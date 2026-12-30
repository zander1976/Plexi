/* For a game without a package for the window: host/sdl.c puts what you press in `controls`, and draws what is in `boxes`.
 * host/game.c wants to know how those look. And in the C of the game itself, where all memory is in sight, this is how they get in and out. */
#ifndef PLEXI_WINDOW_H
#define PLEXI_WINDOW_H
#include <stdint.h>
#ifndef at$controls$left             /* there runtime.h has it */
typedef struct { float x, y, z; } vec3;
#endif
typedef struct { int32_t left, right, up, down, fire, keep, back; vec3 luck; } buttons;
typedef struct { float x, y, width, height; vec3 color; } box;
void game_controls_put(int32_t row, buttons now);
int32_t game_boxes_count(void);
box game_boxes_get(int32_t row);
#endif

#ifdef at$controls$left
void game_controls_put(int32_t row, buttons now)
{
    at$controls$left(row) = now.left;
    at$controls$right(row) = now.right;
    at$controls$up(row) = now.up;
    at$controls$down(row) = now.down;
    at$controls$fire(row) = now.fire;
#ifdef at$controls$keep
    at$controls$keep(row) = now.keep;
    at$controls$back(row) = now.back;
#endif
    at$controls$luck$x(row) = bits(now.luck.x);
    at$controls$luck$y(row) = bits(now.luck.y);
    at$controls$luck$z(row) = bits(now.luck.z);
}

int32_t game_boxes_count(void)
{
    return n$boxes;
}

box game_boxes_get(int32_t row)
{
    return (box){F(at$boxes$x(row)), F(at$boxes$y(row)), F(at$boxes$width(row)), F(at$boxes$height(row)),
                 {F(at$boxes$color$x(row)), F(at$boxes$color$y(row)), F(at$boxes$color$z(row))}};
}
#endif
