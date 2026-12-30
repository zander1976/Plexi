/* The package on a Mac, with Metal and nothing that has to be installed. It does the same as glue.c, and says the same to
 * host_seen, so a rehearsal has the same checksum.
 *
 * All that a frame shows is written down first, in one long row of bytes and a list of what to draw from it. show() gives that
 * to the graphics card. */
#import <AVFoundation/AVFoundation.h>
#import <Cocoa/Cocoa.h>
#import <CoreText/CoreText.h>
#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>
#import <os/lock.h>
#include <math.h>
#include <time.h>
#include <unistd.h>
#include "shared.h"

enum { FRAMES = 3, SAMPLES = 4, ATLAS = 1024, TALL = 96, FIRST = 32, LAST = 126, MOST_DRAWS = 400, MOST_PICTURES = 16, KEYS = 400 };

typedef struct { float x, y, u, v; uint8_t color[4]; } corner;
typedef struct { bool is_solid; size_t start; int count; mat4 camera; int picture; } draw;          /* picture: 1 is the first, 0 is none */
typedef struct { float left, top, size_x, size_y, before, after; } letter;     /* in the atlas, and where that goes, for a size of 1 */

static NSString *const SHADERS = @""
"#include <metal_stdlib>\n"
"using namespace metal;\n"
"struct place { packed_float2 at; packed_float2 in_atlas; uchar4 color; };\n"
"struct piece { packed_float3 corner[4]; packed_float3 color; };\n"
"struct seen { float4 at [[position]]; float2 in_atlas; float4 color [[flat]]; };\n"
"vertex seen flat_corner(uint i [[vertex_id]], const device place *all [[buffer(0)]], constant float2 &size [[buffer(1)]]) {\n"
"    place c = all[i];\n"
"    return {float4(c.at[0] / size.x * 2 - 1, 1 - c.at[1] / size.y * 2, 0, 1), float2(c.in_atlas), float4(c.color) / 255};\n"
"}\n"
"fragment float4 flat_dot(seen s [[stage_in]], texture2d<float> atlas [[texture(0)]]) {\n"
"    constexpr sampler soft(filter::linear, mip_filter::linear);\n"
"    float there = s.in_atlas.x < 0 ? 1 : atlas.sample(soft, s.in_atlas).r;\n"
"    return float4(s.color.rgb, there);\n"
"}\n"
"fragment float4 picture_dot(seen s [[stage_in]], texture2d<float> dots [[texture(0)]]) {\n"
"    constexpr sampler hard(filter::nearest);\n"
"    return dots.sample(hard, s.in_atlas);\n"
"}\n"
"vertex seen solid_corner(uint i [[vertex_id]], uint which [[instance_id]], const device piece *all [[buffer(0)]], constant float4x4 &camera [[buffer(1)]]) {\n"
"    constexpr uint order[] = {0, 1, 2, 0, 2, 3};\n"
"    const device piece &q = all[which];\n"
"    float4 at = camera * float4(float3(q.corner[order[i]]), 1);\n"
"    at.z = (at.z + at.w) / 2;      /* a lens says from -1 to 1 how far it is, and Metal wants from 0 to 1 */\n"
"    return {at, float2(-1), float4(float3(q.color), 1)};\n"
"}\n"
"fragment float4 solid_dot(seen s [[stage_in]]) { return s.color; }\n";

static bool is_open, is_closed, held, clicked, down[KEYS], pressed[KEYS];
static int fresh[32], fresh_count, fresh_next;           /* keys in the order they went down, until the next frame */
static float zoomed = 1;
static int size_x = 800, size_y = 600;
static float background[3];
static NSWindow *window;
static CAMetalLayer *layer;
static id<MTLDevice> device;
static id<MTLCommandQueue> queue;
static id<MTLRenderPipelineState> flat_way, solid_way, picture_way;
static id<MTLDepthStencilState> no_depth, with_depth;
static id<MTLTexture> atlas, colors, depths, paper;             /* paper is for a rehearsal, that has no window */
static id<MTLBuffer> bytes[FRAMES];
static id<MTLTexture> pictures[FRAMES][MOST_PICTURES];
static int picture_count;
static dispatch_semaphore_t free_frames;
static int frame;
static size_t used;
static draw draws[MOST_DRAWS];
static int draw_count;
static letter letters[LAST - FIRST + 1];

static _Noreturn void broken(const char *what)
{
    fprintf(stderr, "raylib with Metal: %s\n", what);
    exit(1);
}

/* The window */

