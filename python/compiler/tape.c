
/* Everything that comes in goes past here, so it can be kept on a tape and played back.
 *
 * What comes in is: answers from outside, files, and how long a frame took. There is nothing else, because plexi has no other doors.
 * So if a tape plays, the same things happen again, exactly. After each frame the tape has a number for every memory that
 * changed. That is how it knows, after you changed the program, whether it still does the same, and if not, in which frame it
 * was different for the first time, and which memory.
 *
 * PLEXI_RECORD=FILE keeps a tape, PLEXI_REPLAY=FILE plays one. Written after every answer, so a game that stops leaves a good tape. */
enum { TAPE_OFF_, TAPE_KEEPS_, TAPE_PLAYS_, TAPE_NOT_YET_ };
typedef struct { uint32_t question; int32_t size; const uint8_t *bytes; bool used; } tape_answer_;
typedef struct { uint64_t (*now)(void); const char *name; } tape_memory_;
extern const tape_memory_ tape_memories_[];         /* made by the compiler */
extern const int tape_memory_count_;

static const char TAPE_BEGINS_[] = "plexi tape 1\n";
static int tape_mode_ = TAPE_NOT_YET_;
static FILE *tape_;
static struct {
    uint8_t *bytes, *at, *end;
    tape_answer_ *answers;                          /* of this frame */
    int count, room, next;
    int frame, strangers;                           /* questions that the tape does not know */
    int names;                                      /* memories that the tape has */
    int *where;                                     /* and which one that is here, or -1 */
    uint64_t *hashes;                               /* what each memory of the tape should be */
    int *differs;                                   /* since which frame, for each memory here. -1 is never */
    bool is_done;
} deck_;
static uint64_t *tape_was_;

MAYBE static uint32_t tape_name_(const void *bytes, size_t size, uint32_t before)
{
    for (size_t i = 0; i < size; i++) {
        before = (before ^ ((const uint8_t *)bytes)[i]) * 16777619u;
    }
    return before;
}
#define TAPE_NAME_(name) tape_name_(name, sizeof name - 1, 2166136261u)

MAYBE static uint64_t tape_mix_(uint64_t hash, const void *bytes, size_t size)
{
    const uint8_t *at = bytes;
    for (; size >= 4; size -= 4, at += 4) {
        uint32_t word;
        memcpy(&word, at, 4);
        hash = (hash ^ word) * 0x9E3779B97F4A7C15u;
        hash ^= hash >> 32;
    }
    for (; size > 0; size--, at++) {
        hash = (hash ^ *at) * 0x9E3779B97F4A7C15u;
    }
    return hash;
}

static void tape_bad_(const char *what)
{
    fprintf(stderr, "tape: %s\n", what);
    exit(2);
}

static void tape_take_(void *to, size_t size)
{
    if ((size_t)(deck_.end - deck_.at) < size) {
        deck_.at = deck_.end;                       /* the game stopped while it was writing this */
        memset(to, 0, size);
        return;
    }
    memcpy(to, deck_.at, size);
    deck_.at += size;
}

static void tape_verdict_(void)
{
    int first = -1, many = 0;
    for (int i = 0; i < tape_memory_count_; i++) {
        if (deck_.differs[i] >= 0) {
            many++;
            first = first < 0 || deck_.differs[i] < deck_.differs[first] ? i : first;
        }
    }
    printf("tape: %d frames, ", deck_.frame);
    if (!deck_.is_done) {
        printf("and it stopped before the end of the tape, ");
    }
    if (first < 0) {
        printf("%s\n", "all the same");
    } else {
        printf("different from frame %d on:", deck_.differs[first]);
        for (int i = 0, shown = 0; i < tape_memory_count_ && shown < 8; i++) {
            if (deck_.differs[i] == deck_.differs[first]) {
                printf("%s %s", shown++ ? "," : "", tape_memories_[i].name);
            }
        }
        printf(". Different in the end or on the way: %d of %d memories\n", many, tape_memory_count_);
    }
    if (deck_.strangers) {
        printf("tape: %d questions were not on the tape, and got 0 as an answer\n", deck_.strangers);
    }
    fflush(stdout);
}

