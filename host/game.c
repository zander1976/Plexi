/* Goes between the window and one game written in plexi. Built with the game by play.py, which sets GAME,
 * GAME_HEADER, GAME_KEEPS if controls has keep and back,
 * GAME_TAPES if all that comes in can be kept on a tape, see compiler/tape.c,
 * GAME_IS_PLAIN if it does not use our window (GAME_ENDS, GAME_STARTS_OVER, GAME_SCORES say what it has then), and GAME_IS_LIVE while editing. */
#include GAME_HEADER
#include <stddef.h>
#include "game.h"

#define JOIN_(a, b) a##_##b
#define JOIN(a, b) JOIN_(a, b)
#define GAME_(name) JOIN(GAME, name)

#ifdef GAME_IS_PLAIN
static void step(const host_buttons *b, float dt)
{
    (void)b;
    GAME_(update)(dt);
}

static bool over(void)
{
#ifdef GAME_ENDS
    return GAME_(over_get)(0) != 0;
#else
    return false;
#endif
}

static bool again(void)
{
#ifdef GAME_STARTS_OVER
    return GAME_(again_get)(0) != 0;
#else
    return false;
#endif
}

static int32_t score(void)
{
#ifdef GAME_SCORES
    return GAME_(score_get)(0);
#else
    return 0;
#endif
}
#else
static void step(const host_buttons *b, float dt)
{
    buttons now = {0};
    now.left = b->left;
    now.right = b->right;
    now.up = b->up;
    now.down = b->down;
    now.fire = b->fire;
    now.luck = (vec3){b->luck[0], b->luck[1], b->luck[2]};
#ifdef GAME_KEEPS
    now.keep = b->keep;
    now.back = b->back;
#endif
    GAME_(controls_put)(0, now);
    GAME_(update)(dt);
}

static host_box one_box(int32_t index)
{
    box b = GAME_(boxes_get)(index);
    return (host_box){b.x, b.y, b.width, b.height, b.color.x, b.color.y, b.color.z};
}

static int32_t score(void)
{
    return GAME_(score_get)(0);
}
#endif

#ifdef GAME_TAPES
void GAME_(tape_frame_)(void);
void GAME_(tape_hear_)(void *value, size_t size);

static void start_(void)
{
    GAME_(start)();
    GAME_(tape_frame_)();
}

static void step_(const host_buttons *b, float dt)
{
    struct { host_buttons buttons; float dt; } now = {*b, dt};
    GAME_(tape_hear_)(&now, sizeof now);
    step(&now.buttons, now.dt);
    GAME_(tape_frame_)();
}
#else
#define start_ GAME_(start)
#define step_ step
#endif

const host_game host_game_doors = {
    .start = start_, .step = step_, .score = score,
#ifdef GAME_IS_PLAIN
    .over = over, .again = again,
#else
    .boxes = GAME_(boxes_count), .box = one_box,
#endif
#ifdef GAME_IS_LIVE
    .keep = GAME_(live_keep_), .back = GAME_(live_back_), .stop = GAME_(live_stop_),
#endif
};
