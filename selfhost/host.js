// The outside world for a program that selfhost/to_wasm.plexi made. It is this small: read a file, write a file, and say what went wrong.
//
//     jsc selfhost/host.js -- program.wasm FOLDER          jsc comes with every Mac, but not where you would look: see selfhost.py
//     node selfhost/host.js program.wasm FOLDER
//
// In a browser: run_plexi(bytes, files). Files is a Map from names to Uint8Array, and what the program saves is in there afterwards.

function run_plexi(bytes, files, start = "start") {
    let memory, said = "";
    const here = (at, size) => new Uint8Array(memory.buffer, at, size);
    const text = (at, size) => { let out = ""; for (const letter of here(at, size)) out += String.fromCharCode(letter); return out; };
    const plexi = {
        load(name, size, to, room) {            // how many bytes, or -1. If room is less than 0 it has to be exactly that many
            const file = files.get(text(name, size));
            if (!file || (room < 0 ? file.length !== -room : file.length > room)) return -1;
            here(to, file.length).set(file);
            return file.length;
        },
        load_after(name, size, to, room, low, high, each) {     // the numbers behind the first `after` bytes: how many there were, or -1
            const file = files.get(text(name, size)), after = high * 4294967296 + (low >>> 0);      // an int64 in two halves
            if (!file || after < 0 || file.length < after) return -1;
            const many = Math.min(room, Math.floor((file.length - after) / each));
            here(to, many * each).set(file.subarray(after, after + many * each));
            return many;
        },
        save(name, size, from, many) { return files.set(text(name, size), here(from, many).slice()) ? 1 : 0; },
        wrong(kind, line, a, b, c, name, size) {
            const memory_name = text(name, size);
            const file = names[Math.floor(line / 20000)];               // which file is in the number too: see lines_a_file in middle.plexi
            said = (file ? `${file}.plexi, ` : "") + `line ${line % 20000}: ` + [, `${memory_name}.${a} does not exist, ${memory_name} has ${b} items`, `${memory_name} is full, it has room for ${a}`, "this divides by 0",
                `part(${memory_name}, ${a}, ${b}) goes outside ${memory_name}, which has ${c} bytes`, memory_name, `a ${memory_name} has no part ${a}, the last one is ${b - 1}`][kind];
            throw new Error(said);
        },
    };
    const module = new WebAssembly.Module(bytes);
    const names = [""];                         // of all files but main
    for (const part of WebAssembly.Module.customSections(module, "files")) {
        for (const letter of new Uint8Array(part)) letter === 10 ? names.push("") : names[names.length - 1] += String.fromCharCode(letter);
        names.unshift("");
    }
    const program = new WebAssembly.Instance(module, { plexi }).exports;
    memory = program.memory;
    program.begin_all();
    try { program[start](); } catch (error) { if (!said) throw error; }
    return { said, program };
}

// Files that are really there. They are written when the program is done
class Folder {
    constructor(read, write, given = []) {      // given: load given from arguments, a file whose name is empty. Each word with a newline behind it
        this.read = read; this.write = write; this.fresh = new Map();
        this.given = new Uint8Array([...given.map(word => word + "\n").join("")].map(letter => letter.charCodeAt(0) & 255));
    }
    get(name) { if (name === "") return this.given; if (this.fresh.has(name)) return this.fresh.get(name); try { return this.read(name); } catch { return undefined; } }
    set(name, bytes) { if (name === "") return false; this.fresh.set(name, bytes); return true; }
    keep() { for (const [name, bytes] of this.fresh) this.write(name, bytes); }
}

if (typeof readFile === "function" || typeof process === "object") {
    const is_node = typeof process === "object";
    const [program, folder = ".", ...given] = is_node ? process.argv.slice(2) : arguments;
    const fs = is_node ? require("fs") : null;
    const read = is_node ? path => new Uint8Array(fs.readFileSync(path)) : path => readFile(path, "binary");
    const write = is_node ? fs.writeFileSync : writeFile;
    const files = new Folder(name => read(`${folder}/${name}`), (name, bytes) => write(`${folder}/${name}`, bytes), given);
    const { said } = run_plexi(read(program), files);
    files.keep();
    if (said) { is_node ? console.log(said) : print(said); is_node ? process.exit(1) : quit(1); }
}
