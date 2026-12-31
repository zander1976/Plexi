
/* Shares work between cores. The answer is the same with or without threads, so use them only when
 * that is faster: waking a thread takes longer than a small piece of work.
 * PLEXI_THREADS=0 never uses them, PLEXI_THREADS=1 always does. PLEXI_CORES=4 uses at most 4 cores.
 *
 * A job is a number of rows that can be done in any order. Whoever has a job puts it on the list,
 * works on it like everyone else, and waits for the last helper to be done. So a job can have jobs
 * of its own: a file that runs together with others can still share its own rows. */
#include <pthread.h>
#include <stdatomic.h>
#include <time.h>
#include <unistd.h>

enum { MOST_HELPERS_ = 15, WORTH_IT_ = 50000, SMALL_ = 256 };  /* nanoseconds of work to share, and rows */
enum { EACH_COSTS_ = 3000 };         /* nanoseconds that everyone waits for one more helper */

typedef struct job_ {
    void (*work)(int32_t from, int32_t to, const void *given);
    const void *given;
    int32_t count, size;            /* rows, and how many to take at once */
    atomic_int next;
    atomic_llong took;              /* by everyone added up */
    atomic_int helpers;             /* working on it now. Only changes under the lock */
    int joined, most;               /* how many ever helped, and how many may. Guarded by the lock */
    struct job_ *after;
} job_;

static struct {
    pthread_mutex_t lock;
    pthread_cond_t wake, done;
    job_ *jobs;
    int helpers, working;           /* all there are, and those that have something to do */
    pthread_t threads[MOST_HELPERS_];
    bool stop;
    atomic_int round;               /* goes up with every new job */
} pool_ = {.lock = PTHREAD_MUTEX_INITIALIZER, .wake = PTHREAD_COND_INITIALIZER, .done = PTHREAD_COND_INITIALIZER};

static _Thread_local bool alone_;       /* this turn is small compared to all others together, so do not split it */
static _Thread_local int64_t helped_;   /* work that others did for this turn, minus the time spent waiting for it */

static int64_t clock_(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return now.tv_sec * 1000000000LL + now.tv_nsec;
}

static void work_on_(job_ *job)
{
    int64_t start = clock_();
    for (;;) {
        int32_t from = atomic_fetch_add(&job->next, job->size);
        if (from >= job->count) {
            break;
        }
        job->work(from, job->count - from < job->size ? job->count : from + job->size, job->given);
    }
    atomic_fetch_add(&job->took, clock_() - start);
}

static void *helper_(void *unused)
{
    (void)unused;
#ifdef SMALL_IS_ZERO_
    small_is_zero_();
#endif
    pthread_mutex_lock(&pool_.lock);
    while (!pool_.stop) {
        job_ *job = pool_.jobs;
        while (job && (job->joined >= job->most || atomic_load(&job->next) >= job->count)) {
            job = job->after;
        }
        if (job) {
            atomic_fetch_add(&job->helpers, 1);
            job->joined++;
            pool_.working++;
            pthread_mutex_unlock(&pool_.lock);
            work_on_(job);
            pthread_mutex_lock(&pool_.lock);
            pool_.working--;
            if (atomic_fetch_sub(&job->helpers, 1) == 1) {
                pthread_cond_broadcast(&pool_.done);
            }
            continue;
        }
        /* Sleep right away. Looking around for a while first made games slower, and took twice the power. */
        int round = atomic_load(&pool_.round);
        while (atomic_load(&pool_.round) == round) {
            pthread_cond_wait(&pool_.wake, &pool_.lock);
        }
    }
    pthread_mutex_unlock(&pool_.lock);
    return NULL;
}

static int cores_(void)
{
    static atomic_int known;
    int cores = atomic_load(&known);
    if (cores == 0) {
        long found = sysconf(_SC_NPROCESSORS_ONLN);
        cores = found < 1 ? 1 : found > MOST_HELPERS_ + 1 ? MOST_HELPERS_ + 1 : (int)found;
#ifdef PLEXI_CORES                       /* never more than this, because others need some too */
        cores = cores > PLEXI_CORES ? PLEXI_CORES : cores;
#endif
        atomic_store(&known, cores);
    }
    return cores;
}

