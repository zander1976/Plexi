/* What a program from selfhost/to_c.plexi needs from C. One small function for each step of our language in the middle, see compiler/middle.py.
 * Every register is a number of 32 bits. If it is a float, these functions know that. */
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static inline float F(int32_t bits) { float x; memcpy(&x, &bits, 4); return x; }
static inline int32_t bits(float x) { int32_t b; memcpy(&b, &x, 4); return b; }

static inline int32_t do_mov(int32_t a) { return a; }
static inline int32_t do_add(int32_t a, int32_t b) { return (int32_t)((uint32_t)a + (uint32_t)b); }
static inline int32_t do_sub(int32_t a, int32_t b) { return (int32_t)((uint32_t)a - (uint32_t)b); }
static inline int32_t do_mul(int32_t a, int32_t b) { return (int32_t)((uint32_t)a * (uint32_t)b); }
static inline int32_t do_both(int32_t a, int32_t b) { return a & b; }
static inline int32_t do_either(int32_t a, int32_t b) { return a | b; }
static inline int32_t do_differ(int32_t a, int32_t b) { return a ^ b; }
static inline int32_t do_shift(int32_t a, int32_t by) { return by > 31 || by < -31 ? 0 : (int32_t)(by < 0 ? (uint32_t)a >> -by : (uint32_t)a << by); }
static inline int32_t do_lt(int32_t a, int32_t b) { return a < b; }
static inline int32_t do_le(int32_t a, int32_t b) { return a <= b; }
static inline int32_t do_eq(int32_t a, int32_t b) { return a == b; }
static inline int32_t do_ne(int32_t a, int32_t b) { return a != b; }
static inline int32_t do_addf(int32_t a, int32_t b) { return bits(F(a) + F(b)); }
static inline int32_t do_subf(int32_t a, int32_t b) { return bits(F(a) - F(b)); }
static inline int32_t do_mulf(int32_t a, int32_t b) { return bits(F(a) * F(b)); }
static inline int32_t do_divf(int32_t a, int32_t b) { return bits(F(a) / F(b)); }
static inline int32_t do_ltf(int32_t a, int32_t b) { return F(a) < F(b); }
static inline int32_t do_lef(int32_t a, int32_t b) { return F(a) <= F(b); }
static inline int32_t do_eqf(int32_t a, int32_t b) { return F(a) == F(b); }
static inline int32_t do_nef(int32_t a, int32_t b) { return F(a) != F(b); }
static inline int32_t do_negf(int32_t a) { return bits(-F(a)); }
static inline int32_t do_root(int32_t a) { return bits(sqrtf(F(a))); }
static inline int32_t do_not(int32_t a) { return !a; }
static inline int32_t do_and(int32_t a, int32_t b) { return a != 0 && b != 0; }      /* both sides are worked out already */
static inline int32_t do_or(int32_t a, int32_t b) { return a != 0 || b != 0; }
static inline int32_t do_choose(int32_t a, int32_t b, int32_t c) { return a ? b : c; }
static inline int32_t do_float(int32_t a) { return bits((float)a); }
/* A double is two registers: low and high. What gives a double back gives both in one int64_t */
static inline double D(int32_t low, int32_t high) { uint64_t all = (uint64_t)(uint32_t)high << 32 | (uint32_t)low; double x; memcpy(&x, &all, 8); return x; }
static inline int64_t W(double x) { int64_t all; memcpy(&all, &x, 8); return all; }
static inline int64_t do_addd(int32_t a, int32_t b, int32_t c, int32_t d) { return W(D(a, b) + D(c, d)); }
static inline int64_t do_subd(int32_t a, int32_t b, int32_t c, int32_t d) { return W(D(a, b) - D(c, d)); }
static inline int64_t do_muld(int32_t a, int32_t b, int32_t c, int32_t d) { return W(D(a, b) * D(c, d)); }
static inline int64_t do_divd(int32_t a, int32_t b, int32_t c, int32_t d) { return W(D(a, b) / D(c, d)); }
static inline int64_t do_negd(int32_t a, int32_t b) { return W(-D(a, b)); }
static inline int64_t do_rootd(int32_t a, int32_t b) { return W(sqrt(D(a, b))); }
static inline int32_t do_ltd(int32_t a, int32_t b, int32_t c, int32_t d) { return D(a, b) < D(c, d); }
static inline int32_t do_led(int32_t a, int32_t b, int32_t c, int32_t d) { return D(a, b) <= D(c, d); }
static inline int32_t do_eqd(int32_t a, int32_t b, int32_t c, int32_t d) { return D(a, b) == D(c, d); }
static inline int32_t do_ned(int32_t a, int32_t b, int32_t c, int32_t d) { return D(a, b) != D(c, d); }
static inline int64_t do_dfloat(int32_t a) { return W((double)F(a)); }
static inline int64_t do_dint(int32_t a) { return W((double)a); }
static inline int32_t do_floatd(int32_t a, int32_t b) { return bits((float)D(a, b)); }
static inline int32_t do_intd(int32_t a, int32_t b)
{
    double x = D(a, b);
    return x >= 2147483648.0 ? INT32_MAX : x <= -2147483648.0 ? INT32_MIN : x == x ? (int32_t)x : 0;
}
/* 0.1 written down: (1 * 1000000000 + 0) / 10 ** 1. Below 2 ** 53 all of it is exact, so it is the closest double */
static inline int64_t do_decimal(int32_t a, int32_t b, int32_t k)
{
    static const double tens[23] = {1e0, 1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12, 1e13, 1e14, 1e15, 1e16, 1e17, 1e18, 1e19, 1e20, 1e21, 1e22};
    return W(((double)a * 1e9 + (double)b) / tens[k < 0 ? 0 : k > 22 ? 22 : k]);
}
/* An int64 is two registers as well: low and high. What does not fit goes around, and divided rounds down, as for an int */
static inline int64_t L(int32_t low, int32_t high) { return (int64_t)((uint64_t)(uint32_t)high << 32 | (uint32_t)low); }
static inline int64_t do_addl(int32_t a, int32_t b, int32_t c, int32_t d) { return (int64_t)((uint64_t)L(a, b) + (uint64_t)L(c, d)); }
static inline int64_t do_subl(int32_t a, int32_t b, int32_t c, int32_t d) { return (int64_t)((uint64_t)L(a, b) - (uint64_t)L(c, d)); }
static inline int64_t do_mull(int32_t a, int32_t b, int32_t c, int32_t d) { return (int64_t)((uint64_t)L(a, b) * (uint64_t)L(c, d)); }
static inline int64_t do_negl(int32_t a, int32_t b) { return (int64_t)(0u - (uint64_t)L(a, b)); }
static inline int32_t do_ltl(int32_t a, int32_t b, int32_t c, int32_t d) { return L(a, b) < L(c, d); }
static inline int32_t do_lel(int32_t a, int32_t b, int32_t c, int32_t d) { return L(a, b) <= L(c, d); }
static inline int32_t do_eql(int32_t a, int32_t b, int32_t c, int32_t d) { return L(a, b) == L(c, d); }
static inline int32_t do_nel(int32_t a, int32_t b, int32_t c, int32_t d) { return L(a, b) != L(c, d); }
static inline int64_t do_lint(int32_t a) { return a; }
static inline int32_t do_intl(int32_t a, int32_t b) { int64_t x = L(a, b); return x > INT32_MAX ? INT32_MAX : x < INT32_MIN ? INT32_MIN : (int32_t)x; }
static inline int64_t do_doublel(int32_t a, int32_t b) { return W((double)L(a, b)); }
static inline int64_t do_ldouble(int32_t a, int32_t b)
{
    double x = D(a, b);
    return x >= 9223372036854775808.0 ? INT64_MAX : x <= -9223372036854775808.0 ? INT64_MIN : x == x ? (int64_t)x : 0;
}
static inline int32_t do_byte(int32_t a) { return a < 0 ? 0 : a > 255 ? 255 : a; }

