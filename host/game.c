/* Goes between the window and one game written in tiny. Built with the game by play.py, which sets GAME,
 * GAME_HEADER, GAME_KEEPS if controls has keep and back, and GAME_IS_LIVE while editing. */
#include GAME_HEADER
#include <stddef.h>
#include "game.h"

#define JOIN_(a, b) a##_##b
#define JOIN(a, b) JOIN_(a, b)
#define GAME_(name) JOIN(GAME, name)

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

const host_game host_game_doors = {
    .start = GAME_(start), .step = step, .boxes = GAME_(boxes_count), .box = one_box, .score = score,
#ifdef GAME_IS_LIVE
    .keep = GAME_(live_keep_), .back = GAME_(live_back_), .stop = GAME_(live_stop_),
#endif
};