/* expected is how long it takes one core. Returns how long everyone worked on it together. */
static int64_t share_(job_ *job, int64_t expected)
{
    int64_t start = clock_();
    int wanted = 1;     /* with n cores it takes expected / n + n * EACH_COSTS_, so more is not always better */
    while (wanted < cores_() - 1 && (int64_t)(wanted + 1) * (wanted + 1) * EACH_COSTS_ < expected) {
        wanted++;
    }
    int32_t pieces = (job->count - 1) / job->size;      /* one is for us */
    wanted = pieces < wanted ? pieces : wanted;
    pthread_mutex_lock(&pool_.lock);
    int idle = cores_() - 1 - pool_.working;            /* when everyone is busy, asking only costs time */
    wanted = idle < wanted ? idle : wanted;
    if (wanted <= 0) {
        pthread_mutex_unlock(&pool_.lock);
        work_on_(job);
        return atomic_load(&job->took);
    }
    job->most = wanted;
    while (pool_.helpers < wanted) {
        if (pthread_create(&pool_.threads[pool_.helpers], NULL, helper_, NULL) != 0) {
            break;
        }
        pool_.helpers++;
    }
    job->after = pool_.jobs;
    pool_.jobs = job;
    atomic_fetch_add(&pool_.round, 1);
    pthread_cond_broadcast(&pool_.wake);
    pthread_mutex_unlock(&pool_.lock);
    work_on_(job);
    pthread_mutex_lock(&pool_.lock);
    job_ **link = &pool_.jobs;
    while (*link != job) {
        link = &(*link)->after;
    }
    *link = job->after;
    pthread_mutex_unlock(&pool_.lock);      /* nobody can join any more. They are almost done, so do not sleep yet */
    for (int64_t until = clock_() + WORTH_IT_; atomic_load(&job->helpers) > 0 && clock_() < until;) {
    }
    pthread_mutex_lock(&pool_.lock);        /* always, because the last helper may still hold it */
    while (atomic_load(&job->helpers) > 0) {
        pthread_cond_wait(&pool_.done, &pool_.lock);
    }
    pthread_mutex_unlock(&pool_.lock);
    helped_ += atomic_load(&job->took) - (clock_() - start);
    return atomic_load(&job->took);
}

/* Does something for every row. weight is how many items one row stands for.
 * took remembers how much work it was the last time, and starts at 0. */
MAYBE static __attribute__((noinline)) void each_row_(void (*work)(int32_t, int32_t, const void *), const void *given, int32_t count,
                            int32_t weight, int64_t *took)
{
#ifdef PLEXI_THREADS
    bool threads = PLEXI_THREADS && count > 1;
    int32_t size = 1 + count / 64;
    (void)weight;
#else
    if (count * weight < SMALL_) {           /* not even worth looking at the clock */
        if (count > 0) {
            work(0, count, given);
        }
        return;
    }
    bool threads = *took > WORTH_IT_ && !alone_;
    int32_t least = weight < 64 ? 64 / weight : 1;              /* so two cores rarely write side by side */
    int32_t size = (count / (cores_() * 4) + least) / least * least;
#endif
    if (threads) {
        job_ job = {.work = work, .given = given, .count = count, .size = size};
        *took = share_(&job, *took);
        return;
    }
    int64_t start = clock_();
#ifndef PLEXI_THREADS
    if (*took == 0 && !alone_) {            /* the first time nobody knows. So begin alone with a few rows, then twice as many, and ask for help as soon as it is a lot */
        int32_t done = 0, now = least;
        while (done < count) {
            int32_t end = count - done < now ? count : done + now;
            work(done, end, given);
            done = end;
            now = now < size ? now * 2 : now;
            int64_t alone = clock_() - start;
            if (alone > WORTH_IT_ && done < count) {
                job_ job = {.work = work, .given = given, .count = count, .size = size, .next = done};
                *took = alone + share_(&job, (int64_t)((double)alone / done * (count - done)));
                return;
            }
        }
        *took = clock_() - start;
        return;
    }
#endif
    if (count > 0) {
        work(0, count, given);
    }
    *took = clock_() - start;
}

/* Eaches right behind each other that the compiler joined (PLAN 21o). Each one is written down here, and nothing runs before each_rows_now_.
 * Then all go as one job, so the cores wait once and not once for every each. They come in groups:
 *   JOIN_SIDE_ it begins a group. It does not touch what one before it writes, and does not write what they touch. So its rows go behind
 *              the rows of the group before, and a core that is done with the last rows of one takes rows of the next one.
 *   JOIN_ROWS_ it is in the group of the one before. It reads what one of them writes, but only in its own row, and they have the same rows.
 *              So a piece of rows goes through all of the group in turn. If the rows are not the same after all, all go one after the other.
 * Either way every row does the same as before, and in the same order, so the answer is the same to the last bit. */
enum { JOIN_SIDE_ = 1, JOIN_ROWS_ = 2, MOST_LATER_ = 16, LATER_GIVEN_ = 1024 };
typedef struct {
    void (*work)(int32_t, int32_t, const void *);
    int32_t first, count, weight;
    int64_t *took;
    int way;
    bool has_given;
    _Alignas(16) unsigned char given[LATER_GIVEN_];
} later_;
typedef struct { later_ *all; int many; } laters_;
static _Thread_local later_ later_list_[MOST_LATER_];
static _Thread_local int later_many_;

MAYBE static void later_rows_(int32_t from, int32_t to, const void *given)
{
    const laters_ *all = given;
    for (int i = 0, at = 0; i < all->many && at < to;) {
        int32_t count = all->all[i].count, begin = from > at ? from - at : 0, end = to - at < count ? to - at : count;
        do {
            if (begin < end) {
                all->all[i].work(begin, end, all->all[i].has_given ? all->all[i].given : NULL);
            }
            i++;
        } while (i < all->many && all->all[i].way == JOIN_ROWS_);
        at += count;
    }
}

