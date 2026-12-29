#!/bin/sh
# Builds tiny on a machine that has never seen it. No Python, and nothing that was made for this kind of processor.
#
#   sh selfhost/from_wasm.sh [FOLDER]
#
# 1. Something that can run WebAssembly runs the slow machine (seed/run.wasm, written in tiny).
# 2. The slow machine runs the compiler (seed/tiny.middle, written in tiny), and the compiler compiles its own source.
# 3. The slow machine runs the C writer in the same way, and a C compiler makes a real program of that.
# 4. The real program compiles the source again. It has to be the same.
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
work=${1:-"$root/build/from_wasm"}
mkdir -p "$work"
work=$(cd "$work" && pwd)
jsc=/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc

wasm() {            # a program and the folder where its files are
    if command -v node > /dev/null; then
        node "$here/host.js" "$1" "$2"
    elif [ -x "$jsc" ]; then
        "$jsc" "$here/host.js" -- "$1" "$2"
    else
        echo "this needs something that runs WebAssembly: node, or the jsc of a Mac" >&2
        exit 1
    fi
}

slowly() {          # run a program in our language in the middle
    cp "$1" "$work/run.middle"
    wasm "$here/seed/run.wasm" "$work"
    if head -1 "$work/run.report" | grep -q '^line [0-9-]*: '; then
        head -1 "$work/run.report" >&2
        exit 1
    fi
}

to_program() {
    ${CC:-cc} -std=gnu11 -O2 -ffp-contract=off -w "-I$here" "$1" -lm -o "$2"
}

cat "$root/examples/lexer.tiny" "$here/compile.tiny" > "$work/program.tiny"
slowly "$here/seed/tiny.middle"
cp "$work/program.middle" "$work/tiny.middle"
slowly "$here/seed/to_c.middle"
cp "$work/program.c" "$work/tiny.c"
to_program "$work/tiny.c" "$work/tiny"
echo "The slow machine ran the compiler, and the compiler made itself: $work/tiny"

(cd "$work" && ./tiny)
cmp "$work/program.middle" "$work/tiny.middle"
echo "The real program compiled it again, and it is the same."
