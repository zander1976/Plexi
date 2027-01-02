/* Where every field of a game is, written by the compiler for report.py, and who uses that. */
#ifndef HOST_MEMORY_H
#define HOST_MEMORY_H
#include <stdbool.h>
#include <stddef.h>

typedef struct {
    const char *name;           /* physics.bodies.position */
    const void *start;
    size_t size, each;          /* all of it, and from one item to the next */
    size_t offset, width;       /* where the field is in an item */
} memory_field;

extern memory_field memory_map[];      /* a big memory gets its start when the program starts */
extern const int memory_map_count;
void memory_watch(bool on);
void memory_report(void);

#endif
