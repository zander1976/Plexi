/* Runs a game that finds its own way outside, with packages like raylib. This knows nothing about windows.
 *
 *     run                       play, until `over` in the memory of main is not 0
 *     run 600                   600 frames with made-up input. The same game always prints the same line
 *     run 600 picture.png       the same, and save the last one, if the package can do that
 *     run time 600              how many microseconds a frame takes, and what came out
 *     run live FILE             play, and do what is asked on stdin. live.py uses this, see there */
#include "host.h"
#include "outside.h"
#ifdef GAME_FINDS_HOME
#include <limits.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
#endif

int host_rehearses;
const char *host_picture, *host_wrong = "";
static uint64_t checksum = 14695981039346656037u;
static bool looks_away;             /* while timing, or most of the time would be the checksum itself */

void host_seen(const void *bytes, size_t count)
{
    if (host_rehearses && !looks_away) {
        for (size_t i = 0; i < count; i++) {
            checksum = (checksum ^ ((const unsigned char *)bytes)[i]) * 1099511628211u;
        }
    }
}

static void frame(float dt)
{
    static const host_buttons nothing;
    game.step(&nothing, dt);
}

static int play(void)
{
    double before = microseconds();
#ifdef GAME_IS_LIVE
    bool was_again = false;
    while (!library) {
        if (!listen()) {
            return 1;
        }
    }
    for (int at = 1; !game.over(); at++) {
        if (!listen()) {
            return 0;
        }
        host_wrong = wrong;
        if (at % 60 == 0) {
            game.keep(memory_file);         /* if the game stops or hangs, it can go on from here */
        }
        if (game.again() && !was_again) {
            printf("again\n");              /* live.py will tell us to start with a fresh copy */
            fflush(stdout);
        }
        was_again = game.again();
#else
    game = host_game_doors;
    game.start();
    while (!game.over()) {
#endif
        double now = microseconds(), dt = (now - before) / 1e6;
        before = now;
        frame(dt > 0.05 ? 0.05f : (float)dt);       /* a long pause is not one huge step */
    }
    return 0;
}

#ifndef GAME_IS_LIVE
static bool is_timed;

static void one_frame(int at)
{
    looks_away = is_timed && at < host_rehearses - 1;
    frame(1.0f / 60);
}

static double what_came_out(void)
{
    return (double)(checksum >> 12);        /* so it fits */
}

static int rehearse(void)
{
    game = host_game_doors;
    game.start();
    for (int at = 0; at < host_rehearses; at++) {
        one_frame(at);
    }
    printf("score %d, checksum %016llx\n", game.score(), (unsigned long long)checksum);
    return 0;
}
#endif

#if defined(GAME_FINDS_HOME)
/* A finished game has its files next to it. */
static void go_home(void)
{
    static char path[PATH_MAX];
#ifdef __APPLE__
    uint32_t size = sizeof path;
    bool found = _NSGetExecutablePath(path, &size) == 0;
#else
    bool found = readlink("/proc/self/exe", path, sizeof path - 1) > 0;
#endif
    char *end = found ? strrchr(path, '/') : NULL;
    if (end) {
        *end = 0;
        if (chdir(path) != 0) {
            fprintf(stderr, "cannot go to %s\n", path);
        }
    }
}
#endif

int main(int argc, char **argv)
{
#ifdef GAME_IS_LIVE
    if (argc != 3 || strcmp(argv[1], "live") != 0) {
        return 2;
    }
    memory_file = argv[2];
    return play();
#else
#ifdef GAME_FINDS_HOME
    go_home();
#endif
    if (argc == 3 && strcmp(argv[1], "time") == 0) {
        host_rehearses = atoi(argv[2]);
        is_timed = true;
        return measure(host_rehearses, one_frame, what_came_out);
    }
    if (argc > 1) {
        host_rehearses = atoi(argv[1]);
        host_picture = argc > 2 ? argv[2] : NULL;
        return rehearse();
    }
    return play();
#endif
}
