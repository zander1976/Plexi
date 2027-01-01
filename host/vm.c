/* The slow machine. It runs our language in the middle, one small step at a time, and pretends to have the caches of a real processor.
 * So it can tell for each line and each piece of memory what was fetched, from how far, and who threw it out. See vm.py.
 *
 * What it knows is what is counted here: steps, fetches, and where each cache line is. It also has a clock, because a real core does
 * several steps at the same moment, and works on while it waits, as long as it does not need what it waits for. See `passes`. That clock is
 * a guess, and test_vm.py knows how good. Only a real clock says how long something takes. */
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define OPS(X) X(halt) X(mov) X(add) X(sub) X(mul) X(div) X(rest) X(both) X(either) X(differ) X(shift) X(addf) X(subf) X(mulf) X(divf) X(negf) X(root) X(lt) X(le) X(eq) X(ne) \
    X(ltf) X(lef) X(eqf) X(nef) X(not) X(and) X(or) X(choose) X(luck) X(float) X(int) X(byte) X(wide) X(get) X(put) X(spill) X(count) X(setcount) X(check) \
    X(append) X(reset) X(copy) X(mail) X(samecount) X(sametext) X(words) X(part) X(go) X(if) X(unless) X(call) X(ret) X(each) X(done) \
    X(core) X(search) X(touching) X(begin) X(give) X(sort) X(turn) X(inside) X(stop) X(stopwith) X(tell) X(broken) X(outside) X(cannot) X(piece) X(load) X(save) X(addtext) X(more) X(ahead) X(landed)
enum {
#define X(name) OP_##name,
    OPS(X)
#undef X
};
static const char *const names[] = {
#define X(name) #name,
    OPS(X)
#undef X
};

typedef struct { int32_t op, d, a, b, c, line; } step;
typedef struct { int64_t at; int32_t next, size, memory, is_float; } column;       /* at: where row 0 is. next: how far to the next row */
typedef struct {
    int64_t at, size;               /* in bytes */
    int32_t count, room, columns, first_column, tray, is_room;      /* tray: registers where a new item waits */
    uint32_t start;
    int32_t box[6];                 /* columns with the middle and the half of each item, or -1 */
    int32_t *begins, *found;        /* what touches: a list for each row */
    int64_t found_room;
} memory;

/* What is counted for each line of source, and once more for each column of memory. */
/* near, far, surprise: reads that had to wait. near_puts and far_puts: writes to a line that was not there, and a core hardly waits for those.
 * jumps, guessed: a core guesses where an `if` goes and works on. guessed is how often that was wrong, and then that work was for nothing. */
typedef struct { int64_t steps, reads, writes, near, far, surprise, near_puts, far_puts, taken, jumps, guessed, gpu, time, for_far, for_near, for_guess, for_write; } counts;
typedef struct { int64_t brought, used; } brought;
typedef struct { int32_t step, column, row, level, core; } fetch;
typedef struct { int32_t step, core, row, level; int64_t retired; } seen;     /* one step as it ran, for a model that watches: see.py */

enum { LINE = 128, L1_WAYS = 8, L2_WAYS = 16, STREAMS = 16, MOST_CORES = 16, CLUSTER = 6, MOST_TOLD = 64, GUESSES = 1 << 16 };
typedef struct { uint64_t line; uint32_t used; int32_t memory; int16_t owner; int16_t dirty; } way;     /* line + 1, so 0 is empty */
typedef struct { uint64_t last; int32_t direction, age; } stream;
typedef struct {
    int32_t l1_sets, l2_sets, cores;
    way *l1[MOST_CORES], *l2[MOST_CORES];
    stream streams[MOST_CORES][STREAMS];
    int32_t clock;
    uint32_t history[MOST_CORES];   /* where the last 16 jumps went */
    uint8_t *guesses[MOST_CORES];   /* three tables: by place, by place and history, and which of those two is right more often */
    int64_t pushed[8][8];           /* pushed[a][b]: lines of program a that b threw out of the big cache */
} world;


/* Time goes in sixteenths of a turn of the processor, and it makes 4.5 of those in a billionth of a second. */
enum { TURN = 16, WINDOW = 1024, WRITES = 128, LAST_WRITES = 4096, CAREFUL = 200, HABITS = 1 << 14 };
typedef struct {
    int64_t clock;                  /* when the next step can begin */
    int64_t retired;                /* when everything up to here is done */
    int64_t count, writes, channel;
    int64_t done[WINDOW], written[WRITES];
    struct { int64_t address, time; int32_t step; } last[LAST_WRITES];        /* who reads what was just written waits for it */
    int32_t guess_line;             /* the jump that everyone waits for, or -1 */
} timing;
typedef struct { int32_t width, window, wrong_guess, first, near, far, near_line, far_line; } speeds;

typedef struct { uint32_t key; int32_t at; } number;
typedef struct { number *items; int32_t count, room; } turns;
typedef struct { int32_t row, step; uint32_t values[64]; } waiting;
typedef struct { int32_t words, kind; uint32_t values[3]; } told;

typedef struct {
    const step *steps;
    column *columns;
    memory *memories;
    counts *of_line, *of_column;
    brought *of_memory;
    uint8_t *data;
    uint32_t *registers;            /* of the first core. Each other core has a copy while many work */
    turns *turns;
    world *world;
    int64_t *asked;                 /* by text: how often something outside was asked */
    const uint32_t *answers;        /* by text: what it says */
    const int64_t *texts;           /* by text: where it is in data */
    const int32_t *text_sizes;
    fetch *log;
    timing *timings;                /* by core */
    int64_t *ready;                 /* by core, by register: when it is known */
    speeds speeds;
    struct { int64_t time; int32_t clashed, careful; } *habits;      /* by place: when it last wrote, whose write it once read too early, and for how long that counts */
    int32_t lines, column_count, memory_count, register_count, step_count, turns_count;
    int32_t me, first_core, cores, watches, uses_gpu, small_is_zero, log_room, log_all, stop_line;
    /* where it is */
    int64_t log_count, total, trips, gpu_rows, could_go, could_trips;
    int64_t core_steps[MOST_CORES];
    int32_t at, status, core, home, last_line, on_trip, could_trip;
    int32_t busy, each_step, each_ways, each_turn, each_gpu, each_could;
    int32_t level, expected, wrong_guess, turning, did, asker;
    int64_t touched;
    int32_t each_row[MOST_CORES], each_end[MOST_CORES];
    uint32_t *each_registers;
    waiting *added;
    int32_t added_count, added_room;
    told told[MOST_TOLD];
    int32_t told_count, wrong[4];
    /* For a model that watches (see.py): the steps from step trace_from on, as they ran, and for each `each` what it cost */
    seen *trace;
    int64_t trace_from, trace_count;
    int32_t trace_room, each_rows;
    int64_t each_began;
    int64_t *each_waits;            /* by step, 4 each: how often it ran, its rows, how long cores waited at its end, how long it took. Time in turns */
    int64_t *of_step;               /* by step, 2 each: how often it ran, and how often of that outside an `each`, on one core */
} machine;

