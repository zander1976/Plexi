
/* Finds which items of a group touch. Each item is a box: a middle, and how far it is from there to
 * the edges. The answer is exactly the same as comparing all items with each other, one by one in order.
 * TINY_SEARCH=0 does compare all, to test that.
 *
 * The world is cut in cells as big as the biggest item, so whatever touches an item is in its own cell
 * or one next to it. Very few cells are needed: far apart places share the same cells, like a
 * wallpaper that repeats. That only means looking at some items that turn out to be far away.
 * A few items much bigger than the rest, like walls, are kept apart and compared with everything. */
#ifndef TINY_SEARCH
#define TINY_SEARCH 1
#endif

enum { FLAT_, SOLID_, MIXED_ };     /* kinds of worlds */
enum { STRETCH_ = 128 };            /* how many items look around in one go */

typedef float four_ __attribute__((vector_size(16)));           /* compared in one go */
typedef int32_t four_rows_ __attribute__((vector_size(16)));
typedef struct { int32_t *rows, count, room; } found_;

typedef struct {
    bool fresh;                     /* nothing moved since the last search */
    bool sized;                     /* nothing changed size, and nothing new */
    int32_t count, room;
    const char *middles, *halves;   /* where the first one is, and how far to the next */
    size_t middle_step, half_step;
    float biggest;                  /* of those that go in cells */
    double cells_per_unit;
    int32_t shift[3], size[3];      /* how many cells before they repeat: 1 << shift */
    int32_t cells;
    float low[3], high[3];          /* where everything is, except the biggest */
    /* Most worlds are simple, and then there is less to compare. Flat: z is the same for all, and all have
     * some width and height. Solid: all have some size along every axis. */
    bool is_flat, is_solid;
    int32_t *cell_of, *start;       /* by row, by cell. The big ones are in the cell after the last */
    float *spots[6];                /* a copy of all of them, in the order of the cells: x y z, and half x y z */
    int32_t *rows;                  /* which ones those are */
    found_ *found;                  /* by stretch */
    int32_t *stretch, *first, *amount;      /* by row, where its answer is */
    void *scratch;                  /* room for new values, while the old ones are still needed */
    int64_t place_took, look_took;
} near_;

static void no_memory_(void)
{
    fprintf(stderr, "not enough memory to find what touches\n");
    exit(1);
}

static void *room_(size_t count, size_t each)
{
    void *made = calloc(count, each);
    if (!made) {
        no_memory_();
    }
    return made;
}

static inline vec3 middle_(const near_ *near, int32_t row)
{
    return *(const vec3 *)(near->middles + near->middle_step * (size_t)row);
}

static inline vec3 half_(const near_ *near, int32_t row)
{
    return *(const vec3 *)(near->halves + near->half_step * (size_t)row);
}

static inline float largest_(vec3 v)
{
    float most = v.x > v.y ? v.x : v.y;
    return v.z > most ? v.z : most;
}

static inline int32_t cell_along_(const near_ *near, float at)
{
    double cell = at * near->cells_per_unit;
    if (!(cell > -1e9)) {           /* also when it is not a number, and then it touches nothing */
        return -1000000000;
    }
    if (cell > 1e9) {
        return 1000000000;
    }
    int32_t whole = (int32_t)cell;
    return whole - (cell < whole);
}

static inline void widen_(float *low, float *high, vec3 at)
{
    const float along[3] = {at.x, at.y, at.z};
    for (int axis = 0; axis < 3; axis++) {
        low[axis] = along[axis] < low[axis] ? along[axis] : low[axis];
        high[axis] = along[axis] > high[axis] ? along[axis] : high[axis];
    }
}

/* Sizes are put in classes that double. Take the biggest classes out, as long as that is only a few items. */
static void choose_biggest_(near_ *near)
{
    int32_t classes[256] = {0};
    float most[256] = {0};
    for (int32_t row = 0; row < near->count; row++) {
        float size = largest_(half_(near, row));
        size = size > 0 ? size : 0;
        uint32_t bits;
        memcpy(&bits, &size, sizeof bits);
        int which = bits >> 23 & 255;
        classes[which]++;
        most[which] = size > most[which] ? size : most[which];
    }
    int32_t few = 8 + near->count / 1000, out = 0;
    int which = 255;
    while (which > 0 && out + classes[which] <= few) {
        out += classes[which--];
    }
    near->biggest = which == 255 ? 3e38f : most[which];
    near->cells_per_unit = near->biggest > 0 ? 1 / (near->biggest * 2.02) : 1;
    for (int32_t row = 0; row < near->count; row++) {
        if (largest_(half_(near, row)) <= near->biggest) {
            widen_(near->low, near->high, middle_(near, row));
        }
    }
}

