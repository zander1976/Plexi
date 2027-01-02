#!/bin/sh
# Builds plexi on a machine that has never seen it. No Python, and nothing that was made for this kind of processor.
#
#   sh selfhost/from_wasm.sh [FOLDER]
#
# 1. Something that can run WebAssembly runs the slow machine (seed/run.wasm, written in plexi).
# 2. The slow machine runs the compiler (seed/plexi.middle, written in plexi), and the compiler compiles its own source.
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

cat "$root/examples/lexer.plexi" "$here/in_files.plexi" "$here/leibniz.plexi" "$here/givens.plexi" "$here/matrices.plexi" "$here/touching.plexi" "$here/units.plexi" "$here/colors.plexi" "$here/worked_out.plexi" "$here/text_constants.plexi" "$here/answers.plexi" "$here/homes.plexi" "$here/blocks.plexi" "$here/points.plexi" "$here/bits.plexi" "$here/areas.plexi" "$here/blames.plexi" "$here/pulls.plexi" "$here/slopes.plexi" "$here/rates.plexi" "$here/picks.plexi" "$here/said.plexi" "$here/clock.plexi" "$here/compile.plexi" "$here/stories.plexi" "$here/checks.plexi" "$here/keep.plexi" > "$work/program.plexi"
slowly "$here/seed/plexi.middle"
cp "$work/program.middle" "$work/plexi.middle"
slowly "$here/seed/to_c.middle"
cp "$work/program.c" "$work/plexi.c"
to_program "$work/plexi.c" "$work/plexi"
echo "The slow machine ran the compiler, and the compiler made itself: $work/plexi"

(cd "$work" && ./plexi)
cmp "$work/program.middle" "$work/plexi.middle"
echo "The real program compiled it again, and it is the same."
