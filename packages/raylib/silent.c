/* The package without a window and without raylib. Only for rehearsals and tests. */
#include <unistd.h>
#define PLAYS_NOTHING
#include "shared.h"

#ifdef PLEXI_READS
#define TELL(how, words) reads_shown(how, words)
#else
#define TELL(how, words) (void)(words)
#endif

void raylib_begin(int32_t width, int32_t height, const char *title, vec3 color)
{
    SEEN((float)width, (float)height, XYZ(color));
    SEEN_TEXT(title);
}

void raylib_show(void)
{
    rehearsed++;
    if (!host_rehearses) {
        usleep(16000);
    }
}

bool raylib_wants_to_stop(void) { return false; }
void raylib_box(vec3 corner, float width, float height, vec3 color) { SEEN(XYZ(corner), width, height, XYZ(color)); }
void raylib_quads(const quad *all, int32_t count) { SEEN((float)count); host_seen(all, (size_t)count * sizeof *all); }
void raylib_solids(mat4 camera, const quad *all, int32_t count)
{
    host_seen(&camera, sizeof camera);
    SEEN((float)count);
    host_seen(all, (size_t)count * sizeof *all);
}

void raylib_picture(const uint8_t *dots, int32_t count, int32_t across, const vec3 *colors, int32_t color_count, vec3 corner, float wide) { SEEN_PICTURE(); }
void raylib_photo(const int32_t *dots, int32_t count, int32_t across, vec3 corner, float wide) { SEEN_PHOTO(); }
void raylib_circle(vec3 middle, float size, vec3 color) { SEEN(XYZ(middle), size, XYZ(color)); }
void raylib_ring(vec3 middle, float size, float thick, vec3 color) { SEEN(XYZ(middle), size, thick, XYZ(color)); }
void raylib_line(vec3 start, vec3 finish, float thick, vec3 color) { SEEN(XYZ(start), XYZ(finish), thick, XYZ(color)); }

void raylib_words(const char *what, vec3 corner, float size, vec3 color)
{
    TELL("word", what);
    SEEN(XYZ(corner), size, XYZ(color));
    SEEN_TEXT(what);
}

void raylib_words_around(const char *what, vec3 middle, float size, vec3 color)
{
    TELL("word", what);
    SEEN(XYZ(middle), size, XYZ(color));
    SEEN_TEXT(what);
}

void raylib_number(int32_t what, vec3 corner, float size, vec3 color)
{
    char words[16];
    snprintf(words, sizeof words, "%d", what);
    TELL("word", words);
    SEEN((float)what, XYZ(corner), size, XYZ(color));
}

float raylib_zoom(void) { return 1; }
#ifdef PLEXI_READS
vec3 raylib_mouse(void)
{
    vec3 at = {0, 0, 0};
    reads_finger(&at.x, &at.y);
    return at;
}

bool raylib_is_clicked(void) { return reads_click(); }
bool raylib_is_held(void) { return reads_hold(); }
bool raylib_is_down(const char *key) { return key_called(key) > 0 && reads_down(key); }
bool raylib_is_pressed(const char *key) { return key_called(key) > 0 && reads_pressed(key); }
int32_t raylib_next_key(void)
{
    static const char *const others[] = {"left", "right", "up", "down", "space", "enter", "tab", "shift"};
    static int frame = -1, at;
    if (frame != rehearsed) {
        frame = rehearsed;
        at = 0;
    }
    while (at < 44) {
        char letter[2] = {(char)(at < 26 ? 'a' + at : '0' + at - 26), 0};
        const char *name = at < 36 ? letter : others[at - 36];
        at++;
        if (reads_pressed(name)) {
            return key_called(name);
        }
    }
    return 0;
}
#else
vec3 raylib_mouse(void) { return made_up_mouse(); }
bool raylib_is_clicked(void) { return made_up_click(); }
bool raylib_is_held(void) { return made_up_click(); }
bool raylib_is_down(const char *key) { return made_up_down(key_called(key)); }
bool raylib_is_pressed(const char *key) { return key_called(key) < 0; }
int32_t raylib_next_key(void) { return made_up_next_key(); }
#endif

void raylib_play(const char *file, float loud, float high)
{
    FILE *there = fopen(file, "rb");
    if (!there) {
        fprintf(stderr, "raylib: cannot read the sound %s\n", file);
        exit(1);
    }
    fclose(there);
    TELL("sound", file);
    SEEN(loud, high);
    SEEN_TEXT(file);
}

void raylib_sound(const uint8_t *all, int32_t count, int32_t from, int32_t length, int32_t size, int32_t pace, float loud, float high)
{
    SEEN_SOUND();
}
