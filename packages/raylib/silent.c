/* The package without a window and without raylib. Only for rehearsals and tests. */
#include <unistd.h>
#include "shared.h"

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

void raylib_circle(vec3 middle, float size, vec3 color) { SEEN(XYZ(middle), size, XYZ(color)); }
void raylib_ring(vec3 middle, float size, float thick, vec3 color) { SEEN(XYZ(middle), size, thick, XYZ(color)); }
void raylib_line(vec3 start, vec3 finish, float thick, vec3 color) { SEEN(XYZ(start), XYZ(finish), thick, XYZ(color)); }

void raylib_words(const char *what, vec3 corner, float size, vec3 color)
{
    SEEN(XYZ(corner), size, XYZ(color));
    SEEN_TEXT(what);
}

void raylib_words_around(const char *what, vec3 middle, float size, vec3 color)
{
    SEEN(XYZ(middle), size, XYZ(color));
    SEEN_TEXT(what);
}

void raylib_number(int32_t what, vec3 corner, float size, vec3 color) { SEEN((float)what, XYZ(corner), size, XYZ(color)); }
vec3 raylib_mouse(void) { return made_up_mouse(); }
float raylib_zoom(void) { return 1; }
bool raylib_is_clicked(void) { return made_up_click(); }
bool raylib_is_held(void) { return made_up_click(); }
bool raylib_is_down(const char *key) { return made_up_down(key_called(key)); }
bool raylib_is_pressed(const char *key) { return key_called(key) < 0; }

void raylib_play(const char *file, float loud, float high)
{
    FILE *there = fopen(file, "rb");
    if (!there) {
        fprintf(stderr, "raylib: cannot read the sound %s\n", file);
        exit(1);
    }
    fclose(there);
    SEEN(loud, high);
    SEEN_TEXT(file);
}
