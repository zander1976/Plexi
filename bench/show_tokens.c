/* Runs the lexer written in plexi and prints what it found, one token per line. */
#include "lexer.h"
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc != 2) {
        return 2;
    }
    lexer_read((text){(const uint8_t *)argv[1], (int32_t)strlen(argv[1])});
    progress now = lexer_now_get(0);
    if (now.trouble) {
        printf("trouble %d %d\n", now.trouble, now.line);
        return 0;
    }
    for (int32_t i = 0; i < lexer_tokens_count(); i++) {
        token t = lexer_tokens_get(i);
        printf("%d %d ", t.kind, t.line);
        for (int32_t at = t.start; at < t.start + t.length; at++) {
            putchar(lexer_source_get(at));
        }
        putchar('\n');
    }
    return 0;
}
