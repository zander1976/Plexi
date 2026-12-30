/* Everything a game needs from a computer, when there is only a web page. It asks the page for five things: the names
 * that begin with page_. This is also what an operating system of our own would have to give. */
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "game.h"
#include "outside.h"

double page_now(void);                                          /* microseconds */
void page_say(const char *words, size_t length);
_Noreturn void page_stop(void);
int page_file(const char *name, void *to, int most);            /* its size, or -1. Copies it if it is not too big */
bool page_keep(const char *name, const void *from, int size);   /* from NULL throws it away */
void page_box(float x, float y, float width, float height, float red, float green, float blue);

/* Bytes. The compiler turns the first three into one instruction. */

void *memcpy(void *to, const void *from, size_t count) { return __builtin_memcpy(to, from, count); }
void *memmove(void *to, const void *from, size_t count) { return __builtin_memmove(to, from, count); }
void *memset(void *to, int value, size_t count) { return __builtin_memset(to, value, count); }

int memcmp(const void *a, const void *b, size_t count)
{
    const uint8_t *x = a, *y = b;
    for (size_t i = 0; i < count; i++) {
        if (x[i] != y[i]) {
            return x[i] - y[i];
        }
    }
    return 0;
}

void *memchr(const void *in, int value, size_t count)
{
    const uint8_t *x = in;
    for (size_t i = 0; i < count; i++) {
        if (x[i] == (uint8_t)value) {
            return (void *)(uintptr_t)(x + i);
        }
    }
    return NULL;
}

size_t strlen(const char *text)
{
    size_t length = 0;
    while (text[length]) {
        length++;
    }
    return length;
}

int strncmp(const char *a, const char *b, size_t most)
{
    size_t i = 0;
    while (i < most && a[i] && a[i] == b[i]) {
        i++;
    }
    return i == most ? 0 : (uint8_t)a[i] - (uint8_t)b[i];
}

int strcmp(const char *a, const char *b) { return strncmp(a, b, SIZE_MAX); }
char *strcpy(char *to, const char *from) { return memcpy(to, from, strlen(from) + 1); }

int atoi(const char *digits)
{
    int value = 0;
    while (*digits >= '0' && *digits <= '9') {
        value = value * 10 + *digits++ - '0';
    }
    return value;
}

/* Only for what put_float wrote. */
float strtof(const char *digits, char **end)
{
    double value = 0, part = 1;
    bool below = *digits == '-', after_dot = false;
    for (digits += below; (*digits >= '0' && *digits <= '9') || (*digits == '.' && !after_dot); digits++) {
        if (*digits == '.') {
            after_dot = true;
        } else {
            value = value * 10 + *digits - '0';
            part *= after_dot ? 10 : 1;
        }
    }
    if (end) {
        *end = (char *)(uintptr_t)digits;
    }
    return (float)((below ? -value : value) / part);
}

/* Memory. A game has nearly all it needs from the start. This is for files, and notes that are made once. What is given
 * back is used again if something of the same size or smaller asks for it. */

typedef struct piece { size_t size; struct piece *next; } piece;
_Static_assert(sizeof(piece) == 8, "what comes after it must be at a multiple of 16");
extern unsigned char __heap_base;
static piece *given_back;
static uintptr_t end;

void *malloc(size_t size)
{
    size = (size + 15) & ~(size_t)15;
    for (piece **at = &given_back; *at; at = &(*at)->next) {
        if ((*at)->size >= size) {
            piece *found = *at;
            *at = found->next;
            return found + 1;
        }
    }
    if (!end) {
        end = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15;
    }
    uintptr_t start = end + 8, after = start + sizeof(piece) + size, now = __builtin_wasm_memory_size(0) * 65536ul;
    if (after < end || (after > now && __builtin_wasm_memory_grow(0, (after - now + 65535) / 65536) == (size_t)-1)) {
        return NULL;
    }
    end = after;
    ((piece *)start)->size = size;
    return (piece *)start + 1;
}

void free(void *old)
{
    if (old) {
        piece *one = (piece *)old - 1;
        one->next = given_back;
        given_back = one;
    }
}

void *calloc(size_t count, size_t size)
{
    void *made = size && count > SIZE_MAX / size ? NULL : malloc(count * size);
    return made ? memset(made, 0, count * size) : NULL;
}

void *realloc(void *old, size_t size)
{
    size_t had = old ? ((piece *)old - 1)->size : 0;
    if (had >= size && old) {
        return old;
    }
    void *made = malloc(size);
    if (made && old) {
        memcpy(made, old, had);
        free(old);
    }
    return made;
}