@interface Watcher : NSObject <NSWindowDelegate, NSApplicationDelegate>
@end
@implementation Watcher
- (BOOL)windowShouldClose:(NSWindow *)sender { (void)sender; is_closed = true; return NO; }
- (NSApplicationTerminateReply)applicationShouldTerminate:(NSApplication *)sender { (void)sender; is_closed = true; return NSTerminateCancel; }
- (void)windowDidResignKey:(NSNotification *)note { (void)note; memset(down, 0, sizeof down); held = false; }
@end

static Watcher *watcher;

static int key_of(NSEvent *event)
{
    static const struct { int code, key; } known[] = {
        {123, LEFT}, {124, RIGHT}, {126, UP}, {125, DOWN}, {49, SPACE}, {36, ENTER}, {76, ENTER}, {48, TAB}, {122, F1}, {120, F1 + 1}, {99, F1 + 2},
        {118, F1 + 3}, {96, F1 + 4}, {97, F1 + 5}, {98, F1 + 6}, {100, F1 + 7}, {101, F1 + 8}, {109, F1 + 9}, {103, F1 + 10}, {111, F1 + 11}};
    for (size_t i = 0; i < sizeof known / sizeof *known; i++) {
        if (known[i].code == event.keyCode) {
            return known[i].key;
        }
    }
    NSString *words = event.charactersIgnoringModifiers.uppercaseString;
    unichar c = words.length == 1 ? [words characterAtIndex:0] : 0;
    return (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') ? c : 0;
}

static void look_at_events(void)
{
    for (NSEvent *event; (event = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:NSDate.distantPast inMode:NSDefaultRunLoopMode dequeue:YES]);) {
        bool is_ours = false;
        switch (event.type) {
        case NSEventTypeKeyDown:
            if (event.modifierFlags & NSEventModifierFlagCommand) {
                break;
            }
            is_ours = true;                             /* or it beeps */
            is_closed = is_closed || event.keyCode == 53;
            if (!event.isARepeat) {
                pressed[key_of(event)] = true;
                if (fresh_count < 32 && key_of(event) != 0) {
                    fresh[fresh_count++] = key_of(event);
                }
            }
            down[key_of(event)] = true;
            break;
        case NSEventTypeKeyUp:
            down[key_of(event)] = false;
            break;
        case NSEventTypeFlagsChanged:
            down[SHIFT] = (event.modifierFlags & NSEventModifierFlagShift) != 0;
            break;
        case NSEventTypeLeftMouseDown:
            if (event.window == window && NSPointInRect(event.locationInWindow, window.contentView.frame)) {
                held = clicked = true;
            }
            break;
        case NSEventTypeLeftMouseUp:
            held = false;
            break;
        case NSEventTypeScrollWheel:
            zoomed *= powf(1.1f, (float)event.scrollingDeltaY / (event.hasPreciseScrollingDeltas ? 12 : 1));
            break;
        case NSEventTypeMagnify:
            zoomed *= 1 + (float)event.magnification;
            break;
        default:
            break;
        }
        if (!is_ours) {
            [NSApp sendEvent:event];
        }
    }
}

static void open_window(const char *title)
{
    [NSApplication sharedApplication];
    NSApp.activationPolicy = NSApplicationActivationPolicyRegular;
    watcher = [Watcher new];
    NSApp.delegate = watcher;
    NSMenu *bar = [NSMenu new], *inside = [NSMenu new];
    [bar addItem:[NSMenuItem new]];
    [inside addItemWithTitle:@"Quit" action:@selector(terminate:) keyEquivalent:@"q"];
    bar.itemArray[0].submenu = inside;
    NSApp.mainMenu = bar;
    window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, size_x, size_y)
                                         styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable
                                           backing:NSBackingStoreBuffered defer:NO];
    window.delegate = watcher;
    window.releasedWhenClosed = NO;
    window.collectionBehavior = NSWindowCollectionBehaviorFullScreenPrimary;
    window.title = @(title);
    layer = [CAMetalLayer layer];
    layer.device = device;
    layer.pixelFormat = MTLPixelFormatBGRA8Unorm;
    layer.framebufferOnly = YES;
    window.contentView.layer = layer;
    window.contentView.wantsLayer = YES;
    [window center];
    [window makeKeyAndOrderFront:nil];
    [NSApp finishLaunching];
    [NSApp activateIgnoringOtherApps:YES];
}

/* Letters. All of them are drawn once, big, and then every size is made of that. */

