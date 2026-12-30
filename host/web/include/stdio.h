#pragma once
#include <stddef.h>
typedef struct web_file FILE;
extern FILE *const stderr;
enum { SEEK_SET, SEEK_CUR, SEEK_END };
FILE *fopen(const char *name, const char *how);
int fclose(FILE *file);
int ferror(FILE *file);
int fseek(FILE *file, long to, int from);
long ftell(FILE *file);
typedef long off_t;              /* files in a page are small */
#define fseeko fseek
#define ftello ftell
size_t fread(void *to, size_t size, size_t count, FILE *file);
size_t fwrite(const void *from, size_t size, size_t count, FILE *file);
int rename(const char *old, const char *new);
int remove(const char *name);
int fprintf(FILE *file, const char *format, ...) __attribute__((format(printf, 2, 3)));
int snprintf(char *room, size_t size, const char *format, ...) __attribute__((format(printf, 3, 4)));
