// Between a game and whatever runs it: a page, or a test without one. Knows nothing about screens.
"use strict";

// files: {name: Uint8Array}. keep: where saved files go, with get, set and remove, or null.
// outside: {C name: function}, and kinds: {C name: [kinds of what goes in, kind that comes out]}. A whole group is the number
// of ints and floats in one item, or 0 for bytes. The page gets it as {count, each, floats, ints}, and may only look at it during the call.
function wakeGame(bytes, { files = {}, keep = null, outside = {}, kinds = {}, box = () => {}, say = () => {}, now = () => 0 }) {
    let memory;
    const kept = new Map(Object.entries(files));
    const reader = new TextDecoder(), writer = new TextEncoder();
    const words = (at, length) => reader.decode(new Uint8Array(memory.buffer, at, length));
    const textAt = (at) => {
        const all = new Uint8Array(memory.buffer);
        let end = at;
        while (all[end]) end++;
        return words(at, end - at);
    };
    const read = {
        vec3: (at) => { const v = new Float32Array(memory.buffer, at, 3); return { x: v[0], y: v[1], z: v[2] }; },
        vec4: (at) => new Float32Array(memory.buffer, at, 4), mat4: (at) => new Float32Array(memory.buffer, at, 16),
        text: textAt, bool: (x) => x !== 0, int: (x) => x, float: (x) => x,
    };
    const host = {
        page_now: () => now() * 1000,
        page_say: (at, length) => say(words(at, length)),
        page_stop: () => { throw new Error("the game stopped"); },
        page_box: box,
        page_file: (nameAt, to, most) => {
            const name = textAt(nameAt), found = (keep && keep.get(name)) || kept.get(name);
            if (!found) return -1;
            if (found.length <= most) new Uint8Array(memory.buffer).set(found, to);
            return found.length;
        },
        page_keep: (nameAt, from, size) => {
            const name = textAt(nameAt);
            if (from === 0) {
                kept.delete(name);
                if (keep) keep.remove(name);
                return 1;
            }
            const copy = new Uint8Array(memory.buffer, from, size).slice();
            if (keep) return keep.set(name, copy) ? 1 : 0;
            kept.set(name, copy);
            return 1;
        },
    };
    for (const [name, [given, result]] of Object.entries(kinds)) {
        const work = outside[name];
        if (!work) throw new Error(`the page has no ${name}`);
        // A vec3 comes as a place in memory, and one that goes back gets such a place first. That is how C does it here.
        host[name] = (...values) => {
            const back = result === "vec3" ? values.shift() : 0;
            let at = 0;
            const answer = work(...given.map((kind) => {
                const value = values[at++];
                if (typeof kind !== "number") return read[kind](value);
                const count = values[at++];
                if (kind === 0) return { count, bytes: new Uint8Array(memory.buffer, value, count) };
                return { count, each: kind, floats: new Float32Array(memory.buffer, value, count * kind), ints: new Int32Array(memory.buffer, value, count * kind) };
            }));
            if (result === "vec3") new Float32Array(memory.buffer, back, 3).set([answer.x, answer.y, answer.z]);
            else return result === null ? undefined : Number(answer);
        };
    }
    const game = new WebAssembly.Instance(new WebAssembly.Module(bytes), { env: host }).exports;
    memory = game.memory;
    return game;
}
