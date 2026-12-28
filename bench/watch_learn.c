/* Is what the network in examples/learn thinks about its weights true? Move one weight a little, and see what the mistake does.
 * Then let it learn, and see if it does. Prints what it found. */
#include "learn.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "outside.h"

int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }

typedef weight (*reader)(int32_t);
typedef void (*writer)(int32_t, weight);

static double mistake(void)
{
    double all = 0;
    learn_net_answer();
    for (int i = 0; i < learn_net_last_count(); i++) {
        vec3 w = learn_net_wanted_get(i / 3);
        double gap = learn_net_last_get(i).out - (i % 3 == 0 ? w.x : i % 3 == 1 ? w.y : w.z);
        all += gap * gap;
    }
    return all / learn_net_last_count();
}

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 600;
    static const reader get[] = {learn_net_to_first_get, learn_net_to_next_get, learn_net_to_last_get};
    static const writer put[] = {learn_net_to_first_put, learn_net_to_next_put, learn_net_to_last_put};
    const int amounts[] = {learn_net_to_first_count(), learn_net_to_next_count(), learn_net_to_last_count()};
    double furthest = 0, most = 0;
    int tried = 0;
    learn_start();
    for (int i = 0; i < 5; i++) learn_net_learn();
    learn_net_answer();
    learn_net_ask_who_is_to_blame();
    for (int layer = 0; layer < 3; layer++) {
        for (int i = 0; i < amounts[layer]; i += amounts[layer] / 25) {
            weight was = get[layer](i), now = was;
            const float little = 0.01f;
            now.is = was.is + little, put[layer](i, now);
            double more = mistake();
            now.is = was.is - little, put[layer](i, now);
            double less = mistake(), real = (more - less) / (2 * (double)little);
            put[layer](i, was);
            furthest = fmax(furthest, fabs(real - was.matters));
            most = fmax(most, fabs(real));
            tried++;
        }
    }
    printf("%d weights tried, the biggest one matters %.5f, furthest from the truth %.7f\n", tried, most, furthest);
    double before = mistake();
    for (int i = 0; i < steps; i++) learn_net_learn();
    double after = mistake();
    printf("mistake %.5f, and after %d steps %.5f\n", before, steps, after);
    return furthest < most * 0.01 && after < before / 10 ? 0 : 1;
}
