/* Runs kernels with Metal. The memory is the memory of the program itself, the GPU of a Mac can see that. So nothing is copied. */
#import <Metal/Metal.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include "gpu.h"

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_t builder;
atomic_int gpu_trips_;
static atomic_int state;                /* 0 not asked, 1 busy, 2 ready, 3 there is no GPU, or it does not understand the code */
static id<MTLDevice> device;
static id<MTLCommandQueue> queue;
static id<MTLLibrary> library;
static NSMutableDictionary<NSString *, id<MTLComputePipelineState>> *kernels;
static NSMutableDictionary<NSNumber *, id<MTLBuffer>> *buffers;

static void *build(void *code)
{
    @autoreleasepool {
        NSError *wrong = nil;
        MTLCompileOptions *options = [MTLCompileOptions new];
        options.mathMode = MTLMathModeSafe;
        options.mathFloatingPointFunctions = MTLMathFloatingPointFunctionsPrecise;
        device = MTLCreateSystemDefaultDevice();
        library = [device newLibraryWithSource:@((const char *)code) options:options error:&wrong];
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
        buffers[key] = found;
    }
    pthread_mutex_unlock(&lock);
    return found;
}

static bool run(const gpu_work_ *work)
{
    NSString *name = @(work->name);
    id<MTLBuffer> wrong = [device newBufferWithLength:4 options:MTLResourceStorageModeShared];
    *(uint32_t *)wrong.contents = 0;
    id<MTLCommandBuffer> commands = [queue commandBuffer];
    id<MTLComputeCommandEncoder> now = [commands computeCommandEncoder];
    if (work->given_size <= 4096) {
        [now setBytes:work->given length:work->given_size atIndex:0];
    } else {
        [now setBuffer:[device newBufferWithBytes:work->given length:work->given_size options:MTLResourceStorageModeShared] offset:0 atIndex:0];
    }
    [now setBuffer:wrong offset:0 atIndex:1];
    if (work->is_apart) {
        [now setBuffer:buffer_for(work->apart) offset:0 atIndex:30];
    }
    for (int i = 0; i < work->count; i++) {
        id<MTLBuffer> memory = buffer_for(work->memories[i]);
        if (!memory) {
            return false;
        }
        [now setBuffer:memory offset:0 atIndex:(NSUInteger)i + 2];
    }
    for (int part = 0; part < (work->is_apart ? 2 : 1); part++) {
        id<MTLComputePipelineState> kernel = kernels[part ? [name stringByAppendingString:@"back_"] : name];
        NSUInteger most = kernel.maxTotalThreadsPerThreadgroup;
        [now setComputePipelineState:kernel];
        [now dispatchThreads:MTLSizeMake((NSUInteger)work->rows, 1, 1) threadsPerThreadgroup:MTLSizeMake(most < 256 ? most : 256, 1, 1)];
    }
    [now endEncoding];
    [commands commit];
    [commands waitUntilCompleted];
    if (commands.status != MTLCommandBufferStatusCompleted) {
        fprintf(stderr, "the GPU did not finish %s: %s\n", work->name, commands.error.localizedDescription.UTF8String);
        if (!work->is_apart) {
            exit(1);                    /* some rows have changed and others have not, so there is no way back */
        }
        return false;
    }
    atomic_fetch_add(&gpu_trips_, 1);
    return *(uint32_t *)wrong.contents == 0;
}

bool gpu_run_(const char *code, const gpu_work_ *work)
{
    (void)code;
    @autoreleasepool {
        return run(work);
    }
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
