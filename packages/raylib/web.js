// The package on a web page. It draws on a canvas, and a finger is a mouse.
(screen) => {
    const { canvas, sounds } = screen, pen = canvas.getContext("2d", { alpha: false });
    const NAMES = { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down", " ": "space", Enter: "enter", Tab: "tab", Shift: "shift" };
    const FONT = 'ui-rounded, "Trebuchet MS", "Segoe UI", sans-serif';
    const down = new Set(), pressed = new Set(), fresh = [];
    const NUMBERS = { left: 263, right: 262, up: 265, down: 264, space: 32, enter: 257, tab: 258, shift: 340 };
    const numberOf = (name) => NUMBERS[name] || (/^[a-z0-9]$/.test(name) ? name.toUpperCase().charCodeAt(0) : /^f([1-9]|1[0-2])$/.test(name) ? 289 + Number(name.slice(1)) : 0);
    let mouse = { x: 0, y: 0, z: 0 }, held = false, clicked = false, zoom = 1, wide = 800, high = 600, last = "";
    let size = 1, left = 0, top = 0;                  // how the picture sits on the canvas

    let shown = null, shownPen = null, shownDots = null;        // the last picture from memory

    const paint = (c) => {
        const shade = (x) => Math.max(0, Math.min(255, Math.floor(x * 255)));
        const now = `rgb(${shade(c.x)},${shade(c.y)},${shade(c.z)})`;
        if (now !== last) pen.fillStyle = pen.strokeStyle = last = now;
    };
    const follow = (event) => {
        const area = canvas.getBoundingClientRect(), scale = Math.min(area.width / wide, area.height / high);
        mouse = { x: (event.clientX - area.left - (area.width - wide * scale) / 2) / scale,
                  y: (event.clientY - area.top - (area.height - high * scale) / 2) / scale, z: 0 };
    };
    // The first finger is the mouse. How far the second one is from it says how much to zoom.
    const fingers = new Map();
    const gap = () => { const [a, b] = [...fingers.values()]; return Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)); };
    const touch = (event) => {
        const was = fingers.size === 2 && fingers.has(event.pointerId) ? gap() : 0;
        fingers.set(event.pointerId, { x: event.clientX, y: event.clientY });
        if (was) zoom *= gap() / was;
    };
    canvas.addEventListener("wheel", (event) => {
        follow(event);
        zoom *= Math.exp(-Math.max(-60, Math.min(60, event.deltaY * (event.deltaMode ? 16 : 1))) * (event.ctrlKey ? 0.01 : 0.002));
        event.preventDefault();
    }, { passive: false });
    canvas.addEventListener("pointerdown", (event) => {
        touch(event);
        if (!event.isPrimary) return;
        follow(event);
        held = clicked = true;
        canvas.setPointerCapture(event.pointerId);
        event.preventDefault();
    });
    canvas.addEventListener("pointermove", (event) => {
        if (fingers.has(event.pointerId)) touch(event);
        if (event.isPrimary) follow(event);
    });
    for (const name of ["pointerup", "pointercancel"]) canvas.addEventListener(name, (event) => {
        fingers.delete(event.pointerId);
        if (event.isPrimary) held = false;
    });
    const nameOf = (event) => NAMES[event.key] || event.key.toLowerCase();
    addEventListener("keydown", (event) => {
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        const name = nameOf(event);
        if (!down.has(name)) { pressed.add(name); if (numberOf(name)) fresh.push(numberOf(name)); }
        down.add(name);
        if (NAMES[event.key] || name === "f5" || name === "f9") event.preventDefault();
    });
    addEventListener("keyup", (event) => down.delete(nameOf(event)));
    addEventListener("blur", () => { down.clear(); fingers.clear(); held = false; });

    const write = (what, x, y, tall, color, align, base) => {
        paint(color);
        pen.font = `600 ${tall}px ${FONT}`;
        pen.textAlign = align;
        pen.textBaseline = base;
        pen.fillText(what, x, y);
    };
    // Solids are drawn on a canvas of their own by the graphics card, and that goes in the picture like any other thing.
    // The card reads the group as it is in memory: one quad after another, and it makes the corners itself.
    let solid = null, isFirst = true;
    const wakeSolid = () => {
        const own = document.createElement("canvas"), gl = own.getContext("webgl2", { antialias: true, alpha: true });
        if (!gl) throw new Error("this browser has no WebGL 2, and solids need that");
        const program = gl.createProgram();
        for (const [kind, text] of [[gl.VERTEX_SHADER, `#version 300 es
            uniform mat4 camera;
            layout(location = 0) in vec3 a; layout(location = 1) in vec3 b; layout(location = 2) in vec3 c; layout(location = 3) in vec3 d;
            layout(location = 4) in vec3 color;
            flat out vec3 paint;
            void main() {
                int k = gl_VertexID;
                paint = color;
                gl_Position = camera * vec4(k == 0 ? a : k == 1 ? b : k == 2 ? c : d, 1.0);
            }`], [gl.FRAGMENT_SHADER, `#version 300 es
            precision mediump float;
            flat in vec3 paint;
            out vec4 seen;
            void main() { seen = vec4(paint, 1.0); }`]]) {
            const shader = gl.createShader(kind);
            gl.shaderSource(shader, text);
            gl.compileShader(shader);
            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(shader));
            gl.attachShader(program, shader);
        }
        gl.linkProgram(program);
        gl.useProgram(program);
        gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
        for (let i = 0; i < 5; i++) {
            gl.enableVertexAttribArray(i);
            gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 60, i * 12);
            gl.vertexAttribDivisor(i, 1);
        }
        gl.enable(gl.DEPTH_TEST);
        // A phone can take the graphics card away. Then all of this is made again for the next picture.
        own.addEventListener("webglcontextlost", () => { solid = null; });
        return { own, gl, camera: gl.getUniformLocation(program, "camera") };
    };
    const showDots = (count, across, corner, shownWide, dot) => {
        const rows = count / across;
        if (!shown || shown.width !== across || shown.height !== rows) {
            shown = document.createElement("canvas");
            shown.width = across;
            shown.height = rows;
            shownPen = shown.getContext("2d");
            shownDots = shownPen.createImageData(across, rows);
        }
        const to = new Uint32Array(shownDots.data.buffer);
        for (let i = 0; i < count; i++) to[i] = dot(i);
        shownPen.putImageData(shownDots, 0, 0);
        pen.imageSmoothingEnabled = false;
        pen.drawImage(shown, corner.x, corner.y, shownWide, shownWide * rows / across);
        pen.imageSmoothingEnabled = true;
    };
    return {
        raylib_begin(width, height, title, color) {
            wide = width;
            high = height;
            if (document.title !== title) document.title = title;
            const sharp = window.devicePixelRatio || 1, w = Math.round(canvas.clientWidth * sharp), h = Math.round(canvas.clientHeight * sharp);
            if (canvas.width !== w || canvas.height !== h) {
                canvas.width = w;
                canvas.height = h;
            }
            last = "";
            isFirst = true;
            pen.setTransform(1, 0, 0, 1, 0, 0);
            paint(color);
            pen.fillRect(0, 0, w, h);
            size = Math.min(w / wide, h / high);
            left = Math.round((w - wide * size) / 2);
            top = Math.round((h - high * size) / 2);
            pen.setTransform(size, 0, 0, size, left, top);
        },
        raylib_show() {
            clicked = false;
            zoom = 1;
            pressed.clear();
            fresh.length = 0;
        },
        raylib_wants_to_stop: () => false,
        raylib_box(corner, width, height, color) {
            paint(color);
            // On whole dots of the screen, or there are seams between boxes that touch.
            const x = Math.round(corner.x * size), y = Math.round(corner.y * size);
            pen.fillRect(x / size, y / size, (Math.round((corner.x + width) * size) - x) / size, (Math.round((corner.y + height) * size) - y) / size);
        },
        raylib_quads({ count, each, floats }) {
            // A little bigger, or there are seams between those that touch.
            const more = 0.35 / size;
            for (let i = 0, at = 0; i < count; i++, at += each) {
                let mx = 0, my = 0;
                for (let k = 0; k < 12; k += 3) { mx += floats[at + k] / 4; my += floats[at + k + 1] / 4; }
                paint({ x: floats[at + 12], y: floats[at + 13], z: floats[at + 14] });
                pen.beginPath();
                for (let k = 0; k < 12; k += 3) {
                    const x = floats[at + k], y = floats[at + k + 1];
                    const px = x + (x > mx + 0.01 ? more : x < mx - 0.01 ? -more : 0), py = y + (y > my + 0.01 ? more : y < my - 0.01 ? -more : 0);
                    if (k) pen.lineTo(px, py); else pen.moveTo(px, py);
                }
                pen.fill();
            }
        },
        raylib_solids(camera, { count, floats }) {
            solid = solid || wakeSolid();
            const { own, gl } = solid, w = Math.max(1, Math.round(wide * size)), h = Math.max(1, Math.round(high * size));
            if (own.width !== w || own.height !== h) {
                own.width = w;
                own.height = h;
            }
            gl.viewport(0, 0, w, h);
            gl.clear(gl.COLOR_BUFFER_BIT | (isFirst ? gl.DEPTH_BUFFER_BIT : 0));
            isFirst = false;
            gl.uniformMatrix4fv(solid.camera, false, camera);
            gl.bufferData(gl.ARRAY_BUFFER, floats, gl.STREAM_DRAW);
            gl.drawArraysInstanced(gl.TRIANGLE_FAN, 0, 4, count);
            pen.drawImage(own, 0, 0, wide, high);
        },
        raylib_picture({ bytes }, across, { count, floats }, corner, shownWide) {
            const shade = (x) => Math.max(0, Math.min(255, Math.floor(x * 255)));
            const known = new Uint32Array(256).fill(0xffff00ff);        // a color that is not there is pink
            for (let i = 0; i < Math.min(count, 256); i++) {
                known[i] = (0xff000000 | shade(floats[i * 3 + 2]) << 16 | shade(floats[i * 3 + 1]) << 8 | shade(floats[i * 3])) >>> 0;
            }
            showDots(bytes.length, across, corner, shownWide, (i) => known[bytes[i]]);
        },
        raylib_photo({ count, ints }, across, corner, shownWide) {
            showDots(count, across, corner, shownWide, (i) => (0xff000000 | ints[i]) >>> 0);
        },
        raylib_circle(middle, far, color) {
            if (!(far > 0)) return;
            paint(color);
            pen.beginPath();
            pen.arc(middle.x, middle.y, far, 0, 7);
            pen.fill();
        },
        raylib_ring(middle, far, thick, color) {
            if (!(far > thick / 2)) return;
            paint(color);
            pen.lineWidth = thick;
            pen.beginPath();
            pen.arc(middle.x, middle.y, far - thick / 2, 0, 7);
            pen.stroke();
        },
        raylib_line(start, finish, thick, color) {
            paint(color);
            pen.lineWidth = thick;
            pen.beginPath();
            pen.moveTo(start.x, start.y);
            pen.lineTo(finish.x, finish.y);
            pen.stroke();
        },
        raylib_words(what, corner, size, color) { write(what, corner.x, corner.y, size, color, "left", "top"); },
        raylib_words_around(what, middle, size, color) { write(what, middle.x, middle.y, size, color, "center", "middle"); },
        raylib_number(what, corner, size, color) { write(String(what), corner.x, corner.y, size, color, "left", "top"); },
        raylib_mouse: () => mouse,
        raylib_local_seconds: () => { const d = new Date(); return d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds() + d.getMilliseconds() / 1000; },
        raylib_zoom: () => zoom,
        raylib_is_clicked: () => clicked,
        raylib_is_held: () => held,
        raylib_is_down: (key) => down.has(key),
        raylib_is_pressed: (key) => pressed.has(key),
        raylib_next_key: () => fresh.shift() || 0,
        raylib_play(file, loud, high) { sounds.play(file, loud, high); },
        raylib_sound({ bytes }, from, long, size, pace, loud, high) {
            const made = new Float32Array(Math.floor(long / size));
            const two = (at) => (bytes[at] | bytes[at + 1] << 8) << 16 >> 16;        // so the highest bit is a minus
            for (let i = 0; i < made.length; i++) made[i] = size === 1 ? (bytes[from + i] - 128) / 128 : two(from + i * 2) / 32768;
            sounds.made(made, pace, loud, high);
        },
    };
}
