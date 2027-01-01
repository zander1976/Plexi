
/* Moves memory to and from files.
 *
 * Bytes are kept as they are. Anything else starts with a line that says what one item looks like, like
 * {int kind, vec3 position}, then how many there are, then the items. They are always one item after
 * another, however they are packed in memory. So changing the packing never makes a file useless, and
 * a file that was made for other fields is never mistaken for this. */
#include <stddef.h>

enum { LONGEST_NAME_ = 4096 };
static const char MADE_BY_[] = "made by plexi\n";

typedef struct {                /* file names are made of these: "levels/", 3, ".txt" */
    text words;
    int32_t number;
    bool is_number;
} piece_;

static bool file_name_(char *name, const piece_ *pieces, int count)
{
    size_t length = 0;
    for (int i = 0; i < count; i++) {
        char digits[16];
        text words = pieces[i].words;
        if (pieces[i].is_number) {
            words = (text){(const uint8_t *)digits, snprintf(digits, sizeof digits, "%d", pieces[i].number)};
        }
        if (length + (size_t)words.count + sizeof ".new" > LONGEST_NAME_ || memchr(words.start, 0, (size_t)words.count)) {
            return false;
        }
        memcpy(name + length, words.start, (size_t)words.count);
        length += (size_t)words.count;
    }
    name[length] = 0;
    return length > 0;
}

/* load given from arguments: a file whose name is empty, made of the words the program was started with, each with a newline behind it.
 * host/run.c knows them. Where nobody does, there are none */
__attribute__((weak)) int host_argument_count;
__attribute__((weak)) char **host_arguments;

static uint8_t *arguments_(size_t most, size_t *got)
{
    size_t size = 0;
    for (int i = 1; i < host_argument_count; i++) {
        size += strlen(host_arguments[i]) + 1;
    }
    uint8_t *data = size <= most ? malloc(size + 1) : NULL;
    if (data) {
        *got = 0;
        for (int i = 1; i < host_argument_count; i++) {
            size_t length = strlen(host_arguments[i]);
            memcpy(data + *got, host_arguments[i], length);
            data[*got + length] = '\n';
            *got += length + 1;
        }
        data[size] = 0;
    }
    return data;
}

/* The whole file, or NULL if it is missing, unreadable or bigger than most. */
static uint8_t *read_file_(const piece_ *pieces, int count, size_t most, size_t *got)
{
    bool is_arguments = true;
    for (int i = 0; i < count; i++) {
        is_arguments = is_arguments && !pieces[i].is_number && pieces[i].words.count == 0;
    }
    if (is_arguments) {
        return arguments_(most, got);
    }
    char name[LONGEST_NAME_];
    FILE *file = file_name_(name, pieces, count) ? fopen(name, "rb") : NULL;
    long size = file && fseek(file, 0, SEEK_END) == 0 ? ftell(file) : -1;
    uint8_t *data = NULL;
    if (size >= 0 && (unsigned long)size <= most && fseek(file, 0, SEEK_SET) == 0) {
        data = malloc((size_t)size + 1);
    }
    if (data) {
        *got = fread(data, 1, (size_t)size + 1, file);
        data[size] = 0;         /* so the lines at the start can be read as text */
        if (*got != (size_t)size || ferror(file)) {
            free(data);
            data = NULL;
        }
    }
    if (file) {
        fclose(file);
    }
#ifdef PLEXI_TAPE_
    data = tape_file_(name, data, got);
#endif
    return data;
}

/* Returns the items, to be given to free, or NULL. There must be from least to most of them.
 * shape says what an item looks like. It is NULL for bytes. */
MAYBE static uint8_t *load_(const piece_ *pieces, int count, const char *shape, size_t each, int32_t least,
                            int32_t most, int32_t *found, const char *where)
{
    size_t start = shape ? strlen(MADE_BY_) + strlen(shape) + 1 + sizeof *found : 0, got;
    uint8_t *data = read_file_(pieces, count, start + (size_t)most * each, &got);
    if (!data) {
        return NULL;
    }
    *found = (int32_t)got;
    if (shape) {
        size_t line = strlen(MADE_BY_), shape_length = strlen(shape);
        bool fits = got >= start && memcmp(data, MADE_BY_, line) == 0 &&
                    memcmp(data + line, shape, shape_length) == 0 && data[line + shape_length] == '\n';
        if (!fits) {            /* this is worth saying, because the file is there */
            fprintf(stderr, "%s: this file was not saved from %s\n", where, shape);
            free(data);
            return NULL;
        }
        memcpy(found, data + start - sizeof *found, sizeof *found);
        if (*found < 0 || got - start != (size_t)*found * each) {
            fprintf(stderr, "%s: this file is damaged\n", where);
            free(data);
            return NULL;
        }
        memmove(data, data + start, got - start);
    }
    if (*found < least || *found > most) {
        free(data);
        return NULL;
    }
    return data;
}

/* load numbers from "model" after 8: the bytes behind the first 8 go straight into memory, as they are. As many as there are, or as fit.
 * Nothing changes if there is no such file, or if it is not that long. */
MAYBE static bool load_from_(const char *name, int64_t after, void *into, size_t each, int32_t most, bool is_room, int32_t *found);

