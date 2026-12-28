/* Plays examples/village with a robot that only has a finger. It keeps everybody at work, and builds a tower for every two
 * houses. Every step it checks that the world is in order. Prints what happened. Second number: 0 does nothing, 1 only chops,
 * 2 (as usual) plays to win. */
#include "village.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "outside.h"

int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }

enum { TREE = 1, HOUSE, TOWER, MILL, EVERYBODY = 10, NOBODY };
static unsigned long long dice_now = 88172645463325252u;
static int dice(int most)
{
    dice_now ^= dice_now << 13, dice_now ^= dice_now >> 7, dice_now ^= dice_now << 17;
    return (int)(dice_now % (unsigned)most);
}

static vec3 finger;
static void tap(vec3 where) { finger = where; village_finger_put(0, (finger_now){where, 1, 1}); }

static void tap_button(int what)
{
    for (int i = 0; i < village_hand_buttons_count(); i++) {
        button b = village_hand_buttons_get(i);
        if (b.what == what) tap((vec3){b.corner.x + 9, b.corner.y + 9, 0});
    }
}

static bool tap_world(vec3 here)
{
    vec3 dot = village_camera_on_screen(here);
    if (dot.x < 5 || dot.x > 995 || dot.y < 45 || dot.y > 560 || dot.z < 0) return false;
    tap(dot);
    return true;
}

static vec3 free_spot(float reach)
{
    for (int i = 0; i < 400; i++) {
        float far = 4 + (float)i / 30, turn = (float)dice(628) / 100;
        vec3 here = village_land_on_ground((vec3){far * sinf(turn), 0, 2 + far * cosf(turn)});
        vec3 dot = village_camera_on_screen(here);
        if (village_things_is_free(here, reach + 0.3f) && dot.y > 60 && dot.y < 540 && dot.x > 20 && dot.x < 980) return here;
    }
    return (vec3){0, -1, 0};
}

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 20000, skill = argc > 2 ? atoi(argv[2]) : 2;
    int games = 0, won = 0, waves = 0, most_orcs = 0, most_gnomes = 0, next = HOUSE, towers = 0, thrown = 0, poor = 0, began = 0;
    long won_after = 0;
    unsigned long long path = 14695981039346656037u;
    vec3 plan = {0, -1, 0};
    village_start();
    for (int step = 0; step < steps; step++) {
        village_finger_put(0, (finger_now){finger, 0, 0});
        village_again_put(0, 0);
        int busy = step % 12;
        if (village_town_is_over_get(0) && busy == 0) {
            games++;
            won += village_town_has_won_get(0) != 0;
            won_after += village_town_has_won_get(0) ? step - began : 0;
            waves += village_town_wave_get(0);
            towers = 0, next = HOUSE, began = step;
            village_again_put(0, 1);
        } else if (skill >= 1 && busy == 0) {
            if (plan.y > 0) {
                tap_world(plan);                    /* the button was the step before */
                plan.y = -1;
            } else if (skill >= 2 && village_town_wood_get(0) >= village_town_price(next)) {
                plan = free_spot(village_things_reach_of(next));
                if (plan.y > 0) {
                    tap_button(next);
                    towers += next == TOWER;
                    next = village_town_houses() / 2 > towers ? TOWER : HOUSE;
                }
            } else {
                int idle = 0;
                for (int i = 0; i < village_gnomes_all_count(); i++) idle += village_gnomes_all_get(i).job == 0;
                for (int i = 0, best = -1; idle && i < village_things_all_count(); i++) {
                    thing it = village_things_all_get(i);
                    vec3 dot = village_camera_on_screen(it.place);
                    bool good = (it.kind == TREE || it.done < 1) && it.done >= (it.kind == TREE) && dot.y > 60 && dot.y < 540 && dot.x > 9 && dot.x < 990;
                    if (good && (best < 0 || dice(6) == 0)) best = i;
                    if (i + 1 == village_things_all_count() && best >= 0) tap_world(village_things_all_get(best).place);
                }
            }
        }
        village_one_step();
        most_orcs = most_orcs > village_orcs_all_count() ? most_orcs : village_orcs_all_count();
        most_gnomes = most_gnomes > village_gnomes_all_count() ? most_gnomes : village_gnomes_all_count();
        thrown += village_kegs_news_thrown__count();
        poor += village_town_news_too_poor__count();
        bool fine = village_town_wood_get(0) >= 0;
        for (int i = 0; i < village_gnomes_all_count(); i++) {
            gnome it = village_gnomes_all_get(i);
            float long_ahead = sqrtf(it.ahead.x * it.ahead.x + it.ahead.y * it.ahead.y + it.ahead.z * it.ahead.z);
            fine = fine && isfinite(it.place.x + it.place.y + it.place.z) && it.place.y > 0.2f && fabsf(long_ahead - 1) < 0.01f && fabsf(it.place.x) < 45;
            fine = fine && it.health <= 10.01f && it.wood >= 0 && it.wood <= 1 && it.busy >= 0;
            const float *bytes = &it.place.x;
            for (int k = 0; k < 6; k++) path = (path ^ *(const unsigned *)&bytes[k]) * 1099511628211u;
        }
        for (int i = 0; i < village_orcs_all_count(); i++) {
            orc it = village_orcs_all_get(i);
            fine = fine && isfinite(it.place.x + it.place.y + it.place.z) && fabsf(it.place.x) < 50 && it.health <= it.most;
        }
        for (int i = 0; i < village_things_all_count(); i++) {
            thing it = village_things_all_get(i);
            fine = fine && it.done >= 0 && it.done <= 1.001f && it.number > 0;
        }
        if (!fine) {
            printf("WRONG at step %d: the world is not in order\n", step);
            for (int i = 0; i < village_gnomes_all_count(); i++) {
                gnome it = village_gnomes_all_get(i);
                if (i == 0) for (int k = 0; k < village_orcs_all_count(); k++) { orc o = village_orcs_all_get(k); printf("  orc %d at %g %g %g health %g of %g\n", o.number, o.place.x, o.place.y, o.place.z, o.health, o.most); }
                if (i == 0) for (int k = 0; k < village_things_all_count(); k++) { thing o = village_things_all_get(k); if (o.done > 1 || o.number <= 0) printf("  thing %d kind %d done %g\n", o.number, o.kind, o.done); }
                printf("  gnome %d at %g %g %g, looks %g %g %g, job %d, health %g, wood %d\n", it.number, it.place.x, it.place.y, it.place.z, it.ahead.x, it.ahead.y, it.ahead.z, it.job, it.health, it.wood);
            }
            return 1;
        }
    }
    printf("%d games, %d won after %ld seconds, %.1f waves in each, now %d houses, wood %d, wave %d, most gnomes %d, most orcs %d, kegs thrown %d, too poor %d, path %016llx\n", games, won,
           won ? won_after / won / 60 : 0, games ? (double)waves / games : 0, village_town_houses(), village_town_wood_get(0), village_town_wave_get(0), most_gnomes, most_orcs, thrown, poor, path);
    return 0;
}
