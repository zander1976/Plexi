/* Letters to where a program says things. */
#include <stdio.h>
#include <time.h>
#include "outside.h"
#include "outside_page.h"

void page_print(const uint8_t *all, int32_t count)
{
    host_seen(all, (size_t)count);
    fwrite(all, 1, (size_t)count, stdout);
    fflush(stdout);
}

int32_t page_next_letter(void)
{
    return getchar();
}

int32_t page_milliseconds(void)
{
    static double first = -1;
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    double here = (double)now.tv_sec * 1e3 + (double)now.tv_nsec / 1e6;
    first = first < 0 ? here : first;
    return (int32_t)(here - first);
}