/* How many cells there are only matters for speed. So this uses what the world looked like last time. */
static void choose_cells_(near_ *near)
{
    for (int axis = 0; axis < 3; axis++) {
        int64_t wide = (int64_t)cell_along_(near, near->high[axis]) - cell_along_(near, near->low[axis]) + 1;
        near->shift[axis] = 0;
        while (1 << near->shift[axis] < wide && 1 << near->shift[axis] < near->room) {
            near->shift[axis]++;
        }
        near->low[axis] = 3e38f;        /* for the next time */
        near->high[axis] = -3e38f;
    }
    while (1LL << (near->shift[0] + near->shift[1] + near->shift[2]) > 4LL * near->room + 8) {
        int longest = near->shift[0] >= near->shift[1] ? 0 : 1;
        near->shift[near->shift[2] > near->shift[longest] ? 2 : longest]--;
    }
    near->cells = 1 << (near->shift[0] + near->shift[1] + near->shift[2]);
    for (int axis = 0; axis < 3; axis++) {
        near->size[axis] = 1 << near->shift[axis];
    }
}

/* Finds the cell of every item. On the way it looks at what kind of world this is. */
static void place_(int32_t from, int32_t to, const void *given)
{
    near_ *all = (near_ *)given;
    const near_ mine = *all, *near = &mine;
    float low[3] = {3e38f, 3e38f, 3e38f}, high[3] = {-3e38f, -3e38f, -3e38f}, level = middle_(near, 0).z;
    bool is_flat = true, is_solid = true;
    for (int32_t row = from; row < to; row++) {
        vec3 at = middle_(near, row), half = half_(near, row);
        int has_area = (half.x > 0) & (half.y > 0);
        is_flat &= has_area & (half.z == 0) & (at.z == level);
        is_solid &= has_area & (half.z > 0);
        if (largest_(half) > near->biggest) {
            near->cell_of[row] = near->cells;
            continue;
        }
        widen_(low, high, at);
        int32_t x = cell_along_(near, at.x) & (near->size[0] - 1), y = cell_along_(near, at.y) & (near->size[1] - 1),
                z = cell_along_(near, at.z) & (near->size[2] - 1);
        near->cell_of[row] = (z << near->shift[1] | y) << near->shift[0] | x;
    }
    pthread_mutex_lock(&pool_.lock);
    all->is_flat &= is_flat;
    all->is_solid &= is_solid;
    for (int axis = 0; axis < 3; axis++) {
        all->low[axis] = low[axis] < all->low[axis] ? low[axis] : all->low[axis];
        all->high[axis] = high[axis] > all->high[axis] ? high[axis] : all->high[axis];
    }
    pthread_mutex_unlock(&pool_.lock);
}

static inline four_ load_four_(const float *from)
{
    four_ v;
    memcpy(&v, from, sizeof v);
    return v;
}

static inline four_ all_four_(float x)
{
    return (four_){x, x, x, x};
}

/* Do these four touch me along one axis? Things without any size along it touch if they are in exactly the
 * same place. So with flat things, everything with z = 0 can touch, and other values of z are other layers. */
static inline four_rows_ along_(const near_ *near, int world, int axis, int32_t me, int32_t at)
{
    four_ gap = all_four_(near->spots[axis][me]) - load_four_(&near->spots[axis][at]);
    four_ size = all_four_(near->spots[axis + 3][me]) + load_four_(&near->spots[axis + 3][at]);
    gap = (four_)((four_rows_)gap & 0x7fffffff);        /* without its sign */
    return world == MIXED_ ? (gap < size) | ((gap == 0) & (size == 0)) : gap < size;
}

/* Compares me with all from here to there. No jumps for yes or no, because guessing wrong is slow. */
static inline void look_at_(const near_ *near, int world, int32_t me, int32_t from, int32_t to, found_ *found)
{
    if (found->room - found->count < to - from + 4) {
        found->room = found->room * 2 + (to - from) + STRETCH_ * 8;
        found->rows = realloc(found->rows, (size_t)found->room * sizeof *found->rows);
        if (!found->rows) {
            no_memory_();
        }
    }
    int32_t *rows = found->rows, count = found->count;
    for (int32_t at = from; at < to; at += 4) {
        four_rows_ which = {at, at + 1, at + 2, at + 3};
        four_rows_ yes = along_(near, world, 0, me, at) & along_(near, world, 1, me, at) & (which < to) & (which != me);
        if (world != FLAT_) {
            yes &= along_(near, world, 2, me, at);
        }
        if (to - from > STRETCH_) {                     /* a wall looks at everything, and mostly at nothing */
            int64_t any[2];
            memcpy(any, &yes, sizeof any);
            if (!(any[0] | any[1])) {
                continue;
            }
        }
        for (int i = 0; i < 4; i++) {
            rows[count] = near->rows[at + i];
            count -= yes[i];                            /* yes is -1 */
        }
    }
    found->count = count;
}