static void make_letters(void)
{
    NSFont *plain = [NSFont systemFontOfSize:TALL weight:NSFontWeightSemibold];
    NSFont *round = [NSFont fontWithDescriptor:[plain.fontDescriptor fontDescriptorWithDesign:NSFontDescriptorSystemDesignRounded] size:TALL];
    CTFontRef font = (__bridge CTFontRef)(round ? round : plain);
    uint8_t *dots = calloc(ATLAS, ATLAS);
    CGColorSpaceRef gray = CGColorSpaceCreateDeviceGray();
    CGContextRef paint = CGBitmapContextCreate(dots, ATLAS, ATLAS, 8, ATLAS, gray, (CGBitmapInfo)kCGImageAlphaNone);
    CGContextSetGrayFillColor(paint, 1, 1);
    int x = 4, y = 4, row = TALL * 5 / 4;
    for (int c = FIRST; c <= LAST; c++) {
        UniChar one = (UniChar)c;
        CGGlyph glyph;
        CGSize step;
        CGRect box;
        CTFontGetGlyphsForCharacters(font, &one, &glyph, 1);
        CTFontGetAdvancesForGlyphs(font, kCTFontOrientationHorizontal, &glyph, &step, 1);
        CTFontGetBoundingRectsForGlyphs(font, kCTFontOrientationHorizontal, &glyph, &box, 1);
        int room = (int)ceil(box.size.width) + 8;
        if (x + room > ATLAS) {
            x = 4;
            y += row;
        }
        if (y + row > ATLAS) {
            broken("there is no room for all letters");
        }
        CGPoint at = {x + 4 - box.origin.x, ATLAS - y - TALL};
        CTFontDrawGlyphs(font, &glyph, &at, 1, paint);
        letters[c - FIRST] = (letter){(float)x, (float)y, (float)room, (float)row, (float)(box.origin.x - 4) / TALL, (float)step.width / TALL};
        x += room;
    }
    MTLTextureDescriptor *what = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatR8Unorm width:ATLAS height:ATLAS mipmapped:YES];
    atlas = [device newTextureWithDescriptor:what];
    [atlas replaceRegion:MTLRegionMake2D(0, 0, ATLAS, ATLAS) mipmapLevel:0 withBytes:dots bytesPerRow:ATLAS];
    id<MTLCommandBuffer> work = [queue commandBuffer];
    id<MTLBlitCommandEncoder> smaller = [work blitCommandEncoder];
    [smaller generateMipmapsForTexture:atlas];
    [smaller endEncoding];
    [work commit];
    CGContextRelease(paint);
    CGColorSpaceRelease(gray);
    free(dots);
}

static id<MTLRenderPipelineState> way_to_draw(id<MTLLibrary> library, NSString *corners, NSString *dots, bool is_solid)
{
    MTLRenderPipelineDescriptor *what = [MTLRenderPipelineDescriptor new];
    what.vertexFunction = [library newFunctionWithName:corners];
    what.fragmentFunction = [library newFunctionWithName:dots];
    what.rasterSampleCount = SAMPLES;
    what.depthAttachmentPixelFormat = MTLPixelFormatDepth32Float;
    what.colorAttachments[0].pixelFormat = MTLPixelFormatBGRA8Unorm;
    if (!is_solid) {
        what.colorAttachments[0].blendingEnabled = YES;
        what.colorAttachments[0].sourceRGBBlendFactor = MTLBlendFactorSourceAlpha;
        what.colorAttachments[0].destinationRGBBlendFactor = MTLBlendFactorOneMinusSourceAlpha;
        what.colorAttachments[0].sourceAlphaBlendFactor = MTLBlendFactorOne;
        what.colorAttachments[0].destinationAlphaBlendFactor = MTLBlendFactorOneMinusSourceAlpha;
    }
    NSError *error;
    id<MTLRenderPipelineState> made = [device newRenderPipelineStateWithDescriptor:what error:&error];
    if (!made) {
        broken(error.localizedDescription.UTF8String);
    }
    return made;
}

static void wake(const char *title)
{
    device = MTLCreateSystemDefaultDevice();
    if (!device) {
        broken("this Mac has no Metal. PLEXI_RAYLIB=1 uses raylib");
    }
    queue = [device newCommandQueue];
    NSError *error;
    id<MTLLibrary> library = [device newLibraryWithSource:SHADERS options:nil error:&error];
    if (!library) {
        broken(error.localizedDescription.UTF8String);
    }
    flat_way = way_to_draw(library, @"flat_corner", @"flat_dot", false);
    picture_way = way_to_draw(library, @"flat_corner", @"picture_dot", false);
    solid_way = way_to_draw(library, @"solid_corner", @"solid_dot", true);
    MTLDepthStencilDescriptor *depth = [MTLDepthStencilDescriptor new];
    no_depth = [device newDepthStencilStateWithDescriptor:depth];
    depth.depthCompareFunction = MTLCompareFunctionLess;
    depth.depthWriteEnabled = YES;
    with_depth = [device newDepthStencilStateWithDescriptor:depth];
    free_frames = dispatch_semaphore_create(FRAMES);
    for (int i = 0; i < FRAMES; i++) {
        bytes[i] = [device newBufferWithLength:1 << 22 options:MTLResourceStorageModeShared];
    }
    make_letters();
    if (!host_rehearses) {
        open_window(title);
    }
    is_open = true;
}

