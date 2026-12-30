/* Between raylib.plexi and raylib. Everything is opened and loaded when it is first needed. */
#include <math.h>
#include <raylib.h>
#include <rlgl.h>
#include "shared.h"

_Static_assert(LEFT == KEY_LEFT && RIGHT == KEY_RIGHT && UP == KEY_UP && DOWN == KEY_DOWN && SPACE == KEY_SPACE &&
               ENTER == KEY_ENTER && TAB == KEY_TAB && SHIFT == KEY_LEFT_SHIFT && F1 == KEY_F1, "raylib changed its keys");

static bool is_open;

static unsigned char shade(float value)
{
    return value <= 0 ? 0 : value >= 1 ? 255 : (unsigned char)(value * 255);
}

static Color paint(vec3 color) { return (Color){shade(color.x), shade(color.y), shade(color.z), 255}; }
static Vector2 flat(vec3 v) { return (Vector2){v.x, v.y}; }

void raylib_begin(int32_t width, int32_t height, const char *title, vec3 color)
{
    static char shown[1200];
    static int32_t wide, high;
    char now[sizeof shown];
    SEEN((float)width, (float)height, XYZ(color));
    SEEN_TEXT(title);
    snprintf(now, sizeof now, "%s", host_wrong[0] ? host_wrong : title);
    if (!is_open) {
        SetTraceLogLevel(LOG_WARNING);
        SetConfigFlags(FLAG_MSAA_4X_HINT | (host_rehearses ? FLAG_WINDOW_HIDDEN : FLAG_VSYNC_HINT | FLAG_WINDOW_HIGHDPI));
        InitWindow(width, height, now);
        if (!IsWindowReady()) {
            fprintf(stderr, "raylib: cannot open a window\n");
            exit(1);
        }
        SetTargetFPS(host_rehearses ? 0 : 240);         /* for when the screen does not hold us back */
        is_open = true;
    } else {
        if (strcmp(now, shown) != 0) {
            SetWindowTitle(now);
        }
        if (width != wide || height != high) {
            SetWindowSize(width, height);
        }
    }
    strcpy(shown, now);
    wide = width;
    high = height;
    BeginDrawing();
    ClearBackground(paint(color));
}

void raylib_show(void)
{
    if (!is_open) {
        return;
    }
    rehearsed++;
    if (host_picture && rehearsed == host_rehearses) {
        rlDrawRenderBatchActive();
        Image picture = LoadImageFromScreen();
        if (!ExportImage(picture, host_picture)) {
            fprintf(stderr, "raylib: cannot write %s\n", host_picture);
            exit(1);
        }
        UnloadImage(picture);
    }
    EndDrawing();
}

bool raylib_wants_to_stop(void) { return is_open && !host_rehearses && WindowShouldClose(); }

void raylib_box(vec3 corner, float width, float height, vec3 color)
{
    SEEN(XYZ(corner), width, height, XYZ(color));
    DrawRectangleV(flat(corner), (Vector2){width, height}, paint(color));
}

void raylib_quads(const quad *all, int32_t count)
{
    SEEN((float)count);
    host_seen(all, (size_t)count * sizeof *all);
    for (int32_t i = 0; i < count; i++) {
        const quad *q = &all[i];
        float turn = (q->c.x - q->a.x) * (q->d.y - q->b.y) - (q->c.y - q->a.y) * (q->d.x - q->b.x);
        vec3 b = turn > 0 ? q->d : q->b, d = turn > 0 ? q->b : q->d;       /* raylib only shows one side */
        Color color = paint(q->color);
        rlCheckRenderBatchLimit(6);
        rlBegin(RL_TRIANGLES);
        rlColor4ub(color.r, color.g, color.b, 255);
        rlVertex2f(q->a.x, q->a.y);
        rlVertex2f(b.x, b.y);
        rlVertex2f(q->c.x, q->c.y);
        rlVertex2f(q->a.x, q->a.y);
        rlVertex2f(q->c.x, q->c.y);
        rlVertex2f(d.x, d.y);
        rlEnd();
    }
}

