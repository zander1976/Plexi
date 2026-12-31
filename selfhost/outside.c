/* What host/outside.h promises to the C of a package, for a program that our own compiler made: nobody rehearses, and nobody looks. host/run.c says the same for ./plexi run */
#include "outside.h"

int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes, (void)count; }
