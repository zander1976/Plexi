/* Follows every read and write of a program through a model of the cache. report.py builds games with this.
 *
 * clang puts a call before each access that is left after optimizing, so this sees what really happens.
 * The model: 128 KB in 8 ways near the core and 16 MB in 16 ways behind it, in lines of 128 bytes, and what was
 * used longest ago goes first. A real core also guesses what comes next. So misses are counted in two kinds:
 * one line after another, which it guesses well, and jumps, which it does not. */
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <mach-o/dyld.h>
#include "memory.h"

enum { LINE = 7, NEAR_SETS = 128, NEAR_WAYS = 8, FAR_SETS = 8192, FAR_WAYS = 16, PLACES = 1 << 16, MOST_FIELDS = 1024 };

typedef struct { uint64_t reads, writes, bytes, misses, jumps, far; } counts;
typedef struct { uintptr_t code; uintptr_t last_line; int32_t fields[4]; counts all; } place;

static uint64_t near_lines[NEAR_SETS][NEAR_WAYS], far_lines[FAR_SETS][FAR_WAYS];
static place places[PLACES];
static counts by_field[MOST_FIELDS + 1];
static bool is_on;

static bool is_there(uint64_t *ways, int count, uint64_t line)
{
    int at = 0;
    while (at < count - 1 && ways[at] != line) at++;
    bool found = ways[at] == line;
    memmove(ways + 1, ways, (size_t)at * sizeof *ways);
    ways[0] = line;
    return found;
}

static int field_of(uintptr_t address)
{
    static int last;
    for (int i = 0; i < memory_map_count; i++) {
        int at = (last + i) % memory_map_count;
        const memory_field *f = &memory_map[at];
        uintptr_t offset = address - (uintptr_t)f->start;
        if (offset < f->size && offset % f->each >= f->offset && offset % f->each < f->offset + f->width) {
            last = at;
            return at;
        }
    }
    return MOST_FIELDS;         /* not memory of the game: notes about what touches, or the stack */
}

static void look(uintptr_t address, uint32_t bytes, bool is_write, uintptr_t code)
{
    if (!is_on) return;
    uint64_t line = (address >> LINE) + 1;      /* 0 is an empty place */
    size_t slot = (code >> 2) * 2654435761u % PLACES;
    while (places[slot].code && places[slot].code != code) slot = (slot + 1) % PLACES;
    place *here = &places[slot];
    if (!here->code) {
        here->code = code;
        for (int i = 0; i < 4; i++) here->fields[i] = -1;
    }
    int field = field_of(address);
    for (int i = 0; i < 4 && here->fields[i] != field; i++) {
        if (here->fields[i] < 0) { here->fields[i] = field; break; }
    }
    counts one = {!is_write, is_write, bytes, 0, 0, 0};
    if (!is_there(near_lines[line % NEAR_SETS], NEAR_WAYS, line)) {
        one.misses = 1;
        one.jumps = line - here->last_line > 1;
        one.far = !is_there(far_lines[line % FAR_SETS], FAR_WAYS, line);
    }
    here->last_line = line;
    counts *both[2] = {&here->all, &by_field[field]};
    for (int i = 0; i < 2; i++) {
        both[i]->reads += one.reads; both[i]->writes += one.writes; both[i]->bytes += one.bytes;
        both[i]->misses += one.misses; both[i]->jumps += one.jumps; both[i]->far += one.far;
    }
}

#define ACCESS(size) \
    void __sanitizer_cov_load##size(void *at); void __sanitizer_cov_store##size(void *at); \
    void __sanitizer_cov_load##size(void *at) { look((uintptr_t)at, size, false, (uintptr_t)__builtin_return_address(0)); } \
    void __sanitizer_cov_store##size(void *at) { look((uintptr_t)at, size, true, (uintptr_t)__builtin_return_address(0)); }
ACCESS(1) ACCESS(2) ACCESS(4) ACCESS(8) ACCESS(16)

void memory_watch(bool on) { is_on = on; }

/* code reads writes bytes misses jumps far fields..., all since it was turned on */
void memory_report(void)
{
    printf("base %lx\n", (unsigned long)_dyld_get_image_header(0));
    for (int i = 0; i < PLACES; i++) {
        const place *p = &places[i];
        if (!p->code) continue;
        printf("code %lx %llu %llu %llu %llu %llu %llu", (unsigned long)p->code, p->all.reads, p->all.writes, p->all.bytes,
               p->all.misses, p->all.jumps, p->all.far);
        for (int f = 0; f < 4 && p->fields[f] >= 0; f++) {
            printf(" %s", p->fields[f] == MOST_FIELDS ? "-" : memory_map[p->fields[f]].name);
        }
        printf("\n");
    }
    for (int i = 0; i <= MOST_FIELDS; i++) {
        const counts *c = &by_field[i];
        if (c->reads + c->writes == 0) continue;
        printf("field %s %llu %llu %llu %llu %llu %llu\n", i == MOST_FIELDS ? "-" : memory_map[i].name, c->reads, c->writes,
               c->bytes, c->misses, c->jumps, c->far);
    }
}
