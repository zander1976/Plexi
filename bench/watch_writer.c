/* Is what the language model in examples/writer thinks about its weights true? Move one a little, and see what the surprise does.
 * Then let it learn, and let it write.     run STEPS [check] */
#include "writer.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef PLEXI_GPU_HERE
#include "gpu.h"
#else
static int gpu_trips_, gpu_journeys_;
#endif
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec + t.tv_nsec / 1e9; }

#define ALL(DO) DO(letters) DO(order) DO(to_ask) DO(to_have) DO(to_give) DO(to_seen) DO(to_idea) DO(to_know) DO(to_say)

static double surprise(void)                    /* in doubles, because the change is small */
{
    double total = 0;
    writer_brain_answer();
    for (int i = 0; i < writer_brain_spot_of_count(); i++)
        total -= log(writer_brain_says_get(i * 96 + writer_brain_spot_of_get(i).next).is);
    return total / writer_brain_spot_of_count();
}

static double unseen(void)
{
    double total = 0;
    for (int i = 0; i < 8; i++) {
        writer_brain_open_book(1000000 + i, writer_book_learned_get(0), writer_book_source_count());
        total += surprise();
    }
    return total / 8;
}

static double furthest, most;
#define CHECK(name) { double far = 0, big = 0; int n = writer_brain_##name##_count(); \
    for (int k = 0; k < 6; k++) { int best = 0; double top = -1; \
        for (int i = k * (n / 6); i < (k + 1) * (n / 6); i++) { double m = fabs(writer_brain_##name##_get(i).matters); if (m > top) { top = m; best = i; } } \
        weight was = writer_brain_##name##_get(best), w = was; const float little = 0.02f; \
        w.is = was.is + little; writer_brain_##name##_put(best, w); double up = surprise(); \
        w.is = was.is - little; writer_brain_##name##_put(best, w); double down = surprise(); \
        writer_brain_##name##_put(best, was); double real = (up - down) / (2 * (double)little); \
        far = fmax(far, fabs(real - was.matters)); big = fmax(big, fabs(real)); } \
    printf("  %-8s the biggest matters %8.5f, furthest from the truth %.6f\n", #name, big, far); furthest = fmax(furthest, far / big); most = fmax(most, big); }

static void writes(int seed, float heat, int amount)
{
    writer_book_begin(seed);
    for (int i = 0; i < amount; i++) writer_write(seed, heat);
    for (int i = 0; i < writer_book_written_count(); i++) { int c = writer_book_written_get(i); putchar(c == 95 ? '\n' : c + 32); }
    puts("");
}

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 200;
    writer_book_start();
    writer_brain_start();
    double start = now();
    for (int i = 0; i < 30; i++) writer_learn();
    printf("30 steps, %.1f ms each\n", (now() - start) / 30 * 1000);
    start = now();
    for (int i = 30; i < steps; i++) {
        writer_learn();
        if (i + 1 == 500 && argc > 2) {                 /* before that most weights hardly matter, and floats cannot see it */
            writer_brain_open_book(5, 0, writer_book_learned_get(0));
            writer_brain_answer(); writer_brain_ask_who_is_to_blame(); writer_brain_weigh();
            ALL(CHECK)
            printf("furthest off, compared to the biggest: %.4f\n", furthest);
        }
        if ((i + 1) % 500 == 0 || i + 1 == steps) {
            double here = writer_brain_surprise(), took = now() - start;
            printf("step %5d   surprise %.3f, for what it never saw %.3f   %.1f ms a step, %d changes in %d trips\n", i + 1, here, unseen(), took / (i + 1 - 30) * 1000,
                   (int)gpu_trips_, (int)gpu_journeys_);
            fflush(stdout);
        }
    }
    start = now();
    writes(3, 0.7f, 600);
    printf("(%.1f ms for each letter)\n", (now() - start) / 600 * 1000);
    return furthest < 0.05 ? 0 : 1;
}
