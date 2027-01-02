/* Runs kernels with Metal. The memory is the memory of the program itself, the GPU of a Mac can see that. So nothing is copied. */
#import <Metal/Metal.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include "gpu.h"

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_t builder;
atomic_int gpu_trips_, gpu_journeys_;
static atomic_int state;                /* 0 not asked, 1 busy, 2 ready, 3 there is no GPU, or it does not understand the code */
static id<MTLDevice> device;
static id<MTLCommandQueue> queue;
static id<MTLLibrary> library;
static NSMutableDictionary<NSString *, id<MTLComputePipelineState>> *kernels;
static NSMutableDictionary<NSNumber *, id<MTLBuffer>> *buffers;

/* -DPLEXI_GPU_FAST=1: what Metal does if we let it, to see what the same bits cost. NOT the same bits, on purpose. The compilers write the same Metal either way; here the two lines
   "#pragma METAL fp math_mode(safe)" and "#pragma METAL fp contract(off)" become comments, and the library is built fast. */
#ifndef PLEXI_GPU_FAST
#define PLEXI_GPU_FAST 0
#endif

static NSString *metal_source(const char *code)
{
    NSString *source = @(code);
    if (PLEXI_GPU_FAST) {
        for (NSString *pragma in @[@"#pragma METAL fp math_mode(safe)", @"#pragma METAL fp contract(off)"]) {
            source = [source stringByReplacingOccurrencesOfString:pragma withString:[@"// fast: " stringByAppendingString:pragma]];
        }
    }
    return source;
}

static void *build(void *code)
{
    @autoreleasepool {
        NSError *wrong = nil;
        MTLCompileOptions *options = [MTLCompileOptions new];
        options.mathMode = PLEXI_GPU_FAST ? MTLMathModeFast : MTLMathModeSafe;
        options.mathFloatingPointFunctions = PLEXI_GPU_FAST ? MTLMathFloatingPointFunctionsFast : MTLMathFloatingPointFunctionsPrecise;
        device = MTLCreateSystemDefaultDevice();
        library = [device newLibraryWithSource:metal_source((const char *)code) options:options error:&wrong];
        queue = [device newCommandQueue];
        kernels = [NSMutableDictionary new];
        buffers = [NSMutableDictionary new];
        bool good = library && queue && device.hasUnifiedMemory;
        for (NSString *name in good ? library.functionNames : @[]) {
            kernels[name] = [device newComputePipelineStateWithFunction:[library newFunctionWithName:name] error:&wrong];
            good = good && kernels[name];
        }
        if (!good) {
            fprintf(stderr, "no GPU for this program, so the cores do everything. %s\n", wrong ? wrong.localizedDescription.UTF8String : "");
        }
        atomic_store(&state, good ? 2 : 3);
    }
    return NULL;
}

bool gpu_ready_(const char *code, bool waits)
{
    int now = atomic_load(&state);
    if (now >= 2) {
        return now == 2;
    }
    pthread_mutex_lock(&lock);
    if (atomic_load(&state) == 0) {
        atomic_store(&state, 1);
        if (waits) {
            build((void *)code);
        } else if (pthread_create(&builder, NULL, build, (void *)code) != 0) {
            atomic_store(&state, 3);
        }
    }
    pthread_mutex_unlock(&lock);
    return atomic_load(&state) == 2;
}

static id<MTLBuffer> buffer_for(gpu_memory_ memory)
{
    pthread_mutex_lock(&lock);
    NSNumber *key = @((uintptr_t)memory.start);
    id<MTLBuffer> found = buffers[key];
    if (!found) {
        found = [device newBufferWithBytesNoCopy:memory.start length:memory.size options:MTLResourceStorageModeShared deallocator:nil];
        if (!found) {
            fprintf(stderr, "the GPU cannot look at a memory of %.2f GB, the most here is %.2f GB. With PLEXI_GPU=0 the cores do it\n",
                    (double)memory.size / 1073741824, (double)device.maxBufferLength / 1073741824);
            exit(1);
        }
        buffers[key] = found;
    }
    pthread_mutex_unlock(&lock);
    return found;
}