enum { RUNNING, FINISHED, WRONG, AT_LINE, ASKS };            /* ASKS: vm.py has to read a file first */

const char *vm_name(int32_t op) { return op >= 0 && op < (int32_t)(sizeof names / sizeof *names) ? names[op] : NULL; }
int32_t vm_size(void) { return (int32_t)sizeof(machine); }
int32_t vm_timing_size(void) { return (int32_t)sizeof(timing); }

static void *get_room(void *old, size_t size)
{
    void *new = realloc(old, size);
    if (!new) {
        fprintf(stderr, "not enough memory for the slow machine\n");
        exit(1);
    }
    return new;
}

static inline int64_t later(int64_t a, int64_t b) { return a > b ? a : b; }

/* The caches */

world *vm_world(int32_t cores, int64_t l1, int64_t l2)
{
    world *w = calloc(1, sizeof *w);
    if (!w) {
        return NULL;
    }
    w->cores = cores;
    w->l1_sets = (int32_t)(l1 / LINE / L1_WAYS);
    w->l2_sets = (int32_t)(l2 / LINE / L2_WAYS);
    for (int32_t i = 0; i < cores; i++) {
        w->l1[i] = calloc((size_t)w->l1_sets * L1_WAYS, sizeof(way));
        w->guesses[i] = calloc(3, GUESSES);
        if (i % CLUSTER == 0) {
            w->l2[i / CLUSTER] = calloc((size_t)w->l2_sets * L2_WAYS, sizeof(way));
        }
    }
    return w;
}

void vm_drop_world(world *w)
{
    for (int32_t i = 0; i < w->cores; i++) {
        free(w->l1[i]);
        free(w->l2[i]);
        free(w->guesses[i]);
    }
    free(w);
}

int64_t vm_time(const machine *m)
{
    int64_t last = 0;
    for (int32_t k = 0; k < m->cores; k++) {
        last = m->timings[k].retired > last ? m->timings[k].retired : last;
    }
    return last;
}

int64_t vm_pushed(const world *w, int32_t whose, int32_t by) { return w->pushed[whose & 7][by & 7]; }

/* Is this line in the set? Then it comes to the front, because the one at the end is thrown out first. */
static inline bool look(way *set, int32_t ways, uint64_t line)
{
    if (set[0].line == line) {
        return true;
    }
    for (int32_t i = 1; i < ways; i++) {
        if (set[i].line == line) {
            way it = set[i];
            memmove(set + 1, set, (size_t)i * sizeof *set);
            set[0] = it;
            return true;
        }
    }
    return false;
}

static void leaves(machine *m, const way *old)
{
    if (old->line && old->owner == m->me) {
        m->of_memory[old->memory].brought += LINE / 4;
        m->of_memory[old->memory].used += __builtin_popcount(old->used);
    }
}

static void put_in(way *set, int32_t ways, way it)
{
    memmove(set + 1, set, (size_t)(ways - 1) * sizeof *set);
    set[0] = it;
}

/* A real processor sees when lines are fetched one after the other, and gets the next ones before anyone asks. */
static bool was_expected(world *w, int32_t core, uint64_t line)
{
    stream *all = w->streams[core], *oldest = all;
    w->clock++;
    for (int i = 0; i < STREAMS; i++) {
        int64_t gap = (int64_t)(line - all[i].last);
        if (all[i].last && gap >= -4 && gap <= 4 && gap != 0 && (all[i].direction == 0 || (gap > 0) == (all[i].direction > 0))) {
            bool is_known = all[i].direction != 0;
            all[i] = (stream){line, gap > 0 ? 1 : -1, w->clock};
            return is_known;
        }
        oldest = all[i].age < oldest->age ? &all[i] : oldest;
    }
    *oldest = (stream){line, 0, w->clock};
    return false;
}

/* A pretend one, because nobody outside knows how the real one works. It learns from what this jump did before, and from the jumps just before it. */
static bool guesses_right(world *w, int32_t core, int32_t at, bool goes)
{
    uint8_t *all = w->guesses[core];
    uint32_t place = (uint32_t)at * 2654435761u >> 16, mixed = (place ^ w->history[core]) & (GUESSES - 1);
    uint8_t *simple = &all[place], *clever = &all[GUESSES + mixed], *choice = &all[2 * GUESSES + place];
    bool a = *simple >= 2, b = *clever >= 2, guess = *choice >= 2 ? b : a;
    if (a != b) {
        *choice = (uint8_t)(b == goes ? *choice + (*choice < 3) : *choice - (*choice > 0));
    }
    *simple = (uint8_t)(goes ? *simple + (*simple < 3) : *simple - (*simple > 0));
    *clever = (uint8_t)(goes ? *clever + (*clever < 3) : *clever - (*clever > 0));
    w->history[core] = (w->history[core] << 1 | goes) & 0xffff;
    return guess == goes;
}

