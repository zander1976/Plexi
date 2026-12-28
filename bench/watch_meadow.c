/* Plays examples/meadow with a dog that walks everywhere, and checks what the contracts promise. Prints what happened. */
#include "meadow.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "outside.h"

int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 20000, bites = 0;
    unsigned long long path = 14695981039346656037u;
    meadow_start();
    for (int step = 0; step < steps; step++) {
        float turn = (float)step / 90;
        meadow_finger_put(0, (vec3){450 + 430 * cosf(turn * 0.37f), 300 + 290 * sinf(turn), 0});
        meadow_one_step();
        int sheep = meadow_sheep_all_count(), home = meadow_score_numbers_get(0), lost = meadow_score_numbers_get(1);
        if (sheep + home + lost > 40 || sheep + home + lost < 38) {     /* news of this step is counted in the next */
            printf("step %d: %d sheep, %d home and %d lost is not 40\n", step, sheep, home, lost);
            return 1;
        }
        for (int i = 0; i < sheep; i++) {
            woolly one = meadow_sheep_all_get(i);
            if (one.life < 1 || one.life > 3 || !(one.place.x >= 12 && one.place.x <= 888)) {
                printf("step %d: sheep %d is not right\n", step, one.number);
                return 1;
            }
            path = (path ^ (unsigned)(one.place.x * 1000) ^ (unsigned long long)(one.place.y * 1000) << 20) * 1099511628211u;
        }
        bites += meadow_sheep_told_bitten__count();
    }
    printf("%d sheep left, %d home, %d lost, %d bites on their way, path %016llx\n", meadow_sheep_all_count(), meadow_score_numbers_get(0),
           meadow_score_numbers_get(1), bites, path);
    return 0;
}