static inline int32_t do_int(int32_t a)
{
    float x = F(a);
    return x >= 2147483648.0f ? INT32_MAX : x <= -2147483648.0f ? INT32_MIN : x == x ? (int32_t)x : 0;
}

static inline int32_t do_luck(int32_t a, int32_t b)
{
    uint32_t x = (uint32_t)a * 2654435761u ^ ((uint32_t)b + 2246822519u) * 3266489917u;
    x = (x ^ x >> 16) * 2246822507u;
    x = (x ^ x >> 13) * 3266489909u;
    x ^= x >> 16;
    return bits((float)(x >> 8) * 0x1p-24f);
}

/* A graphics card has nothing between 0 and 1.2e-38. In a program that may go there, those are 0 on the cores too, so both say the same */
static inline void small_is_zero(void)
{
#if defined(__aarch64__)
    uint64_t how;
    __asm__ volatile("mrs %0, fpcr" : "=r"(how));
    __asm__ volatile("msr fpcr, %0" : : "r"(how | 1u << 24));
#elif defined(__SSE__)
    __builtin_ia32_ldmxcsr(__builtin_ia32_stmxcsr() | 0x8040);
#endif
}

/* Which file a line is from is in the number too: see lines_a_file in middle.plexi */
static const char *file_name(int file);

