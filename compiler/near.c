
/* Finds the nearest item. The answer is exactly the same as looking at all of them in order, and TINY_NEAR=0 does that.
 *
 * The ground (x and y) is cut in squares. Look in the own square, then in the ring around it, and stop when the next ring
 * is surely too far away. That is slow for what is rare, because it looks everywhere before it knows that something is not
 * there. So memory can also be near by a kind. Whoever shares a kind with few others is in a short list. */
#include <math.h>
#ifndef TINY_NEAR
#define TINY_NEAR 1
#endif

enum { KINDS_ = 64, SHORT_LIST_ = 100, MOST_ACROSS_ = 256 };

typedef struct {
    bool fresh, flat;                   /* flat: squares make no sense for these places */
    int32_t across, down, cells_room;
    float left, top, size;
    int32_t *cells, *in_cells;          /* where each cell begins, and who is in it, in order */
    int32_t kinds[KINDS_ + 1], *in_kinds;
} near_by_;

typedef struct {
    const near_by_ *near;
    const int32_t *rows;                /* NULL means every row */
    int32_t at, end, count, looked;
    int32_t column, row, ring, x, y;
    bool rings;
    float limit;                        /* what is further away than this does not count */
} near_walk_;

MAYBE static inline int32_t cell_at_(float x, float start, float size, int32_t most)
{
    float at = (x - start) / size;
    return at > 0 ? at < (float)most ? (int32_t)at : most - 1 : 0;      /* also for what is no number */
}

/* Sorts rows by a number from 0 to groups, and keeps their order. where gets the start of each group. */
static void sort_rows_(int32_t *where, int32_t *rows, int32_t groups, int32_t count, const int32_t *group_of)
{
    memset(where, 0, (size_t)(groups + 1) * sizeof *where);
    for (int32_t i = 0; i < count; i++) {
        where[group_of[i] + 1]++;
    }
    for (int32_t i = 0; i < groups; i++) {
        where[i + 1] += where[i];
    }
    for (int32_t i = 0; i < count; i++) {
        rows[where[group_of[i]]++] = i;
    }
    for (int32_t i = groups; i > 0; i--) {
        where[i] = where[i - 1];
    }
    where[0] = 0;
}

MAYBE static void near_ready_(near_by_ *near, int32_t count, int32_t room, vec3 (*place)(int32_t), int32_t (*kind)(int32_t))
{
    if (!TINY_NEAR || near->fresh) {
        return;
    }
    if (!near->in_cells) {
        near->cells_room = room < MOST_ACROSS_ ? MOST_ACROSS_ : room;
        near->cells = malloc((size_t)(near->cells_room + 1) * sizeof(int32_t));
        near->in_cells = malloc((size_t)room * 3 * sizeof(int32_t));
        if (!near->cells || !near->in_cells) {
            fprintf(stderr, "not enough memory to find what is near\n");
            exit(1);
        }
        near->in_kinds = near->in_cells + room;
    }
    int32_t *notes = near->in_cells + (size_t)room * 2;
    float left = INFINITY, top = INFINITY, right = -INFINITY, bottom = -INFINITY;
    bool numbers = true;
    for (int32_t i = 0; i < count; i++) {
        vec3 at = place(i);
        left = at.x < left ? at.x : left;
        right = at.x > right ? at.x : right;
        top = at.y < top ? at.y : top;
        bottom = at.y > bottom ? at.y : bottom;
        numbers &= at.x - at.x == 0 && at.y - at.y == 0;
    }
    float wide = right - left, high = bottom - top;
    near->flat = !numbers || count < 16 || !(wide < 1e15f && high < 1e15f);
    if (!near->flat) {
        float most = wide > high ? wide : high, size = sqrtf(wide * high / (float)count * 2);
        size = size > most / (MOST_ACROSS_ - 2) ? size : most / (MOST_ACROSS_ - 2);
        for (;;) {
            size += size * 0.001f + (fabsf(left) + fabsf(right) + fabsf(top) + fabsf(bottom)) * 1e-6f + 1e-20f;
            near->across = (int32_t)(wide / size) + 1;
            near->down = (int32_t)(high / size) + 1;
            if (near->across * near->down <= near->cells_room) {
                break;
            }
            size *= 1.2f;
        }
        near->left = left;
        near->top = top;
        near->size = size;
        for (int32_t i = 0; i < count; i++) {
            vec3 at = place(i);
            notes[i] = cell_at_(at.x, left, size, near->across) + cell_at_(at.y, top, size, near->down) * near->across;
        }
        sort_rows_(near->cells, near->in_cells, near->across * near->down, count, notes);
    }
    if (kind) {
        for (int32_t i = 0; i < count; i++) {
            notes[i] = kind(i) & (KINDS_ - 1);
        }
        sort_rows_(near->kinds, near->in_kinds, KINDS_, count, notes);
    }
    near->fresh = true;
}

/* kind is NULL if any will do. */
MAYBE static near_walk_ near_begin_(const near_by_ *near, int32_t count, vec3 here, const int32_t *kind, float limit)
{
    near_walk_ walk = {.near = near, .end = count, .count = count, .limit = limit};
    if (!TINY_NEAR) {
        return walk;
    }
    if (kind) {
        int32_t start = near->kinds[*kind & (KINDS_ - 1)], end = near->kinds[(*kind & (KINDS_ - 1)) + 1];
        if (end - start < SHORT_LIST_ || near->flat) {
            walk.rows = near->in_kinds;
            walk.at = start;
            walk.end = end;
            return walk;
        }
    }
    if (near->flat || !(here.x - here.x == 0 && here.y - here.y == 0)) {
        return walk;
    }
    walk.rings = true;
    walk.rows = near->in_cells;
    walk.end = 0;
    walk.column = cell_at_(here.x, near->left, near->size, near->across);
    walk.row = cell_at_(here.y, near->top, near->size, near->down);
    walk.x = walk.y = 0;
    return walk;
}

/* The next one to look at, or -1. best is the distance of the best one so far. */
MAYBE static inline int32_t near_next_(near_walk_ *walk, float best)
{
    while (walk->at == walk->end) {
        if (!walk->rings) {
            return -1;
        }
        const near_by_ *near = walk->near;
        int32_t y = walk->row + walk->y, x = walk->column + walk->x;
        if (walk->x > walk->ring) {                     /* the end of a line of this ring */
            walk->y++;
            walk->x = -walk->ring;
            if (walk->y <= walk->ring) {
                continue;
            }
            walk->ring++;
            walk->y = walk->x = -walk->ring;
            float least = ((float)walk->ring - 1.01f) * near->size;     /* a little less, because floats round */
            float far = best < walk->limit ? best : walk->limit;
            if ((walk->ring > 1 && least * least > far) || (walk->ring > near->across && walk->ring > near->down)) {
                return -1;
            }
            if (walk->looked > walk->count) {           /* this takes longer than looking at all, so do that */
                walk->rings = false;
                walk->rows = NULL;
                walk->at = 0;
                walk->end = walk->count;
            }
            continue;
        }
        bool whole = walk->y == -walk->ring || walk->y == walk->ring;
        walk->x += whole || walk->ring == 0 ? 1 : walk->ring * 2;
        walk->looked++;
        if (y < 0 || y >= near->down) {
            walk->x = walk->ring + 1;
        } else if (x >= 0 && x < near->across) {
            walk->at = near->cells[x + y * near->across];
            walk->end = near->cells[x + y * near->across + 1];
            walk->looked += walk->end - walk->at;
        }
    }
    int32_t at = walk->at++;
    return walk->rows ? walk->rows[at] : at;
}
