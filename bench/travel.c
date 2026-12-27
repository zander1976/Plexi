/* Plays examples/crates, saves everything, plays on, goes back and plays on again. Both must be the same.
 * Also in a new run of the program: travel (saves) and then travel again (starts from that). */
#include "crates.h"
#include <stdio.h>
#include <time.h>

static double now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec * 1e3 + (double)t.tv_nsec / 1e6;
}

static void play(int frames, int keep, int back)
{
    for (int i = 0; i < frames; i++) {
        buttons b = {0};
        b.left = i % 40 < 20;
        b.up = 1;
        b.fire = 1;
        b.keep = keep;
        b.back = back;
        crates_controls_put(0, b);
        crates_update(keep || back ? 0 : 1.0f / 60);
    }
}

static unsigned long long everything_seen(void)
{
    unsigned long long hash = 14695981039346656037u;
    for (int32_t i = 0; i < crates_physics_bodies_count(); i++) {
        body b = crates_physics_bodies_get(i);
        const unsigned char *bytes = (const unsigned char *)&b;
        for (size_t at = 0; at < sizeof b; at++) hash = (hash ^ bytes[at]) * 1099511628211u;
    }
    return hash;
}

int main(int argc, char **argv)
{
    (void)argv;
    crates_start();
    if (argc == 1) {
        play(1, 0, 1);              /* nothing was saved yet: must do nothing */
        play(20, 0, 0);
        double start = now();
        play(1, 1, 0);
        fprintf(stderr, "saving took %.1f ms\n", now() - start);
        play(100, 0, 0);
        printf("%d crates %016llx\n", crates_physics_bodies_count(), everything_seen());
    }
    double start = now();
    play(1, 0, 1);
    fprintf(stderr, "going back took %.1f ms\n", now() - start);
    int32_t then = crates_physics_bodies_count();
    play(100, 0, 0);
    printf("%d crates %016llx\n", crates_physics_bodies_count(), everything_seen());
    return then > 9000;             /* it must have been halfway, with messages waiting */
}
