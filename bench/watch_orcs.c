/* Plays examples/orcs for a long time and checks that nobody is lost between the files: who is alive has one
 * body, and every body belongs to someone. Prints what happened. */
#include "orcs.h"
#include <stdio.h>
#include <stdlib.h>
#include "outside.h"

/* Nobody plays, and nothing is drawn. But the game knows about both. */
int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }

enum { ORC = 1, GNOME, BEER, GADGET };

static int missing[2][100000];         /* for how many steps [kind][number] has had no body */

static int bodies_of(int kind, int number)
{
    int found = 0;
    for (int32_t i = 0; i < orcs_physics_bodies_count(); i++) {
        body b = orcs_physics_bodies_get(i);
        found += b.kind == kind && b.number == number;
    }
    return found;
}

static int wrong(int step, const char *what, int number)
{
    printf("WRONG at step %d: %s %d\n", step, what, number);
    return 1;
}

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 100000, helps = argc > 2 ? atoi(argv[2]) : 0;
    int crazy = 0, bangs = 0, most_bangs = 0, burst = 0, deaths[2] = {0}, sips = 0, longest = 0, round = 0, before = 0;
    unsigned long long path = 14695981039346656037u;
    orcs_start();
    for (int at = 0; at < steps; at++) {
        buttons b = {0};
        if (helps) {
            b.left = at / 200 % 2 == 0;
            b.right = !b.left;
            b.fire = at % 300 < 30;
        }
        orcs_controls_put(0, b);
        orcs_live(0.0166668f);
        for (int32_t i = 0; i < orcs_orcs_orcs_count(); i++) {
            orc o = orcs_orcs_orcs_get(i);
            int bodies = bodies_of(ORC, o.number);
            missing[0][o.number] = bodies ? 0 : missing[0][o.number] + 1;
            if (bodies > 1 || missing[0][o.number] > 2) return wrong(at, "bodies of orc", o.number);
            crazy += o.crazy > 4.49f;
        }
        for (int32_t i = 0; i < orcs_gnomes_gnomes_count(); i++) {
            gnome g = orcs_gnomes_gnomes_get(i);
            int bodies = bodies_of(GNOME, g.number);
            missing[1][g.number] = bodies ? 0 : missing[1][g.number] + 1;
            if (bodies > 1 || missing[1][g.number] > 2) return wrong(at, "bodies of gnome", g.number);
        }
        int alive = orcs_orcs_orcs_count() + orcs_gnomes_gnomes_count() + orcs_beer_mugs_count() + orcs_gadgets_gadgets_count();
        if (abs(alive - orcs_physics_bodies_count()) > 45) return wrong(at, "too many or too few bodies", orcs_physics_bodies_count());
        int now = orcs_gadgets_news_bang__count();
        bangs += now;
        burst = now ? burst + now : at % 40 ? burst : 0;
        most_bangs = burst > most_bangs ? burst : most_bangs;
        deaths[0] += orcs_orcs_news_dead__count();
        deaths[1] += orcs_gnomes_news_dead__count();
        sips += orcs_beer_news_drunk_up__count();
        int won = orcs_rounds_orcs_won_get(0) + orcs_rounds_gnomes_won_get(0);
        round = won > before ? 0 : round + 1;
        before = won;
        longest = round > longest ? round : longest;
        for (int32_t i = 0; i < orcs_physics_bodies_count(); i++) {
            union { vec3 v; unsigned char b[12]; } where = {orcs_physics_bodies_get(i).position};
            if (!(where.v.x >= 0 && where.v.x <= 800 && where.v.y >= 0 && where.v.y <= 600)) return wrong(at, "outside the world is body", i);
            for (int k = 0; k < 12; k++) path = (path ^ where.b[k]) * 1099511628211u;
        }
    }
    printf("rounds won by orcs %d and gnomes %d, longest %d s, went crazy %d, beers %d, bangs %d (%d in a row), dead orcs %d, "
           "dead gnomes %d, path %016llx\n", orcs_rounds_orcs_won_get(0), orcs_rounds_gnomes_won_get(0), longest / 60, crazy, sips,
           bangs, most_bangs, deaths[0], deaths[1], path);
    return 0;
}
