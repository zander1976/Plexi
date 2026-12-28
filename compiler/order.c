/* Who comes first in `in order ... nearest`. The smallest number does, and of two that are the same the first in memory. */

typedef struct { uint32_t key; int32_t at; } numbered_;
typedef struct { numbered_ *items; int32_t count; } numbers_;

MAYBE static void drop_numbers_(numbers_ *all) { free(all->items); }

MAYBE static numbers_ make_numbers_(int32_t most)
{
    numbers_ all = {malloc((size_t)(most > 0 ? most : 1) * 2 * sizeof(numbered_)), 0};    /* the second half is for sorting */
    if (!all.items) {
        fprintf(stderr, "not enough memory to put a group in order\n");
        exit(1);
    }
    return all;
}

MAYBE static void give_number_(numbers_ *all, float number, int32_t at)
{
    number += 0.0f;                                         /* -0 is 0 */
    uint32_t bits = 0x7fc00000u;                            /* not a number comes last */
    if (number == number) {
        memcpy(&bits, &number, sizeof bits);
    }
    all->items[all->count++] = (numbered_){bits >> 31 ? ~bits : bits | 0x80000000u, at};
}

/* Eight bits at a time, from the least to the most important. That keeps those that are the same as they were. */
MAYBE static void sort_numbers_(numbers_ *all)
{
    numbered_ *from = all->items, *to = from + all->count;
    int32_t count = all->count;
    if (count < 40) {
        for (int32_t i = 1; i < count; i++) {
            numbered_ one = from[i];
            int32_t k = i;
            for (; k > 0 && from[k - 1].key > one.key; k--) {
                from[k] = from[k - 1];
            }
            from[k] = one;
        }
        return;
    }
    for (int shift = 0; shift < 32; shift += 8) {
        int32_t starts[257] = {0};
        for (int32_t i = 0; i < count; i++) {
            starts[(from[i].key >> shift & 255) + 1]++;
        }
        if (starts[(from[0].key >> shift & 255) + 1] == count) {
            continue;                                       /* all the same here */
        }
        for (int i = 0; i < 256; i++) {
            starts[i + 1] += starts[i];
        }
        for (int32_t i = 0; i < count; i++) {
            to[starts[from[i].key >> shift & 255]++] = from[i];
        }
        numbered_ *other = from;
        from = to;
        to = other;
    }
    if (from != all->items) {
        memcpy(all->items, from, (size_t)count * sizeof *from);
    }
}
