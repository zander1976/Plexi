/* How long does a core of this Mac wait for memory? vm.py uses the answers.
 *
 *     cc -O2 bench/waiting.c -o build/waiting && build/waiting
 *
 * near, far: each place in memory says where the next one is, so the core cannot start on the next fetch before this one is there.
 * in a row: read everything from start to end. Here the processor sees what is next, and fetches it before it is needed. */
#include <pthread/qos.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

enum { LINE = 128 };

static double now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_UPTIME_RAW, &t);
    return (double)t.tv_sec * 1e9 + (double)t.tv_nsec;
}

static double jump_around(size_t bytes)
{
    size_t count = bytes / LINE;
    char *memory = aligned_alloc(16384, bytes);
    size_t *order = malloc(count * sizeof *order);
    for (size_t i = 0; i < count; i++) {
        order[i] = i;
    }
    uint64_t luck = 88172645463325252u;
    for (size_t i = count - 1; i > 0; i--) {
        luck ^= luck << 13;
        luck ^= luck >> 7;
        luck ^= luck << 17;
        size_t k = luck % (i + 1), other = order[i];
        order[i] = order[k];
        order[k] = other;
    }
    for (size_t i = 0; i < count; i++) {
        *(char **)(memory + order[i] * LINE) = memory + order[(i + 1) % count] * LINE;
    }
    char *at = memory;
    double best = 1e30;
    for (int again = 0; again < 7; again++) {
        double from = now();
        for (int i = 0; i < 2000000; i++) {
            at = *(char **)at;
        }
        double took = (now() - from) / 2000000;
        best = took < best ? took : best;
    }
    if (at == NULL) {
        puts("");
    }
    free(order);
    free(memory);
    return best;
}

static double in_a_row(size_t bytes)
{
    uint64_t *memory = aligned_alloc(16384, bytes), sum = 0;
    for (size_t i = 0; i < bytes / 8; i++) {
        memory[i] = i;
    }
    double best = 1e30;
    for (int again = 0; again < 7; again++) {
        double from = now();
        for (size_t i = 0; i < bytes / 8; i += LINE / 8) {
            sum += memory[i];
        }
        double took = (now() - from) / (double)(bytes / LINE);
        best = took < best ? took : best;
    }
    if (sum == 1) {
        puts("");
    }
    free(memory);
    return best;
}

int main(void)
{
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
    printf("jumping around in\n");
    for (size_t kb = 32; kb <= 512 * 1024; kb *= 2) {
        printf("%8zu KB  %6.2f ns\n", kb, jump_around(kb * 1024));
    }
    printf("in a row, 256 MB: %.2f ns for each line of 128 bytes\n", in_a_row(256u << 20));
    return 0;
}