/* Writing down what to draw */

static void *room_for(size_t size, size_t step)
{
    size_t start = (used + step - 1) / step * step;
    if (start + size > bytes[frame].length) {
        id<MTLBuffer> bigger = [device newBufferWithLength:(start + size) * 2 options:MTLResourceStorageModeShared];
        memcpy(bigger.contents, bytes[frame].contents, used);
        bytes[frame] = bigger;
    }
    used = start + size;
    return (uint8_t *)bytes[frame].contents + start;
}

static corner *corners(int count)
{
    if (!is_open) {
        return NULL;
    }
    draw *last = draw_count ? &draws[draw_count - 1] : NULL;
    if (last && !last->is_solid && !last->picture) {                          /* goes on right behind it */
        last->count += count;
        return room_for((size_t)count * sizeof(corner), 4);
    }
    if (draw_count == MOST_DRAWS) {
        broken("solids and flat things take turns too often in one picture");
    }
    corner *made = room_for((size_t)count * sizeof(corner), 16);
    draws[draw_count++] = (draw){.start = (size_t)((uint8_t *)made - (uint8_t *)bytes[frame].contents), .count = count};
    return made;
}

static uint8_t shade(float value) { return value <= 0 ? 0 : value >= 1 ? 255 : (uint8_t)(value * 255); }

static corner corner_at(float x, float y, vec3 color)
{
    return (corner){x, y, -1, -1, {shade(color.x), shade(color.y), shade(color.z), 255}};
}

static void four(vec3 a, vec3 b, vec3 c, vec3 d, vec3 color)
{
    corner *to = corners(6);
    const vec3 all[] = {a, b, c, a, c, d};
    for (int i = 0; to && i < 6; i++) {
        to[i] = corner_at(all[i].x, all[i].y, color);
    }
}

static float write_line(const char *what, float x, float y, float size, vec3 color, bool is_real)
{
    for (; *what; what++) {
        int c = *what < FIRST || *what > LAST ? '?' : *what;
        const letter *l = &letters[c - FIRST];
        if (is_real && c != ' ') {
            float left = x + l->before * size, top = y - size, right = left + l->size_x / TALL * size, bottom = top + l->size_y / TALL * size;
            float u = l->left / ATLAS, v = l->top / ATLAS, u2 = (l->left + l->size_x) / ATLAS, v2 = (l->top + l->size_y) / ATLAS;
            const float all[6][4] = {{left, top, u, v}, {right, top, u2, v}, {right, bottom, u2, v2}, {left, top, u, v}, {right, bottom, u2, v2}, {left, bottom, u, v2}};
            corner *to = corners(6);
            for (int i = 0; to && i < 6; i++) {
                to[i] = corner_at(all[i][0], all[i][1], color);
                to[i].u = all[i][2];
                to[i].v = all[i][3];
            }
        }
        x += l->after * size;
    }
    return x;
}

/* Showing it */

static id<MTLTexture> surface(MTLPixelFormat format, int samples, NSUInteger w, NSUInteger h, bool can_read)
{
    MTLTextureDescriptor *what = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format width:w height:h mipmapped:NO];
    what.usage = MTLTextureUsageRenderTarget;
    what.storageMode = can_read ? MTLStorageModeShared : MTLStorageModePrivate;
    what.textureType = samples > 1 ? MTLTextureType2DMultisample : MTLTextureType2D;
    what.sampleCount = (NSUInteger)samples;
    return [device newTextureWithDescriptor:what];
}

