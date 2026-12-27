/* Runs one job for a number of frames. Prints nanoseconds and a checksum of the final state.
 * It knows nothing about packing, so every version is driven the same way. */
#include "enemy.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static uint64_t mix(uint64_t sum, const void *data, size_t size)
{
    const unsigned char *bytes = data;
    for (size_t i = 0; i < size; i++) {
        sum = (sum ^ bytes[i]) * 1099511628211u;
    }
    return sum;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        return 2;
    }
    const char *job = argv[1];
    int frames = atoi(argv[2]);
    for (int32_t i = 0; i < enemy_living_count(); i++) {
        float f = (float)(i % 1000);
        enemy e = {{f, f * 0.5f, f * 0.25f}, {1.0f + f * 0.001f, 0.3f, -0.7f}, 1 + (i * 7919LL) % 2000};
        enemy_living_put(i, e);
    }

    struct timespec start, stop;
    uint64_t checksum = 14695981039346656037u;
    int64_t total = 0;
    clock_gettime(CLOCK_MONOTONIC, &start);
    for (int frame = 0; frame < frames; frame++) {
        if (strcmp(job, "move") == 0) enemy_move(0.016f);
        else if (strcmp(job, "burn") == 0) enemy_burn(1);
        else if (strcmp(job, "bury") == 0) enemy_bury();
        else if (strcmp(job, "total") == 0) total += enemy_total_health();
        else if (strcmp(job, "update") == 0) enemy_update(0.016f);
        else return 2;
    }
    clock_gettime(CLOCK_MONOTONIC, &stop);

    for (int32_t i = 0; i < enemy_living_count(); i++) {
        enemy e = enemy_living_get(i);
        checksum = mix(checksum, &e, sizeof e);
    }
    checksum = mix(checksum, &total, sizeof total);
    printf("%lld %016llx %d\n",
           (stop.tv_sec - start.tv_sec) * 1000000000LL + (stop.tv_nsec - start.tv_nsec),
           (unsigned long long)checksum, enemy_living_count());
    return 0;
}
