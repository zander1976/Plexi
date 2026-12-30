/* Hands a network to Core ML. What the network is, npu.plexi wrote down, byte for byte. It is never in a file. */
#import <CoreML/CoreML.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include "outside.h"
#include "outside_npu.h"

static MLModel *model;
static id kept;                 /* Core ML still looks at the weights after loading, and does not hold on to them. Without this they are all 0 */
static MLMultiArray *in;
static NSString *trouble, *last;
static int runs_on[3];          /* cores, GPU, NPU: how many steps of the network */
static float *answers;
static long most;

/* 1, how many questions, 1, how many numbers in each */
static MLMultiArray *room_for(MLFeatureDescription *what)
{
    return [[MLMultiArray alloc] initWithShape:what.multiArrayConstraint.shape dataType:MLMultiArrayDataTypeFloat16 error:nil];
}

/* Core ML does most things later and tells when it is done. We have nothing else to do */
static id wait_for(void (^ask)(void (^)(id, NSError *)))
{
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    __block id got = nil;
    ask(^(id found, NSError *error) {
        got = found;
        if (error) {
            trouble = error.localizedDescription;
        }
        dispatch_semaphore_signal(done);
    });
    dispatch_semaphore_wait(done, DISPATCH_TIME_FOREVER);
    return got;
}

static void count_steps(MLModelAsset *asset, MLModelConfiguration *how)
{
    MLComputePlan *plan = wait_for(^(void (^then)(id, NSError *)) { [MLComputePlan loadModelAsset:asset configuration:how completionHandler:then]; });
    for (MLModelStructureProgramOperation *one in plan.modelStructure.program.functions[@"main"].block.operations) {
        id where = [plan computeDeviceUsageForMLProgramOperation:one].preferredComputeDevice;
        if (where) {
            runs_on[[where isKindOfClass:MLNeuralEngineComputeDevice.class] ? 2 : [where isKindOfClass:MLGPUComputeDevice.class] ? 1 : 0]++;
        }
    }
}

/* Core ML writes notes for itself while it loads, right through what a program says */
static int hush(void)
{
    fflush(stderr);
    int kept_err = dup(2), nowhere = open("/dev/null", O_WRONLY);
    dup2(nowhere, 2);
    close(nowhere);
    return kept_err;
}

static void speak(int kept_err)
{
    fflush(stderr);
    dup2(kept_err, 2);
    close(kept_err);
}

static int32_t load(const uint8_t *shape, int32_t shapes, const uint8_t *weights, int32_t many, int32_t who);

/* 0: it is ready. 1: this computer cannot do it. 2: Core ML does not want it, and npu_why says why */
int32_t npu_open(const uint8_t *shape, int32_t shapes, const uint8_t *weights, int32_t many, int32_t who)
{
    int kept_err = hush();
    int32_t how = load(shape, shapes, weights, many, who);
    speak(kept_err);
    return how;
}

static int32_t load(const uint8_t *shape, int32_t shapes, const uint8_t *weights, int32_t many, int32_t who)
{
    model = nil;
    in = nil;
    memset(runs_on, 0, sizeof runs_on);
    if (@available(macOS 15.0, *)) {
        @autoreleasepool {
            NSError *error = nil;
            NSURL *name = [NSURL URLWithString:@"weights.bin"];
            MLModelAsset *asset = [MLModelAsset modelAssetWithSpecificationData:[NSData dataWithBytes:shape length:shapes]
                                                                    blobMapping:@{name: [NSData dataWithBytes:weights length:many]} error:&error];
            kept = asset;
            trouble = error.localizedDescription;
            if (!asset) {
                return 2;
            }
            MLModelConfiguration *how = [MLModelConfiguration new];
            how.computeUnits = who == 0 ? MLComputeUnitsCPUOnly : who == 1 ? MLComputeUnitsCPUAndGPU : MLComputeUnitsCPUAndNeuralEngine;
            model = wait_for(^(void (^then)(id, NSError *)) { [MLModel loadModelAsset:asset configuration:how completionHandler:then]; });
            if (!model) {
                return 2;
            }
            count_steps(asset, how);
            in = room_for(model.modelDescription.inputDescriptionsByName[@"in"]);
            last = model.modelDescription.outputDescriptionsByName.allKeys[0];
            NSArray<NSNumber *> *size = model.modelDescription.outputDescriptionsByName[last].multiArrayConstraint.shape;
            most = size[1].longValue * size[3].longValue;
            answers = realloc(answers, most * sizeof *answers);
            return 0;
        }
    }
    return 1;
}

/* Between 32 and 16 bits. A row can have some room behind it, so that the next one begins at a good place */
void npu_think(const float *from, int32_t many)
{
    @autoreleasepool {
        if (!model || many != in.shape[1].longValue * in.shape[3].longValue) {
            fprintf(stderr, "npu.think: %s\n", model ? "this is not as many numbers as npu.begin said" : "first npu.finish()");
            exit(1);
        }
        long wide = in.shape[3].longValue, rows = in.shape[1].longValue, over = in.strides[1].longValue;
        __fp16 *to = in.dataPointer;
        for (long row = 0; row < rows; row++) {
            for (long i = 0; i < wide; i++) {
                to[row * over + i] = (__fp16)from[row * wide + i];
            }
        }
        NSError *error = nil;
        MLDictionaryFeatureProvider *given = [[MLDictionaryFeatureProvider alloc] initWithDictionary:@{@"in": in} error:&error];
        id<MLFeatureProvider> found = [model predictionFromFeatures:given error:&error];
        if (!found) {
            fprintf(stderr, "npu.think: %s\n", error.localizedDescription.UTF8String);
            exit(1);
        }
        MLMultiArray *out = [found featureValueForName:last].multiArrayValue;
        long cells = out.shape[3].longValue, next = out.strides[1].longValue, step = out.strides[3].longValue;
        [out getBytesWithHandler:^(const void *bytes, NSInteger size) {
            const __fp16 *read = bytes;
            for (long row = 0; row < rows; row++) {
                for (long i = 0; i < cells; i++) {
                    answers[row * cells + i] = read[row * next + i * step];
                }
            }
        }];
    }
}

float npu_part(int32_t which)
{
    return which >= 0 && which < most ? answers[which] : 0;
}

int32_t npu_runs_on(int32_t who)
{
    return who >= 0 && who < 3 ? runs_on[who] : 0;
}

void npu_why(void)
{
    fprintf(stderr, "Core ML says: %s\n", trouble ? trouble.UTF8String : "nothing");
}