static void draw_all(id<MTLCommandBuffer> work, id<MTLTexture> target)
{
    if (!colors || colors.width != target.width || colors.height != target.height) {
        colors = surface(MTLPixelFormatBGRA8Unorm, SAMPLES, target.width, target.height, false);
        depths = surface(MTLPixelFormatDepth32Float, SAMPLES, target.width, target.height, false);
    }
    MTLRenderPassDescriptor *pass = [MTLRenderPassDescriptor renderPassDescriptor];
    pass.colorAttachments[0].texture = colors;
    pass.colorAttachments[0].resolveTexture = target;
    pass.colorAttachments[0].loadAction = MTLLoadActionClear;
    pass.colorAttachments[0].storeAction = MTLStoreActionMultisampleResolve;
    pass.colorAttachments[0].clearColor = MTLClearColorMake(background[0], background[1], background[2], 1);
    pass.depthAttachment.texture = depths;
    pass.depthAttachment.loadAction = MTLLoadActionClear;
    pass.depthAttachment.storeAction = MTLStoreActionDontCare;
    pass.depthAttachment.clearDepth = 1;
    id<MTLRenderCommandEncoder> to = [work renderCommandEncoderWithDescriptor:pass];
    double scale = fmin((double)target.width / size_x, (double)target.height / size_y), w = size_x * scale, h = size_y * scale;
    [to setViewport:(MTLViewport){((double)target.width - w) / 2, ((double)target.height - h) / 2, w, h, 0, 1}];
    NSUInteger left = (NSUInteger)(((double)target.width - w) / 2), top = (NSUInteger)(((double)target.height - h) / 2);
    [to setScissorRect:(MTLScissorRect){left, top, MIN((NSUInteger)ceil(w), target.width - left), MIN((NSUInteger)ceil(h), target.height - top)}];
    float size[2] = {(float)size_x, (float)size_y};
    for (int i = 0; i < draw_count; i++) {
        const draw *one = &draws[i];
        [to setVertexBuffer:bytes[frame] offset:one->start atIndex:0];
        [to setRenderPipelineState:one->is_solid ? solid_way : one->picture ? picture_way : flat_way];
        [to setFragmentTexture:one->picture ? pictures[frame][one->picture - 1] : atlas atIndex:0];
        [to setDepthStencilState:one->is_solid ? with_depth : no_depth];
        if (one->is_solid) {
            [to setVertexBytes:&one->camera length:sizeof one->camera atIndex:1];
            [to drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6 instanceCount:(NSUInteger)one->count];
        } else {
            [to setVertexBytes:size length:sizeof size atIndex:1];
            [to drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:(NSUInteger)one->count];
        }
    }
    [to endEncoding];
}

static void keep_picture(void)
{
    NSInteger w = (NSInteger)paper.width, h = (NSInteger)paper.height;
    NSBitmapImageRep *picture = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES
                                                                          isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:w * 4 bitsPerPixel:32];
    uint8_t *dots = picture.bitmapData;
    [paper getBytes:dots bytesPerRow:(NSUInteger)w * 4 fromRegion:MTLRegionMake2D(0, 0, (NSUInteger)w, (NSUInteger)h) mipmapLevel:0];
    for (NSInteger i = 0; i < w * h * 4; i += 4) {
        uint8_t blue = dots[i];
        dots[i] = dots[i + 2];
        dots[i + 2] = blue;
        dots[i + 3] = 255;
    }
    NSString *name = @(host_picture);
    NSBitmapImageFileType kind = [name.pathExtension isEqual:@"bmp"] ? NSBitmapImageFileTypeBMP : NSBitmapImageFileTypePNG;
    if (![[picture representationUsingType:kind properties:@{}] writeToFile:name atomically:YES]) {
        fprintf(stderr, "raylib: cannot write %s\n", host_picture);
        exit(1);
    }
}

void raylib_begin(int32_t width, int32_t height, const char *title, vec3 color)
{
    static char shown[1200];
    SEEN((float)width, (float)height, XYZ(color));
    SEEN_TEXT(title);
    @autoreleasepool {
        const char *now = host_wrong[0] ? host_wrong : title;
        bool is_other = width != size_x || height != size_y;
        size_x = width;
        size_y = height;
        if (!is_open) {
            wake(now);
        } else if (is_other && window) {
            [window setContentSize:NSMakeSize(size_x, size_y)];
        }
        if (window && strncmp(now, shown, sizeof shown - 1) != 0) {
            window.title = @(now);
            snprintf(shown, sizeof shown, "%s", now);
        }
        dispatch_semaphore_wait(free_frames, DISPATCH_TIME_FOREVER);
        frame = (frame + 1) % FRAMES;
        used = 0;
        draw_count = picture_count = 0;
        background[0] = color.x, background[1] = color.y, background[2] = color.z;
    }
}

