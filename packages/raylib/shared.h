/* What glue.c and silent.c both do, so a rehearsal without a window is the same as one with it. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "outside.h"            /* from host/ */
#include "outside_raylib.h"     /* made from raylib.tiny */

enum { LEFT = 263, RIGHT = 262, UP = 265, DOWN = 264, SPACE = 32, ENTER = 257, TAB = 258, SHIFT = 340, F1 = 290 };

/* The number that raylib has for a key. */
static int key_called(const char *name)
{
    static const struct { const char *name; int key; } known[] = {
        {"left", LEFT}, {"right", RIGHT}, {"up", UP}, {"down", DOWN}, {"space", SPACE}, {"enter", ENTER}, {"tab", TAB},
        {"shift", SHIFT}};
    char c = name[0];
    if (c && !name[1] && ((c >= '0' && c <= '9') || (c >= 'a' && c <= 'z'))) {
        return c >= 'a' ? c - 'a' + 'A' : c;
    }
    for (size_t i = 0; i < sizeof known / sizeof *known; i++) {
        if (strcmp(name, known[i].name) == 0) {
            return known[i].key;
        }
    }
    int number = c == 'f' ? atoi(name + 1) : 0;
    if (number >= 1 && number <= 12) {
        return F1 + number - 1;
    }
    fprintf(stderr, "raylib: there is no key called '%s'\n", name);
    exit(1);
}

/* Made-up input. The mouse goes round everywhere, and clicks now and then. */
static int rehearsed;               /* frames so far */

static int back_and_forth(int at, int most)
{
    return at / most % 2 ? most - at % most : at % most;
}

static vec3 made_up_mouse(void)
{
    return (vec3){(float)back_and_forth(rehearsed * 7, 800), (float)back_and_forth(rehearsed * 5, 600), 0};
}

#ifndef TINY_READS
static bool made_up_click(void) { return rehearsed % 45 == 30; }

static bool made_up_down(int key)
{
    bool goes_right = rehearsed / 90 % 2 == 0;
    return key == SPACE || ((key == RIGHT || key == DOWN) && goes_right) || ((key == LEFT || key == UP) && !goes_right);
}

/* An arrow when made_up_down changes, and a space now and then. */
static int made_up_next_key(void)
{
    static int told = -1;
    if (told == rehearsed) {
        return 0;
    }
    told = rehearsed;
    return rehearsed % 90 == 0 ? (rehearsed / 90 % 2 == 0 ? RIGHT : LEFT) : rehearsed % 45 == 10 ? SPACE : 0;
}

#else
/* read.py: somebody wrote down what the finger does, and wants to know what there is to see and hear. */
void reads_finger(float *x, float *y);
bool reads_click(void), reads_hold(void), reads_down(const char *key), reads_pressed(const char *key);
void reads_shown(const char *how, const char *words);
#endif

/* Everything that goes out */

#define SEEN(...) do { const float seen_[] = {__VA_ARGS__}; host_seen(__func__, sizeof __func__); host_seen(seen_, sizeof seen_); } while (0)
#define SEEN_TEXT(what) host_seen(what, strlen(what))
#define XYZ(v) (v).x, (v).y, (v).z