/* The camera already says where everything is on the screen, from -1 to 1. So nothing that raylib does itself may be left. */
void raylib_solids(mat4 camera, const quad *all, int32_t count)
{
    host_seen(&camera, sizeof camera);
    SEEN((float)count);
    host_seen(all, (size_t)count * sizeof *all);
    rlDrawRenderBatchActive();
    Matrix view = rlGetMatrixModelview(), lens = rlGetMatrixProjection();
    const vec3 *c[] = {&camera.right, &camera.up, &camera.back, &camera.place};
    rlSetMatrixProjection((Matrix){
        c[0]->x, c[1]->x, c[2]->x, c[3]->x, c[0]->y, c[1]->y, c[2]->y, c[3]->y, c[0]->z, c[1]->z, c[2]->z, c[3]->z,
        camera.right_w, camera.up_w, camera.back_w, camera.place_w});
    rlSetMatrixModelview((Matrix){1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1});
    rlEnableDepthTest();
    rlDisableBackfaceCulling();
    for (int32_t i = 0; i < count; i++) {
        const quad *q = &all[i];
        const vec3 corners[] = {q->a, q->b, q->c, q->a, q->c, q->d};
        Color color = paint(q->color);
        rlCheckRenderBatchLimit(6);
        rlBegin(RL_TRIANGLES);
        rlColor4ub(color.r, color.g, color.b, 255);
        for (int k = 0; k < 6; k++) {
            rlVertex3f(corners[k].x, corners[k].y, corners[k].z);
        }
        rlEnd();
    }
    rlDrawRenderBatchActive();
    rlDisableDepthTest();
    rlEnableBackfaceCulling();
    rlSetMatrixModelview(view);
    rlSetMatrixProjection(lens);
}

/* The same texture again if it has the same size. One picture after another of other sizes works too, only slower. */
static void show_dots(const uint8_t *dots, const vec3 *colors, int32_t color_count, const int32_t *photo, int32_t count, int32_t across, vec3 corner, float wide)
{
    static Texture2D shown;
    static uint8_t *room;
    static int32_t size;
    int32_t rows = count / across;
    if (count > size) {
        room = realloc(room, (size_t)count * 4);
        size = count;
    }
    if (!room) {
        return;
    }
    if (photo) {
        photo_dots(photo, count, room);
    } else {
        picture_dots(dots, count, colors, color_count, room);
    }
    rlDrawRenderBatchActive();                  /* what was drawn with the old one has to be there first */
    if (shown.width != across || shown.height != rows) {
        if (shown.id) {
            UnloadTexture(shown);
        }
        shown = LoadTextureFromImage((Image){room, across, rows, 1, PIXELFORMAT_UNCOMPRESSED_R8G8B8A8});
        SetTextureFilter(shown, TEXTURE_FILTER_POINT);
    } else {
        UpdateTexture(shown, room);
    }
    DrawTexturePro(shown, (Rectangle){0, 0, (float)across, (float)rows}, (Rectangle){corner.x, corner.y, wide, wide * (float)rows / (float)across}, (Vector2){0, 0}, 0, WHITE);
}

void raylib_picture(const uint8_t *dots, int32_t count, int32_t across, const vec3 *colors, int32_t color_count, vec3 corner, float wide)
{
    SEEN_PICTURE();
    show_dots(dots, colors, color_count, NULL, count, across, corner, wide);
}

void raylib_photo(const int32_t *dots, int32_t count, int32_t across, vec3 corner, float wide)
{
    SEEN_PHOTO();
    show_dots(NULL, NULL, 0, dots, count, across, corner, wide);
}

void raylib_circle(vec3 middle, float size, vec3 color)
{
    SEEN(XYZ(middle), size, XYZ(color));
    DrawCircleV(flat(middle), size, paint(color));
}

void raylib_ring(vec3 middle, float size, float thick, vec3 color)
{
    SEEN(XYZ(middle), size, thick, XYZ(color));
    DrawRing(flat(middle), size - thick, size, 0, 360, 48, paint(color));
}

void raylib_line(vec3 start, vec3 finish, float thick, vec3 color)
{
    SEEN(XYZ(start), XYZ(finish), thick, XYZ(color));
    DrawLineEx(flat(start), flat(finish), thick, paint(color));
}

static void write_at(const char *what, Vector2 corner, float size, vec3 color)
{
    DrawTextEx(GetFontDefault(), what, corner, size, size / 10, paint(color));
}

void raylib_words(const char *what, vec3 corner, float size, vec3 color)
{
    SEEN(XYZ(corner), size, XYZ(color));
    SEEN_TEXT(what);
    write_at(what, flat(corner), size, color);
}

