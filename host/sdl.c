/* Opens a window and runs a game written in plexi. Built by play.py.
 *
 * The two only meet in memory, see game.h and game.c:
 *   controls   filled in before every update
 *   boxes      drawn after every update
 *   score      shown in the window title
 *
 *     run                       play
 *     run 600 picture.bmp       no window: 600 frames with made-up input, then save the last one. Without a name no picture.
 *                               Everything is fixed, so the same game always prints the same line.
 *     run time 600              no window: how many microseconds a frame takes, and what came out
 *     run live FILE             play, and do what is asked on stdin. live.py uses this, see there.
 *                               FILE is where all memory goes once a second, and with every new version */
#include <SDL.h>
#include "host.h"

enum { WIDTH = 800, HEIGHT = 600 };

static uint32_t seed = 1;

static float random_float(void)     /* xorshift, from 0 up to but not including 1 */
{
    seed ^= seed << 13;
    seed ^= seed >> 17;
    seed ^= seed << 5;
    return (float)(seed >> 8) / 16777216.0f;
}

static void step(host_buttons now, float dt) /* everything in now is set, except luck */
{
    for (int i = 0; i < 3; i++) {
        now.luck[i] = random_float();
    }
    game.step(&now, dt);
}

static uint8_t shade(float value)
{
    return value <= 0 ? 0 : value >= 1 ? 255 : (uint8_t)(value * 255);
}

static void draw(SDL_Renderer *renderer)
{
    SDL_SetRenderDrawColor(renderer, 12, 12, 20, 255);
    SDL_RenderClear(renderer);
    for (int32_t i = 0; i < game.boxes(); i++) {
        host_box b = game.box(i);
        SDL_FRect area = {b.x, b.y, b.width, b.height};
        SDL_SetRenderDrawColor(renderer, shade(b.red), shade(b.green), shade(b.blue), 255);
        SDL_RenderFillRectF(renderer, &area);
    }
}

static int failed(void)
{
    fprintf(stderr, "SDL: %s\n", SDL_GetError());
    return 1;
}

#ifndef GAME_IS_LIVE
static void made_up_input(int frame)
{
    int goes_right = frame / 90 % 2 == 0;
    host_buttons now = {0};
    now.left = now.up = !goes_right;
    now.right = now.down = goes_right;
    now.fire = 1;
    step(now, 1.0f / 60);
}

static double sum_of_boxes(void)
{
    double sum = 0;
    for (int32_t i = 0; i < game.boxes(); i++) {
        sum += game.box(i).x + game.box(i).y * 3;
    }
    return sum;
}

static int rehearse(int frames, const char *picture)
{
    game = host_game_doors;
    uint64_t checksum = 14695981039346656037u;
    game.start();
    for (int frame = 0; frame < frames; frame++) {
        made_up_input(frame);
        for (int32_t i = 0; i < game.boxes(); i++) {
            host_box b = game.box(i);
            const unsigned char *bytes = (const unsigned char *)&b;
            for (size_t at = 0; at < sizeof b; at++) {
                checksum = (checksum ^ bytes[at]) * 1099511628211u;
            }
        }
    }
    if (picture) {
        SDL_Surface *surface = SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, SDL_PIXELFORMAT_ARGB8888);
        SDL_Renderer *renderer = surface ? SDL_CreateSoftwareRenderer(surface) : NULL;
        if (!renderer) {
            return failed();
        }
        draw(renderer);
        SDL_RenderPresent(renderer);
        if (SDL_SaveBMP(surface, picture) != 0) {
            return failed();
        }
    }
    printf("score %d, boxes %d, checksum %016llx\n", game.score(), game.boxes(),
           (unsigned long long)checksum);
    return 0;
}
#endif

