/* Who comes first in `in order ... nearest`. The smallest number does, and of two that are the same the first in memory. */

typedef struct { uint32_t key; int32_t at; } numbered_;
#define NUMBER_BITS_(x, shift) ((((uint64_t)(x).key << 32 | (uint32_t)(x).at) >> (shift)) & 255)
enum { FEW_NUMBERS_ = 32 };
typedef struct {
    numbered_ *items;                   /* few, or a place that is big enough */
    int32_t count, room;
    numbered_ few[FEW_NUMBERS_];
} numbers_;

MAYBE static void begin_numbers_(numbers_ *all)
{
    all->items = all->few;
    all->count = 0;
    all->room = FEW_NUMBERS_;
}

MAYBE static void drop_numbers_(numbers_ *all)
{
    if (all->items != all->few) {
        free(all->items);
    }
}

MAYBE static void more_numbers_(numbers_ *all)
{
    size_t room = (size_t)all->room * 4;
    numbered_ *bigger = malloc(room * 2 * sizeof *bigger);          /* the second half is for sorting */
    if (!bigger) {
        fprintf(stderr, "not enough memory to put a group in order\n");
        exit(1);
    }
    memcpy(bigger, all->items, (size_t)all->count * sizeof *bigger);
    drop_numbers_(all);
    all->items = bigger;
    all->room = (int32_t)room;
}

MAYBE static void give_number_(numbers_ *all, float number, int32_t at)
{
    number += 0.0f;                                         /* -0 is 0 */
    uint32_t bits = 0x7fc00000u;                            /* not a number comes last */
    if (number == number) {
        memcpy(&bits, &number, sizeof bits);
    }
    if (all->count == all->room) {
        more_numbers_(all);
    }
    all->items[all->count++] = (numbered_){bits >> 31 ? ~bits : bits | 0x80000000u, at};
}

MAYBE static inline bool comes_later_(numbered_ a, numbered_ b) { return a.key > b.key || (a.key == b.key && a.at > b.at); }

/* Eight bits at a time, from the least to the most important. That keeps those that are the same as they were. If they do
 * not come in the order of memory, that is sorted first. */
MAYBE static void sort_numbers_(numbers_ *all)
{
    numbered_ *from = all->items, *to = from + all->count;
    int32_t count = all->count;
    if (count <= FEW_NUMBERS_) {
        for (int32_t i = 1; i < count; i++) {
            numbered_ one = from[i];
            int32_t k = i;
            for (; k > 0 && comes_later_(from[k - 1], one); k--) {
                from[k] = from[k - 1];
            }
            from[k] = one;
        }
        return;
    }
    bool in_order = true;
    for (int32_t i = 1; i < count && in_order; i++) {
        in_order = from[i - 1].at < from[i].at;
    }
    for (int shift = in_order ? 32 : 0; shift < 64; shift += 8) {
        int32_t starts[257] = {0};
        for (int32_t i = 0; i < count; i++) {
            starts[NUMBER_BITS_(from[i], shift) + 1]++;
        }
        if (starts[NUMBER_BITS_(from[0], shift) + 1] == count) {
            continue;                                       /* all the same here */
        }
        for (int i = 0; i < 256; i++) {
            starts[i + 1] += starts[i];
        }
        for (int32_t i = 0; i < count; i++) {
            to[starts[NUMBER_BITS_(from[i], shift)]++] = from[i];
        }
        numbered_ *other = from;
        from = to;
        to = other;
    }
    if (from != all->items) {
        memcpy(all->items, from, (size_t)count * sizeof *from);
    }
}
