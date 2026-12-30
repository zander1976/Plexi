
/* Memory that says `on gpu` may be worked on by the GPU. It gives the same bits as the cores, so nobody has to know which of
 * them did it. That makes choosing simple: try both, and let the fastest one do it. Look again now and then, because a game
 * changes. PLEXI_GPU=0 never uses the GPU, PLEXI_GPU=1 always does. Without a GPU (PLEXI_GPU_HERE) the cores do everything.
 *
 * A trip to the GPU and back takes about 0.1 milliseconds, however small the work is. */
#ifdef PLEXI_GPU_HERE
#include "gpu.h"
#ifndef PLEXI_GPU
#define PLEXI_GPU 2
#endif

enum { GPU_WORTH_IT_ = 60000 };                 /* nanoseconds on the cores. For less it is never worth the trip */

enum { WARMING_UP_ = 3, TRIES_ = 4 };           /* the first turns are slow for both: threads still sleep, kernels are new */

enum { ENOUGH_ = 10000000 };                    /* nanoseconds of trying, for each of the two */

typedef struct {
    int64_t cores, gpu;                         /* how long it takes, in nanoseconds */
    int64_t turns, look_again;
    int cores_turns, gpu_turns, tries;          /* tries: how often the slower one still gets a chance now */
    bool never, gpu_is_best;
} race_;

/* One slow turn says little, because something else can be busy. So the best of a few tries counts, and later a slow average. */
static int64_t time_of_(int64_t before, int64_t took, int turn, bool is_try)
{
    return turn <= 1 ? took : turn <= WARMING_UP_ + TRIES_ || is_try ? (took < before ? took : before) : (before * 7 + took) / 8;
}

/* Is that enough to know how long it takes? For something short 7 turns. A few turns of something long say as much, and nobody wants to wait for more of them. */
static bool is_known_(int turns, int64_t best)
{
    return turns >= WARMING_UP_ + TRIES_ || (turns >= 2 && turns * best > ENOUGH_);
}

/* size is how many times anything looks at anything */
static bool gpu_goes_(race_ *race, int64_t size)
{
    if (PLEXI_GPU == 0 || race->never || size <= 0) {
        return false;
    }
    if (PLEXI_GPU == 1) {
        return gpu_ready_(gpu_code_, true);
    }
    /* Everybody looks at everybody: that can take seconds, and as long as it does nothing can be drawn. */
    if (race->cores < GPU_WORTH_IT_ || size > 2000000000 || !gpu_ready_(gpu_code_, false)) {
        return false;
    }
    race->turns++;
    if (!is_known_(race->cores_turns, race->cores)) {
        return false;
    }
    if (!is_known_(race->gpu_turns, race->gpu)) {
        return true;
    }
    if (race->tries > 0) {
        race->tries--;
        return !race->gpu_is_best;
    }
    race->gpu_is_best = race->gpu < race->cores;
    if (race->look_again == 0 || race->turns >= race->look_again) {
        bool is_new = race->look_again == 0;
        int64_t slow = race->gpu_is_best ? race->cores : race->gpu, fast = race->gpu_is_best ? race->gpu : race->cores;
        race->look_again = race->turns + 100 + 50 * TRIES_ * (slow / (fast + 1));   /* so looking again costs about 2 percent */
        if (is_new) {
            return race->gpu_is_best;           /* both are known since a moment ago */
        }
        *(race->gpu_is_best ? &race->cores : &race->gpu) = INT64_MAX;
        race->tries = TRIES_ - 1;
        return !race->gpu_is_best;
    }
    return race->gpu_is_best;
}

/* Returns how many of the changes are done. INT32_MAX is all of them. Whatever comes after that has not happened, and the cores have to do it. */
static int32_t gpu_came_back_(race_ *race, int64_t start)
{
    int32_t done = gpu_end_();
    if (done != INT32_MAX) {
        race->never = true;             /* the cores will tell what is wrong */
        return done;
    }
    int64_t took = clock_() - start;
    race->gpu = time_of_(race->gpu, took, ++race->gpu_turns, race->gpu == INT64_MAX || (race->tries > 0 && !race->gpu_is_best));
    return done;
}

static void cores_did_(race_ *race, int64_t start, bool gpu_tried)
{
    if (!gpu_tried) {
        race->cores = time_of_(race->cores, clock_() - start, ++race->cores_turns, race->cores == INT64_MAX || (race->tries > 0 && race->gpu_is_best));
    }
}

/* A journey is everything that can happen on the GPU without anybody looking in between: many changes, also through `count`, `when` and other functions.
 * The program goes through it once and only says what has to be done. If the cores have to do it, or have to finish it because something went wrong, it goes
 * through it again and does what is not done yet. Whoever is called on the way comes along. */
enum { AT_HOME_, BY_GPU_, BY_CORES_ };
static _Thread_local struct { int way; int32_t at, did; int64_t from; bool gpu_goes; } journey_;

MAYBE static int first_way_(race_ *race, int64_t size, bool *is_mine)
{
    *is_mine = journey_.way == AT_HOME_;
    if (*is_mine) {
        journey_.at = journey_.did = 0;
        journey_.from = clock_();
        journey_.gpu_goes = gpu_goes_(race, size);
        journey_.way = journey_.gpu_goes ? BY_GPU_ : BY_CORES_;
        if (journey_.gpu_goes) {
            gpu_begin_();
        }
    }
    return journey_.way;
}

MAYBE static int next_way_(race_ *race, bool is_mine)
{
    if (!is_mine) {
        return AT_HOME_;
    }
    if (journey_.way == BY_GPU_) {
        journey_.did = gpu_came_back_(race, journey_.from);
        return journey_.way = journey_.did == INT32_MAX ? AT_HOME_ : BY_CORES_;
    }
    cores_did_(race, journey_.from, journey_.gpu_goes);
    return journey_.way = AT_HOME_;
}

/* Is this change still to do? */
MAYBE static bool my_turn_(void) { return journey_.at++ >= journey_.did; }
#else
MAYBE static bool my_turn_(void) { return true; }
#endif
