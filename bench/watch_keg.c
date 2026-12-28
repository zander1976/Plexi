/* Plays examples/keg with a robot that only has a finger: it taps buttons and the map, like you. It builds where many roads
 * are close, lets hot gadgets rest, and now and then does something silly, or paints. Every step it checks that the world
 * is in order. Prints what happened. Second number: 0 does nothing, 1 is silly, 2 (as usual) plays to win.
 * 3 paints map 7 and keeps it, and 4 only opens it. Both print the map. */
#include "keg.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "outside.h"

int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }

#define PLACES keg_land_places_get(0)
enum { HIRE = 10, SELL, WAVE, PAINT, PLAY, KEEP, BEFORE, NEXT, EMPTY, MOVE, SMALLER, BIGGER };

static unsigned long long dice_now = 88172645463325252u;
static int dice(int most)
{
    dice_now ^= dice_now << 13, dice_now ^= dice_now >> 7, dice_now ^= dice_now << 17;
    return (int)(dice_now % (unsigned)most);
}

static int wrong(int step, const char *what, int number)
{
    printf("WRONG at step %d: %s %d\n", step, what, number);
    return 1;
}

static finger_now tap(vec3 where) { return (finger_now){where, 1, 1}; }

static finger_now tap_button(int what)
{
    for (int32_t i = 0; i < keg_hand_buttons_count(); i++) {
        button b = keg_hand_buttons_get(i);
        if (b.what == what) {
            return tap((vec3){b.corner.x + b.width / 2, b.corner.y + 20, 0});
        }
    }
    return (finger_now){0};
}

static int later = -1;                      /* first look there, and then tap */

static finger_now tap_spot(int spot)
{
    vec3 there = keg_land_middle_of(spot), dot = keg_camera_on_screen(keg_hand_seen_at(there));
    if (dot.x > 2 && dot.x < 798 && dot.y > 2 && dot.y < 530 && keg_camera_what_is_at(dot) == 1) {
        return tap(dot);
    }
    if (!keg_camera_has_small() || later == spot) {     /* a second time does not help */
        later = -1;
        return (finger_now){0};
    }
    later = spot;
    return tap(keg_camera_small_at(there));
}

static int good_spot(float reach)           /* free, and with much road around it, best close to the beer */
{
    int best = -1;
    float most = 0;
    for (int spot = 0; spot < PLACES; spot++) {
        if (!keg_land_is_free(spot)) {
            continue;
        }
        vec3 here = keg_land_middle_of(spot);
        float score = (float)dice(100) / 100;
        for (int other = 0; other < PLACES; other++) {
            int letter = keg_land_letter_at(other);
            vec3 there = keg_land_middle_of(other);
            bool is_near = (letter == '=' || letter == 'K') && hypotf(here.x - there.x, here.y - there.y) < reach + here.z;
            score += is_near ? 30.0f / (30.0f + (float)keg_land_far_get(other) / 10) : 0;   /* all come by where the beer is */
        }
        if (score > most) {
            most = score;
            best = spot;
        }
    }
    return best;
}

static int beside_hot(void)                 /* a free spot where a fan helps most */
{
    int best = -1;
    float most = 0.4f;
    for (int spot = 0; spot < PLACES; spot++) {
        if (!keg_land_is_free(spot)) {
            continue;
        }
        vec3 here = keg_land_middle_of(spot);
        float score = 0;
        for (int32_t i = 0; i < keg_gadgets_gadgets_count(); i++) {
            gadget g = keg_gadgets_gadgets_get(i);
            float gap = hypotf(here.x - g.place.x, here.y - g.place.y);
            score += gap < 1.6f ? g.kind == 3 ? -0.5f : 0.2f + g.heat : 0;
        }
        if (score > most) {
            most = score;
            best = spot;
        }
    }
    return best;
}

static int count_of(int kind)
{
    int found = 0;
    for (int32_t i = 0; i < keg_gadgets_gadgets_count(); i++) {
        found += keg_gadgets_gadgets_get(i).kind == kind;
    }
    return found;
}

/* What does the robot want? First the button, and in a later turn the map. */
static int wants = -1, wants_spot = -1;