/* All answers of the next frame. */
static void tape_next_frame_(void)
{
    deck_.count = deck_.next = 0;
    for (uint8_t *at = deck_.at; at < deck_.end && *at != 'f';) {
        if (deck_.end - at < 9) {
            deck_.end = at;
            break;
        }
        tape_answer_ one = {.bytes = at + 9};
        memcpy(&one.question, at + 1, 4);
        memcpy(&one.size, at + 5, 4);
        if ((*at != 'a') || (one.size > 0 && deck_.end - one.bytes < one.size)) {
            deck_.end = at;                         /* half an answer: here the game stopped */
            break;
        }
        if (deck_.count == deck_.room) {
            deck_.room = deck_.room * 2 + 64;
            deck_.answers = realloc(deck_.answers, (size_t)deck_.room * sizeof *deck_.answers);
            if (!deck_.answers) {
                tape_bad_("not enough memory");
            }
        }
        deck_.answers[deck_.count++] = one;
        at += 9 + (one.size > 0 ? one.size : 0);
        deck_.at = at;
    }
}

static void tape_begin_(void)
{
    const char *keep = getenv("PLEXI_RECORD"), *play = getenv("PLEXI_REPLAY");
    tape_mode_ = keep && *keep ? TAPE_KEEPS_ : play && *play ? TAPE_PLAYS_ : TAPE_OFF_;
    if (tape_mode_ == TAPE_KEEPS_) {
        tape_ = fopen(keep, "wb");
        tape_was_ = calloc((size_t)tape_memory_count_ + 1, sizeof *tape_was_);
        if (!tape_ || !tape_was_) {
            tape_bad_("cannot write it");
        }
        fputs(TAPE_BEGINS_, tape_);
        fwrite(&tape_memory_count_, 4, 1, tape_);
        for (int i = 0; i < tape_memory_count_; i++) {
            fprintf(tape_, "%s\n", tape_memories_[i].name);
        }
    } else if (tape_mode_ == TAPE_PLAYS_) {
        FILE *file = fopen(play, "rb");
        long size = file && fseek(file, 0, SEEK_END) == 0 ? ftell(file) : -1;
        deck_.bytes = size >= 0 ? malloc((size_t)size + 1) : NULL;
        if (!deck_.bytes || fseek(file, 0, SEEK_SET) != 0 || fread(deck_.bytes, 1, (size_t)size, file) != (size_t)size) {
            tape_bad_("cannot read it");
        }
        fclose(file);
        deck_.at = deck_.bytes;
        deck_.end = deck_.bytes + size;
        size_t begins = strlen(TAPE_BEGINS_);
        if ((size_t)size < begins + 4 || memcmp(deck_.bytes, TAPE_BEGINS_, begins) != 0) {
            tape_bad_("this is not a tape");
        }
        deck_.at += begins;
        tape_take_(&deck_.names, 4);
        if (deck_.names < 0 || deck_.names > size) {
            tape_bad_("this tape is damaged");
        }
        deck_.where = calloc((size_t)deck_.names + 1, sizeof *deck_.where);
        deck_.hashes = calloc((size_t)deck_.names + 1, sizeof *deck_.hashes);
        deck_.differs = malloc(((size_t)tape_memory_count_ + 1) * sizeof *deck_.differs);
        if (!deck_.where || !deck_.hashes || !deck_.differs) {
            tape_bad_("not enough memory");
        }
        for (int i = 0; i < tape_memory_count_; i++) {
            deck_.differs[i] = -1;
        }
        for (int i = 0; i < deck_.names; i++) {
            uint8_t *line = memchr(deck_.at, '\n', (size_t)(deck_.end - deck_.at));
            if (!line) {
                tape_bad_("this tape is damaged");
            }
            *line = 0;
            deck_.where[i] = -1;
            for (int j = 0; j < tape_memory_count_; j++) {
                if (strcmp(tape_memories_[j].name, (char *)deck_.at) == 0) {
                    deck_.where[i] = j;
                }
            }
            deck_.at = line + 1;
        }
        tape_next_frame_();
        atexit(tape_verdict_);
    }
}

