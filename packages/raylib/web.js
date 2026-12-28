// The package on a web page. It draws on a canvas, and a finger is a mouse.
(screen) => {
    const { canvas, sounds } = screen, pen = canvas.getContext("2d", { alpha: false });
    const NAMES = { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down", " ": "space", Enter: "enter", Tab: "tab", Shift: "shift" };
    const FONT = 'ui-rounded, "Trebuchet MS", "Segoe UI", sans-serif';
    const down = new Set(), pressed = new Set();
    let mouse = { x: 0, y: 0, z: 0 }, held = false, clicked = false, zoom = 1, wide = 800, high = 600, last = "";
    let size = 1, left = 0, top = 0;                  // how the picture sits on the canvas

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
        if (!down.has(name)) pressed.add(name);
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
        raylib_zoom: () => zoom,
        raylib_is_clicked: () => clicked,
        raylib_is_held: () => held,
        raylib_is_down: (key) => down.has(key),
        raylib_is_pressed: (key) => pressed.has(key),
        raylib_play(file, loud, high) { sounds.play(file, loud, high); },
    };
}
