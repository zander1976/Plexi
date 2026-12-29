#!/bin/sh
# Builds tiny from tiny, with only a C compiler. No Python.
#
#   sh selfhost/build.sh            the seed builds the compiler, the compiler builds itself, and both have to be the same
#   sh selfhost/build.sh a.tiny b   compiles the program a.tiny to b. Only what selfhost/compile.tiny knows
#   sh selfhost/build.sh folder b   the same for a folder with a main.tiny
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
work="$root/build/selfhost"
mkdir -p "$work"

to_program() {      # C in, a program out
    ${CC:-cc} -std=gnu11 -O2 -ffp-contract=off -w "-I$here" "$1" -lm -o "$2"
}

to_c() {            # tiny in, C out, with the compiler and the C writer that are in $1
    cp "$2" "$work/program.tiny"
    (cd "$work" && "./$1tiny" && "./$1to_c")
    if ! head -1 "$work/program.middle" | grep -q '^middle'; then
        cat "$work/program.middle" >&2
        exit 1
    fi
    cp "$work/program.c" "$3"
}

cat "$root/examples/lexer.tiny" "$here/compile.tiny" > "$work/source.tiny"
cat "$here/middle.tiny" "$here/to_c.tiny" > "$work/to_c.tiny"
to_program "$here/seed/tiny.c" "$work/seed_tiny"
to_program "$here/seed/to_c.c" "$work/seed_to_c"
to_c seed_ "$work/source.tiny" "$work/new_tiny.c"
to_c seed_ "$work/to_c.tiny" "$work/new_to_c.c"
to_program "$work/new_tiny.c" "$work/new_tiny"
to_program "$work/new_to_c.c" "$work/new_to_c"

if [ $# -eq 2 ]; then
    program="$1"
    if [ -d "$1" ]; then            # all files as one text: main first, and a line with its name before each other one
        program="$work/together.tiny"
        cat "$1/main.tiny" > "$program"
        for file in "$1"/*.tiny; do
            name=$(basename "$file" .tiny)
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

to_c new_ "$work/source.tiny" "$work/again_tiny.c"
to_c new_ "$work/to_c.tiny" "$work/again_to_c.c"
cmp "$work/new_tiny.c" "$work/again_tiny.c"
cmp "$work/new_to_c.c" "$work/again_to_c.c"
echo "The compiler built itself, and it is the same."
if cmp -s "$work/again_tiny.c" "$here/seed/tiny.c" && cmp -s "$work/again_to_c.c" "$here/seed/to_c.c"; then
    echo "The seed is up to date."
else
    echo "The source is newer than the seed. If all is well: ./tiny selfhost seed"
fi