static inline int tape_does_(void)
{
    if (tape_mode_ == TAPE_NOT_YET_) {
        tape_begin_();
    }
    return tape_mode_;
}

static void tape_put_(uint32_t question, const void *bytes, int32_t size)
{
    fputc('a', tape_);
    fwrite(&question, 4, 1, tape_);
    fwrite(&size, 4, 1, tape_);
    if (size > 0) {
        fwrite(bytes, 1, (size_t)size, tape_);
    }
    fflush(tape_);
}

/* The next answer to this question, or NULL. A program that changed may ask things in another order. */
static const tape_answer_ *tape_find_(uint32_t question)
{
    for (int i = deck_.next; i < deck_.count; i++) {
        tape_answer_ *one = &deck_.answers[i];
        if (!one->used && one->question == question) {
            one->used = true;
            while (deck_.next < deck_.count && deck_.answers[deck_.next].used) {
                deck_.next++;
            }
            return one;
        }
    }
    deck_.strangers++;
    return NULL;
}

/* Something came in. Keep it, or put what is on the tape in its place. */
MAYBE static void tape_hear_(uint32_t question, void *value, size_t size)
{
    int does = tape_does_();
    if (does == TAPE_KEEPS_) {
        tape_put_(question, value, (int32_t)size);
    } else if (does == TAPE_PLAYS_) {
        const tape_answer_ *one = tape_find_(question);
        memset(value, 0, size);
        if (one && one->size == (int32_t)size) {
            memcpy(value, one->bytes, size);
        }
    }
}

/* A whole file came in, or NULL if there was none. Returns what the program has to use. */
MAYBE static uint8_t *tape_file_(const char *name, uint8_t *data, size_t *size)
{
    int does = tape_does_();
    uint32_t question = tape_name_(name, strlen(name), TAPE_NAME_("load "));
    if (does == TAPE_KEEPS_) {
        tape_put_(question, data, data ? (int32_t)*size : -1);
    } else if (does == TAPE_PLAYS_) {
        const tape_answer_ *one = tape_find_(question);
        free(data);
        data = one && one->size >= 0 ? malloc((size_t)one->size + 1) : NULL;
        if (data) {
            memcpy(data, one->bytes, (size_t)one->size);
            data[one->size] = 0;
            *size = (size_t)one->size;
        }
    }
    return data;
}

static void tape_frame_ends_(void)
{
    if (tape_mode_ == TAPE_KEEPS_) {
        int32_t many = 0;
        long at = ftell(tape_);
        fputc('f', tape_);
        fwrite(&many, 4, 1, tape_);
        for (int32_t i = 0; i < tape_memory_count_; i++) {
            uint64_t now = tape_memories_[i].now();
            if (now != tape_was_[i]) {
                tape_was_[i] = now;
                fwrite(&i, 4, 1, tape_);
                fwrite(&now, 8, 1, tape_);
                many++;
            }
        }
        fseek(tape_, at + 1, SEEK_SET);
        fwrite(&many, 4, 1, tape_);
        fseek(tape_, 0, SEEK_END);
        fflush(tape_);
    } else if (tape_mode_ == TAPE_PLAYS_) {
        if (deck_.at >= deck_.end || *deck_.at != 'f') {        /* the program stopped here when the tape was made */
            deck_.is_done = true;
            exit(0);
        }
        int32_t many = 0, which = 0;
        uint8_t mark;
        tape_take_(&mark, 1);
        tape_take_(&many, 4);
        for (int32_t i = 0; i < many; i++) {
            uint64_t hash = 0;
            tape_take_(&which, 4);
            tape_take_(&hash, 8);
            if (which >= 0 && which < deck_.names) {
                deck_.hashes[which] = hash;
            }
        }
        for (int i = 0; i < deck_.names; i++) {
            int here = deck_.where[i];
            if (here >= 0 && deck_.differs[here] < 0 && tape_memories_[here].now() != deck_.hashes[i]) {
                deck_.differs[here] = deck_.frame;
            }
        }
        deck_.frame++;
        tape_next_frame_();
        if (deck_.at >= deck_.end) {
            deck_.is_done = true;
        }
    }
}
