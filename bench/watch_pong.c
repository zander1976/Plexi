/* Plays examples/pong one step at a time and checks that no message is lost or handled twice.
 * Prints what happened, or what went wrong. */
#include "pong.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

enum { WALL = 1, BALL, PADDLE, GOAL, CRATE };

static int count_of(int kind)
{
    int found = 0;
    for (int32_t i = 0; i < pong_physics_bodies_count(); i++) {
        found += pong_physics_bodies_get(i).kind == kind;
    }
    return found;
}

int main(int argc, char **argv)
{
    int steps = argc > 1 ? atoi(argv[1]) : 100000;
    int ball_goals = 0, crate_goals = 0, serves = 0, wins = 0, levels = 0;
    uint32_t seed = 7;
    uint64_t path = 14695981039346656037u;
    float wait_before = 1;
    int level_before = 1;
    pong_start();
    for (int at = 0; at < steps; at++) {
        float ball_y = 0, paddle_y = 0, ball_x = 0;
        for (int32_t i = 0; i < pong_physics_bodies_count(); i++) {
            body b = pong_physics_bodies_get(i);
            if (b.kind == BALL) { ball_x = b.position.x; ball_y = b.position.y; }
            if (b.kind == PADDLE && b.number == 1) paddle_y = b.position.y;
        }
        buttons now = {0};
        if (at % 2400 < 2000) {
            now.up = ball_y < paddle_y - 20;
            now.down = ball_y > paddle_y + 20;
        }
        seed = seed * 1664525u + 1013904223u;
        now.luck.y = (float)(seed >> 8) / 16777216.0f;
        pong_controls_put(0, now);
        scoreboard before = pong_points_tally_get(0);
        pong_update(0.0083333f);

        scoreboard after = pong_points_tally_get(0);
        int won = pong_points_news_won__count();
        int goals = pong_points_news_goal__count();
        if (after.left + after.right != (won ? 0 : before.left + before.right + goals)) {
            printf("WRONG at step %d: the points do not match the goals\n", at);
            return 1;
        }
        wins += won;
        for (int32_t i = 0; i < goals; i++) {
            int kind = pong_points_news_goal__get(i).kind;
            ball_goals += kind == BALL;
            crate_goals += kind == CRATE;
        }
        float wait = pong_ball_next_serve_get(0).wait;
        serves += wait > wait_before + 0.1f || (at > 0 && wait_before <= 0 && wait > 0);
        wait_before = wait;
        levels += pong_levels_current_get(0) != level_before;
        level_before = pong_levels_current_get(0);
        if (at > 2 && (count_of(BALL) != 1 || count_of(PADDLE) != 2 || count_of(WALL) != 2)) {
            printf("WRONG at step %d: %d balls, %d paddles\n", at, count_of(BALL), count_of(PADDLE));
            return 1;
        }
        if (!(ball_x > -30 && ball_x < 830 && ball_y >= 40 && ball_y <= 600) && at > 2) {
            printf("WRONG at step %d: the ball is at %g %g\n", at, ball_x, ball_y);
            return 1;
        }
        union { float f[2]; uint8_t b[8]; } where = {{ball_x, ball_y}};
        for (int i = 0; i < 8; i++) path = (path ^ where.b[i]) * 1099511628211u;
    }
    int late = ball_goals - serves;         /* the last goal may not have been answered yet */
    if (late < 0 || late > 1) {
        printf("WRONG: %d ball goals, %d crate goals, %d serves\n", ball_goals, crate_goals, serves);
        return 1;
    }
    printf("%d ball goals, %d crate goals, %d wins, %d level changes, path %016llx\n",
           ball_goals, crate_goals, wins, levels, (unsigned long long)path);
    return 0;
}
