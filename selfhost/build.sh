#!/bin/sh
# Builds plexi from plexi, with only a C compiler. No Python.
#
#   sh selfhost/build.sh            the seed builds the compiler, the compiler builds itself, and both have to be the same
#   sh selfhost/build.sh a.plexi b   compiles the program a.plexi to b. Only what selfhost/compile.plexi knows
#   sh selfhost/build.sh folder b   the same for a folder with a main.plexi
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
work="$root/build/selfhost"
mkdir -p "$work"

to_program() {      # C in, a program out
    ${CC:-cc} -std=gnu11 -O2 -ffp-contract=off -w "-I$here" "$1" -lm -o "$2"
}

to_c() {            # plexi in, C out, with the compiler and the C writer that are in $1
    cp "$2" "$work/program.plexi"
    (cd "$work" && "./$1plexi" && "./$1to_c")
    if ! head -1 "$work/program.middle" | grep -q '^middle'; then
        cat "$work/program.middle" >&2
        exit 1
    fi
    cp "$work/program.c" "$3"
}

cat "$root/examples/lexer.plexi" "$here/in_files.plexi" "$here/givens.plexi" "$here/touching.plexi" "$here/units.plexi" "$here/colors.plexi" "$here/blocks.plexi" "$here/points.plexi" "$here/bits.plexi" "$here/areas.plexi" "$here/blames.plexi" "$here/pulls.plexi" "$here/slopes.plexi" "$here/rates.plexi" "$here/picks.plexi" "$here/said.plexi" "$here/clock.plexi" "$here/compile.plexi" "$here/stories.plexi" "$here/checks.plexi" "$here/keep.plexi" > "$work/source.plexi"
cat "$here/middle.plexi" "$here/kernels.plexi" "$here/to_c.plexi" > "$work/to_c.plexi"
to_program "$here/seed/plexi.c" "$work/seed_plexi"
to_program "$here/seed/to_c.c" "$work/seed_to_c"
to_c seed_ "$work/source.plexi" "$work/new_plexi.c"
to_c seed_ "$work/to_c.plexi" "$work/new_to_c.c"
to_program "$work/new_plexi.c" "$work/new_plexi"
to_program "$work/new_to_c.c" "$work/new_to_c"

if [ $# -eq 2 ]; then
    program="$1"
    if [ -d "$1" ]; then            # all files as one text: main first, and a line with its name before each other one
        program="$work/together.plexi"
        cat "$1/main.plexi" > "$program"
        for file in "$1"/*.plexi; do
            name=$(basename "$file" .plexi)
            if [ "$name" != main ]; then
                printf '\nfile %s\n' "$name" >> "$program"
                cat "$file" >> "$program"
            fi
        done
    fi
    to_c new_ "$program" "$work/made.c"
    to_program "$work/made.c" "$2"
    exit 0
fi

to_c new_ "$work/source.plexi" "$work/again_plexi.c"
to_c new_ "$work/to_c.plexi" "$work/again_to_c.c"
cmp "$work/new_plexi.c" "$work/again_plexi.c"
cmp "$work/new_to_c.c" "$work/again_to_c.c"
echo "The compiler built itself, and it is the same."
if cmp -s "$work/again_plexi.c" "$here/seed/plexi.c" && cmp -s "$work/again_to_c.c" "$here/seed/to_c.c"; then
    echo "The seed is up to date."
else
    echo "The source is newer than the seed. If all is well: ./plexi selfhost seed"
fi
