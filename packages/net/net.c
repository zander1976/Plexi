/* One other computer, over UDP. */
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>
#include "outside.h"
#include "outside_net.h"

enum { MOST = 80, MARK = 0x78656c70 };              /* "plex" */
typedef struct { uint32_t mark, from, count; packet all[MOST]; } parcel;
_Static_assert(sizeof(packet) == 16, "a packet is four numbers");

static int line = -1;
static struct sockaddr_in other;
static int port;
static uint32_t me;
static bool knows_port;                             /* two programs on one computer cannot have the same one */
static parcel in;
static uint32_t next_in;

int32_t net_open(const char *who, int32_t wanted)
{
    if (line >= 0) {
        close(line);
    }
    knows_port = false;
    in.count = next_in = 0;
    memset(&other, 0, sizeof other);
    other.sin_family = AF_INET;
    if (wanted < 1024 || wanted > 65000 || inet_pton(AF_INET, who, &other.sin_addr) != 1) {
        return 0;
    }
    line = socket(AF_INET, SOCK_DGRAM, 0);
    struct sockaddr_in here = {.sin_family = AF_INET};
    bool is_near = ntohl(other.sin_addr.s_addr) >> 24 == 127;
    here.sin_addr.s_addr = is_near ? htonl(INADDR_LOOPBACK) : htonl(INADDR_ANY);       /* only this computer, if that is all we need */
    port = wanted;
    for (int mine = wanted; mine <= wanted + 1; mine++) {
        here.sin_port = htons((uint16_t)mine);
        if (line >= 0 && bind(line, (struct sockaddr *)&here, sizeof here) == 0) {
            fcntl(line, F_SETFL, O_NONBLOCK);
            me = arc4random() >> 1 | 1;
            return (int32_t)me;
        }
    }
    if (line >= 0) {
        close(line);
    }
    line = -1;
    return 0;
}

void net_send(const packet *all, int32_t count)
{
    parcel out = {.mark = MARK, .from = me, .count = (uint32_t)count};
    if (line < 0 || count < 1) {
        return;
    }
    if (count > MOST) {
        fprintf(stderr, "net: %d packets at once is too much, %d is the most\n", count, MOST);
        exit(1);
    }
    memcpy(out.all, all, (size_t)count * sizeof *all);
    for (int to = port; to <= port + 1; to++) {     /* until we heard something, it can be at either of two doors */
        if (!knows_port) {
            other.sin_port = htons((uint16_t)to);
        }
        sendto(line, &out, sizeof out - sizeof out.all + (size_t)count * sizeof *all, 0, (struct sockaddr *)&other, sizeof other);
        if (knows_port) {
            break;
        }
    }
    if (host_rehearses) {
        usleep(500);                                /* nobody looks, but the other one needs time */
    }
}

bool net_next(void)
{
    while (++next_in >= in.count) {
        struct sockaddr_in from;
        socklen_t size = sizeof from;
        ssize_t got = line < 0 ? -1 : recvfrom(line, &in, sizeof in, 0, (struct sockaddr *)&from, &size);
        next_in = UINT32_MAX;                       /* so the next one is 0 */
        if (got < 0) {
            in.count = 0;
            next_in = 0;
            return false;
        }
        bool is_right = (size_t)got >= sizeof in - sizeof in.all && in.mark == MARK && in.from != me && in.count >= 1 && in.count <= MOST &&
                        (size_t)got == sizeof in - sizeof in.all + in.count * sizeof *in.all && from.sin_addr.s_addr == other.sin_addr.s_addr;
        if (!is_right) {
            in.count = 0;                           /* from somebody else, or from myself: both doors can be mine */
            continue;
        }
        other.sin_port = from.sin_port;
        knows_port = true;
        next_in = 0;
        return true;
    }
    return true;
}

int32_t net_part(int32_t which)
{
    const packet *one = next_in < in.count ? &in.all[next_in] : NULL;
    return !one ? 0 : which == 0 ? one->kind : which == 1 ? one->a : which == 2 ? one->b : which == 3 ? one->c : 0;
}