MAYBE static void each_rows_now_(void)
{
    int many = later_many_;
    if (many == 0) {
        return;
    }
    later_ *all = later_list_;
    later_many_ = 0;
    all[0].way = JOIN_SIDE_;
    bool same = true;
    int64_t took = 0, work = 0, total = 0, weight = INT32_MAX, group = 0;
    for (int i = 0, begins = 0; i < many; i++) {
        if (all[i].way != JOIN_ROWS_) {
            begins = i;
            total += all[i].count;
            weight = i > 0 && group < weight ? group : weight;
            group = 0;
        }
        same = same && all[i].first == all[begins].first && all[i].count == all[begins].count;
        took += *all[i].took;
        work += (int64_t)all[i].count * all[i].weight;
        group += all[i].weight;
    }
    weight = group < weight ? group : weight;
    if (many == 1 || !same || total > INT32_MAX) {
        for (int i = 0; i < many; i++) {
            each_row_(all[i].work, all[i].has_given ? all[i].given : NULL, all[i].count, all[i].weight, all[i].took);
        }
        return;
    }
    laters_ given = {all, many};
    each_row_(later_rows_, &given, (int32_t)total, (int32_t)weight, &took);
    for (int i = 0; i < many; i++) {           /* how long it took last time is only known for all together: share it out by the work */
        int64_t mine = work > 0 ? (int64_t)((double)took * all[i].count * all[i].weight / work) : 0;
        *all[i].took = took > 0 && mine < 1 ? 1 : mine;
    }
}

MAYBE static void each_row_later_(void (*work)(int32_t, int32_t, const void *), const void *given, size_t size, int32_t first, int32_t count,
                                  int32_t weight, int64_t *took, int way)
{
#if defined(PLEXI_JOIN) && !PLEXI_JOIN                 /* -DPLEXI_JOIN=0: every each waits for itself, as before, to compare */
    (void)size, (void)first, (void)way;
    each_row_(work, given, count, weight, took);
#else
    if (later_many_ == MOST_LATER_ || size > LATER_GIVEN_) {
        each_rows_now_();
    }
    if (size > LATER_GIVEN_) {
        each_row_(work, given, count, weight, took);
        return;
    }
    later_ *one = &later_list_[later_many_++];
    *one = (later_){.work = work, .first = first, .count = count, .weight = weight, .took = took, .way = way, .has_given = given != NULL};
    if (given) {
        memcpy(one->given, given, size);
    }
#endif
}

/* each x at i where i >= from and i < end: only those rows are visited. */
typedef struct { int32_t first, count; } rows_;
MAYBE static rows_ rows_between_(int64_t first, int64_t end, int32_t count)
{
    first = first < 0 ? 0 : first;
    end = end > count ? count : end;
    return first < end ? (rows_){(int32_t)first, (int32_t)(end - first)} : (rows_){0, 0};
}
MAYBE static int64_t larger_(int64_t a, int64_t b) { return a > b ? a : b; }
MAYBE static int64_t smaller_(int64_t a, int64_t b) { return a < b ? a : b; }

/* Before this program is replaced by a newer version of itself. */
MAYBE static void stop_threads_(void)
{
    pthread_mutex_lock(&pool_.lock);
    pool_.stop = true;
    atomic_fetch_add(&pool_.round, 1);
    pthread_cond_broadcast(&pool_.wake);
    pthread_mutex_unlock(&pool_.lock);
    for (int i = 0; i < pool_.helpers; i++) {
        pthread_join(pool_.threads[i], NULL);
    }
    pool_.helpers = 0;
    pool_.stop = false;
}

typedef struct {
    void (*const *turns)(void);
    int64_t *took, large;           /* a turn that takes longer than this can be split */
} turns_;

MAYBE static void take_turns_(int32_t from, int32_t to, const void *given)
{
    const turns_ *all = given;
    for (int32_t at = from; at < to; at++) {
        int64_t start = clock_();
        alone_ = all->took[at] < all->large;
        helped_ = 0;
        all->turns[at]();
        all->took[at] = clock_() - start + helped_;
        alone_ = false;
    }
}

/* took holds how long each turn took last time, and starts at 0. */
MAYBE static void run_together_(void (*const *turns)(void), int count, int64_t *took)
{
    int64_t total = 0, longest = 0;
    for (int i = 0; i < count; i++) {
        total += took[i];
        longest = took[i] > longest ? took[i] : longest;
    }
#ifdef PLEXI_THREADS
    bool threads = PLEXI_THREADS;
    (void)total;
#else
    bool threads = total - longest > WORTH_IT_;
#endif
    turns_ all = {turns, took, threads ? total * 5 / 2 / cores_() : 0};     /* two and a half fair shares */
    if (threads) {
        job_ job = {.work = take_turns_, .given = &all, .count = count, .size = 1};
        share_(&job, INT64_MAX);
    } else {
        take_turns_(0, count, &all);
    }
}
