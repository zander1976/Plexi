/* All that the window knows about a game. This never changes, whatever the game looks like inside.
 * So a new version of the game can take the place of the old one while the window stays open. */
#ifndef HOST_GAME_H
#define HOST_GAME_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    int left, right, up, down, fire;
    int keep, back;             /* only for games that have those in controls */
    float luck[3];
} host_buttons;

typedef struct { float x, y, width, height, red, green, blue; } host_box;

typedef struct {
    void (*start)(void);
    void (*step)(const host_buttons *now, float dt);
    int32_t (*boxes)(void);
    host_box (*box)(int32_t index);
    int32_t (*score)(void);
    bool (*over)(void);                 /* only for plain.c: main says it is done */
    bool (*again)(void);                /* or that it wants to start over */
    /* only while editing */
    bool (*keep)(const char *path);     /* all memory to a file */
    bool (*back)(const char *path);     /* and from a file, also one of an older version */
    void (*stop)(void);                 /* its threads */
} host_game;

extern const host_game host_game_doors;

#endif
