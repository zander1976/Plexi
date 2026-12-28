
/* Loads all memory from a file that may come from another version of the program. The file says what
 * was in it, so everything finds its place by name: memory by its name, and fields by theirs.
 * New fields are 0, new memory is left as it is, and what no longer exists is skipped.
 *
 * What was in it looks like this:   everything {room 200 {int kind, vec3 position} bodies, 1 int score} */

typedef struct {
    const char *name, *shape;
    int32_t least, most;                                    /* how many there can be */
    size_t each;
    void (*set)(const uint8_t *items, int32_t count);
} memory_;

typedef struct { const char *at; size_t length; } word_;

static bool same_word_(word_ a, word_ b)
{
    return a.length == b.length && memcmp(a.at, b.at, a.length) == 0;
}

static word_ take_word_(const char **text)
{
    word_ word = {*text, 0};
    while ((**text >= 'a' && **text <= 'z') || (**text >= 'A' && **text <= 'Z') || (**text >= '0' && **text <= '9') ||
           **text == '_') {
        (*text)++;
    }
    word.length = (size_t)(*text - word.at);
    return word;
}

static bool take_(const char **text, const char *wanted)
{
    size_t length = strlen(wanted);
    if (strncmp(*text, wanted, length) != 0) {
        return false;
    }
    *text += length;
    return true;
}

/* Steps over a type, and says how many bytes it is. 0 if this is not a type. */
static size_t take_type_(const char **text, int depth)
{
    static const struct { const char *name; size_t size; } basic[] = {{"int", 4}, {"float", 4}, {"bool", 4}, {"vec3", 12}, {"byte", 1}};
    if (!take_(text, "{")) {
        word_ word = take_word_(text);
        for (size_t i = 0; i < sizeof basic / sizeof *basic; i++) {
            if (same_word_(word, (word_){basic[i].name, strlen(basic[i].name)})) {
                return basic[i].size;
            }
        }
        return 0;
    }
    size_t total = 0;
    do {
        size_t size = depth < 50 ? take_type_(text, depth + 1) : 0;
        if (size == 0 || !take_(text, " ") || take_word_(text).length == 0) {
            return 0;
        }
        total += size;
    } while (take_(text, ", "));
    return take_(text, "}") ? total : 0;
}

/* Gives the next field of a layout. Start with text just after the {. */
static bool next_field_(const char **text, const char **type, word_ *name, size_t *at, size_t *size)
{
    if (**text == '}') {
        return false;
    }
    take_(text, ", ");
    *at += *size;
    *type = *text;
    *size = take_type_(text, 0);
    take_(text, " ");
    *name = take_word_(text);
    return true;
}

/* Copies what both know. What is new was already 0. */
static void convert_(const char *new_type, uint8_t *to, const char *old_type, const uint8_t *from, bool is_first, const char *shown)
{
    if (*new_type != '{' && *old_type != '{') {
        word_ is = take_word_(&new_type), was = take_word_(&old_type), whole = {"int", 3}, broken = {"float", 5}, yes_or_no = {"bool", 4};
        if (same_word_(is, was)) {
            const char *type = is.at;
            memcpy(to, from, take_type_(&type, 0));
        } else if ((same_word_(is, yes_or_no) && same_word_(was, whole)) || (same_word_(is, whole) && same_word_(was, yes_or_no))) {
            int32_t number;
            memcpy(&number, from, sizeof number);
            memcpy(to, &(int32_t){same_word_(is, whole) ? number : number != 0}, sizeof number);
        } else if (same_word_(is, broken) && same_word_(was, whole)) {
            int32_t number;
            memcpy(&number, from, sizeof number);
            memcpy(to, &(float){(float)number}, sizeof(float));
        } else if (same_word_(is, whole) && same_word_(was, broken)) {
            float number;
            memcpy(&number, from, sizeof number);
            memcpy(to, &(int32_t){number > -2e9f && number < 2e9f ? (int32_t)number : 0}, sizeof(int32_t));
        }
        return;
    }
    if (*new_type != *old_type) {
        return;
    }
    const char *type, *was_type, *fields = new_type + 1;
    word_ name, was;
    for (size_t at = 0, size = 0; next_field_(&fields, &type, &name, &at, &size);) {
        const char *old_fields = old_type + 1;
        bool found = false;
        for (size_t was_at = 0, was_size = 0; !found && next_field_(&old_fields, &was_type, &was, &was_at, &was_size);) {
            found = same_word_(name, was);
            if (found) {
                convert_(type, to + at, was_type, from + was_at, is_first, shown);
            }
        }
        if (!found && is_first) {
            fprintf(stderr, "%s.%.*s is new, so it is 0\n", shown, (int)name.length, name.at);
        }
    }
}