static void wrong_at(int line)
{
    if (line >= 20000) {
        fprintf(stderr, "%s.plexi, ", file_name(line / 20000));
    }
    fprintf(stderr, "line %d: ", line % 20000);
}

static void by_zero(int line)
{
    wrong_at(line);
    fprintf(stderr, "this divides by 0\n");
    exit(1);
}

static inline int32_t do_rest(int32_t a, int32_t b, int line)
{
    if (b == 0) {
        by_zero(line);
    }
    int32_t rest = b == -1 ? 0 : a % b;
    return rest != 0 && (rest ^ b) < 0 ? rest + b : rest;
}

static inline int32_t do_div(int32_t a, int32_t b, int line)
{
    if (b == 0) {
        by_zero(line);
    }
    if (b == -1) {
        return do_sub(0, a);
    }
    int32_t rest = a % b;
    return a / b - (rest != 0 && (rest ^ b) < 0);
}

static inline int64_t do_restl(int32_t a0, int32_t a1, int32_t b0, int32_t b1, int line)
{
    int64_t a = L(a0, a1), b = L(b0, b1);
    if (b == 0) {
        by_zero(line);
    }
    int64_t rest = b == -1 ? 0 : a % b;
    return rest != 0 && (rest ^ b) < 0 ? rest + b : rest;
}

static inline int64_t do_divl(int32_t a0, int32_t a1, int32_t b0, int32_t b1, int line)
{
    int64_t a = L(a0, a1), b = L(b0, b1);
    if (b == 0) {
        by_zero(line);
    }
    if (b == -1) {
        return (int64_t)(0u - (uint64_t)a);
    }
    int64_t rest = a % b;
    return a / b - (rest != 0 && (rest ^ b) < 0);
}

/* Memory */

static inline void check(int32_t row, int32_t count, const char *name, int line)
{
    if (row < 0 || row >= count) {
        wrong_at(line);
        fprintf(stderr, "%s.%d does not exist, %s has %d items\n", name, row, name, count);
        exit(1);
    }
}

static inline void full(int32_t more, int32_t count, int32_t room, const char *name, int line)
{
    if (more > room - count) {
        wrong_at(line);
        fprintf(stderr, "%s is full, it has room for %d\n", name, room);
        exit(1);
    }
}

/* v.i of a vec3 */
static inline void inside(int32_t at, int32_t size, const char *kind, int line)
{
    if (at < 0 || at >= size) {
        wrong_at(line);
        fprintf(stderr, "a %s has no part %d, the last one is %d\n", kind, at, size - 1);
        exit(1);
    }
}

static void stop(int line, const char *words)
{
    wrong_at(line);
    fprintf(stderr, "%s\n", words);
    exit(1);
}

static __attribute__((unused)) void stop_with(int line, const void *words, int32_t many)       /* stop why: the words are in memory */
{
    wrong_at(line);
    fprintf(stderr, "%.*s\n", (int)many, (const char *)words);
    exit(1);
}

/* A promise that is not kept: first what the numbers in it were (tell), then what it said (broken). From python/compiler/middle.py */
static __attribute__((unused)) char told_[1000];
static __attribute__((unused)) int told_used_;
static inline void tell_(const char *words, const char *value)
{
    told_used_ += snprintf(told_ + told_used_, sizeof told_ - (size_t)told_used_, "%s%s is %s", told_used_ ? ", " : "", words, value);
    if (told_used_ > (int)sizeof told_ - 1) {
        told_used_ = (int)sizeof told_ - 1;
    }
}
static inline void tell_int_(const char *words, int32_t a) { char room[32]; snprintf(room, sizeof room, "%d", a); tell_(words, room); }
static inline void tell_float_(const char *words, int32_t a) { char room[32]; snprintf(room, sizeof room, "%g", F(a)); tell_(words, room); }
static inline void tell_bool_(const char *words, int32_t a) { tell_(words, a ? "true" : "false"); }
static inline void tell_byte_(const char *words, int32_t a) { tell_int_(words, a); }
static inline void tell_short_(const char *words, int32_t a) { tell_int_(words, a); }
static inline void tell_ushort_(const char *words, int32_t a) { tell_int_(words, a); }
static inline void tell_double_(const char *words, int32_t low, int32_t high) { char room[40]; snprintf(room, sizeof room, "%.15g", D(low, high)); tell_(words, room); }
static inline void tell_vec3_(const char *words, int32_t x, int32_t y, int32_t z) { char room[100]; snprintf(room, sizeof room, "vec3(%g, %g, %g)", F(x), F(y), F(z)); tell_(words, room); }
static inline void broken_(int line, const char *words)
{
    wrong_at(line);
    fprintf(stderr, told_used_ ? "%s, but %s\n" : "%s\n", words, told_);
    exit(1);
}

