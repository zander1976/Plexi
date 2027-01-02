/* For programs with a big memory, made by selfhost/to_c.plexi. How that is asked for is in python/compiler/big.c, the same for both compilers. */
#include "../python/compiler/big.c"

/* Memory that the program takes texts from. A text knows where it begins in 32 bits, so all of this is in one piece, see place() in runtime.h */
#if defined(BIG_TEXTS_) && !defined(__wasm__)
static void *ask_text_(size_t size, const char *shown)
{
    static size_t used;
    const size_t most = (size_t)INT32_MAX + 1;
    if (!texts_) {
        texts_ = ask_(most, shown);
    }
    if (size > most - used) {
        fprintf(stderr, "there is no room for %s: all big memories that this program takes texts from can be 2 GB together\n", shown);
        exit(1);
    }
    uint8_t *at = texts_ + used;
    used += (size + BIG_PAGE_ - 1) / BIG_PAGE_ * BIG_PAGE_;
    return at;
}
#define BIG_TEXT_(name, shown, kind, ...) static kind *name; \
    static __attribute__((constructor)) void name##ask_(void) { if (!name) name = ask_text_(sizeof *name, shown); }
#else
#define BIG_TEXT_ BIG_
#endif