static finger_now play_to_win(void)
{
    if (later >= 0) {
        int spot = later;
        finger_now f = tap_spot(spot);
        later = -1;
        return f;
    }
    if (wants_spot >= 0) {
        int spot = wants_spot;
        wants_spot = -1;
        return tap_spot(spot);
    }
    for (int32_t i = 0; i < keg_gadgets_gadgets_count(); i++) {
        gadget g = keg_gadgets_gadgets_get(i);
        if ((g.heat > 0.8f && !g.is_resting) || (g.is_resting && g.heat < 0.25f)) {
            return tap_spot(g.spot);
        }
    }
    int gold = keg_town_gold_get(0), guns = count_of(1), mortars = count_of(2), fans = count_of(3), gnomes = keg_town_gnomes_count();
    int waits = 0;
    for (int32_t i = 0; i < keg_gadgets_gadgets_count(); i++) {
        waits += keg_gadgets_gadgets_get(i).done < 1;
    }
    if (waits > 2) {
        return (finger_now){0};
    }
    if (gnomes < 3 + guns / 2 && gnomes < 12 && guns >= 2) {
        return gold >= 40 ? tap_button(HIRE) : (finger_now){0};
    }
    wants = fans * 4 < guns + mortars * 2 - 2 ? 3 : mortars * 3 < guns - 1 ? 2 : 1;
    wants_spot = wants == 3 ? beside_hot() : good_spot(wants == 1 ? 3.2f : 4.6f);
    if (wants_spot < 0 || gold < (wants == 1 ? 30 : wants == 2 ? 70 : 25)) {
        wants_spot = -1;
        return (finger_now){0};
    }
    return tap_button(wants);
}

static finger_now be_silly(void)
{
    static const int all[] = {1, 1, 1, 1, 2, 3, 4, 4, HIRE, SELL, WAVE};
    return dice(3) ? tap_spot(dice(PLACES)) : tap_button(all[dice(11)]);
}

static bool is_close(float a, float b) { return fabsf(a - b) < 0.5f; }

static finger_now use_editor(int turn)           /* a few taps in the editor, and back */
{
    static const char letters[] = ".=~T^$DK";
    return turn > 10 ? tap_button(dice(12) ? NEXT : EMPTY) : turn == 0 ? tap_button(PLAY) :
        turn % 2 ? tap_button(letters[dice(8)]) : dice(25) == 0 ? tap_button(dice(2) ? SMALLER : BIGGER) : tap_spot(dice(PLACES));
}

static int step(finger_now f)
{
    keg_finger_put(0, f);
    keg_live(0.0166668f);
    keg_finger_put(0, (finger_now){0});
    for (int i = 0; i < 6; i++) keg_live(0.0166668f);
    return 0;
}

static void go_to_map(int number)
{
    for (int i = 0; i < 9 && keg_land_which_map_get(0) != number; i++) step(tap_button(NEXT));
}