/* Words. Only what plexi uses: %d %s %.*s %c %g, and %.9g */

static void put(char *room, size_t size, size_t *at, char c)
{
    if (*at + 1 < size) {
        room[*at] = c;
    }
    ++*at;
}

static void put_digits(char *room, size_t size, size_t *at, unsigned long long value, int least)
{
    char digits[24];
    int count = 0;
    while (value || count < least) {
        digits[count++] = (char)('0' + value % 10);
        value /= 10;
    }
    while (count) {
        put(room, size, at, digits[--count]);
    }
}

/* Enough for a message to a person, not for getting the same float back. */
static void put_float(char *room, size_t size, size_t *at, double x)
{
    if (x != x || x > 1e15 || x < -1e15) {
        for (const char *c = x != x ? "nan" : x > 0 ? "huge" : "-huge"; *c; c++) {
            put(room, size, at, *c);
        }
        return;
    }
    if (x < 0) {
        put(room, size, at, '-');
        x = -x;
    }
    unsigned long long millionths = (unsigned long long)(x * 1e6 + 0.5), part = millionths % 1000000;
    put_digits(room, size, at, millionths / 1000000, 1);
    if (part) {
        int least = 6;
        while (part % 10 == 0) {
            part /= 10;
            least--;
        }
        put(room, size, at, '.');
        put_digits(room, size, at, part, least);
    }
}

static int write_words(char *room, size_t size, const char *format, va_list more)
{
    size_t at = 0;
    for (const char *f = format; *f; f++) {
        if (*f != '%') {
            put(room, size, &at, *f);
            continue;
        }
        size_t most = SIZE_MAX;
        if (*++f == '.') {
            f++;
            most = *f == '*' ? (size_t)va_arg(more, int) : (size_t)(*f - '0');
            f++;
        }
        if (*f == 'd') {
            int value = va_arg(more, int);
            if (value < 0) {
                put(room, size, &at, '-');
            }
            put_digits(room, size, &at, value < 0 ? -(unsigned long long)value : (unsigned long long)value, 1);
        } else if (*f == 's') {
            const char *words = va_arg(more, const char *);
            for (size_t i = 0; i < most && words[i]; i++) {
                put(room, size, &at, words[i]);
            }
        } else if (*f == 'c') {
            put(room, size, &at, (char)va_arg(more, int));
        } else if (*f == 'g') {
            put_float(room, size, &at, va_arg(more, double));
        } else {
            put(room, size, &at, *f);
        }
    }
    if (size) {
        room[at < size ? at : size - 1] = 0;
    }
    return (int)at;
}

int snprintf(char *room, size_t size, const char *format, ...)
{
    va_list more;
    va_start(more, format);
    int length = write_words(room, size, format, more);
    va_end(more);
    return length;
}

/* Files are read and written in one go. */

struct web_file { char *name; uint8_t *bytes; size_t size, room, at; bool writes, failed; };
static struct web_file error_file;
FILE *const stderr = &error_file;

FILE *fopen(const char *name, const char *how)
{
    FILE *file = calloc(1, sizeof *file);
    char *kept = malloc(strlen(name) + 1);
    if (!file || !kept) {
        return NULL;
    }
    file->name = strcpy(kept, name);
    file->writes = how[0] == 'w';
    int size = file->writes ? 0 : page_file(name, NULL, 0);
    file->bytes = size > 0 ? malloc((size_t)size) : NULL;
    if (size < 0 || (size > 0 && (!file->bytes || page_file(name, file->bytes, size) != size))) {
        free(kept);
        free(file);
        return NULL;
    }
    file->size = (size_t)size;
    return file;
}

int fclose(FILE *file)
{
    bool good = !file->failed && (!file->writes || page_keep(file->name, file->size ? file->bytes : (uint8_t *)"", (int)file->size));
    free(file->bytes);
    free(file->name);
    free(file);
    return good ? 0 : -1;
}

int ferror(FILE *file) { return file->failed; }
long ftell(FILE *file) { return (long)file->at; }

int fseek(FILE *file, long to, int from)
{
    file->at = (from == SEEK_END ? file->size : from == SEEK_CUR ? file->at : 0) + (size_t)to;
    return 0;
}

size_t fread(void *to, size_t size, size_t count, FILE *file)
{
    size_t left = file->at < file->size ? file->size - file->at : 0, wanted = size * count;
    size_t got = wanted < left ? wanted : left;
    memcpy(to, file->bytes + file->at, got);
    file->at += got;
    return size ? got / size : 0;
}

