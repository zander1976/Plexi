/* What glue.c and silent.c both do, so a rehearsal without a window is the same as one with it. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "outside.h"            /* from host/ */
#include "outside_raylib.h"     /* made from raylib.plexi */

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

/* Seconds since midnight, local time. In a rehearsal it is made up: 65 seconds before midnight, and then as many frames as went by. */
#ifndef __wasm__
#include <sys/time.h>
#endif
#include <time.h>
extern int host_rehearses;
static int rehearsed;               /* frames so far */
float raylib_local_seconds(void)
{
    if (host_rehearses) {
        return 86400.0f - 65.0f + (float)rehearsed / 60.0f;
    }
#ifdef __wasm__
    struct timespec clock;           /* the web has no local time of day here: seconds of the page's clock, as a day */
    clock_gettime(CLOCK_MONOTONIC, &clock);
    return (float)(clock.tv_sec % 86400) + (float)clock.tv_nsec / 1e9f;
#else
    struct timeval now;
    gettimeofday(&now, NULL);
    time_t whole = now.tv_sec;
    struct tm here;
    localtime_r(&whole, &here);
    return (float)(here.tm_hour * 3600 + here.tm_min * 60 + here.tm_sec) + (float)now.tv_usec / 1e6f;
#endif
}

/* Made-up input. The mouse goes round everywhere, and clicks now and then. */

static int back_and_forth(int at, int most)
{
    return at / most % 2 ? most - at % most : at % most;
}

static vec3 made_up_mouse(void)
{
    return (vec3){(float)back_and_forth(rehearsed * 7, 800), (float)back_and_forth(rehearsed * 5, 600), 0};
}

#ifndef PLEXI_READS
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

/* A picture from memory as red, green, blue and 255 for each dot. A color that is not there is pink, so you see it. */
static int32_t picture_rows(int32_t count, int32_t across)
{
    if (across < 1 || count % across != 0) {
        fprintf(stderr, "raylib: a picture of %d dots cannot have %d in every row\n", count, across);
        exit(1);
    }
    return count / across;
}

__attribute__((unused)) static void picture_dots(const uint8_t *dots, int32_t count, const vec3 *colors, int32_t color_count, uint8_t *to)
{
    uint8_t known[256][4];
    for (int i = 0; i < 256; i++) {
        const float all[3] = {i < color_count ? colors[i].x : 1, i < color_count ? colors[i].y : 0, i < color_count ? colors[i].z : 1};
        for (int k = 0; k < 3; k++) {
            known[i][k] = all[k] <= 0 ? 0 : all[k] >= 1 ? 255 : (uint8_t)(all[k] * 255);
        }
        known[i][3] = 255;
    }
    for (int32_t i = 0; i < count; i++) {
        memcpy(to + (size_t)i * 4, known[dots[i]], 4);
    }
}

__attribute__((unused)) static void photo_dots(const int32_t *dots, int32_t count, uint8_t *to)
{
    for (int32_t i = 0; i < count; i++) {
        uint32_t one = (uint32_t)dots[i];
        to[i * 4] = one & 255;
        to[i * 4 + 1] = one >> 8 & 255;
        to[i * 4 + 2] = one >> 16 & 255;
        to[i * 4 + 3] = 255;
    }
}

/* A sound from memory. */

static void check_sound(int32_t count, int32_t from, int32_t length, int32_t size, int32_t pace)
{
    if (from < 0 || length < 0 || from > count - length || (size != 1 && size != 2) || pace < 1000 || pace > 200000) {
        fprintf(stderr, "raylib: a sound from byte %d, %d long, of %d bytes each and %d in a second, is not in memory like that\n", from, length, size, pace);
        exit(1);
    }
}

#ifndef PLAYS_NOTHING
/* From -1 to 1. A wav has 128 in the middle for one byte, and 0 for two. */
static float speaker_at(const uint8_t *from, int32_t size, int32_t at)
{
    return size == 1 ? (from[at] - 128) / 128.0f : (int16_t)(from[at * 2] | from[at * 2 + 1] << 8) / 32768.0f;
}
#endif

/* Everything that goes out */

#define SEEN(...) do { const float seen_[] = {__VA_ARGS__}; host_seen(__func__, sizeof __func__); host_seen(seen_, sizeof seen_); } while (0)
#define SEEN_PICTURE() do { SEEN((float)across, (float)picture_rows(count, across), XYZ(corner), wide); host_seen(dots, (size_t)count); \
                            host_seen(colors, (size_t)color_count * sizeof *colors); } while (0)
#define SEEN_PHOTO() do { SEEN((float)across, (float)picture_rows(count, across), XYZ(corner), wide); host_seen(dots, (size_t)count * 4); } while (0)
#define SEEN_TEXT(what) host_seen(what, strlen(what))
#define SEEN_SOUND() do { SEEN((float)size, (float)pace, loud, high); check_sound(count, from, length, size, pace); \
                          host_seen(all + from, (size_t)length); } while (0)
#define XYZ(v) (v).x, (v).y, (v).z