static void touch(machine *m, int64_t address, uint32_t used, bool writes, int32_t where, int32_t row, int32_t line_of)
{
    world *w = m->world;
    counts *by_line = &m->of_line[line_of], *by_column = &m->of_column[where];
    if (writes) {
        by_line->writes++;
        by_column->writes++;
    } else {
        by_line->reads++;
        by_column->reads++;
    }
    if (m->each_gpu) {
        by_line->gpu++;
        by_column->gpu++;
        return;
    }
    m->on_trip = 0;
    m->could_trip &= m->each_could;
    int32_t core = m->first_core + m->core;
    uint64_t line = (uint64_t)address / LINE + ((uint64_t)m->me << 40) + 1;
    way *set = w->l1[core] + (line % (uint64_t)w->l1_sets) * L1_WAYS;
    int32_t level = 0;
    bool expected = false;
    if (!look(set, L1_WAYS, line)) {
        expected = was_expected(w, core, line);
        bool is_taken = false;
        if (m->cores > 1) {
            for (int32_t c = m->first_core; c < m->first_core + m->cores; c++) {        /* did another core write it? */
                way *other = w->l1[c] + (line % (uint64_t)w->l1_sets) * L1_WAYS;
                for (int32_t i = 0; c != core && i < L1_WAYS; i++) {
                    if (other[i].line == line && other[i].dirty) {
                        is_taken = true;
                        other[i].dirty = 0;
                    }
                }
            }
        }
        way *big = w->l2[core / CLUSTER] + (line % (uint64_t)w->l2_sets) * L2_WAYS;
        level = 1;
        if (!look(big, L2_WAYS, line)) {
            level = is_taken ? 1 : expected ? 2 : 3;
            const way *old = &big[L2_WAYS - 1];
            if (old->line) {
                w->pushed[old->owner & 7][m->me & 7]++;
            }
            put_in(big, L2_WAYS, (way){line, 0, m->columns[where].memory, (int16_t)m->me, 0});
        }
        by_line->taken += is_taken;
        by_column->taken += is_taken;
        for (int k = 0; k < 2; k++) {
            counts *here = k ? by_column : by_line;
            if (writes) {
                here->near_puts += level == 1;
                here->far_puts += level >= 2;
            } else {
                here->near += level == 1;
                here->far += level >= 2;
                here->surprise += level == 3;
            }
        }
        leaves(m, &set[L1_WAYS - 1]);
        put_in(set, L1_WAYS, (way){line, 0, m->columns[where].memory, (int16_t)m->me, 0});
    }
    if (level > m->level) {
        m->level = level;
        m->expected = expected;
    }
    m->touched = address;
    set[0].used |= used;
    if (writes && !set[0].dirty && m->cores > 1) {      /* only one core at a time can write a line */
        for (int32_t c = m->first_core; c < m->first_core + m->cores; c++) {
            way *other = w->l1[c] + (line % (uint64_t)w->l1_sets) * L1_WAYS;
            for (int32_t i = 0; c != core && i < L1_WAYS; i++) {
                if (other[i].line == line) {
                    leaves(m, &other[i]);
                    other[i] = (way){0};
                }
            }
        }
        for (int32_t c = m->first_core / CLUSTER; c <= (m->first_core + m->cores - 1) / CLUSTER; c++) {
            way *other = w->l2[c] + (line % (uint64_t)w->l2_sets) * L2_WAYS;
            for (int32_t i = 0; c != core / CLUSTER && i < L2_WAYS; i++) {
                if (other[i].line == line) {
                    other[i] = (way){0};
                }
            }
        }
    }
    set[0].dirty |= writes;
    if (m->log_room && (level || m->log_all) && m->log_count < m->log_room && m->total > m->trace_from) {
        m->log[m->log_count++] = (fetch){m->at, where, row, level, core};
    }
}

/* A whole piece of memory, line by line. */
static void touch_all(machine *m, int64_t from, int64_t size, bool writes, int32_t where, int32_t line)
{
    for (int64_t at = from; m->watches && at < from + size; at = at / LINE * LINE + LINE) {
        touch(m, at, UINT32_MAX, writes, where, -1, line);
    }
}

/* What the GPU wrote is not in the caches of the cores any more. */
static void forget(machine *m, const memory *it)
{
    uint64_t from = (uint64_t)it->at / LINE + ((uint64_t)m->me << 40) + 1, to = (uint64_t)(it->at + it->size - 1) / LINE + ((uint64_t)m->me << 40) + 1;
    world *w = m->world;
    for (int32_t c = 0; c < w->cores; c++) {
        for (int32_t i = 0; i < w->l1_sets * L1_WAYS; i++) {
            if (w->l1[c][i].line >= from && w->l1[c][i].line <= to) {
                leaves(m, &w->l1[c][i]);
                w->l1[c][i] = (way){0};
            }
        }
        for (int32_t i = 0; c % CLUSTER == 0 && i < w->l2_sets * L2_WAYS; i++) {
            if (w->l2[c / CLUSTER][i].line >= from && w->l2[c / CLUSTER][i].line <= to) {
                w->l2[c / CLUSTER][i] = (way){0};
            }
        }
    }
}

/* At the end: how much was used of what is still in the caches. */
void vm_count_what_is_left(machine *m)
{
    for (int32_t c = 0; c < m->world->cores; c++) {
        for (int32_t i = 0; i < m->world->l1_sets * L1_WAYS; i++) {
            way *it = &m->world->l1[c][i];
            if (it->line && it->owner == m->me) {
                leaves(m, it);
                *it = (way){0};
            }
        }
    }
}

/* Numbers. The same as in the program in C, see SUPPORT and DIVIDE in emit_c.py */

static inline float as_f(uint32_t bits) { float x; memcpy(&x, &bits, 4); return x; }
static inline uint32_t bits_of(float x) { uint32_t bits; memcpy(&bits, &x, 4); return bits; }

static uint32_t luck(uint32_t a, uint32_t b)
{
    uint32_t x = a * 2654435761u ^ (b + 2246822519u) * 3266489917u;
    x = (x ^ x >> 16) * 2246822507u;
    x = (x ^ x >> 13) * 3266489909u;
    x ^= x >> 16;
    return bits_of((float)(x >> 8) * 0x1p-24f);
}

/* A double is two registers. wide does all that can be done with them: the next step holds the fourth number, where the high half of the answer goes,
 * and which of these it is. They are in the same order as WIDE in vm.py */
enum { W_add, W_sub, W_mul, W_div, W_neg, W_root, W_lt, W_le, W_eq, W_ne, W_float, W_int, W_tofloat, W_toint, W_decimal,
       L_add, L_sub, L_mul, L_div, L_rest, L_neg, L_lt, L_le, L_eq, L_ne, L_int, L_toint, L_double, L_todouble };      /* and an int64, a whole number of 64 bits */
static double joined(uint32_t low, uint32_t high) { uint64_t all = (uint64_t)high << 32 | low; double x; memcpy(&x, &all, 8); return x; }
static int32_t whole_of_double(double x) { return x >= 2147483648.0 ? INT32_MAX : x <= -2147483648.0 ? INT32_MIN : x == x ? (int32_t)x : 0; }
static int64_t int64_of_double(double x) { return x >= 9223372036854775808.0 ? INT64_MAX : x <= -9223372036854775808.0 ? INT64_MIN : x == x ? (int64_t)x : 0; }

