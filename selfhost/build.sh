#!/bin/sh
# Builds plexi from plexi, with only a C compiler. No Python.
#
#   sh selfhost/build.sh            the seed builds the compiler, the compiler builds itself, and both have to be the same
#   sh selfhost/build.sh a.plexi b   compiles the program a.plexi to b. Only what selfhost/compile.plexi knows
#   sh selfhost/build.sh folder b   the same for a folder with a main.plexi. The packages it uses come along, and their C (package.toml) too
#   sh selfhost/build.sh a x b y    more programs at once, with one compiler. A game (with an update) gets host/game.c; PLEXI_SILENT=1 without window or sound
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

cat "$root/examples/lexer.plexi" "$here/in_files.plexi" "$here/leibniz.plexi" "$here/givens.plexi" "$here/matrices.plexi" "$here/touching.plexi" "$here/units.plexi" "$here/colors.plexi" "$here/worked_out.plexi" "$here/text_constants.plexi" "$here/answers.plexi" "$here/homes.plexi" "$here/blocks.plexi" "$here/points.plexi" "$here/bits.plexi" "$here/areas.plexi" "$here/blames.plexi" "$here/pulls.plexi" "$here/slopes.plexi" "$here/rates.plexi" "$here/picks.plexi" "$here/said.plexi" "$here/clock.plexi" "$here/compile.plexi" "$here/stories.plexi" "$here/checks.plexi" "$here/keep.plexi" > "$work/source.plexi"
cat "$here/middle.plexi" "$here/kernels.plexi" "$here/to_c.plexi" > "$work/to_c.plexi"
to_program "$here/seed/plexi.c" "$work/seed_plexi"
to_program "$here/seed/to_c.c" "$work/seed_to_c"
to_c seed_ "$work/source.plexi" "$work/new_plexi.c"
to_c seed_ "$work/to_c.plexi" "$work/new_to_c.c"
to_program "$work/new_plexi.c" "$work/new_plexi"
to_program "$work/new_to_c.c" "$work/new_to_c"