static int play(void)
{
    if (SDL_Init(SDL_INIT_VIDEO) != 0) {
        return failed();
    }
    SDL_Window *window = SDL_CreateWindow("plexi", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
                                          WIDTH, HEIGHT, SDL_WINDOW_ALLOW_HIGHDPI);
    SDL_Renderer *renderer = window ? SDL_CreateRenderer(window, -1, SDL_RENDERER_PRESENTVSYNC) : NULL;
    if (!renderer) {
        return failed();
    }
    SDL_RenderSetLogicalSize(renderer, WIDTH, HEIGHT);
    seed = (uint32_t)SDL_GetPerformanceCounter() | 1;
#ifdef GAME_IS_LIVE
    while (!library) {
        if (!listen()) {
            return 1;
        }
    }
    int frame = 0;
#else
    game = host_game_doors;
    game.start();
#endif
    uint64_t before = SDL_GetPerformanceCounter();
    int32_t shown = -1;
    for (;;) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT ||
                (event.type == SDL_KEYDOWN && event.key.keysym.sym == SDLK_ESCAPE)) {
                SDL_Quit();
                return 0;
            }
#ifdef GAME_IS_LIVE
            if (event.type == SDL_KEYDOWN && event.key.keysym.sym == SDLK_r && !event.key.repeat) {
                printf("again\n");        /* live.py will tell us to start with a fresh copy */
                fflush(stdout);
            }
#endif
        }
#ifdef GAME_IS_LIVE
        if (!listen()) {
            SDL_Quit();
            return 0;
        }
        if (++frame % 60 == 0) {
            game.keep(memory_file);         /* if the game stops or hangs, it can go on from here */
        }
#endif
        uint64_t now = SDL_GetPerformanceCounter();
        float dt = (float)(now - before) / (float)SDL_GetPerformanceFrequency();
        before = now;
        const uint8_t *keys = SDL_GetKeyboardState(NULL);
        host_buttons pressed = {0};
        pressed.left = keys[SDL_SCANCODE_LEFT] || keys[SDL_SCANCODE_A];
        pressed.right = keys[SDL_SCANCODE_RIGHT] || keys[SDL_SCANCODE_D];
        pressed.up = keys[SDL_SCANCODE_UP] || keys[SDL_SCANCODE_W];
        pressed.down = keys[SDL_SCANCODE_DOWN] || keys[SDL_SCANCODE_S];
        pressed.fire = keys[SDL_SCANCODE_SPACE];
        pressed.keep = keys[SDL_SCANCODE_F5];
        pressed.back = keys[SDL_SCANCODE_F9];
        step(pressed, dt > 0.05f ? 0.05f : dt);     /* a long pause is not one huge step */
#ifdef GAME_IS_LIVE
        static char shown_wrong[sizeof wrong];
        if (strcmp(wrong, shown_wrong) != 0) {
            strcpy(shown_wrong, wrong);
            shown = game.score() + 1;       /* so the title is written again */
        }
        if (game.score() != shown && wrong[0]) {
            shown = game.score();
            SDL_SetWindowTitle(window, wrong);
        }
#endif
        if (game.score() != shown) {
            char title[64];
            shown = game.score();
            snprintf(title, sizeof title, "plexi - score %d", shown);
            SDL_SetWindowTitle(window, title);
        }
        draw(renderer);
        SDL_RenderPresent(renderer);
    }
}

int main(int argc, char **argv)
{
#ifdef GAME_IS_LIVE
    if (argc != 3 || strcmp(argv[1], "live") != 0) {
        return 2;
    }
    memory_file = argv[2];
    return play();
#else
#ifdef GAME_FINDS_HOME                      /* a finished game has its files next to it */
    char *here = SDL_GetBasePath();
    if (here && chdir(here) != 0) {
        return failed();
    }
#endif
    if (argc == 3 && strcmp(argv[1], "time") == 0) {
        return measure(atoi(argv[2]), made_up_input, sum_of_boxes);
    }
    return argc > 1 ? rehearse(atoi(argv[1]), argc > 2 ? argv[2] : NULL) : play();
#endif
}