/* The steps for an int64: what does not fit goes around, and divided rounds down, as for an int. Done in uint64_t, so C does not mind */
static bool int64_step(int which, uint64_t x, uint64_t y, uint64_t *out, uint32_t *small)
{
    int64_t a = (int64_t)x, b = (int64_t)y;
    switch (which) {
    case L_add: *out = x + y; break;
    case L_sub: *out = x - y; break;
    case L_mul: *out = x * y; break;
    case L_div:
    case L_rest: {
        if (b == 0) {
            return false;
        }
        int64_t rest = b == -1 ? 0 : a % b;
        bool goes_down = rest != 0 && (rest ^ b) < 0;
        *out = which == L_rest ? (uint64_t)(goes_down ? rest + b : rest) : b == -1 ? 0 - x : (uint64_t)(a / b - goes_down);
        break;
    }
    case L_neg: *out = 0 - x; break;
    case L_lt: *small = a < b; return true;
    case L_le: *small = a <= b; return true;
    case L_eq: *small = a == b; return true;
    case L_ne: *small = a != b; return true;
    case L_int: *out = (uint64_t)(int64_t)(int32_t)(uint32_t)x; break;
    case L_toint: *small = (uint32_t)(a > INT32_MAX ? INT32_MAX : a < INT32_MIN ? INT32_MIN : (int32_t)a); return true;
    case L_double: { double d; memcpy(&d, &x, 8); *out = (uint64_t)int64_of_double(d); break; }
    case L_todouble: { double d = (double)a; memcpy(out, &d, 8); break; }
    }
    *small = (uint32_t)*out;
    return true;
}
static const double tens[23] = {1e0, 1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12, 1e13, 1e14, 1e15, 1e16, 1e17, 1e18, 1e19, 1e20, 1e21, 1e22};
static int32_t whole(float x) { return x >= 2147483648.0f ? INT32_MAX : x <= -2147483648.0f ? INT32_MIN : x == x ? (int32_t)x : 0; }

static int by_number(const void *a, const void *b)
{
    const number *x = a, *y = b;
    return x->key != y->key ? (x->key > y->key) - (x->key < y->key) : (x->at > y->at) - (x->at < y->at);
}

static inline int64_t place_of(const machine *m, int32_t col, int32_t row) { return m->columns[col].at + (int64_t)m->columns[col].next * row; }

static inline uint32_t load(const machine *m, int32_t col, int32_t row)
{
    const uint8_t *at = m->data + place_of(m, col, row);
    uint32_t out = *at;
    if (m->columns[col].size == 4) {
        memcpy(&out, at, 4);
    }
    return out;
}

static inline void store(const machine *m, int32_t col, int32_t row, uint32_t value)
{
    uint8_t *at = m->data + place_of(m, col, row);
    if (m->columns[col].size == 4) {
        memcpy(at, &value, 4);
    } else {
        *at = (uint8_t)value;
    }
}

static inline void watched(machine *m, int32_t col, int32_t row, bool writes, int32_t line)
{
    if (m->watches) {
        int64_t at = place_of(m, col, row);
        touch(m, at, 1u << (at / 4 % (LINE / 4)), writes, col, row, line);
    }
}

/* Every pair, one by one. The real program cuts the world in cells, so there the boxes are read about once. That is what is counted here. */
static void search(machine *m, memory *it, int32_t line)
{
    it->begins = get_room(it->begins, (size_t)(it->room + 1) * sizeof *it->begins);
    int64_t count = 0;
    for (int32_t i = 0; i < it->count; i++) {
        it->begins[i] = (int32_t)count;
        float mine[6];
        for (int k = 0; k < 6; k++) {
            mine[k] = as_f(load(m, it->box[k], i));
            watched(m, it->box[k], i, false, line);
        }
        for (int32_t j = 0; j < it->count; j++) {
            bool yes = j != i;
            for (int k = 0; yes && k < 3; k++) {
                float gap = fabsf(mine[k] - as_f(load(m, it->box[k], j))), size = mine[k + 3] + as_f(load(m, it->box[k + 3], j));
                yes = gap < size || (gap == 0 && size == 0);
            }
            if (yes) {
                if (count == it->found_room) {
                    it->found_room = it->found_room * 2 + 256;
                    it->found = get_room(it->found, (size_t)it->found_room * sizeof *it->found);
                }
                it->found[count++] = j;
            }
        }
    }
    it->begins[it->count] = (int32_t)count;
}

static void wrong(machine *m, int32_t a, int32_t b, int32_t c)
{
    m->status = WRONG;
    m->wrong[0] = m->at;
    m->wrong[1] = a;
    m->wrong[2] = b;
    m->wrong[3] = c;
}

static bool append(machine *m, memory *it, const uint32_t *values, int32_t line)
{
    if (it->count >= it->room) {
        wrong(m, (int32_t)(it - m->memories), it->room, 0);
        return false;
    }
    for (int32_t k = 0; k < it->columns; k++) {
        store(m, it->first_column + k, it->count, values[k]);
        watched(m, it->first_column + k, it->count, true, line);
    }
    it->count++;
    return true;
}

static int by_row(const void *a, const void *b)
{
    const waiting *x = a, *y = b;
    return x->row != y->row ? (x->row > y->row) - (x->row < y->row) : (x->step > y->step) - (x->step < y->step);
}

/* What the rows added while they all worked, in the order there would be with one core. */
static void empty_added(machine *m)
{
    if (m->each_ways > 1) {
        for (int32_t i = 0; i < m->added_count; i++) {
            m->added[i].step = i;                       /* keeps the order inside a row */
        }
        /* the memory it goes to is in the last value, so nothing is lost */
        qsort(m->added, (size_t)m->added_count, sizeof *m->added, by_row);
    }
    for (int32_t i = 0; i < m->added_count; i++) {
        const waiting *one = &m->added[i];
        const step *from = &m->steps[one->values[63]];
        int32_t here = m->at;
        m->at = (int32_t)one->values[63];
        if (!append(m, &m->memories[from->a], one->values, from->line)) {
            return;
        }
        m->at = here;
    }
    m->added_count = 0;
}

