
/* Finds items by name, which is up to three ints that are in the item itself. The answer is exactly the same as
 * looking at all of them in order, and TINY_NAMES=0 does that.
 *
 * Every item is in a chain with those that have the same number after mixing, in order. Whoever looks still has
 * to compare, because different names can end up in the same chain. */
#ifndef TINY_NAMES
#define TINY_NAMES 1
#endif

typedef struct {
    bool fresh;
    int32_t buckets, count;
    int32_t *first, *last, *next;       /* first and last by bucket, next by row. -1 is none */
} names_;

MAYBE static inline uint32_t mix_name_(int32_t a, int32_t b, int32_t c)
{
    uint32_t x = ((uint32_t)a * 2654435761u ^ (uint32_t)b) * 3266489917u ^ (uint32_t)c;
    x = (x ^ x >> 15) * 2246822507u;
    return x ^ x >> 13;
}

static inline void add_name_(names_ *names, int32_t row, uint32_t mixed)
{
    int32_t bucket = (int32_t)(mixed & (uint32_t)(names->buckets - 1));
    names->next[row] = -1;
    if (names->first[bucket] < 0) {
        names->first[bucket] = row;
    } else {
        names->next[names->last[bucket]] = row;
    }
    names->last[bucket] = row;
    names->count = row + 1;
}

/* After something was added at the end. */
MAYBE static inline void named_one_more_(names_ *names, int32_t row, uint32_t mixed)
{
    if (names->fresh) {
        add_name_(names, row, mixed);
    }
}

MAYBE static void names_ready_(names_ *names, int32_t count, int32_t room, uint32_t (*mixed)(int32_t row))
{
    if (!TINY_NAMES || (names->fresh && names->count == count)) {
        return;
    }
    if (!names->first) {
        names->buckets = 8;
        while (names->buckets < room) {
            names->buckets *= 2;
        }
        names->first = malloc((size_t)names->buckets * sizeof(int32_t));
        names->last = malloc((size_t)names->buckets * sizeof(int32_t));
        names->next = malloc((size_t)room * sizeof(int32_t));
        if (!names->first || !names->last || !names->next) {
            fprintf(stderr, "not enough memory to find things by name\n");
            exit(1);
        }
    }
    memset(names->first, -1, (size_t)names->buckets * sizeof(int32_t));
    names->count = 0;
    for (int32_t row = 0; row < count; row++) {
        add_name_(names, row, mixed(row));
    }
    names->fresh = true;
}

MAYBE static inline int32_t first_named_(const names_ *names, int32_t count, uint32_t mixed)
{
    return !TINY_NAMES ? (count > 0 ? 0 : -1) : names->first[mixed & (uint32_t)(names->buckets - 1)];
}

MAYBE static inline int32_t next_named_(const names_ *names, int32_t count, int32_t row)
{
    return !TINY_NAMES ? (row + 1 < count ? row + 1 : -1) : names->next[row];
}
