/* Runs a program that is not a game: start() does everything, and then it is done. ./plexi run */
#include GAME_HEADER
#include "outside.h"

#define JOINED_(a, b) a##b
#define JOINED(a, b) JOINED_(a, b)

int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes, (void)count; }

int main(void)
{
    JOINED(GAME, _start)();
    return 0;
}