/* -DPLEXI_GPU_ALONG=0: every work waits for the one before it, as it was before PLAN 21o, to compare */
#ifndef PLEXI_GPU_ALONG
#define PLEXI_GPU_ALONG 1
#endif
#define DISPATCH_ (PLEXI_GPU_ALONG ? MTLDispatchTypeConcurrent : MTLDispatchTypeSerial)

/* Of this trip. Files that run together can each make their own. */
static _Thread_local struct {
    void *pool, *commands, *encoder, *wrong;
    const char *name;
    uint32_t count, waited;     /* the last that waited for those before it */
    uint32_t *waits, room;      /* of each work: the last that waited before it or with it */
    bool can_again;
} trip;

extern void *objc_autoreleasePoolPush(void);
extern void objc_autoreleasePoolPop(void *);

/* -DPLEXI_GPU_TIMES=1 says at the end how long the GPU worked for each `each`. Then every one is a journey of its own, so all together it takes longer. */
#ifndef PLEXI_GPU_TIMES
#define PLEXI_GPU_TIMES 0
#endif
#if PLEXI_GPU_TIMES
static NSMutableDictionary<NSString *, NSArray<NSNumber *> *> *times;

static void tell_times(void)
{
    double all = 0;
    for (NSString *name in times) {
        all += times[name][0].doubleValue;
    }
    fprintf(stderr, "%10s %8s %10s  the GPU, %.1f ms in all\n", "ms", "times", "ms each", all * 1000);
    for (NSString *name in [times keysSortedByValueUsingComparator:^(NSArray *a, NSArray *b) { return [b[0] compare:a[0]]; }]) {
        double took = times[name][0].doubleValue * 1000;
        fprintf(stderr, "%10.2f %8d %10.4f  %s\n", took, times[name][1].intValue, took / times[name][1].intValue, name.UTF8String);
    }
}

static void note_time(const char *name, double took)
{
    pthread_mutex_lock(&lock);
    if (!times) {
        times = [NSMutableDictionary new];
        atexit(tell_times);
    }
    NSArray<NSNumber *> *old = times[@(name)] ?: @[@0, @0];
    times[@(name)] = @[@(old[0].doubleValue + took), @(old[1].intValue + 1)];
    pthread_mutex_unlock(&lock);
}
#endif

void gpu_begin_(void)
{
    trip.pool = objc_autoreleasePoolPush();
    id<MTLBuffer> wrong = [device newBufferWithLength:4 options:MTLResourceStorageModeShared];
    id<MTLCommandBuffer> commands = [queue commandBuffer];
    *(uint32_t *)wrong.contents = 0;
    trip.encoder = (__bridge_retained void *)[commands computeCommandEncoderWithDispatchType:DISPATCH_];
    trip.commands = (__bridge_retained void *)commands;
    trip.wrong = (__bridge_retained void *)wrong;
    trip.count = trip.waited = 0;
}