static void begin_each(machine *m, const step *it, uint32_t *r)
{
    memory *group = &m->memories[it->a];
    int32_t count = group->count, could = it->c, gpu = could && m->uses_gpu;
    if (m->busy) {
        wrong(m, -1, OP_each, 0);
        return;
    }
    if (could == 2) {
        m->could_trip = m->on_trip = 0;
    }
    if (could && could != 3) {
        m->could_go++;
        m->could_trips += !m->could_trip;
        m->could_trip = 1;
    }
    if (gpu) {
        m->trips += !m->on_trip;
        m->on_trip = 1;
        m->gpu_rows += count;
    }
    if (count == 0) {
        m->at = it->b;
        return;
    }
    int32_t ways = !gpu && m->cores > 1 && count >= 2 * m->cores ? m->cores : 1;
    m->busy = 1;
    m->each_step = m->at;
    m->each_ways = ways;
    m->each_turn = 0;
    m->each_gpu = gpu;
    m->each_could = could;
    for (int32_t k = 0; k < ways; k++) {
        m->each_row[k] = (int32_t)((int64_t)count * k / ways);
        m->each_end[k] = (int32_t)((int64_t)count * (k + 1) / ways);
        if (k) {
            memcpy(m->each_registers + (size_t)k * (size_t)m->register_count, r, (size_t)m->register_count * sizeof *r);
        }
    }
    if (ways > 1) {
        memset(m->ready + m->register_count, 0, (size_t)(ways - 1) * (size_t)m->register_count * sizeof *m->ready);
        for (int32_t k = 0; k < ways; k++) {            /* those that were waiting begin now. In a together they may be busy with another file */
            timing *t = &m->timings[k], *mine = &m->timings[m->home];
            t->clock = later(t->clock, mine->retired);
            t->retired = later(t->retired, mine->retired);
        }
    }
    r[it->d] = 0;
    m->core = ways > 1 ? 0 : m->home;
    m->each_rows = count;
    m->each_began = m->timings[m->home].retired;
    m->at++;
}

/* One row is done. Every core does one row, and then it is the turn of the next core. */
static uint32_t *next_row(machine *m)
{
    const step *it = &m->steps[m->each_step];
    m->each_row[m->each_turn]++;
    for (int32_t k = 1; k <= m->each_ways; k++) {
        int32_t turn = (m->each_turn + k) % m->each_ways;
        if (m->each_row[turn] < m->each_end[turn]) {
            uint32_t *r = turn ? m->each_registers + (size_t)turn * (size_t)m->register_count : m->registers;
            m->each_turn = turn;
            m->core = m->each_ways > 1 ? turn : m->home;
            r[it->d] = (uint32_t)m->each_row[turn];
            m->at = m->each_step + 1;
            return r;
        }
    }
    m->busy = 0;
    m->core = m->home;
    if (m->each_waits) {
        int64_t last = 0, waited = 0, *mine = m->each_waits + (size_t)m->each_step * 4;
        for (int32_t k = 0; k < m->each_ways; k++) {
            last = later(last, m->timings[k].retired);
        }
        for (int32_t k = 0; k < m->each_ways; k++) {
            waited += last - m->timings[k].retired;
        }
        mine[0]++;
        mine[1] += m->each_rows;
        mine[2] += waited;
        mine[3] += last > m->each_began ? last - m->each_began : 0;
    }
    if (m->each_ways > 1) {
        timing *mine = &m->timings[m->home];
        for (int32_t k = 0; k < m->each_ways; k++) {
            mine->retired = later(mine->retired, m->timings[k].retired);
        }
        mine->clock = later(mine->clock, mine->retired);
    }
    if (m->each_gpu) {
        forget(m, &m->memories[it->a]);
    }
    m->each_gpu = m->each_could = 0;
    m->at = it->b;
    empty_added(m);
    return m->registers;
}

/* The clock. Every step begins when a place is free, when what it needs is there, and not more than WINDOW steps before the oldest that is not
 * done yet. So a step that nobody waits for costs nearly nothing, and one that everybody waits for costs all of it. The time that
 * goes by until everything up to here is done belongs to the line that held it up. */
enum { A = 1, B = 2, C = 4 };
static const uint8_t looks_at[] = {
    [OP_mov] = A, [OP_more] = A, [OP_add] = A | B, [OP_sub] = A | B, [OP_mul] = A | B, [OP_div] = A | B, [OP_rest] = A | B, [OP_both] = A | B, [OP_either] = A | B, [OP_differ] = A | B, [OP_shift] = A | B, [OP_addf] = A | B, [OP_subf] = A | B,
    [OP_mulf] = A | B, [OP_divf] = A | B, [OP_negf] = A, [OP_root] = A, [OP_lt] = A | B, [OP_le] = A | B, [OP_eq] = A | B, [OP_ne] = A | B, [OP_ltf] = A | B,
    [OP_lef] = A | B, [OP_eqf] = A | B, [OP_nef] = A | B, [OP_not] = A, [OP_and] = A | B, [OP_or] = A | B, [OP_choose] = A | B | C, [OP_luck] = A | B,
    [OP_float] = A, [OP_int] = A, [OP_byte] = A, [OP_wide] = A | B | C, [OP_get] = B, [OP_put] = B | C, [OP_spill] = B | C, [OP_check] = B, [OP_if] = A, [OP_unless] = A, [OP_cannot] = 0};
static const uint8_t takes[] = {                        /* turns until the answer is there */
    [OP_add] = 1, [OP_sub] = 1, [OP_mul] = 3, [OP_div] = 8, [OP_rest] = 8, [OP_both] = 1, [OP_either] = 1, [OP_differ] = 1, [OP_shift] = 1, [OP_addf] = 3, [OP_subf] = 3, [OP_mulf] = 4, [OP_divf] = 8, [OP_root] = 10,
    [OP_lt] = 1, [OP_le] = 1, [OP_eq] = 1, [OP_ne] = 1, [OP_ltf] = 2, [OP_lef] = 2, [OP_eqf] = 2, [OP_nef] = 2, [OP_not] = 1, [OP_and] = 1, [OP_or] = 1,
    [OP_choose] = 1, [OP_luck] = 10, [OP_float] = 3, [OP_int] = 3, [OP_byte] = 1, [OP_wide] = 4, [OP_cannot] = 0};

