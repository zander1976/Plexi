/* What the C code of a package can know about the host. */
#ifndef HOST_OUTSIDE_H
#define HOST_OUTSIDE_H
#include <stddef.h>
#include <stdint.h>

extern int host_rehearses;          /* 0 if someone plays. Otherwise how many frames there will be, and nobody is there:
                                     * input is made up, always the same, and there is no sound */
extern const char *host_picture;    /* where the last frame of a rehearsal goes, or NULL */
extern const char *host_wrong;      /* what is wrong with the newest version of the game, or "" */

void host_seen(const void *bytes, size_t count);    /* whatever goes out, so two rehearsals can be compared */

#endif
