/* Big memories. The C of both compilers asks the system for them when the program starts, and does not put them in the one block of C.
 * That block ends at 2 or 4 GB, and nobody can make it longer. What the system gives is only an address: a page of it is there when somebody touches it.
 * A memory never moves, so a pointer into it stays good.
 *
 *     BIG_(orcs_big_, "orcs", struct { orc items[9000000]; }, {0})
 *
 * makes orcs_big_, and (*orcs_big_) is what the static struct would be. The last one is what it begins with if it is static after all: in WebAssembly,
 * where memory is one row that begins at 0. Anywhere else a program that wants other numbers than 0 puts them there itself.
 *
 * Without mmap (Windows) it is calloc. That was never tried. */
#ifdef __wasm__
#define BIG_(name, shown, kind, ...) static kind name[1] = {__VA_ARGS__};
#define BIG_BEGINS_(kind, name, first, big) static kind *name = first;
#else
#if defined(__unix__) || defined(__APPLE__)
#include <sys/mman.h>
#define BIG_MMAP_ 1
#else
#define BIG_MMAP_ 0
#endif
enum { BIG_PAGE_ = 16384 };                     /* a graphics card sees whole pages, and this is the biggest page of a Mac */

/* In the page before each of them, so that they can be given back when a new version of the program takes over */
typedef struct big_ { struct big_ *before; void *start; size_t size; } big_;
static big_ *bigs_;

static void *ask_(size_t size, const char *shown)
{
    size_t all = size + 2 * BIG_PAGE_;
#if BIG_MMAP_
    int how = MAP_PRIVATE | MAP_ANON;
#ifdef MAP_NORESERVE
    how |= MAP_NORESERVE;                       /* Linux: this is the most it can be, not what it will be */
#endif
    void *start = mmap(NULL, all, PROT_READ | PROT_WRITE, how, -1, 0);
    bool good = start != MAP_FAILED;
#else
    void *start = calloc(all, 1);
    bool good = start != NULL;
#endif
    if (!good) {
        fprintf(stderr, "there is no room for %s: it wants %.2f GB, and the system does not give that\n", shown, (double)size / 1073741824);
        exit(1);
    }
    uintptr_t at = ((uintptr_t)start + sizeof(big_) + BIG_PAGE_ - 1) / BIG_PAGE_ * BIG_PAGE_;
    big_ *note = (big_ *)at - 1;
    *note = (big_){bigs_, start, all};
    bigs_ = note;
    return (void *)at;
}

/* Only when nobody will look at any of them again */
__attribute__((unused)) static void give_back_(void)
{
    while (bigs_) {
        big_ note = *bigs_;
        bigs_ = note.before;
#if BIG_MMAP_
        munmap(note.start, note.size);
#else
        free(note.start);
#endif
    }
}

/* What begins with a place in a big memory asks for that memory itself. clang may do a constructor while it compiles, and then the ones before it did not happen yet */
#define BIG_(name, shown, kind, ...) static kind *name; \
    static __attribute__((constructor)) void name##ask_(void) { if (!name) name = ask_(sizeof *name, shown); }
#define BIG_BEGINS_(kind, name, first, big) static kind *name; \
    static __attribute__((constructor)) void name##begins_(void) { big##ask_(); name = first; }
#endif
