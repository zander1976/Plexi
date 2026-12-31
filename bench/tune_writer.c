/* The ordinary way of a model: learn, keep it in a file, take it in another program, teach it one more thing there, and let it write.
 *     run learn STEPS        learns from the programs, and keeps brain.safetensors
 *     run tune STEPS         takes brain.safetensors, and learns from the tutorial
 *     run thin ROWS STEPS    the same, but only thin tables learn (LoRA), and keeps them in thin.safetensors
 *     run take_thin          takes brain.safetensors with thin.safetensors on top
 * Both say how surprised it is by the parts of the two books that it never learned. 4.56 is somebody who knows nothing. */
#include "writer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec + t.tv_nsec / 1e9; }

static double unseen(int from, int until)
{
    double total = 0;
    for (int i = 0; i < 8; i++) {
        writer_brain_open_book(1000000 + i, from, until);
        writer_brain_answer();
        total += writer_brain_surprise();
    }
    return total / 8;
}

static void tell(const char *when)
{
    printf("%-22s programs %.3f   tutorial %.3f\n", when, unseen(writer_book_learned_get(0), writer_book_ends_get(0)), unseen(writer_book_tuned_get(0), writer_book_source_count()));
    fflush(stdout);
}

static void writes(int seed)
{
    for (int i = 0; i < 300; i++) writer_write(seed, 0.6f);
    for (int i = 0; i < writer_book_written_count(); i++) { int c = writer_book_written_get(i); putchar(c == 95 ? '\n' : c + 32); }
    puts("\n");
}

int main(int argc, char **argv)
{
    int thin = argc > 1 && strcmp(argv[1], "thin") == 0;
    int steps = argc > 2 + thin ? atoi(argv[2 + thin]) : 300;
    writer_book_start();
    writer_brain_start();
    double start = now(), learning = 0;
    if (argc > 1 && strcmp(argv[1], "take_thin") == 0) {
        writer_take_thin();
        tell("taken with thin tables");
        return 0;
    }
    if (argc > 1 && (strcmp(argv[1], "tune") == 0 || thin)) {
        writer_take();
        tell("taken from the file");
        if (thin) writer_tune_thin(atoi(argv[2]));
        else writer_tune(true);
        double begun = now();
        for (int i = 0; i < steps; i++) writer_learn();
        learning = now() - begun;
        tell("after the tutorial");
        if (thin) writer_keep_thin();
        writer_book_begin(5);
        writes(5);
    } else {
        tell("knows nothing");
        double begun = now();
        for (int i = 0; i < steps; i++) writer_learn();
        learning = now() - begun;
        tell("after the programs");
        writer_keep();
        writer_book_begin(5);
        writes(5);
    }
    printf("%.1f ms a step, %.1f ms a step of learning alone\n", (now() - start) / steps * 1000, learning / steps * 1000);
    return 0;
}