static void passes(machine *m, const step *it, int32_t core, int32_t copy)
{
    timing *t = &m->timings[core];
    int64_t *ready = m->ready + (size_t)copy * (size_t)m->register_count;
    int32_t looks = it->op <= OP_more ? looks_at[it->op] : 0;
    int64_t start = it->op == OP_more ? 0 : later(t->clock, t->done[t->count % m->speeds.window]);
    int64_t begin = start;
    begin = looks & A ? later(begin, ready[it->a]) : begin;
    begin = looks & B ? later(begin, ready[it->b]) : begin;
    begin = looks & C ? later(begin, ready[it->c]) : begin;
    if (it->op == OP_more) {
        ready[it->d] = begin;
        return;
    }
    t->clock = start + m->speeds.width;
    int64_t done = begin + (it->op < OP_cannot ? takes[it->op] * TURN : 0);
    bool reads = it->op == OP_get, writes = it->op == OP_put || it->op == OP_spill || it->op == OP_append || it->op == OP_addtext || it->op == OP_mail || it->op == OP_copy || it->op == OP_reset;
    bool behind = false;
    if (m->level && (reads || writes)) {                /* lines come one after the other, and this one has to come first */
        t->channel = later(t->channel, begin) + (m->level == 1 ? m->speeds.near_line : m->speeds.far_line);
    }
    if (reads) {
        int32_t slot = (int32_t)(m->touched / 4 % LAST_WRITES);
        int32_t me = m->did;
        int64_t alone = begin;
        bool is_kept = m->memories[m->columns[it->a].memory].room == 1;     /* one number: a compiler keeps that in a register */
        if (t->last[slot].address == m->touched) {
            if (t->last[slot].time > begin && !is_kept) {           /* a core that made this mistake once is careful from then on */
                m->habits[me].clashed = t->last[slot].step;
                m->habits[me].careful = CAREFUL;
            }
            begin = later(begin, t->last[slot].time);
        }
        if (m->habits[me].careful > 0) {
            m->habits[me].careful--;
            begin = later(begin, m->habits[m->habits[me].clashed].time);
        }
        behind = begin > alone;
        if (is_kept) {
            begin -= m->speeds.first;
        }
        done = begin + (m->level == 0 || m->expected ? m->speeds.first : m->level == 1 ? m->speeds.near : m->speeds.far);
        done = m->level ? later(done, t->channel) : done;
    } else if (writes) {                                /* it waits in a row of its own, and only holds up others when that is full */
        int32_t slot = (int32_t)(m->touched / 4 % LAST_WRITES);
        t->last[slot].address = m->touched;
        t->last[slot].time = done;
        t->last[slot].step = m->did;
        m->habits[m->did].time = done;
        int64_t gone = later(done, m->level ? t->channel : 0);
        done = later(done, t->written[t->writes % WRITES]);
        t->written[t->writes++ % WRITES] = gone;
    }
    if (it->d && it->op != OP_call) {
        ready[it->d] = done;
    }
    int64_t held = later(0, done - t->retired);
    counts *whose = &m->of_line[t->guess_line >= 0 ? t->guess_line : it->line];
    whose->time += held;
    if (t->guess_line >= 0) {
        whose->for_guess += held;
    } else if (reads && m->level) {
        whose->for_far += m->level > 1 ? held : 0;
        whose->for_near += m->level == 1 ? held : 0;
        m->of_column[it->a].time += held;
    } else if (behind) {
        whose->for_write += held;
        m->of_column[it->a].time += held;
    }
    t->guess_line = held ? -1 : t->guess_line;
    t->retired += held;
    t->done[t->count++ % m->speeds.window] = t->retired;
    if (m->wrong_guess) {                               /* everything after it was for nothing, so begin again */
        t->clock = later(t->clock, done + m->speeds.wrong_guess);
        t->guess_line = it->line;
    }
}

/* All cores wait for the last one, or begin at the same moment. */
static void meet(machine *m, int64_t at_least)
{
    int64_t last = at_least;
    for (int32_t k = 0; k < m->cores; k++) {
        last = later(last, m->timings[k].retired);
    }
    for (int32_t k = 0; k < m->cores; k++) {
        m->timings[k].retired = m->timings[k].clock = last;
        m->timings[k].guess_line = -1;
    }
}

