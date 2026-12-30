/* For programs with memory `on gpu`, made by selfhost/to_c.plexi. With -DPLEXI_GPU_HERE they can go to the card: then the work itself is in program_spirv.h, that
 * selfhost/to_spirv.plexi wrote, and host/gpu_vulkan.c brings it there. When that is worth it, is in python/compiler/gpu.c, the same for both compilers. */
#ifdef PLEXI_GPU_HERE
#include <stdatomic.h>
#include <time.h>
static const uint32_t gpu_words_[] = {
#include "program_spirv.h"
};
#define gpu_code_ ((const char *)gpu_words_)

static int64_t clock_(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return now.tv_sec * 1000000000LL + now.tv_nsec;
}
#include "../python/compiler/gpu.c"
#endif