static inline __attribute__((always_inline)) void look_around_(int32_t first, int32_t last, near_ mine_only, int world)
{
    const near_ *near = &mine_only;     /* a copy, so it is clear that nobody else changes it */
    for (int32_t stretch = first; stretch < last; stretch++) {
        found_ mine = near->found[stretch], *found = &mine;     /* other cores write right next to it */
        found->count = 0;
        int32_t end = (stretch + 1) * STRETCH_ < near->count ? (stretch + 1) * STRETCH_ : near->count;
        for (int32_t at = stretch * STRETCH_; at < end; at++) {
            int32_t row = near->rows[at], begin = found->count, cell = near->cell_of[row];
            if (!TINY_SEARCH || cell == near->cells) {
                look_at_(near, world, at, 0, near->count, found);
            } else {
                const int32_t *size = near->size;
                int32_t x = cell & (size[0] - 1), y = cell >> near->shift[0] & (size[1] - 1),
                        z = cell >> (near->shift[0] + near->shift[1]);
                for (int32_t up = 0; up < 3 && up < size[2]; up++) {
                    for (int32_t down = 0; down < 3 && down < size[1]; down++) {
                        int32_t line = (((z + up - 1) & (size[2] - 1)) << near->shift[1] |
                                        ((y + down - 1) & (size[1] - 1))) << near->shift[0];
                        if (x > 0 && x < size[0] - 1) {
                            look_at_(near, world, at, near->start[line + x - 1], near->start[line + x + 2], found);
                            continue;
                        }
                        for (int32_t along = 0; along < 3 && along < size[0]; along++) {
                            int32_t there = line + ((x + along - 1) & (size[0] - 1));
                            look_at_(near, world, at, near->start[there], near->start[there + 1], found);
                        }
                    }
                }
                look_at_(near, world, at, near->start[near->cells], near->count, found);
            }
            /* In the order of the group. Adding floats in another order gives another answer. */
            int32_t *rows = found->rows + begin, amount = found->count - begin;
            for (int32_t i = 1; i < amount; i++) {
                int32_t one = rows[i], to = i;
                for (; to > 0 && rows[to - 1] > one; to--) {
                    rows[to] = rows[to - 1];
                }
                rows[to] = one;
            }
            near->stretch[row] = stretch;
            near->first[row] = begin;
            near->amount[row] = amount;
        }
        near->found[stretch] = mine;
    }
}

static void look_around_flat_(int32_t first, int32_t last, const void *near)
{
    look_around_(first, last, *(const near_ *)near, FLAT_);
}

static void look_around_solid_(int32_t first, int32_t last, const void *near)
{
    look_around_(first, last, *(const near_ *)near, SOLID_);
}

static void look_around_mixed_(int32_t first, int32_t last, const void *near)
{
    look_around_(first, last, *(const near_ *)near, MIXED_);
}

static void find_touching_(near_ *near, const void *middles, size_t middle_step, const void *halves, size_t half_step,
                           int32_t count, int32_t room, size_t each)
{
    if (near->fresh) {
        return;
    }
    if (!near->rows) {
        size_t rows = (size_t)room;
        near->room = room;
        near->cell_of = room_(rows, sizeof *near->cell_of);
        near->start = room_(rows * 4 + 8 + 3, sizeof *near->start);
        near->found = room_(rows / STRETCH_ + 1, sizeof *near->found);
        near->stretch = room_(rows, sizeof *near->stretch);
        near->first = room_(rows, sizeof *near->first);
        near->amount = room_(rows, sizeof *near->amount);
        near->scratch = room_(rows, each);
        for (int i = 0; i < 6; i++) {
            near->spots[i] = room_(rows + 4, sizeof *near->spots[i]);       /* 4 more, because they are read in fours */
        }
        near->rows = room_(rows + 4, sizeof *near->rows);
    }
    near->fresh = true;
    near->count = count;
    near->middles = middles;
    near->middle_step = middle_step;
    near->halves = halves;
    near->half_step = half_step;
    if (!near->sized) {
        choose_biggest_(near);
        near->sized = true;
    }
    choose_cells_(near);
    near->is_flat = near->is_solid = true;
    each_row_(place_, near, count, 1, &near->place_took);
    /* Count how many are in each cell, then put them there in order. start is one cell ahead meanwhile. */
    int32_t *start = near->start;
    memset(start, 0, (size_t)(near->cells + 3) * sizeof *start);
    for (int32_t row = 0; row < count; row++) {
        start[near->cell_of[row] + 2]++;
    }
    for (int32_t cell = 0; cell <= near->cells; cell++) {
        start[cell + 2] += start[cell + 1];
    }
    for (int32_t row = 0; row < count; row++) {
        int32_t to = start[near->cell_of[row] + 1]++;
        vec3 middle = middle_(near, row), half = half_(near, row);
        const float values[6] = {middle.x, middle.y, middle.z, half.x, half.y, half.z};
        for (int i = 0; i < 6; i++) {
            near->spots[i][to] = values[i];
        }
        near->rows[to] = row;
    }
    each_row_(near->is_flat ? look_around_flat_ : near->is_solid ? look_around_solid_ : look_around_mixed_,
              near, (count + STRETCH_ - 1) / STRETCH_, STRETCH_, &near->look_took);
}

static inline const int32_t *touching_(const near_ *near, int32_t row)
{
    const int32_t *rows = near->found[near->stretch[row]].rows;
    return rows ? rows + near->first[row] : rows;
}
