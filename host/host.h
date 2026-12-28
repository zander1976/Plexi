/* What every host does the same way: time a game, and change it while it runs. sdl.c and plain.c use this. */
#ifndef HOST_HOST_H
#define HOST_HOST_H
#include <dlfcn.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "game.h"
#ifdef GAME_WATCHES_MEMORY
#include "memory.h"
#endif

static host_game game;

static inline double microseconds(void)
{
    struct timespec now;
#ifdef __APPLE__
    clock_gettime(CLOCK_UPTIME_RAW, &now);      /* the other one only knows whole microseconds here */
#else
    clock_gettime(CLOCK_MONOTONIC, &now);
#endif
    return (double)now.tv_sec * 1e6 + (double)now.tv_nsec / 1e3;
}

#ifndef GAME_IS_LIVE
static int compare_times(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

/* Prints the usual, average and nearly slowest frame, and what came out. */
static int measure(int frames, void (*one_frame)(int frame), double (*what_came_out)(void))
{
    double *took = calloc((size_t)frames + 1, sizeof *took), all = 0;
    if (!took) {
        return 1;
    }
    game = host_game_doors;
    game.start();
    for (int frame = 0; frame < frames; frame++) {
#ifdef GAME_WATCHES_MEMORY
        memory_watch(true);
#endif
        double start = microseconds();
        one_frame(frame);
        took[frame] = microseconds() - start;
        all += took[frame];
#ifdef GAME_WATCHES_MEMORY
        memory_watch(false);
        if (frame == frames - 1) {
            memory_report();
        }
#endif
    }
    qsort(took, (size_t)frames, sizeof *took, compare_times);
    printf("%.2f %.2f %.2f %.17g\n", took[frames / 2], all / frames, took[frames * 99 / 100], what_came_out());
    free(took);
    return 0;
}
#else
static const char *memory_file;         /* NULL if this is not live */
static void *library;
static char wrong[200];                 /* what is wrong with the newest version, for the title */

/* Lets another version of the game go on where this one is. */
static bool change_game(const char *path, bool carries_on)
{
    void *newer = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    const host_game *doors = newer ? dlsym(newer, "host_game_doors") : NULL;
    if (!doors) {
        fprintf(stderr, "%s\n", dlerror());
        return false;
    }
    if (library) {
        if (carries_on) {
            game.keep(memory_file);
        }
        game.stop();
        dlclose(library);
    }
    library = newer;
    game = *doors;
    if (!carries_on || !game.back(memory_file)) {
        game.start();
    }
    return true;
}

/* One question on every line, and one line as the answer. */
static bool answer(char *line)
{
    if (strncmp(line, "go on with ", 11) == 0) {
        wrong[0] = 0;
        printf("%s\n", change_game(line + 11, true) ? "yes" : "no");
    } else if (strncmp(line, "start with ", 11) == 0) {
        printf("%s\n", change_game(line + 11, false) ? "yes" : "no");
    } else if (strncmp(line, "wrong ", 6) == 0) {
        snprintf(wrong, sizeof wrong, "%s", line + 6);
        printf("yes\n");
    } else if (strcmp(line, "keep") == 0) {
        printf("%s\n", game.keep(memory_file) ? "yes" : "no");
    } else {
        return false;
    }
    fflush(stdout);
    return true;
}

/* False if nobody is there any more. */
static bool listen(void)
{
    static char lines[8192];
    static size_t length;
    struct pollfd input = {.fd = STDIN_FILENO, .events = POLLIN};
    while (poll(&input, 1, library ? 0 : 1000) > 0) {
        ssize_t got = read(STDIN_FILENO, lines + length, sizeof lines - 1 - length);
        if (got <= 0) {
            return false;
        }
        length += (size_t)got;
        lines[length] = 0;
        for (char *end; (end = strchr(lines, '\n'));) {
            *end = 0;
            if (!answer(lines)) {
                return false;
            }
            length -= (size_t)(end + 1 - lines);
            memmove(lines, end + 1, length + 1);
        }
    }
    return true;
}
#endif

#endif