build_one() {      # all files as one text: main first, and a line with its name before each other one. Packages too
    made="$2"
    if [ -d "$1" ]; then
        home=$(cd "$1" && pwd)
        cp "$home/main.plexi" "$work/file_main"
        names=$(for file in "$home"/*.plexi; do basename "$file" .plexi; done | grep -v '^main$' | tr '\n' ' ' || true)
        for name in $names; do cp "$home/$name.plexi" "$work/file_$name"; done
        names="main $names"
    else
        home=$(cd "$(dirname "$1")" && pwd)
        cp "$1" "$work/file_main"
        names=main
    fi
    rm -f "$work/outside.txt"
    waiting="$names"
    while [ -n "$waiting" ]; do         # what each file says it uses, the way python/compiler/__init__.py finds it: the program's own packages first
        set -- $waiting
        file=$1
        shift
        waiting="$*"
        for name in $(sed -n 's/^[[:space:]]*use[[:space:]]\{1,\}\([A-Za-z0-9_]\{1,\}\).*/\1/p' "$work/file_$file"); do
            case " $names " in *" $name "*) continue ;; esac
            folder=""
            for place in "$home/packages/$name" "$root/packages/$name"; do
                if [ -z "$folder" ] && [ -f "$place/$name.plexi" ]; then folder=$place; fi
            done
            if [ -z "$folder" ]; then
                echo "$file.plexi: there is no package called '$name'" >&2
                exit 1
            fi
            cp "$folder/$name.plexi" "$work/file_$name"
            names="$names $name"
            waiting="$waiting $name"
            if [ -f "$folder/package.toml" ]; then
                echo "$folder" >> "$work/outside.txt"
            fi
        done
    done
    program="$work/together.plexi"
    cat "$work/file_main" > "$program"
    for name in $(echo "$names" | tr ' ' '\n' | grep -v '^main$' | LC_ALL=C sort); do
        printf '\n\001file %s\n' "$name" >> "$program"
        cat "$work/file_$name" >> "$program"
        rm "$work/file_$name"
    done
    rm "$work/file_main"
    rm -f "$work/program_outside.h"
    to_c new_ "$program" "$work/made.c"
    # A game has an update: host/game.c gives it its turns, in our window (host/sdl.c, with SDL2) or in the one of a package (host/plain.c).
    # Everything else has a start, and that is all
    is_game=""
    grep -q '^void game_update' "$work/made.c" && is_game=yes
    silent=${PLEXI_SILENT:-}
    [ -n "$is_game" ] || silent=1
    # What a package has in C, as package.toml says in [outside.NAME]: silent if there is one and nobody looks, mac on a Mac, or else code.
    # Like play.py
    more=""
    has_outside=""
    if [ -f "$work/outside.txt" ]; then
        for folder in $(cat "$work/outside.txt"); do
            for library in $(sed -n 's/^\[outside\.\([A-Za-z0-9_]*\)\].*/\1/p' "$folder/package.toml"); do
                say() {     # the files of one key in [outside.library]
                    awk -v want="$1" -v part="[outside.$library]" '
                        /^\[/ { inside = ($0 == part) }
                        inside && $1 == want && $2 == "=" { sub(/^[^=]*=[ \t]*/, ""); sub(/#.*/, ""); gsub(/[][",]/, " "); print }' "$folder/package.toml"
                }
                has_outside=yes
                files=""
                [ -n "$silent" ] && files=$(say silent)
                if [ -z "$files" ] && [ "$(uname)" = Darwin ] && [ -n "$(say mac)" ] && [ "${PLEXI_RAYLIB:-}" != 1 ]; then
                    files=$(say mac)
                    more="$more -fobjc-arc"
                    for name in $(say frameworks); do more="$more -framework $name"; done
                fi
                if [ -z "$files" ]; then
                    files=$(say code)
                    for need in $(say needs); do
                        if ! more="$more $(pkg-config --cflags --libs "$need" 2>/dev/null)"; then
                            echo "$library needs $need, and that is not here. $(say help)" >&2
                            exit 1
                        fi
                    done
                fi
                cp "$work/program_outside.h" "$work/outside_$library.h"
                for file in $files; do more="$more $folder/$file"; done
            done
        done
    fi
    more="$more -I$work -I$root/host"
    if [ -n "$is_game" ]; then
        knows="-DGAME=game"
        if grep -q '^#include "window.h"' "$work/made.c"; then
            echo '#include "window.h"' > "$work/game.h"
            more="$more $root/host/sdl.c $(sdl2-config --cflags --libs)"
            grep -q 'at\$controls\$keep' "$work/made.c" && knows="$knows -DGAME_KEEPS"
        else
            echo '#include <stdint.h>' > "$work/game.h"
            more="$more $root/host/plain.c"
            knows="$knows -DGAME_IS_PLAIN"
            grep -q '^int32_t game_over_get' "$work/made.c" && knows="$knows -DGAME_ENDS"
            grep -q '^int32_t game_again_get' "$work/made.c" && knows="$knows -DGAME_STARTS_OVER"
            grep -q '^int32_t game_score_get' "$work/made.c" && knows="$knows -DGAME_SCORES"
        fi
        printf 'void game_start(void);\nvoid game_update(float dt);\n' >> "$work/game.h"
        for name in over again score; do printf 'int32_t game_%s_get(int32_t row);\n' $name >> "$work/game.h"; done
        more="$more $knows -DGAME_HEADER=\"$work/game.h\" $root/host/game.c"
    elif [ -n "$has_outside" ]; then
        more="$more $here/outside.c"
    fi
    ${CC:-cc} -std=gnu11 -O2 -ffp-contract=off -pthread -w "-I$here" "$work/made.c" $more -lm -o "$made"
}

if [ $# -ge 2 ]; then
    while [ $# -ge 2 ]; do
        build_one "$1" "$2"
        shift 2
    done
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