void raylib_words_around(const char *what, vec3 middle, float size, vec3 color)
{
    SEEN(XYZ(middle), size, XYZ(color));
    SEEN_TEXT(what);
    Vector2 all = MeasureTextEx(GetFontDefault(), what, size, size / 10);
    write_at(what, (Vector2){middle.x - all.x / 2, middle.y - all.y / 2}, size, color);
}

void raylib_number(int32_t what, vec3 corner, float size, vec3 color)
{
    char digits[16];
    SEEN((float)what, XYZ(corner), size, XYZ(color));
    snprintf(digits, sizeof digits, "%d", what);
    write_at(digits, flat(corner), size, color);
}

vec3 raylib_mouse(void)
{
    if (host_rehearses || !is_open) {
        return host_rehearses ? made_up_mouse() : (vec3){0, 0, 0};
    }
    Vector2 at = GetMousePosition();
    return (vec3){at.x, at.y, 0};
}

float raylib_zoom(void)
{
    return host_rehearses || !is_open ? 1 : powf(1.1f, GetMouseWheelMove());
}

bool raylib_is_clicked(void)
{
    return host_rehearses ? made_up_click() : is_open && IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
}

bool raylib_is_held(void)
{
    return host_rehearses ? made_up_click() : is_open && IsMouseButtonDown(MOUSE_BUTTON_LEFT);
}

bool raylib_is_down(const char *key)
{
    int number = key_called(key);
    return host_rehearses ? made_up_down(number) : is_open && IsKeyDown(number);
}

bool raylib_is_pressed(const char *key)
{
    int number = key_called(key);
    return !host_rehearses && is_open && IsKeyPressed(number);
}

int32_t raylib_next_key(void) { return host_rehearses ? made_up_next_key() : is_open ? GetKeyPressed() : 0; }

/* Sounds. The same one can be heard a few times at once. */

enum { MOST_SOUNDS = 100, AT_ONCE = 4 };

void raylib_play(const char *file, float loud, float high)
{
    static struct { char file[256]; Sound sound[AT_ONCE]; int next; } known[MOST_SOUNDS];
    static int count;
    int at = 0;
    SEEN(loud, high);
    SEEN_TEXT(file);
    if (!FileExists(file)) {
        fprintf(stderr, "raylib: cannot read the sound %s\n", file);
        exit(1);
    }
    if (host_rehearses) {
        return;
    }
    if (!IsAudioDeviceReady()) {
        InitAudioDevice();
        if (!IsAudioDeviceReady()) {
            return;                             /* a computer without sound can still play */
        }
    }
    while (at < count && strcmp(known[at].file, file) != 0) {
        at++;
    }
    if (at == count) {
        if (count == MOST_SOUNDS || strlen(file) >= sizeof known[at].file) {
            fprintf(stderr, "raylib: %d sounds is the most, and %s is too much\n", MOST_SOUNDS, file);
            exit(1);
        }
        strcpy(known[at].file, file);
        known[at].sound[0] = LoadSound(file);
        for (int i = 1; i < AT_ONCE; i++) {
            known[at].sound[i] = LoadSoundAlias(known[at].sound[0]);
        }
        count++;
    }
    Sound sound = known[at].sound[known[at].next++ % AT_ONCE];
    SetSoundVolume(sound, loud);
    SetSoundPitch(sound, high);
    PlaySound(sound);
}

void raylib_sound(const uint8_t *all, int32_t count, int32_t from, int32_t length, int32_t size, int32_t pace, float loud, float high)
{
    static Sound kept[32];
    static bool is_kept[32];
    static int next;
    SEEN_SOUND();
    if (host_rehearses || length < size) {
        return;
    }
    if (!IsAudioDeviceReady()) {
        InitAudioDevice();
        if (!IsAudioDeviceReady()) {
            return;
        }
    }
    int at = next++ % 32;
    if (is_kept[at]) {
        UnloadSound(kept[at]);
    }
    float *made = malloc((size_t)(length / size) * sizeof *made);
    for (int32_t i = 0; i < length / size; i++) {
        made[i] = speaker_at(all + from, size, i);
    }
    kept[at] = LoadSoundFromWave((Wave){(unsigned)(length / size), (unsigned)pace, 32, 1, made});
    is_kept[at] = true;
    free(made);
    SetSoundVolume(kept[at], loud);
    SetSoundPitch(kept[at], high);
    PlaySound(kept[at]);
}
