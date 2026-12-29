
/* Memory that says `on gpu` may be worked on by the GPU. It gives the same bits as the cores, so nobody has to know which of
 * them did it. That makes choosing simple: try both, and let the fastest one do it. Look again now and then, because a game
 * changes. TINY_GPU=0 never uses the GPU, TINY_GPU=1 always does. Without a GPU (TINY_GPU_HERE) the cores do everything.
 *
 * A trip to the GPU and back takes about 0.1 milliseconds, however small the work is. */
#ifdef TINY_GPU_HERE
#include "gpu.h"
#ifndef TINY_GPU
#define TINY_GPU 2
#endif

enum { GPU_WORTH_IT_ = 60000 };                 /* nanoseconds on the cores. For less it is never worth the trip */

typedef struct {
    int64_t cores, gpu, turns, look_again;      /* how long it takes, in nanoseconds, and when to try the slower one */
    int tried;
    bool never;
} race_;

static const char gpu_code_[];

static bool gpu_goes_(race_ *race, const gpu_work_ *work)
{
    if (TINY_GPU == 0 || race->never || work->rows <= 0) {
        return false;
    }
    if (TINY_GPU == 1) {
        return gpu_ready_(gpu_code_, true);
    }
    /* Everybody looks at everybody: that can take seconds, and as long as it does nothing can be drawn. */
    if (race->cores < GPU_WORTH_IT_ || (int64_t)work->rows * work->looks > 2000000000 || !gpu_ready_(gpu_code_, false)) {
        return false;
    }
    race->turns++;
    if (race->tried < 4) {
        return true;
    }
    bool is_gpu = race->gpu < race->cores;
    if (race->turns < race->look_again) {
        return is_gpu;
    }
    int64_t slow = is_gpu ? race->cores : race->gpu, fast = is_gpu ? race->gpu : race->cores;
    race->look_again = race->turns + 60 + 50 * (slow / (fast + 1));     /* so looking again costs at most 2 percent */
    return !is_gpu;
}

/* Returns if the GPU did it. If not, nothing has changed and the cores have to. */
static bool gpu_did_(race_ *race, const gpu_work_ *work)
{
    if (!gpu_goes_(race, work)) {
        return false;
    }
    int64_t start = clock_();
    if (!gpu_run_(gpu_code_, work)) {
        race->never = true;             /* the cores will tell what is wrong */
        return false;
    }
    int64_t took = clock_() - start;
    race->gpu = race->tried++ < 4 ? took : (race->gpu * 3 + took) / 4;  /* the first ones are slow, everything is new */
    return true;
}

static void cores_did_(race_ *race, int64_t start)
{
    int64_t took = clock_() - start;
    race->cores = race->cores ? (race->cores * 3 + took) / 4 : took;
}
#endif
