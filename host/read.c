/* Plays a game without a window, and writes down everything that happens. read.py builds this with the game, and with moves.h,
 * where the moves are that somebody wrote. */
#include GAME_HEADER
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "outside.h"

#define JOIN_(a, b) a##_##b
#define JOIN(a, b) JOIN_(a, b)
#define GAME_(name) JOIN(GAME, name)

typedef struct { int32_t from, to; const char *what, *key; float x, y; } move_;     /* steps from up to, not including to */
#include "moves.h"

int host_rehearses = 1;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }

FILE *tells_;
int32_t tells_step_;
static int32_t look_every, before_step;         /* steps between two looks at everything in memory */

void GAME_(tell_memory_)(void);

/* The step that comes now, if the game asks before it. Moves count from there. */
static const move_ *now(const char *what, const char *key)
{
    for (int i = 0; i < MOVES; i++) {
        if (before_step >= moves_[i].from && before_step < moves_[i].to && strcmp(moves_[i].what, what) == 0 && (!key || strcmp(moves_[i].key, key) == 0)) {
            return &moves_[i];
        }
    }
    return NULL;
}

bool reads_click(void)
{
    const move_ *held = now("hold", NULL);
    return now("click", NULL) || (held && held->from == before_step);
}

bool reads_hold(void) { return now("hold", NULL) || now("click", NULL); }
bool reads_down(const char *key) { return now("press", key) != NULL; }

bool reads_pressed(const char *key)
{
    const move_ *press = now("press", key);
    return press && press->from == before_step;
}

void reads_finger(float *x, float *y)
{
    static float last_x, last_y;
    const move_ *move = now("click", NULL);
    move = move ? move : now("hold", NULL);
    if (move) {
        last_x = move->x;
        last_y = move->y;
    }
    *x = last_x;
    *y = last_y;
}

void reads_shown(const char *how, const char *words)
{
    if (how[0] != 'w' || tells_step_ % look_every == 0) {
        fprintf(tells_, "%d\t%s\t", tells_step_, how);
        for (; *words; words++) {
            fputc(*words == '\n' || *words == '\t' ? ' ' : *words, tells_);
        }
        fputc('\n', tells_);
    }
}

int main(int argc, char **argv)
{
    int32_t steps = argc > 1 ? atoi(argv[1]) : 600;
    look_every = argc > 2 ? atoi(argv[2]) : 600;
    tells_ = stdout;
    GAME_(start)();
    GAME_(tell_memory_)();
    for (int32_t at = 0; at < steps; at++) {
        before_step = at;
        tells_step_ = at + 1;
        GAME_(player_does)(at);
        GAME_(update)(STEP);
        if (tells_step_ % look_every == 0 || tells_step_ == steps) {
            GAME_(tell_memory_)();
        }
    }
    fprintf(tells_, "%d\tend\n", steps);
    return 0;
}