/* Runs at most this many steps. Returns what the status is then. */
int32_t vm_run(machine *m, int64_t most)
{
    if (m->status == FINISHED || m->status == WRONG) {
        return m->status;
    }
    bool was_stopped = m->status == AT_LINE;
    m->status = RUNNING;
#if defined(__aarch64__)
    uint64_t how;
    __asm__ volatile("mrs %0, fpcr" : "=r"(how));
    if (m->small_is_zero) {
        __asm__ volatile("msr fpcr, %0" : : "r"(how | 1u << 24));
    }
#endif
    uint32_t *r = m->registers;
    if (m->busy && m->each_turn) {
        r = m->each_registers + (size_t)m->each_turn * (size_t)m->register_count;
    }
#define R(x) r[it->x]
#define I(x) ((int32_t)r[it->x])
#define F(x) as_f(r[it->x])
#define SET(value) r[it->d] = (uint32_t)(value); m->at++; break
#define SETF(value) r[it->d] = bits_of(value); m->at++; break
    for (int64_t n = 0; n < most && m->status == RUNNING; n++) {
        const step *it = &m->steps[m->at];
        if (it->line != m->last_line) {
            m->last_line = it->line;
            if (it->line == m->stop_line && !was_stopped) {
                m->status = AT_LINE;
                m->last_line = -1;
                break;
            }
            was_stopped = false;
        }
        if (it->op != OP_more && it->op != OP_halt) {
            m->total++;
            m->of_line[it->line].steps++;
            m->core_steps[m->core]++;
            if (m->of_step) {
                m->of_step[2 * m->at]++;
                m->of_step[2 * m->at + 1] += !m->busy;
            }
        }
        m->did = (int32_t)(((uint32_t)m->at * 31u + (uint32_t)m->asker * 2654435761u) >> 7 & (HABITS - 1));     /* small functions are copied to where they are called */
        int32_t core = m->core, copy = m->busy ? m->each_turn : 0, row = m->busy && it->op != OP_each ? m->each_row[m->each_turn] : -1, here = m->at;
        m->level = m->expected = m->wrong_guess = 0;
        switch (it->op) {
        case OP_halt: m->status = FINISHED; break;
        case OP_more:                                           /* moves an argument to where the next step wants it */
        case OP_mov: SET(R(a));
        case OP_add: SET(R(a) + R(b));
        case OP_sub: SET(R(a) - R(b));
        case OP_mul: SET(R(a) * R(b));
        case OP_div:
        case OP_rest: {
            int32_t a = I(a), b = I(b);
            if (b == 0) {
                wrong(m, 0, 0, 0);
                break;
            }
            int32_t rest = b == -1 ? 0 : a % b;
            bool goes_down = rest != 0 && (rest ^ b) < 0;
            if (it->op == OP_rest) {
                SET(goes_down ? rest + b : rest);
            }
            SET(b == -1 ? 0u - (uint32_t)a : (uint32_t)(a / b - goes_down));
        }
        case OP_both: SET(R(a) & R(b));
        case OP_either: SET(R(a) | R(b));
        case OP_differ: SET(R(a) ^ R(b));
        case OP_shift: { int32_t by = I(b); SET(by > 31 || by < -31 ? 0 : by < 0 ? (uint32_t)R(a) >> -by : (uint32_t)R(a) << by); }
        case OP_addf: SETF(F(a) + F(b));
        case OP_subf: SETF(F(a) - F(b));
        case OP_mulf: SETF(F(a) * F(b));
        case OP_divf: SETF(F(a) / F(b));
        case OP_negf: SETF(-F(a));
        case OP_root: SETF(sqrtf(F(a)));
        case OP_lt: SET(I(a) < I(b));
        case OP_le: SET(I(a) <= I(b));
        case OP_eq: SET(I(a) == I(b));
        case OP_ne: SET(I(a) != I(b));
        case OP_ltf: SET(F(a) < F(b));
        case OP_lef: SET(F(a) <= F(b));
        case OP_eqf: SET(F(a) == F(b));
        case OP_nef: SET(F(a) != F(b));
        case OP_not: SET(!R(a));
        case OP_and: SET(R(a) && R(b));
        case OP_or: SET(R(a) || R(b));
        case OP_choose: SET(R(a) ? R(b) : R(c));
        case OP_luck: SET(luck(R(a), R(b)));
        case OP_float: SETF((float)I(a));
        case OP_int: SET(whole(F(a)));
        case OP_byte: SET(I(a) < 0 ? 0 : I(a) > 255 ? 255 : I(a));
        case OP_wide: {
            const step *more = &m->steps[m->at + 1];
            if (more->b >= L_add) {
                uint64_t out = 0;
                uint32_t small = 0;
                if (!int64_step(more->b, (uint64_t)R(b) << 32 | R(a), (uint64_t)r[more->a] << 32 | R(c), &out, &small)) {
                    wrong(m, 0, 0, 0);          /* divides by 0 */
                    break;
                }
                bool is_small = more->b >= L_lt && more->b <= L_ne || more->b == L_toint;
                r[it->d] = small;
                if (!is_small) {
                    r[more->d] = (uint32_t)(out >> 32);
                }
                m->at += 2;
                break;
            }
            double x = joined(R(a), R(b)), y = joined(R(c), r[more->a]), out = 0;
            uint32_t small = 0;
            bool is_wide = true;
            switch (more->b) {
            case W_add: out = x + y; break;
            case W_sub: out = x - y; break;
            case W_mul: out = x * y; break;
            case W_div: out = x / y; break;
            case W_neg: out = -x; break;
            case W_root: out = sqrt(x); break;
            case W_lt: small = x < y; is_wide = false; break;
            case W_le: small = x <= y; is_wide = false; break;
            case W_eq: small = x == y; is_wide = false; break;
            case W_ne: small = x != y; is_wide = false; break;
            case W_float: out = (double)as_f(R(a)); break;
            case W_int: out = (double)(int32_t)R(a); break;
            case W_tofloat: small = bits_of((float)x); is_wide = false; break;
            case W_toint: small = (uint32_t)whole_of_double(x); is_wide = false; break;
            case W_decimal: {
                int32_t k = (int32_t)R(c);
                out = ((double)(int32_t)R(a) * 1e9 + (double)(int32_t)R(b)) / tens[k < 0 ? 0 : k > 22 ? 22 : k];
                break;
            }
            }
            if (is_wide) {
                uint64_t all;
                memcpy(&all, &out, 8);
                r[it->d] = (uint32_t)all;
                r[more->d] = (uint32_t)(all >> 32);
            } else {
                r[it->d] = small;
            }
            m->at += 2;
            break;
        }
        case OP_get:
            watched(m, it->a, I(b), false, it->line);
            SET(load(m, it->a, I(b)));
        case OP_spill:                                          /* one step, so nobody can come in between */
            watched(m, it->a, I(b), false, it->line);
            store(m, it->a, I(b), load(m, it->a, I(b)) + R(c));
            watched(m, it->a, I(b), true, it->line);
            m->at++;
            break;
        case OP_put:
            store(m, it->a, I(b), R(c));
            watched(m, it->a, I(b), true, it->line);
            m->at++;
            break;
        case OP_count: SET(m->memories[it->a].count);
        case OP_setcount: m->memories[it->a].count = I(b); m->at++; break;
        case OP_check:
            if (I(b) < 0 || I(b) >= m->memories[it->a].count) {
                wrong(m, it->a, I(b), m->memories[it->a].count);
                break;
            }
            m->at++;
            break;
        case OP_append: {
            memory *to = &m->memories[it->a];
            if (!m->busy) {
                m->at += append(m, to, r + to->tray, it->line);
                break;
            }
            if (m->added_count == m->added_room) {
                m->added_room = m->added_room * 2 + 64;
                m->added = get_room(m->added, (size_t)m->added_room * sizeof *m->added);
            }
            waiting *one = &m->added[m->added_count++];
            one->row = m->each_row[m->each_turn];
            memcpy(one->values, r + to->tray, (size_t)to->columns * 4);
            one->values[63] = (uint32_t)m->at;
            m->at++;
            break;
        }
        case OP_reset: {
            memory *of = &m->memories[it->a];
            memset(m->data + of->at, 0, (size_t)of->size);
            touch_all(m, of->at, of->size, true, of->first_column, it->line);
            for (int32_t i = 0; of->start && i < of->count; i++) {
                store(m, of->first_column, i, of->start);
            }
            m->at++;
            break;
        }
        case OP_copy: {
            memory *to = &m->memories[it->a], *from = &m->memories[it->b];
            to->count = from->count;
            for (int32_t k = 0; k < to->columns; k++) {
                for (int32_t i = 0; i < from->count; i++) {
                    store(m, to->first_column + k, i, load(m, from->first_column + k, i));
                }
            }
            int64_t size = from->size * from->count / (from->room ? from->room : 1);
            touch_all(m, from->at, size, false, from->first_column, it->line);
            touch_all(m, to->at, size, true, to->first_column, it->line);
            m->at++;
            break;
        }
        case OP_mail: {
            memory *from = &m->memories[it->a], *to = &m->memories[it->b];
            if (to->count + from->count - 1 >= to->room) {
                wrong(m, it->b, to->room, 1);
                break;
            }
            for (int32_t i = 0; i < from->count; i++) {
                uint32_t values[64];
                for (int32_t k = 0; k < from->columns; k++) {
                    values[k] = load(m, from->first_column + k, i);
                    watched(m, from->first_column + k, i, false, it->line);
                }
                append(m, to, values, it->line);
            }
            from->count = 0;
            m->at++;
            break;
        }
        case OP_samecount:
            if (m->memories[it->a].count != m->memories[it->b].count) {
                wrong(m, it->a, it->b, 0);
                break;
            }
            m->at++;
            break;
        case OP_sametext: {                                     /* the last number is in the next step */
            int32_t count = I(b);
            bool same = count == (int32_t)r[m->steps[m->at + 1].a] && memcmp(m->data + R(a), m->data + R(c), (size_t)count) == 0;
            r[it->d] = same;
            m->at += 2;
            break;
        }
        case OP_words:
            r[it->d] = (uint32_t)m->texts[it->a];
            r[it->c] = (uint32_t)m->text_sizes[it->a];
            m->at++;
            break;
        case OP_part: {                                         /* the length is in the next step */
            const step *more = &m->steps[m->at + 1];
            int32_t start = I(b), length = (int32_t)r[more->a];
            const memory *of = &m->memories[it->a];
            if (start < 0 || length < 0 || (int64_t)start + length > of->count) {
                wrong(m, it->a, start, length);
                break;
            }
            r[it->d] = (uint32_t)(of->at + start);
            r[it->c] = (uint32_t)length;
            m->at += 2;
            break;
        }
        case OP_go: m->at = it->b; break;
        case OP_if:
        case OP_unless: {
            bool goes = (R(a) != 0) == (it->op == OP_if);
            if (m->watches && !m->each_gpu) {
                m->of_line[it->line].jumps++;
                m->wrong_guess = !guesses_right(m->world, m->first_core + m->core, m->at, goes);
                m->of_line[it->line].guessed += m->wrong_guess;
            }
            m->at = goes ? it->b : m->at + 1;
            break;
        }
        case OP_call:
            r[it->d] = (uint32_t)m->at + 1;                     /* d: where this function remembers where to go back to */
            m->asker = m->at;
            m->at = it->b;
            break;
        case OP_ret: m->at = m->asker = I(a); break;
        case OP_each: begin_each(m, it, r); break;
        case OP_done: r = next_row(m); break;
        case OP_core:                                           /* -1: everyone waits until all are done */
            if (I(a) < 0) {
                meet(m, 0);
                m->turning = 0;
            } else if (!m->turning) {
                meet(m, 0);
                m->turning = 1;
            }
            m->home = m->core = I(a) < 0 ? 0 : I(a) % m->cores;
            m->at++;
            break;
        case OP_search: search(m, &m->memories[it->a], it->line); m->at++; break;
        case OP_touching: {
            const memory *of = &m->memories[it->a];
            int32_t at = of->begins[I(b)] + I(c);
            SET(at < of->begins[I(b) + 1] ? of->found[at] : -1);
        }
        case OP_begin: m->turns[it->a].count = 0; m->at++; break;
        case OP_give: {
            turns *all = &m->turns[it->a];
            if (all->count == all->room) {
                all->room = all->room * 2 + 64;
                all->items = get_room(all->items, (size_t)all->room * sizeof *all->items);
            }
            float x = F(b) + 0.0f;
            uint32_t bits = x == x ? bits_of(x) : 0x7fc00000u;
            all->items[all->count++] = (number){bits >> 31 ? ~bits : bits | 0x80000000u, I(c)};
            m->at++;
            break;
        }
        case OP_sort: qsort(m->turns[it->a].items, (size_t)m->turns[it->a].count, sizeof(number), by_number); m->at++; break;
        case OP_turn: SET(I(b) < m->turns[it->a].count ? m->turns[it->a].items[I(b)].at : -1);
        case OP_inside:
            if (I(a) < 0 || I(a) >= I(b)) {
                wrong(m, I(a), I(b), it->c);
                break;
            }
            m->at++;
            break;
        case OP_tell: {                                         /* the values are in the next three */
            if (m->told_count < MOST_TOLD) {
                told *one = &m->told[m->told_count++];
                *one = (told){it->a, it->b, {0}};
                const step *more = &m->steps[m->at + 1];
                one->values[0] = r[more->a];
                one->values[1] = r[more->b];
                one->values[2] = r[more->c];
            }
            m->at += 2;
            break;
        }
        case OP_piece:                                          /* 1: a number. 2: a text, and b is how long */
            if (m->told_count < MOST_TOLD) {
                m->told[m->told_count++] = (told){-1, it->c, {R(a), R(b), 0}};
            }
            m->at++;
            break;
        case OP_load:
        case OP_ahead:                                          /* load ... meanwhile: vm.py keeps the name, and reads it at landed */
        case OP_landed:
        case OP_save: m->status = ASKS; break;
        case OP_addtext: {
            memory *to = &m->memories[it->a];
            int32_t count = I(c);
            if (count > to->room - to->count) {
                wrong(m, it->a, to->room, 0);
                break;
            }
            memcpy(m->data + to->at + to->count, m->data + R(b), (size_t)count);
            for (int32_t i = 0; i < count; i++) {
                watched(m, to->first_column, to->count + i, true, it->line);
            }
            to->count += count;
            m->at++;
            break;
        }
        case OP_broken: wrong(m, it->a, I(b), 0); break;        /* b: where the question came from */
        case OP_stop:
        case OP_stopwith:                                       /* a: the memory of bytes with the words */
        case OP_cannot: wrong(m, it->a, 0, 0); break;
        case OP_outside: m->asked[it->a]++; m->on_trip = m->could_trip = 0; SET(it->d ? m->answers[it->a] : 0);
        default: wrong(m, -1, it->op, 0); break;
        }
        if (m->watches && !m->each_gpu && it->op != OP_core && it->op != OP_halt && it->op != OP_each && it->op != OP_done) {
            passes(m, it, core, copy);
        }
        if (m->trace_room && m->total > m->trace_from && m->trace_count < m->trace_room && it->op != OP_more && it->op != OP_halt) {
            m->trace[m->trace_count++] = (seen){here, core, row, m->level, m->timings[core].retired};
        }
    }
#if defined(__aarch64__)
    __asm__ volatile("msr fpcr, %0" : : "r"(how));
#endif
    return m->status;
}

uint32_t vm_get(const machine *m, int32_t col, int32_t row) { return load(m, col, row); }
void vm_put(machine *m, int32_t col, int32_t row, uint32_t value) { store(m, col, row, value); }
