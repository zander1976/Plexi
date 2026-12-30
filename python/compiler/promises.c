
/* What a function expects and promises is checked while the program runs. PLEXI_CHECKS=0 leaves that out. */
#ifndef PLEXI_CHECKS
#define PLEXI_CHECKS 1
#endif

typedef struct { char text[600]; int length; } told_;       /* the values that matter, in words */

MAYBE static void tell_(told_ *told, const char *name, const char *value)
{
    int left = (int)sizeof told->text - told->length;
    int more = snprintf(told->text + told->length, (size_t)left, "%s%s is %s", told->length ? ", " : "", name, value);
    told->length += more < left ? more : left - 1;
}

/* As short as possible, but never so short that it is another number. */
static const char *float_words_(char *words, size_t room, float x)
{
    snprintf(words, room, "%g", x);
    if (strtof(words, NULL) != x) {
        snprintf(words, room, "%.9g", x);
    }
    return words;
}

MAYBE static void tell_float_(told_ *told, const char *name, float x)
{
    char words[40];
    tell_(told, name, float_words_(words, sizeof words, x));
}

MAYBE static void tell_int_(told_ *told, const char *name, int32_t x)
{
    char words[40];
    snprintf(words, sizeof words, "%d", x);
    tell_(told, name, words);
}

MAYBE static void tell_bool_(told_ *told, const char *name, bool x)
{
    tell_(told, name, x ? "true" : "false");
}

MAYBE static void tell_vec3_(told_ *told, const char *name, vec3 v)
{
    char x[40], y[40], z[40], words[140];
    snprintf(words, sizeof words, "vec3(%s, %s, %s)", float_words_(x, sizeof x, v.x), float_words_(y, sizeof y, v.y),
             float_words_(z, sizeof z, v.z));
    tell_(told, name, words);
}

#ifdef PLEXI_TRY         /* prove.py looks for broken promises, and then the program must not stop */
#include <setjmp.h>
static jmp_buf try_again_;
static char try_words_[1000];
#endif

MAYBE static _Noreturn void broken_(const char *where, const char *words, const told_ *told)
{
#ifdef PLEXI_TRY
    snprintf(try_words_, sizeof try_words_, "%s: %s%s%s", where, words, told->length ? ", but " : "", told->text);
    longjmp(try_again_, 1);
#endif
    fprintf(stderr, "%s: %s%s%s\n", where, words, told->length ? ", but " : "", told->text);
    exit(1);
}
