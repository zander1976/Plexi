/* The physics of examples/crates the way someone would write it in C, on one core: a grid with a list for
 * every cell, and every pair handled once, for both sides. Same doors as the compiled plexi program. */
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include "heap.h"

typedef struct { float x, y, half_x, half_y, speed_x, speed_y, push_x, push_y, give; } thing;

static thing things[ROOM];
static int count, *cell_first, *after, big[16], bigs, wide, high;
static float left, top;
static const float CELL = 6.0f, SMALL = 0.0020833f;

void heap_put(body b)
{
    if (b.half.x * 2 > CELL) {
        big[bigs++] = count;
    }
    things[count++] = (thing){b.position.x, b.position.y, b.half.x, b.half.y, 0, 0, 0, 0, b.give};
}

static float between(float x, float low, float high)
{
    return x < low ? low : x > high ? high : x;
}

static inline void meet(thing *a, thing *b)
{
    float gap_x = a->x - b->x, gap_y = a->y - b->y;
    float deep_x = a->half_x + b->half_x - fabsf(gap_x), deep_y = a->half_y + b->half_y - fabsf(gap_y);
    if (deep_x <= 0 || deep_y <= 0) {
        return;
    }
    float speed_x = b->speed_x - a->speed_x, speed_y = b->speed_y - a->speed_y, x, y;
    if (deep_x < deep_y) {
        float side = gap_x < 0 ? -1 : 1, strength = fmaxf(deep_x * 60000 + speed_x * side * 70, 0);
        x = strength * side;
        y = between(speed_y * 70, -strength * 0.5f, strength * 0.5f);
    } else {
        float side = gap_y < 0 ? -1 : 1, strength = fmaxf(deep_y * 60000 + speed_y * side * 70, 0);
        x = between(speed_x * 70, -strength * 0.5f, strength * 0.5f);
        y = strength * side;
    }
    a->push_x += x;
    a->push_y += y;
    b->push_x -= x;
    b->push_y -= y;
}

static void small_step(void)
{
    if (!after) {
        wide = COLUMNS * 7 / 6 + 40;
        high = 400;
        left = -60;
        top = -1700;
        after = malloc(sizeof *after * ROOM);
        cell_first = malloc(sizeof *cell_first * (size_t)wide * high);
    }
    for (int i = 0; i < wide * high; i++) {
        cell_first[i] = -1;
    }
    for (int i = 0; i < count; i++) {
        things[i].push_x = things[i].push_y = 0;
    }
    for (int i = 0; i < count; i++) {
        thing *me = &things[i];
        if (me->half_x * 2 > CELL) {
            continue;
        }
        for (int b = 0; b < bigs; b++) {
            meet(me, &things[big[b]]);
        }
        int x = (int)((me->x - left) / CELL), y = (int)((me->y - top) / CELL);
        if (x < 1 || y < 1 || x >= wide - 1 || y >= high - 1) {
            abort();
        }
        for (int down = y - 1; down <= y + 1; down++) {     /* only those already in the grid, so each pair once */
            for (int along = x - 1; along <= x + 1; along++) {
                for (int j = cell_first[down * wide + along]; j >= 0; j = after[j]) {
                    meet(me, &things[j]);
                }
            }
        }
        after[i] = cell_first[y * wide + x];
        cell_first[y * wide + x] = i;
    }
    for (int i = 0; i < count; i++) {
        thing *t = &things[i];
        if (t->give > 0) {
            t->speed_x += t->push_x * SMALL;
            t->speed_y += (t->push_y + 500) * SMALL;
        }
        t->x += t->speed_x * SMALL;
        t->y += t->speed_y * SMALL;
    }
}

void heap_step(void)
{
    for (int i = 0; i < 4; i++) {
        small_step();
    }
}

float heap_height(void)     /* all y added up */
{
    float sum = 0;
    for (int i = 0; i < count; i++) {
        sum += things[i].y;
    }
    return sum;
}
