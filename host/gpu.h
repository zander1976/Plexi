/* What a program written in plexi asks of a GPU. gpu.m does it with Metal, and gpu_vulkan.c with Vulkan. */
#pragma once
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct { void *start; size_t size; } gpu_memory_;       /* starts at a page, and is a number of whole pages */

typedef struct {
    const char *name;
    bool is_apart;              /* what is new goes in `apart` first, and only gets its place if nothing went wrong */
    int32_t rows;
    const void *given;
    size_t given_size;
    const gpu_memory_ *memories;
    int count;
    gpu_memory_ apart;
    bool can_again;             /* it does not look at what was there, so if it stops halfway the cores can do it all again */
    bool is_listed;             /* there are too many memories to hand over one by one, so it gets one list that says where they are */
    bool goes_along;            /* it need not wait for the ones before it since the last that waits (PLAN 21o): it does not touch what they write,
                                   and does not write what they touch. If one of them goes wrong, the cores do all of those again */
} gpu_work_;
/* How many were done before a trip went wrong is counted from the first of those that went along with each other */

bool gpu_ready_(const char *code, bool waits);                  /* the first time this starts building it, next to everything else */
/* One trip: begin, add as much as you want, end. Nothing happens before the end, and then all of it in this order. */
void gpu_begin_(void);
void gpu_add_(const char *code, const gpu_work_ *work);
int32_t gpu_end_(void);                                         /* how many were done before one went wrong. INT32_MAX is all */
void gpu_stop_(void);
extern atomic_int gpu_trips_;       /* how many changes it made, for tests */
extern atomic_int gpu_journeys_;    /* and in how many trips */