void raylib_show(void)
{
    if (!is_open) {
        return;
    }
    rehearsed++;
    @autoreleasepool {
        id<MTLCommandBuffer> work = [queue commandBuffer];
        dispatch_semaphore_t done = free_frames;
        [work addCompletedHandler:^(id<MTLCommandBuffer> ignored) { (void)ignored; dispatch_semaphore_signal(done); }];
        if (host_rehearses) {
            if (!paper || paper.width != (NSUInteger)size_x * 2 || paper.height != (NSUInteger)size_y * 2) {
                paper = surface(MTLPixelFormatBGRA8Unorm, 1, (NSUInteger)size_x * 2, (NSUInteger)size_y * 2, true);
            }
            draw_all(work, paper);
            [work commit];
            if (host_picture && rehearsed == host_rehearses) {
                [work waitUntilCompleted];
                keep_picture();
            }
            return;
        }
        NSSize points = window.contentView.bounds.size;
        CGFloat sharp = window.backingScaleFactor;
        CGSize dots = CGSizeMake(fmax(1, round(points.width * sharp)), fmax(1, round(points.height * sharp)));
        if (!CGSizeEqualToSize(layer.drawableSize, dots)) {
            layer.contentsScale = sharp;
            layer.drawableSize = dots;
        }
        bool is_visible = (window.occlusionState & NSWindowOcclusionStateVisible) != 0;
        id<CAMetalDrawable> next = is_visible ? [layer nextDrawable] : nil;
        if (next) {
            draw_all(work, next.texture);
            [work presentDrawable:next];
        } else {
            usleep(16000);                              /* nobody can see it, so nobody waits for the screen */
        }
        [work commit];
        clicked = false;
        zoomed = 1;
        memset(pressed, 0, sizeof pressed);
        fresh_count = fresh_next = 0;
        look_at_events();
    }
}

bool raylib_wants_to_stop(void) { return is_open && !host_rehearses && is_closed; }

void raylib_box(vec3 at, float width, float height, vec3 color)
{
    SEEN(XYZ(at), width, height, XYZ(color));
    four(at, (vec3){at.x + width, at.y, 0}, (vec3){at.x + width, at.y + height, 0}, (vec3){at.x, at.y + height, 0}, color);
}

void raylib_quads(const quad *all, int32_t count)
{
    SEEN((float)count);
    host_seen(all, (size_t)count * sizeof *all);
    for (int32_t i = 0; i < count; i++) {
        four(all[i].a, all[i].b, all[i].c, all[i].d, all[i].color);
    }
}

void raylib_solids(mat4 camera, const quad *all, int32_t count)
{
    host_seen(&camera, sizeof camera);
    SEEN((float)count);
    host_seen(all, (size_t)count * sizeof *all);
    if (!is_open || count <= 0) {
        return;
    }
    if (draw_count == MOST_DRAWS) {
        broken("solids and flat things take turns too often in one picture");
    }
    uint8_t *to = room_for((size_t)count * sizeof *all, 16);
    memcpy(to, all, (size_t)count * sizeof *all);
    draws[draw_count++] = (draw){.is_solid = true, .start = (size_t)(to - (uint8_t *)bytes[frame].contents), .count = count, .camera = camera};
}

static void show_dots(const uint8_t *dots, const vec3 *known, int32_t color_count, const int32_t *photo, int32_t count, int32_t across, vec3 corner_of, float wide)
{
    if (!is_open || count <= 0) {
        return;
    }
    if (picture_count == MOST_PICTURES || draw_count == MOST_DRAWS) {
        broken("there are too many pictures in one frame");
    }
    static uint8_t *room;
    static int32_t size;
    if (count > size) {
        room = realloc(room, (size_t)count * 4);
        size = count;
    }
    if (!room) {
        broken("there is no memory for this picture");
    }
    if (photo) {
        photo_dots(photo, count, room);
    } else {
        picture_dots(dots, count, known, color_count, room);
    }
    NSUInteger w = (NSUInteger)across, h = (NSUInteger)(count / across);
    @autoreleasepool {
        id<MTLTexture> to = pictures[frame][picture_count];             /* the graphics card is done with it, begin() waited for that */
        if (!to || to.width != w || to.height != h) {
            MTLTextureDescriptor *what = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:w height:h mipmapped:NO];
            to = pictures[frame][picture_count] = [device newTextureWithDescriptor:what];
        }
        [to replaceRegion:MTLRegionMake2D(0, 0, w, h) mipmapLevel:0 withBytes:room bytesPerRow:w * 4];
    }
    picture_count++;
    float left = corner_of.x, top = corner_of.y, right = left + wide, bottom = top + wide * (float)h / (float)w;
    const float all[6][4] = {{left, top, 0, 0}, {right, top, 1, 0}, {right, bottom, 1, 1}, {left, top, 0, 0}, {right, bottom, 1, 1}, {left, bottom, 0, 1}};
    corner *made = room_for(6 * sizeof(corner), 16);
    for (int i = 0; i < 6; i++) {
        made[i] = (corner){all[i][0], all[i][1], all[i][2], all[i][3], {255, 255, 255, 255}};
    }
    draws[draw_count++] = (draw){.start = (size_t)((uint8_t *)made - (uint8_t *)bytes[frame].contents), .count = 6, .picture = picture_count};
}

