
/* Moves memory to and from files.
 *
 * Bytes are kept as they are. Anything else starts with a line that says what one item looks like, like
 * {int kind, vec3 position}, then how many there are, then the items. They are always one item after
 * another, however they are packed in memory. So changing the packing never makes a file useless, and
 * a file that was made for other fields is never mistaken for this. */
#include <stddef.h>

enum { LONGEST_NAME_ = 4096 };
static const char MADE_BY_[] = "made by tiny\n";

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

/* The whole file, or NULL if it is missing, unreadable or bigger than most. */
static uint8_t *read_file_(const piece_ *pieces, int count, size_t most, size_t *got)
{
    char name[LONGEST_NAME_];
    FILE *file = file_name_(name, pieces, count) ? fopen(name, "rb") : NULL;
    uint8_t *data = file ? malloc(most + 1) : NULL;
    if (data) {
        *got = fread(data, 1, most + 1, file);
        if (*got > most || ferror(file)) {
            free(data);
            data = NULL;
        }
    }
    if (file) {
        fclose(file);
    }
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

/* Everything goes in a new file first, that takes the name of the old one when it is complete.
 * So whatever goes wrong, there is always one good file. */
MAYBE static FILE *save_start_(char *name, const piece_ *pieces, int count, const char *shape, int32_t items)
{
    if (!file_name_(name, pieces, count)) {
        return NULL;
    }
    char new_name[LONGEST_NAME_];
    snprintf(new_name, sizeof new_name, "%.*s.new", LONGEST_NAME_ - 5, name);
    FILE *file = fopen(new_name, "wb");
    if (file && shape) {
        fprintf(file, "%s%s\n", MADE_BY_, shape);
        fwrite(&items, sizeof items, 1, file);
    }
    return file;
}

MAYBE static bool save_end_(const char *name, FILE *file)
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

/* Steps over one group in a file with everything. False if that cannot be right. */
MAYBE static bool skip_(const uint8_t **data, const uint8_t *end, int32_t least, int32_t most, size_t each)
{
    int32_t count;
    if ((size_t)(end - *data) < sizeof count) {
        return false;
    }
    memcpy(&count, *data, sizeof count);
    *data += sizeof count;
    if (count < least || count > most || (size_t)(end - *data) < (size_t)count * each) {
        return false;
    }
    *data += (size_t)count * each;
    return true;
}
