/* Opens a window and runs a game written in tiny. Built by play.py, which sets GAME and GAME_HEADER.
 *
 * The two only meet in memory:
 *   controls   filled in here before every update
 *   boxes      drawn here after every update
 *   score      shown in the window title
 *
 *     run                       play
 *     run 600 picture.bmp       no window: 600 frames with made-up input, then save the last one.
 *                               Everything is fixed, so the same game always prints the same line. */
#include GAME_HEADER
#include <SDL.h>
#include <stdio.h>
#include <stdlib.h>

#define JOIN_(a, b) a##_##b
#define JOIN(a, b) JOIN_(a, b)
#define GAME_(name) JOIN(GAME, name)

enum { WIDTH = 800, HEIGHT = 600 };

static uint32_t seed = 1;

static float random_float(void)     /* xorshift, from 0 up to but not including 1 */
{
    seed ^= seed << 13;
    seed ^= seed >> 17;
    seed ^= seed << 5;
    return (float)(seed >> 8) / 16777216.0f;
}

static void step(buttons now, float dt)      /* everything in now is set, except luck */
{
    now.luck.x = random_float();
    now.luck.y = random_float();
    now.luck.z = random_float();
    GAME_(controls_put)(0, now);
    GAME_(update)(dt);
}

static uint8_t shade(float value)
{
    return value <= 0 ? 0 : value >= 1 ? 255 : (uint8_t)(value * 255);
}

static void draw(SDL_Renderer *renderer)
{
    SDL_SetRenderDrawColor(renderer, 12, 12, 20, 255);
    SDL_RenderClear(renderer);
    for (int32_t i = 0; i < GAME_(boxes_count)(); i++) {
        box b = GAME_(boxes_get)(i);
        SDL_FRect area = {b.x, b.y, b.width, b.height};
        SDL_SetRenderDrawColor(renderer, shade(b.color.x), shade(b.color.y), shade(b.color.z), 255);
        SDL_RenderFillRectF(renderer, &area);
    }
}

static int failed(void)
{
    fprintf(stderr, "SDL: %s\n", SDL_GetError());
    return 1;
}

static int rehearse(int frames, const char *picture)
{
    uint64_t checksum = 14695981039346656037u;
    GAME_(start)();
    for (int frame = 0; frame < frames; frame++) {
        int goes_right = frame / 90 % 2 == 0;
        buttons now = {0};
        now.left = now.up = !goes_right;
        now.right = now.down = goes_right;
        now.fire = 1;
        step(now, 1.0f / 60);
        for (int32_t i = 0; i < GAME_(boxes_count)(); i++) {
            box b = GAME_(boxes_get)(i);
            const unsigned char *bytes = (const unsigned char *)&b;
            for (size_t at = 0; at < sizeof b; at++) {
                checksum = (checksum ^ bytes[at]) * 1099511628211u;
            }
        }
    }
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
    printf("score %d, boxes %d, checksum %016llx\n", GAME_(score_get)(0), GAME_(boxes_count)(),
           (unsigned long long)checksum);
    return 0;
}

static int play(void)
{
    if (SDL_Init(SDL_INIT_VIDEO) != 0) {
        return failed();
    }
    SDL_Window *window = SDL_CreateWindow("tiny", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
                                          WIDTH, HEIGHT, SDL_WINDOW_ALLOW_HIGHDPI);
    SDL_Renderer *renderer = window ? SDL_CreateRenderer(window, -1, SDL_RENDERER_PRESENTVSYNC) : NULL;
    if (!renderer) {
        return failed();
    }
    SDL_RenderSetLogicalSize(renderer, WIDTH, HEIGHT);
    seed = (uint32_t)SDL_GetPerformanceCounter() | 1;
    GAME_(start)();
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
        }
        uint64_t now = SDL_GetPerformanceCounter();
        float dt = (float)(now - before) / (float)SDL_GetPerformanceFrequency();
        before = now;
        const uint8_t *keys = SDL_GetKeyboardState(NULL);
        buttons pressed = {0};
        pressed.left = keys[SDL_SCANCODE_LEFT] || keys[SDL_SCANCODE_A];
        pressed.right = keys[SDL_SCANCODE_RIGHT] || keys[SDL_SCANCODE_D];
        pressed.up = keys[SDL_SCANCODE_UP] || keys[SDL_SCANCODE_W];
        pressed.down = keys[SDL_SCANCODE_DOWN] || keys[SDL_SCANCODE_S];
        pressed.fire = keys[SDL_SCANCODE_SPACE];
#ifdef GAME_KEEPS                               /* play.py looks if controls has keep and back */
        pressed.keep = keys[SDL_SCANCODE_F5];
        pressed.back = keys[SDL_SCANCODE_F9];
#endif
        step(pressed, dt > 0.05f ? 0.05f : dt);     /* a long pause is not one huge step */
        if (GAME_(score_get)(0) != shown) {
            char title[64];
            shown = GAME_(score_get)(0);
            snprintf(title, sizeof title, "tiny - score %d", shown);
            SDL_SetWindowTitle(window, title);
        }
        draw(renderer);
        SDL_RenderPresent(renderer);
    }
}

int main(int argc, char **argv)
{
    return argc == 3 ? rehearse(atoi(argv[1]), argv[2]) : play();
}