/* What is outside is ordinary C, and that wants these */
typedef struct { float x, y, z; } vec3;
typedef struct { float x, y, z, w; } vec4;
typedef struct { vec3 right; float right_w; vec3 up; float up_w; vec3 back; float back_w; vec3 place; float place_w; } mat4;

/* Text is where it begins and how long it is. Where, is how far from this byte, because that fits in a register. */
static uint8_t here_;
#ifndef BIG_TEXTS_
static inline int32_t place(const void *at) { return (int32_t)((intptr_t)at - (intptr_t)&here_); }
static inline const uint8_t *at_place(int32_t place) { return (const uint8_t *)((intptr_t)&here_ + place); }
#else
/* This program takes parts of a memory that came from the system, see big.h, and that is too far from here. All of those are behind each other, from texts_ on,
 * and a place below 0 is how far from there. So they can be 2 GB together. The rest is how far from here, and has to be within 1 GB. */
static uint8_t *texts_;
static inline int32_t place(const void *at)
{
    uintptr_t far = (uintptr_t)at - (uintptr_t)texts_;
    if (far <= INT32_MAX) {
        return (int32_t)((uint32_t)far | 0x80000000u);
    }
    intptr_t near = (intptr_t)at - (intptr_t)&here_ + (1 << 30);
    if (near < 0 || near > INT32_MAX) {
        fprintf(stderr, "a text is too far away: all small memories together are more than 1 GB\n");
        exit(1);
    }
    return (int32_t)near;
}
static inline const uint8_t *at_place(int32_t place)
{
    return place < 0 ? texts_ + (place & INT32_MAX) : (const uint8_t *)((intptr_t)&here_ + place - (1 << 30));
}
#endif

/* Text in C ends with a zero, and a part of memory does not. So C gets a copy. */
enum { longest_words = 1000 };
static inline const char *for_outside(int32_t start, int32_t count, char *room, int line)
{
    if (count > longest_words) {
        wrong_at(line);
        fprintf(stderr, "this text has %d letters, and only %d can go outside\n", count, longest_words);
        exit(1);
    }
    memcpy(room, at_place(start), (size_t)count);
    room[count] = 0;
    return room;
}

static inline int32_t do_sametext(int32_t a, int32_t a_count, int32_t b, int32_t b_count)
{
    return a_count == b_count && memcmp(at_place(a), at_place(b), (size_t)a_count) == 0;
}

static inline void inside_part(int32_t start, int32_t length, int32_t count, const char *name, int line)
{
    if (start < 0 || length < 0 || (int64_t)start + length > count) {
        wrong_at(line);
        fprintf(stderr, "part(%s, %d, %d) goes outside %s, which has %d bytes\n", name, start, length, name, count);
        exit(1);
    }
}

/* Files. The name comes in pieces */
static _Thread_local char name_[4096];     /* files that run together can load at the same moment */
static _Thread_local size_t name_size_;

static void piece_bytes_(const void *from, int32_t count)
{
    if (name_size_ + (size_t)count + sizeof ".new" > sizeof name_) {
        stop(0, "the name of a file is too long");
    }
    memcpy(name_ + name_size_, from, (size_t)count);
    name_size_ += (size_t)count;
    name_[name_size_] = 0;
}

static void piece_text(int32_t start, int32_t count) { piece_bytes_(at_place(start), count); }

static void piece_int(int32_t number)       /* digits are on the stack, and that can be too far away for place() */
{
    char digits[16];
    piece_bytes_(digits, snprintf(digits, sizeof digits, "%d", number));
}

/* load given from arguments: a file whose name is empty, made of the words the program was started with, each with a newline behind it */
static int arguments_count_;
static char **arguments_;