#define corner corner_of
void raylib_picture(const uint8_t *dots, int32_t count, int32_t across, const vec3 *colors, int32_t color_count, vec3 corner_of, float wide)
{
    SEEN_PICTURE();
    show_dots(dots, colors, color_count, NULL, count, across, corner_of, wide);
}

void raylib_photo(const int32_t *dots, int32_t count, int32_t across, vec3 corner_of, float wide)
{
    SEEN_PHOTO();
    show_dots(NULL, NULL, 0, dots, count, across, corner_of, wide);
}
#undef corner

static void round_shape(vec3 middle, float inside, float outside, vec3 color)
{
    int parts = (int)fminf(96, fmaxf(20, outside * 1.5f));
    corner *to = outside > 0 ? corners(parts * 6) : NULL;
    for (int i = 0; to && i < parts; i++) {
        float a = (float)i / (float)parts * 2 * (float)M_PI, b = (float)(i + 1) / (float)parts * 2 * (float)M_PI;
        const float all[6][2] = {{a, inside}, {a, outside}, {b, outside}, {a, inside}, {b, outside}, {b, inside}};
        for (int k = 0; k < 6; k++) {
            to[i * 6 + k] = corner_at(middle.x + cosf(all[k][0]) * all[k][1], middle.y + sinf(all[k][0]) * all[k][1], color);
        }
    }
}

void raylib_circle(vec3 middle, float size, vec3 color)
{
    SEEN(XYZ(middle), size, XYZ(color));
    round_shape(middle, 0, size, color);
}

void raylib_ring(vec3 middle, float size, float thick, vec3 color)
{
    SEEN(XYZ(middle), size, thick, XYZ(color));
    round_shape(middle, fmaxf(0, size - thick), size, color);
}

void raylib_line(vec3 start, vec3 finish, float thick, vec3 color)
{
    SEEN(XYZ(start), XYZ(finish), thick, XYZ(color));
    float x = finish.x - start.x, y = finish.y - start.y, far = sqrtf(x * x + y * y);
    if (far > 0) {
        vec3 side = {-y / far * thick / 2, x / far * thick / 2, 0};
        four((vec3){start.x + side.x, start.y + side.y, 0}, (vec3){finish.x + side.x, finish.y + side.y, 0},
             (vec3){finish.x - side.x, finish.y - side.y, 0}, (vec3){start.x - side.x, start.y - side.y, 0}, color);
    }
}

void raylib_words(const char *what, vec3 at, float size, vec3 color)
{
    SEEN(XYZ(at), size, XYZ(color));
    SEEN_TEXT(what);
    write_line(what, at.x, at.y + size * 0.88f, size, color, true);
}

void raylib_words_around(const char *what, vec3 middle, float size, vec3 color)
{
    SEEN(XYZ(middle), size, XYZ(color));
    SEEN_TEXT(what);
    write_line(what, middle.x - write_line(what, 0, 0, size, color, false) / 2, middle.y + size * 0.355f, size, color, true);
}

void raylib_number(int32_t what, vec3 at, float size, vec3 color)
{
    char digits[16];
    SEEN((float)what, XYZ(at), size, XYZ(color));
    snprintf(digits, sizeof digits, "%d", what);
    write_line(digits, at.x, at.y + size * 0.88f, size, color, true);
}

vec3 raylib_mouse(void)
{
    if (host_rehearses || !is_open) {
        return host_rehearses ? made_up_mouse() : (vec3){0, 0, 0};
    }
    NSPoint at = window.mouseLocationOutsideOfEventStream;
    NSSize size = window.contentView.bounds.size;
    double scale = fmin(size.width / size_x, size.height / size_y);
    return (vec3){(float)((at.x - (size.width - size_x * scale) / 2) / scale), (float)((size.height - at.y - (size.height - size_y * scale) / 2) / scale), 0};
}

float raylib_zoom(void) { return host_rehearses || !is_open ? 1 : zoomed; }
bool raylib_is_clicked(void) { return host_rehearses ? made_up_click() : clicked; }
bool raylib_is_held(void) { return host_rehearses ? made_up_click() : held; }

bool raylib_is_down(const char *key)
{
    int number = key_called(key);
    return host_rehearses ? made_up_down(number) : down[number];
}

bool raylib_is_pressed(const char *key)
{
    int number = key_called(key);
    return !host_rehearses && pressed[number];
}

int32_t raylib_next_key(void) { return host_rehearses ? made_up_next_key() : fresh_next < fresh_count ? fresh[fresh_next++] : 0; }

/* Sounds. One small mixer: each voice walks through its sound at its own pace. */