MAYBE static bool load_after_(const piece_ *pieces, int count, int64_t after, void *into, size_t each, int32_t most, bool is_room, int32_t *found)
{
    char name[LONGEST_NAME_];
    return file_name_(name, pieces, count) && load_from_(name, after, into, each, most, is_room, found);
}

MAYBE static bool load_from_(const char *name, int64_t after, void *into, size_t each, int32_t most, bool is_room, int32_t *found)
{
    FILE *file = fopen(name, "rb");
    off_t size = file && fseeko(file, 0, SEEK_END) == 0 ? ftello(file) : -1, many = 0;
    bool good = after >= 0 && size >= after && fseeko(file, after, SEEK_SET) == 0;
    if (good) {
        many = (size - after) / (off_t)each;
        many = many > most ? most : many;
    }
#ifdef PLEXI_TAPE_
    size_t got = (size_t)many * each;
    uint8_t *data = good ? malloc(got + 1) : NULL;
    if (data && fread(data, 1, got, file) != got) {
        free(data);
        data = NULL;
    }
    data = tape_file_(name, data, &got);
    good = data != NULL;
    if (good) {
        many = (off_t)(got / each);
        memcpy(into, data, got);
        free(data);
    }
#else
    good = good && fread(into, each, (size_t)many, file) == (size_t)many;
#endif
    if (file) {
        fclose(file);
    }
    if (good && is_room) {
        *found = (int32_t)many;
    }
    return good;
}

/* load pictures from "train" after next meanwhile { ... } otherwise { }: the file comes into the other half of the memory on a thread of its own,
 * while the program goes on with the half that it has. ahead_landed_ waits for it. The compiler has made sure that nobody touches that other half
 * in between, and that nothing is saved. -DPLEXI_AHEAD=0 reads it only when it is needed, to compare. A tape reads it then too, to keep it */
#ifndef PLEXI_AHEAD
#if defined(PLEXI_TAPE_) || defined(__wasm__)
#define PLEXI_AHEAD 0
#else
#define PLEXI_AHEAD 1
#endif
#endif
#if PLEXI_AHEAD
#include <pthread.h>
#endif

typedef struct {
    char name[LONGEST_NAME_];
    bool is_named, is_good, is_busy;
    int64_t after;
    void *into;
    size_t each;
    int32_t most, found;
#if PLEXI_AHEAD
    pthread_t thread;
#endif
} ahead_;

static void *ahead_read_(void *job)
{
    ahead_ *it = job;
    it->is_good = it->is_named && load_from_(it->name, it->after, it->into, it->each, it->most, true, &it->found);
    return NULL;
}

MAYBE static void ahead_start_(ahead_ *it, const piece_ *pieces, int count, int64_t after, void *into, size_t each, int32_t most)
{
    it->is_named = file_name_(it->name, pieces, count);
    it->after = after;
    it->into = into;
    it->each = each;
    it->most = most;
    it->found = 0;
    it->is_busy = false;
#if PLEXI_AHEAD
    it->is_busy = pthread_create(&it->thread, NULL, ahead_read_, it) == 0;
#endif
}

MAYBE static bool ahead_landed_(ahead_ *it, int32_t *found)
{
#if PLEXI_AHEAD
    if (it->is_busy) {
        pthread_join(it->thread, NULL);
    } else
#endif
    ahead_read_(it);
    it->is_busy = false;
    if (it->is_good) {
        *found = it->found;
    }
    return it->is_good;
}

/* Everything goes in a new file first, that takes the name of the old one when it is complete.
 * So whatever goes wrong, there is always one good file. */
MAYBE static FILE *save_start_(char *name, const piece_ *pieces, int count, const char *shape, int32_t items)
{
    if (!file_name_(name, pieces, count)) {
        return NULL;
    }
    char new_name[LONGEST_NAME_];
    snprintf(new_name, sizeof new_name, "%.*s.new", LONGEST_NAME_ - 5, name);
#ifdef PLEXI_TAPE_
    FILE *file = fopen(tape_does_() == TAPE_PLAYS_ ? "/dev/null" : new_name, "wb");      /* a tape never changes your files */
#else
    FILE *file = fopen(new_name, "wb");
#endif
    if (file && shape) {
        fprintf(file, "%s%s\n", MADE_BY_, shape);
        fwrite(&items, sizeof items, 1, file);
    }
    return file;
}

static bool save_done_(const char *name, FILE *file)
{
    if (!file) {
        return false;
    }
    char new_name[LONGEST_NAME_];
    snprintf(new_name, sizeof new_name, "%.*s.new", LONGEST_NAME_ - 5, name);
    bool good = !ferror(file);
    good = fclose(file) == 0 && good;
    good = good && rename(new_name, name) == 0;
    if (!good) {
        remove(new_name);
    }
    return good;
}

MAYBE static bool save_end_(const char *name, FILE *file)
{
#ifdef PLEXI_TAPE_
    int32_t good = 0;
    if (tape_does_() != TAPE_PLAYS_) {
        good = save_done_(name, file);
    } else if (file) {
        fclose(file);
    }
    tape_hear_(tape_name_(name, strlen(name), TAPE_NAME_("save ")), &good, sizeof good);
    return good != 0;
#else
    return save_done_(name, file);
#endif
}