size_t fwrite(const void *from, size_t size, size_t count, FILE *file)
{
    size_t more = size * count;
    if (file->size + more > file->room) {
        size_t room = (file->size + more) * 2 + 256;
        uint8_t *bigger = realloc(file->bytes, room);
        if (!bigger) {
            file->failed = true;
            return 0;
        }
        file->bytes = bigger;
        file->room = room;
    }
    memcpy(file->bytes + file->size, from, more);
    file->size += more;
    return count;
}

int fprintf(FILE *file, const char *format, ...)
{
    static char words[9000];
    va_list more;
    va_start(more, format);
    int length = write_words(words, sizeof words, format, more);
    va_end(more);
    size_t shown = (size_t)length < sizeof words ? (size_t)length : sizeof words - 1;
    if (file == stderr) {
        page_say(words, shown);
    } else {
        fwrite(words, 1, shown, file);
    }
    return length;
}

int remove(const char *name) { return page_keep(name, NULL, 0) ? 0 : -1; }

int rename(const char *old, const char *new)
{
    int size = page_file(old, NULL, 0);
    uint8_t *bytes = size < 0 ? NULL : malloc((size_t)size + 1);
    bool good = bytes && page_file(old, bytes, size) == size && page_keep(new, bytes, size);
    free(bytes);
    return good && page_keep(old, NULL, 0) ? 0 : -1;
}

/* The rest */

_Noreturn void exit(int code) { (void)code; page_stop(); }
long sysconf(int what) { (void)what; return 1; }
int usleep(unsigned microseconds) { (void)microseconds; return 0; }

int clock_gettime(int which, struct timespec *now)
{
    double at = page_now();
    (void)which;
    now->tv_sec = (long long)(at / 1e6);
    now->tv_nsec = (long)((at - (double)now->tv_sec * 1e6) * 1e3);
    return 0;
}

/* What a package can know, see outside.h */

int host_rehearses;
const char *host_picture, *host_wrong = "";
static uint64_t checksum = 14695981039346656037u;

void host_seen(const void *bytes, size_t count)
{
    for (size_t i = 0; i < count && host_rehearses; i++) {
        checksum = (checksum ^ ((const uint8_t *)bytes)[i]) * 1099511628211u;
    }
}

/* What the page asks */

#define FOR_PAGE(name) __attribute__((export_name(name)))

FOR_PAGE("start") void start(void) { host_game_doors.start(); }

/* Returns 0, or 1 if it is over, or 2 to start over. */
FOR_PAGE("frame") int frame(float dt, int left, int right, int up, int down, int fire, int keep, int back)
{
    static uint32_t seed = 1;
    host_buttons now = {.left = left, .right = right, .up = up, .down = down, .fire = fire, .keep = keep, .back = back};
    for (int i = 0; i < 3; i++) {
        seed ^= seed << 13;
        seed ^= seed >> 17;
        seed ^= seed << 5;
        now.luck[i] = (float)(seed >> 8) / 16777216.0f;
    }
    host_game_doors.step(&now, dt);
    for (int32_t i = 0; host_game_doors.boxes && i < host_game_doors.boxes(); i++) {
        host_box b = host_game_doors.box(i);
        host_seen(&b, sizeof b);
        page_box(b.x, b.y, b.width, b.height, b.red, b.green, b.blue);
    }
    return host_game_doors.over && host_game_doors.over() ? 1 : host_game_doors.again && host_game_doors.again() ? 2 : 0;
}

/* Says the same as play.py does with a number of frames, so the two can be compared. */
FOR_PAGE("rehearse") void rehearse(int frames)
{
    static const char hex[] = "0123456789abcdef";
    char sum[17] = {0};
    host_rehearses = frames;
    start();
    for (int at = 0; at < frames; at++) {
        int goes_right = at / 90 % 2 == 0;
        frame(1.0f / 60, !goes_right, goes_right, !goes_right, goes_right, 1, 0, 0);
    }
    for (int i = 0; i < 16; i++) {
        sum[i] = hex[checksum >> (60 - i * 4) & 15];
    }
    if (host_game_doors.boxes) {
        fprintf(stderr, "score %d, boxes %d, checksum %s\n", host_game_doors.score(), host_game_doors.boxes(), sum);
    } else {
        fprintf(stderr, "score %d, checksum %s\n", host_game_doors.score(), sum);
    }
}