void gpu_add_(const char *code, const gpu_work_ *work)
{
    (void)code;
    id<MTLComputeCommandEncoder> now = (__bridge id<MTLComputeCommandEncoder>)trip.encoder;
    uint32_t number = ++trip.count;
    trip.name = work->name;
    trip.can_again = work->is_apart || work->can_again;
    bool along = PLEXI_GPU_ALONG && work->goes_along && number > 1;
    bool waits = PLEXI_GPU_ALONG && number > 1 && !along;      /* the dispatches may overlap, so the ones that need those before them say so */
    trip.waited = along ? trip.waited : number;
    if (number > trip.room) {
        trip.room = number * 2;
        trip.waits = realloc(trip.waits, trip.room * sizeof *trip.waits);
    }
    trip.waits[number - 1] = trip.waited;
    if (work->rows <= 0) {
        if (waits) {
            [now memoryBarrierWithScope:MTLBarrierScopeBuffers];
        }
        return;
    }
    if (work->given_size <= 4096) {
        [now setBytes:work->given length:work->given_size atIndex:0];
    } else {
        [now setBuffer:[device newBufferWithBytes:work->given length:work->given_size options:MTLResourceStorageModeShared] offset:0 atIndex:0];
    }
    [now setBuffer:(__bridge id<MTLBuffer>)trip.wrong offset:0 atIndex:1];
    [now setBytes:&number length:sizeof number atIndex:29];
    if (work->is_apart) {
        [now setBuffer:buffer_for(work->apart) offset:0 atIndex:30];
    }
    uint64_t places[256];
    for (int i = 0; i < work->count; i++) {
        id<MTLBuffer> memory = buffer_for(work->memories[i]);
        if (work->is_listed) {
            places[i] = memory.gpuAddress;
            [now useResource:memory usage:MTLResourceUsageRead | MTLResourceUsageWrite];
        } else {
            [now setBuffer:memory offset:0 atIndex:(NSUInteger)i + 2];
        }
    }
    if (work->is_listed) {
        [now setBytes:places length:(NSUInteger)work->count * sizeof *places atIndex:2];
    }
    NSString *name = @(work->name);
    for (int part = 0; part < (work->is_apart ? 2 : 1); part++) {
        id<MTLComputePipelineState> kernel = kernels[part ? [name stringByAppendingString:@"back_"] : name];
        NSUInteger most = kernel.maxTotalThreadsPerThreadgroup;
        [now setComputePipelineState:kernel];
        if (waits || (PLEXI_GPU_ALONG && part > 0)) {
            [now memoryBarrierWithScope:MTLBarrierScopeBuffers];
        }
        [now dispatchThreads:MTLSizeMake((NSUInteger)work->rows, 1, 1) threadsPerThreadgroup:MTLSizeMake(most < 256 ? most : 256, 1, 1)];
    }
#if PLEXI_GPU_TIMES
    id<MTLCommandBuffer> commands = (__bridge_transfer id<MTLCommandBuffer>)trip.commands;
    [now endEncoding];
    CFRelease(trip.encoder);
    [commands commit];
    [commands waitUntilCompleted];
    note_time(work->name, commands.GPUEndTime - commands.GPUStartTime);
    commands = [queue commandBuffer];
    trip.encoder = (__bridge_retained void *)[commands computeCommandEncoderWithDispatchType:DISPATCH_];
    trip.commands = (__bridge_retained void *)commands;
#endif
}

int32_t gpu_end_(void)
{
    int32_t done = INT32_MAX;
    {
        id<MTLComputeCommandEncoder> now = (__bridge_transfer id<MTLComputeCommandEncoder>)trip.encoder;
        id<MTLCommandBuffer> commands = (__bridge_transfer id<MTLCommandBuffer>)trip.commands;
        id<MTLBuffer> wrong = (__bridge_transfer id<MTLBuffer>)trip.wrong;
        [now endEncoding];
        [commands commit];
        [commands waitUntilCompleted];
        if (commands.status != MTLCommandBufferStatusCompleted) {
            fprintf(stderr, "the GPU did not finish %s: %s\n", trip.name, commands.error.localizedDescription.UTF8String);
            if (trip.count > 1 || !trip.can_again) {
                exit(1);                /* some rows have changed and others have not, so there is no way back */
            }
            done = 0;
        } else if (*(uint32_t *)wrong.contents) {
            done = (int32_t)trip.waits[*(uint32_t *)wrong.contents - 1] - 1;
        }
    }
    objc_autoreleasePoolPop(trip.pool);
    atomic_fetch_add(&gpu_trips_, (int)trip.count);
    atomic_fetch_add(&gpu_journeys_, 1);
    return done;
}

void gpu_stop_(void)
{
    if (atomic_load(&state) == 0) {
        return;
    }
    if (builder) {
        pthread_join(builder, NULL);
        builder = NULL;
    }
    buffers = nil;
    kernels = nil;
    library = nil;
    queue = nil;
    device = nil;
    atomic_store(&state, 0);
}
