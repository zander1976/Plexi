/* For programs where an `each` or a `together` can be split over many cores, made by selfhost/to_c.plexi. How that is done is in python/compiler/threads.c, the same for both compilers.
 * With -DPLEXI_ONE_CORE there are no threads at all, and nothing is needed but C. */
#define MAYBE __attribute__((unused))
#ifdef PLEXI_ONE_CORE
static inline void each_row_(void (*work)(int32_t, int32_t, const void *), const void *given, int32_t count, int32_t weight, int64_t *took)
{
    work(0, count, given);
}
static inline void each_row_later_(void (*work)(int32_t, int32_t, const void *), const void *given, size_t size, int32_t first, int32_t count,
                                   int32_t weight, int64_t *took, int way)
{
    work(0, count, given);              /* one core: right away is the same as all together */
}
static inline void each_rows_now_(void) { }
static inline void run_together_(void (*const *turns)(void), int count, int64_t *took)
{
    for (int i = 0; i < count; i++) {
        turns[i]();
    }
}
#else
#ifdef SMALL_IS_ZERO_
static void small_is_zero_(void) { small_is_zero(); }
#endif
#include "../python/compiler/threads.c"
#endif