/* Goes through a file with everything. The first time only to see if all of it is right, then to use it. */
static int go_through_(const char *shape, const uint8_t *data, const uint8_t *end, const memory_ *all, int count, bool use)
{
    int known = 0;
    if (!take_(&shape, "everything {")) {
        return -1;
    }
    do {
        take_(&shape, "room ");
        word_ most = take_word_(&shape);
        bool good = most.length > 0 && take_(&shape, " ");
        const char *type = shape;
        size_t each = good ? take_type_(&shape, 0) : 0;
        size_t type_length = (size_t)(shape - type);
        good = each > 0 && take_(&shape, " ");
        word_ name = take_word_(&shape);
        int32_t items;
        if (!good || name.length == 0 || (size_t)(end - data) < sizeof items) {
            return -1;
        }
        memcpy(&items, data, sizeof items);
        data += sizeof items;
        if (items < 0 || (size_t)(end - data) / each < (size_t)items) {
            return -1;
        }
        for (int i = 0; i < count; i++) {
            const memory_ *here = &all[i];
            if (!same_word_(name, (word_){here->name, strlen(here->name)})) {
                continue;
            }
            known++;
            if (!use) {
                break;
            }
            int32_t kept = items < here->most ? items : here->most;
            if (kept < items) {
                fprintf(stderr, "%s has only room for %d now, so %d are gone\n", here->name, kept, items - kept);
            }
            if (strlen(here->shape) == type_length && memcmp(type, here->shape, type_length) == 0) {
                here->set(data, kept);
                break;
            }
            uint8_t *made = calloc((size_t)kept + 1, here->each);
            if (!made) {
                fprintf(stderr, "not enough memory to load %s\n", here->name);
                exit(1);
            }
            for (int32_t row = 0; row < kept; row++) {
                convert_(here->shape, made + (size_t)row * here->each, type, data + (size_t)row * each, row == 0, here->name);
            }
            here->set(made, kept);
            free(made);
            break;
        }
        data += (size_t)items * each;
    } while (take_(&shape, ", "));
    return strcmp(shape, "}") == 0 && data == end ? known : -1;
}

MAYBE static bool load_everything_(const piece_ *pieces, int count, const memory_ *all, int memories, const char *where)
{
    size_t got;
    uint8_t *data = read_file_(pieces, count, INT32_MAX, &got);
    if (!data) {
        return false;
    }
    int known = -1;
    size_t start = strlen(MADE_BY_);
    char *shape = (char *)data + start;
    uint8_t *line = got > start && memcmp(data, MADE_BY_, start) == 0 ? memchr(shape, '\n', got - start) : NULL;
    const uint8_t *end = data + got;
    int32_t size;
    if (line && (size_t)(end - line) > sizeof size) {
        *line = 0;
        memcpy(&size, line + 1, sizeof size);
        const uint8_t *items = line + 1 + sizeof size;
        known = size == end - items ? go_through_(shape, items, end, all, memories, false) : -1;
        if (known > 0) {
            go_through_(shape, items, end, all, memories, true);
        }
    }
    if (known <= 0) {
        fprintf(stderr, "%s: this file is %s\n", where, known == 0 ? "from another program" : "damaged");
    }
    free(data);
    return known > 0;
}
