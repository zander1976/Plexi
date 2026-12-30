
/* What the items of a group send or add while they all work at once. Each piece of the group has a box of its own, and
 * a piece is a number of items in a row. So emptying the boxes in the order of the pieces gives exactly the order there
 * would be with one core. */
enum { MOST_PIECES_ = 256 };

typedef struct { uint8_t *bytes; int32_t from, count, room; } box_of_;
typedef struct { box_of_ boxes[MOST_PIECES_]; atomic_int used; } boxes_;

MAYBE static box_of_ *open_box_(boxes_ *all, int32_t from)
{
    int at = atomic_fetch_add(&all->used, 1);
    if (at >= MOST_PIECES_) {
        fprintf(stderr, "a group was cut in too many pieces, and that is a mistake in plexi\n");
        exit(1);
    }
    all->boxes[at].from = from;
    all->boxes[at].count = 0;
    return &all->boxes[at];
}

MAYBE static void put_in_box_(box_of_ *box, const void *item, size_t size)
{
    if (box->count == box->room) {
        int32_t room = box->room ? box->room * 2 : 16;
        uint8_t *bigger = realloc(box->bytes, (size_t)room * size);
        if (!bigger) {
            fprintf(stderr, "not enough memory for what a group sends\n");
            exit(1);
        }
        box->bytes = bigger;
        box->room = room;
    }
    memcpy(box->bytes + (size_t)box->count++ * size, item, size);
}

/* Returns how many boxes there are. */
MAYBE static int sort_boxes_(boxes_ *all)
{
    int count = atomic_load(&all->used);
    atomic_store(&all->used, 0);
    for (int i = 1; i < count; i++) {
        box_of_ box = all->boxes[i];
        int at = i;
        for (; at > 0 && all->boxes[at - 1].from > box.from; at--) {
            all->boxes[at] = all->boxes[at - 1];
        }
        all->boxes[at] = box;
    }
    return count;
}