enum { MOST_SOUNDS = 100, VOICES = 32 };
typedef struct { const float *all; int count; double at, step; float loud; float *own; } voice;       /* own: made for this one, so it goes with it */
static voice voices[VOICES];
static int next_voice;
static os_unfair_lock voices_lock = OS_UNFAIR_LOCK_INIT;
static AVAudioEngine *engine;
static const double RATE = 48000;

static void wake_sound(void)
{
    engine = [AVAudioEngine new];
    AVAudioFormat *format = [[AVAudioFormat alloc] initStandardFormatWithSampleRate:RATE channels:1];
    AVAudioSourceNode *source = [[AVAudioSourceNode alloc] initWithFormat:format renderBlock:
        ^OSStatus(BOOL *is_silence, const AudioTimeStamp *time, AVAudioFrameCount count, AudioBufferList *out) {
            (void)is_silence, (void)time;
            float *to = out->mBuffers[0].mData;
            memset(to, 0, count * sizeof *to);
            os_unfair_lock_lock(&voices_lock);
            for (int v = 0; v < VOICES; v++) {
                voice *one = &voices[v];
                for (AVAudioFrameCount i = 0; one->all && i < count; i++) {
                    int here = (int)one->at;
                    if (here + 1 >= one->count) {
                        one->all = NULL;
                        break;
                    }
                    float part = (float)(one->at - here);
                    to[i] += (one->all[here] * (1 - part) + one->all[here + 1] * part) * one->loud;
                    one->at += one->step;
                }
            }
            os_unfair_lock_unlock(&voices_lock);
            for (AVAudioFrameCount i = 0; i < count; i++) {
                to[i] = tanhf(to[i]);                   /* many at once get louder, but never break */
            }
            return noErr;
        }];
    [engine attachNode:source];
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"    /* the new way is not on older Macs */
    [engine connect:source to:engine.mainMixerNode format:format];
#pragma clang diagnostic pop
    [engine startAndReturnError:nil];                   /* a computer without sound can still play */
}

static void begin_voice(voice new)
{
    os_unfair_lock_lock(&voices_lock);
    voice *at = &voices[next_voice++ % VOICES];
    float *old = at->own;
    *at = new;
    os_unfair_lock_unlock(&voices_lock);
    free(old);                      /* nobody listens to that one any more */
}

void raylib_play(const char *file, float loud, float high_or_low)
{
    static struct { char file[256]; float *all; int count; double rate; } known[MOST_SOUNDS];
    static int count;
    int at = 0;
    SEEN(loud, high_or_low);
    SEEN_TEXT(file);
    if (access(file, R_OK) != 0) {
        fprintf(stderr, "raylib: cannot read the sound %s\n", file);
        exit(1);
    }
    if (host_rehearses) {
        return;
    }
    @autoreleasepool {
        if (!engine) {
            wake_sound();
        }
        while (at < count && strcmp(known[at].file, file) != 0) {
            at++;
        }
        if (at == count) {
            AVAudioFile *from = [[AVAudioFile alloc] initForReading:[NSURL fileURLWithPath:@(file)] error:nil];
            AVAudioPCMBuffer *all = from ? [[AVAudioPCMBuffer alloc] initWithPCMFormat:from.processingFormat frameCapacity:(AVAudioFrameCount)from.length] : nil;
            if (count == MOST_SOUNDS || strlen(file) >= sizeof known[at].file || !all || ![from readIntoBuffer:all error:nil]) {
                fprintf(stderr, "raylib: %d sounds is the most, and %s is too much, or not a sound\n", MOST_SOUNDS, file);
                exit(1);
            }
            strcpy(known[at].file, file);
            known[at].count = (int)all.frameLength;
            known[at].rate = from.processingFormat.sampleRate;
            known[at].all = malloc(all.frameLength * sizeof(float) + 1);
            memcpy(known[at].all, all.floatChannelData[0], all.frameLength * sizeof(float));
            count++;
        }
        begin_voice((voice){known[at].all, known[at].count, 0, known[at].rate / RATE * high_or_low, loud, NULL});
    }
}

void raylib_sound(const uint8_t *all, int32_t count, int32_t from, int32_t length, int32_t size, int32_t pace, float loud, float high)
{
    SEEN_SOUND();
    if (host_rehearses || length < size) {
        return;
    }
    @autoreleasepool {
        if (!engine) {
            wake_sound();
        }
    }
    float *made = malloc((size_t)(length / size) * sizeof *made);
    for (int32_t i = 0; i < length / size; i++) {
        made[i] = speaker_at(all + from, size, i);
    }
    begin_voice((voice){made, length / size, 0, pace / RATE * high, loud, made});
}
