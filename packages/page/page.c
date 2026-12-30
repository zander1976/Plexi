/* Letters to where a program says things. */
#include <stdio.h>
#include "outside.h"
#include "outside_page.h"

void page_print(const uint8_t *all, int32_t count)
{
    host_seen(all, (size_t)count);
    fwrite(all, 1, (size_t)count, stdout);
    fflush(stdout);
}