static int32_t load_arguments_(uint8_t *memory, int32_t *count, int32_t room, int is_room)
{
    int32_t size = 0;
    for (int i = 1; i < arguments_count_; i++) {
        size += (int32_t)strlen(arguments_[i]) + 1;
    }
    if (is_room ? size > room : size != room) {
        return 0;
    }
    *count = 0;
    for (int i = 1; i < arguments_count_; i++) {
        int32_t length = (int32_t)strlen(arguments_[i]);
        memcpy(memory + *count, arguments_[i], (size_t)length);
        memory[*count + length] = '\n';
        *count += length + 1;
    }
    return 1;
}

static int32_t load(uint8_t *memory, int32_t *count, int32_t room, int is_room)
{
    if (name_size_ == 0) {
        return load_arguments_(memory, count, room, is_room);
    }
    name_size_ = 0;
    FILE *file = fopen(name_, "rb");
    long size = file && fseek(file, 0, SEEK_END) == 0 ? ftell(file) : -1;
    int32_t good = size >= 0 && (is_room ? size <= room : size == room) && fseek(file, 0, SEEK_SET) == 0;
    if (good) {
        good = fread(memory, 1, (size_t)size, file) == (size_t)size;
        *count = (int32_t)size;
    }
    if (file) {
        fclose(file);
    }
    return good;
}

/* load numbers from "model" after 8: the bytes behind the first 8, as they are. As many as there are, or as fit. */
static int32_t load_after_from_(const char *name, int64_t after, int32_t each, uint8_t *memory, int32_t *count, int32_t room, int is_room);

static int32_t load_after(int64_t after, int32_t each, uint8_t *memory, int32_t *count, int32_t room, int is_room)
{
    name_size_ = 0;
    return load_after_from_(name_, after, each, memory, count, room, is_room);
}

static int32_t load_after_from_(const char *name, int64_t after, int32_t each, uint8_t *memory, int32_t *count, int32_t room, int is_room)
{
    FILE *file = fopen(name, "rb");
    off_t size = file && fseeko(file, 0, SEEK_END) == 0 ? ftello(file) : -1, many = 0;
    int32_t good = after >= 0 && size >= after && fseeko(file, after, SEEK_SET) == 0;
    if (good) {
        many = (size - after) / each;
        many = many > room ? room : many;
        good = fread(memory, (size_t)each, (size_t)many, file) == (size_t)many;
    }
    if (file) {
        fclose(file);
    }
    if (good && is_room) {
        *count = (int32_t)many;
    }
    return good;
}

/* load pictures from "train" after next meanwhile { } otherwise { }: the file comes into the other half on a thread of its own, and landed waits for it.
 * Nobody touches that half in between, the compiler made sure. -DPLEXI_AHEAD=0 reads it at landed, to compare */
#ifndef PLEXI_AHEAD
#define PLEXI_AHEAD 1
#endif
#if PLEXI_AHEAD
#include <pthread.h>
#endif
typedef struct {
    char name[sizeof name_];
    int64_t after;
    uint8_t *into;
    int32_t each, room, found, good, busy;
#if PLEXI_AHEAD
    pthread_t thread;
#endif
} ahead_;

static void *ahead_read_(void *job)
{
    ahead_ *it = job;
    it->good = load_after_from_(it->name, it->after, it->each, it->into, &it->found, it->room, 1);
    return NULL;
}

static void ahead(ahead_ *it, int64_t after, int32_t each, uint8_t *into, int32_t room)
{
    memcpy(it->name, name_, sizeof name_);
    name_size_ = 0;
    it->after = after;
    it->each = each;
    it->into = into;
    it->room = room;
    it->found = 0;
    it->busy = 0;
#if PLEXI_AHEAD
    it->busy = pthread_create(&it->thread, NULL, ahead_read_, it) == 0;
#endif
}

static int32_t landed(ahead_ *it, int32_t *count)
{
#if PLEXI_AHEAD
    if (it->busy) {
        pthread_join(it->thread, NULL);
    } else
#endif
    ahead_read_(it);
    it->busy = 0;
    if (it->good) {
        *count = it->found;
    }
    return it->good;
}

/* First a new file, that takes the name of the old one when it is complete. */
static int32_t save(const uint8_t *memory, int32_t count)
{
    if (name_size_ == 0) {          /* that is the arguments, and they are only read */
        return 0;
    }
    char fresh[sizeof name_ + 8];
    snprintf(fresh, sizeof fresh, "%s.new", name_);
    name_size_ = 0;
    FILE *file = fopen(fresh, "wb");
    int32_t good = file && fwrite(memory, 1, (size_t)count, file) == (size_t)count;
    good = file && fclose(file) == 0 && good;
    return good && rename(fresh, name_) == 0;
}
