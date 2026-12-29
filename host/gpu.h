/* What a program written in tiny asks of a GPU. gpu.m does it with Metal. Another GPU would need another file like that. */
#pragma once
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct { void *start; size_t size; } gpu_memory_;       /* starts at a page, and is a number of whole pages */

typedef struct {
    const char *name;
    bool is_apart;              /* what is new goes in `apart` first, and only gets its place if nothing went wrong */
    int32_t rows, looks;        /* how many, and how many others each of them looks at */
    const void *given;
    size_t given_size;
    const gpu_memory_ *memories;
    int count;
    gpu_memory_ apart;
} gpu_work_;

bool gpu_ready_(const char *code, bool waits);                  /* the first time this starts building it, next to everything else */
bool gpu_run_(const char *code, const gpu_work_ *work);         /* false: nothing has changed */
void gpu_stop_(void);
extern atomic_int gpu_trips_;       /* how often it did something, for tests */