static int editor_only(int taps, bool paints)
{
    step((finger_now){0});
    step(tap_button(PAINT));
    go_to_map(7);
    for (int i = 0; paints && i < taps; i++) step(use_editor(10 - i % 10));
    if (paints) {
        step(tap_button(KEEP));
        step(tap_button(EMPTY));
        go_to_map(6);
        go_to_map(7);
    }
    for (int32_t i = 0; i < keg_land_drawing_count(); i++) putchar(keg_land_drawing_get(i));
    return keg_rounds_mode_get(0) != 1;
}

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 100000, skill = argc > 2 ? atoi(argv[2]) : 2;
    int games = 0, won = 0, waves = 0, painting = 0, before = 0, shots = 0, bangs = 0, crazy = 0, most_orcs = 0, stolen = 0, painted = 0, far_off = 0;
    int refused = 0, map_games[10] = {0}, map_waves[10] = {0}, map_won[10] = {0}, drags = 0, dragging = 0, biggest = 0;
    vec3 finger = {0}, pull = {0};
    int reached[13] = {0};
    unsigned long long path = 14695981039346656037u;
    keg_start();
    if (skill > 2) return editor_only(steps, skill == 3);
    for (int at = 0; at < steps; at++) {
        int mode = keg_rounds_mode_get(0);
        finger_now f = {0};
        if (mode != before && mode >= 2) {
            games++;
            int map = keg_land_which_map_get(0);
            map_games[map]++;
            map_waves[map] += keg_rounds_wave_get(0);
            map_won[map] += mode == 3;
            won += mode == 3;
            waves += keg_rounds_wave_get(0);
            reached[keg_rounds_wave_get(0)]++;
        }
        if (at % 12 == 0 && skill) {
            if (mode == 1) {
                f = use_editor(painting = painting == 11 && dice(2) ? 0 : painting > 0 ? painting - 1 : 11 + dice(5));
                painted++;
            } else if (mode >= 2) {
                f = dice(3) ? tap((vec3){400, 300, 0}) : tap_button(PAINT);
                painting = 0;
            } else {
                f = skill == 1 || dice(60) == 0 ? be_silly() : play_to_win();
            }
        } else if (mode >= 2 && at % 12 == 0) {
            f = tap((vec3){400, 300, 0});
        }
        if (dragging) {                         /* pull the map around, or a wheel */
            dragging--;
            finger = (vec3){finger.x + pull.x, finger.y + pull.y, 0};
            f = (finger_now){finger, 0, 1};
        } else if (mode == 0 && at % 12 == 5 && dice(80) == 0) {
            finger = (vec3){(float)(100 + dice(500)), (float)(100 + dice(300)), 0};
            pull = (vec3){(float)(dice(21) - 10), (float)(dice(21) - 10), 0};
            f = tap(finger);
            dragging = 6;
            drags++;
        }
        vec3 there = keg_camera_place_at((vec3){300, 200, 0});
        bool zooms = mode == 0 && dice(400) == 0;
        if (zooms) keg_wheel_put(0, dice(2) ? 1.2f : 0.8f);
        before = mode;
        if (zooms) f.place = (vec3){300, 200, 0};
        keg_finger_put(0, f);
        keg_live(0.0166668f);

        vec3 look = keg_camera_middle_get(0), after = keg_camera_place_at((vec3){300, 200, 0});
        float zoom = keg_camera_zoom_get(0);
        int wide = keg_land_wide_get(0), high = keg_land_high_get(0);
        static int size, settled;
        settled = size == wide * 100 + high ? settled + 1 : 0;
        size = wide * 100 + high;
        if (settled > 3) if (look.x < 0 || look.y < 0 || look.x > wide || look.y > high || zoom < 0.2f || zoom > 2.5f) return wrong(at, "the camera, times 1000", (int)(zoom * 1000));
        bool is_inside = look.x > 1 && look.y > 1 && look.x < wide - 1 && look.y < high - 1;
        if (zooms && settled > 3 && is_inside && !dragging && !f.is_new && !keg_camera_is_dragging_get(0) && !(is_close(after.x, there.x) && is_close(after.y, there.y)))
            return wrong(at, "zooming moved what is under the mouse", (int)(after.x * 1000));
        biggest = PLACES > biggest ? PLACES : biggest;
        for (int32_t i = 0; i < keg_gadgets_news_shot__count(); i++, shots++) {}
        for (int32_t i = 0; i < keg_gadgets_news_blast__count(); i++) bangs += keg_gadgets_news_blast__get(i).is_gadget;
        crazy += keg_orcs_news_gone_crazy__count();
        stolen += keg_orcs_news_got_away__count();
        refused += keg_land_news_in_the_way__count();
        if (keg_town_gold_get(0) < 0) return wrong(at, "gold", keg_town_gold_get(0));
        int carried = 0;
        for (int32_t i = 0; i < keg_orcs_orcs_count(); i++) {
            orc him = keg_orcs_orcs_get(i);
            int spot = keg_land_spot_at(him.place);
            if (spot < 0) return wrong(at, "an orc left the world", him.number);
            far_off = keg_land_is_walkable(spot) ? 0 : far_off + 1;     /* a gadget can be planned while he comes in */
            if (far_off > 200) return wrong(at, "an orc stands in something", him.number);
            carried += him.has_keg;
        }
        most_orcs = keg_orcs_orcs_count() > most_orcs ? keg_orcs_orcs_count() : most_orcs;
        if (mode == 0 && keg_town_kegs_get(0) + keg_town_away_get(0) > 10) return wrong(at, "kegs", keg_town_kegs_get(0));
        if (keg_town_away_get(0) < 0 || abs(carried - keg_town_away_get(0)) > 5) return wrong(at, "kegs that orcs have", keg_town_away_get(0));
        if (keg_town_live_count() != keg_town_gnomes_count()) return wrong(at, "lives of gnomes", keg_town_live_count());
        int taken = 0;
        for (int spot = 0; spot < PLACES; spot++) taken += keg_land_taken_get(spot);
        if (abs(taken - keg_gadgets_gadgets_count()) > 12) return wrong(at, "places that are taken", taken);
        for (int32_t i = 0; i < keg_gadgets_gadgets_count(); i++) {
            for (int32_t k = 0; k < i; k++) {
                if (keg_gadgets_gadgets_get(i).spot == keg_gadgets_gadgets_get(k).spot) return wrong(at, "two gadgets in one place", keg_gadgets_gadgets_get(i).spot);
            }
        }
        for (int32_t i = 0; i < keg_orcs_orcs_count(); i++) {
            union { vec3 v; unsigned char b[12]; } where = {keg_orcs_orcs_get(i).place};
            for (int k = 0; k < 12; k++) path = (path ^ where.b[k]) * 1099511628211u;
        }
        path = (path ^ (unsigned)keg_town_gold_get(0)) * 1099511628211u;
    }
    printf("%d games, %d won, %.1f waves in each, most orcs %d, shots %d, gadgets exploded %d, went crazy %d, kegs stolen %d, not allowed there %d, "
           "taps in the editor %d, pulled the map %d, biggest map %d, path %016llx\n", games, won, games ? (double)waves / games : 0.0, most_orcs, shots, bangs, crazy, stolen, refused, painted, drags, biggest, path);
    if (argc > 2) {
        for (int i = 1; i <= 12; i++) printf("%d ", reached[i]);
        printf("games ended in wave 1 to 12\n");
        for (int i = 1; i < 10; i++) printf("map %d: %d games, %d won, %.1f waves\n", i, map_games[i], map_won[i], map_games[i] ? (double)map_waves[i] / map_games[i] : 0.0);
    }
    return 0;
}
