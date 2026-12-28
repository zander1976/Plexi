/* Plays examples/jam with a robot that drags cars, sometimes wrong ones. Whenever it is the robot's turn, the street must
 * be in order: one car on each place, nobody twice, and no three of the same. Prints what happened. */
#include "jam.h"
#include <stdio.h>
#include <stdlib.h>
#include "outside.h"

int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }

static int wrong(int step, const char *what, int number)
{
    printf("WRONG at step %d: %s %d\n", step, what, number);
    return 1;
}

static vec3 finger_on(int spot) { return (vec3){256 + (spot % 8 + 0.5f) * 66, 36 + (spot / 8 + 0.5f) * 66, 0}; }

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 100000, turns = 0, best_chain = 0, best_level = 0, most_stories = 0, buses = 0, waited = 0;
    int lost = 0, stuck = 0, before = 0;
    unsigned luck = 1;
    unsigned long long path = 14695981039346656037u;
    int from = -1, to = -1;
    jam_start();
    for (int at = 0; at < steps; at++) {
        finger_now f = {0};
        bool my_turn = jam_jam_is_your_turn() && jam_jam_made_get(0) > 0;
        waited = my_turn ? 0 : waited + 1;
        if (waited > 6000) return wrong(at, "the game never goes on, stories", jam_jam_play_count());
        if (my_turn && from < 0) {
            if (jam_jam_cars_count() != 64) return wrong(at, "cars", jam_jam_cars_count());
            if (!jam_jam_is_jammed()) return wrong(at, "there are three of the same left", 0);
            for (int i = 0; i < 64; i++) {
                int found = 0;
                for (int k = 0; k < 64; k++) {
                    car c = jam_jam_cars_get(k);
                    if (c.number == jam_jam_street_get(i)) {
                        found++;
                        if (c.place.x != i % 8 || c.place.y != i / 8) return wrong(at, "this car is not where it should be", i);
                    }
                    buses += i == 0 && c.is_bus;
                }
                if (found != 1) return wrong(at, "cars on this place", i);
            }
            luck = luck * 1664525u + 1013904223u;
            int first = (int)(luck >> 9) % 64;
            vec3 move = jam_jam_good_move(first);
            if (move.x < 0) return wrong(at, "no move is left", 0);
            from = (int)move.x, to = (int)move.y;
            if (turns % 7 == 3) from = first, to = first % 8 < 7 ? first + 1 : first - 1;     /* not always a good one */
            f = (finger_now){finger_on(from), 1, 1};
            turns++;
        } else if (from >= 0) {
            f = (finger_now){finger_on(to), 0, 1};
            from = -1;
        }
        jam_finger_put(0, f);
        jam_live(0.0166668f);
        int stories = jam_jam_slide_count() + jam_jam_drop_count() + jam_jam_drive_off_count() + jam_jam_settle_count() + jam_jam_play_count();
        most_stories = stories > most_stories ? stories : most_stories;
        best_chain = jam_jam_chain_get(0) > best_chain ? jam_jam_chain_get(0) : best_chain;
        best_level = jam_jam_level_get(0) > best_level ? jam_jam_level_get(0) : best_level;
        int banner = jam_jam_banner_get(0);
        lost += banner == 3 && before != 3;
        stuck += banner == 4 && before != 4;
        before = banner;
        for (int i = 0; i < jam_jam_cars_count(); i++) {
            union { vec3 v; unsigned char b[12]; } where = {jam_jam_cars_get(i).place};
            for (int k = 0; k < 12; k++) path = (path ^ where.b[k]) * 1099511628211u;
        }
    }
    printf("%d turns, best level %d, lost %d, best chain %d, buses seen %d, nobody could move %d, %d stories at once, path %016llx\n",
           turns, best_level, lost, best_chain, buses, stuck, most_stories, path);
    return 0;
}
