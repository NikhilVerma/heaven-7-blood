// The window and the sound card. Blood draws every pixel and mixes every sample; this only shows and plays them.
#import <AppKit/AppKit.h>
#import <AudioToolbox/AudioToolbox.h>
#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>
#include <mach/mach_time.h>
#include <stdatomic.h>
#include <stdint.h>

enum { QUIT = 1, PAUSE = 2 };
static uint32_t keys;

@interface H7Window : NSWindow <NSWindowDelegate>
@end
@implementation H7Window
- (BOOL)canBecomeKeyWindow { return YES; }
- (BOOL)windowShouldClose:(NSWindow *)w { keys |= QUIT; return NO; }
- (void)keyDown:(NSEvent *)e {
    if (e.isARepeat) return;
    if (e.keyCode == 53) keys |= QUIT;
    else if (e.keyCode == 49) keys |= PAUSE;
    else if ([e.charactersIgnoringModifiers isEqualToString:@"f"]) [self toggleFullScreen:nil];
}
@end

static H7Window *win;
static CAMetalLayer *layer;
static id<MTLDevice> dev;
static id<MTLCommandQueue> queue;
static id<MTLRenderPipelineState> pipe_;
static id<MTLTexture> tex[2];
static int turn, pw, ph;

static NSString *const SHADER = @"#include <metal_stdlib>\nusing namespace metal;\n"
    "struct V { float4 p [[position]]; float2 t; };\n"
    "vertex V vs(uint i [[vertex_id]], constant float2 &s [[buffer(0)]]) {\n"
    "  float2 q = float2(i & 1, i >> 1); V o; o.p = float4((q * 2 - 1) * s, 0, 1); o.t = float2(q.x, 1 - q.y); return o; }\n"
    "fragment float4 fs(V v [[stage_in]], texture2d<float> t [[texture(0)]]) {\n"
    "  constexpr sampler s(filter::linear); return float4(t.sample(s, v.t).rgb, 1); }\n";

int32_t h7_open(uint32_t w, uint32_t h, uint32_t full) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        NSMenu *bar = [NSMenu new], *app = [NSMenu new];
        NSMenuItem *item = [NSMenuItem new];
        [bar addItem:item];
        [app addItemWithTitle:@"Quit" action:@selector(performClose:) keyEquivalent:@"q"];
        item.submenu = app;
        NSApp.mainMenu = bar;
        [NSApp finishLaunching];
        dev = MTLCreateSystemDefaultDevice();
        if (!dev) return 1;
        pw = w; ph = h;
        NSRect room = NSScreen.mainScreen.visibleFrame;
        double k = MIN(room.size.width * 0.9 / w, room.size.height * 0.9 / h);
        win = [[H7Window alloc] initWithContentRect:NSMakeRect(0, 0, w * k, h * k)
            styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable | NSWindowStyleMaskMiniaturizable
            backing:NSBackingStoreBuffered defer:NO];
        win.releasedWhenClosed = NO;
        win.title = @"Heaven 7";
        win.delegate = win;
        win.backgroundColor = NSColor.blackColor;
        win.collectionBehavior = NSWindowCollectionBehaviorFullScreenPrimary;
        layer = [CAMetalLayer layer];
        layer.device = dev;
        layer.pixelFormat = MTLPixelFormatBGRA8Unorm;
        layer.framebufferOnly = YES;
        layer.displaySyncEnabled = NO;
        layer.allowsNextDrawableTimeout = YES;
        NSView *v = win.contentView;
        v.layer = layer;
        v.wantsLayer = YES;
        queue = [dev newCommandQueue];
        NSError *err = nil;
        id<MTLLibrary> lib = [dev newLibraryWithSource:SHADER options:nil error:&err];
        if (!lib) { NSLog(@"%@", err); return 2; }
        MTLRenderPipelineDescriptor *d = [MTLRenderPipelineDescriptor new];
        d.vertexFunction = [lib newFunctionWithName:@"vs"];
        d.fragmentFunction = [lib newFunctionWithName:@"fs"];
        d.colorAttachments[0].pixelFormat = layer.pixelFormat;
        pipe_ = [dev newRenderPipelineStateWithDescriptor:d error:&err];
        if (!pipe_) { NSLog(@"%@", err); return 3; }
        MTLTextureDescriptor *t = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:w height:h mipmapped:NO];
        t.usage = MTLTextureUsageShaderRead;
        t.storageMode = MTLStorageModeShared;
        for (int i = 0; i < 2; i++) tex[i] = [dev newTextureWithDescriptor:t];
        [win center];
        [win makeKeyAndOrderFront:nil];
        [NSApp activateIgnoringOtherApps:YES];
        if (full) { [win toggleFullScreen:nil]; [NSCursor setHiddenUntilMouseMoves:YES]; }
    }
    return 0;
}

uint32_t h7_poll(void) {
    @autoreleasepool {
        for (NSEvent *e; (e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:nil inMode:NSDefaultRunLoopMode dequeue:YES]);) [NSApp sendEvent:e];
    }
    uint32_t k = keys;
    keys = 0;
    return k;
}

void h7_show(const uint32_t *px, size_t n, uint32_t stride) {
    if (n < (size_t)stride * ph) return;
    @autoreleasepool {
        id<MTLTexture> t = tex[turn ^= 1];
        [t replaceRegion:MTLRegionMake2D(0, 0, pw, ph) mipmapLevel:0 withBytes:px bytesPerRow:stride * 4];
        NSSize s = win.contentView.bounds.size;
        double k = win.backingScaleFactor;
        CGSize want = CGSizeMake(MAX(s.width * k, 1), MAX(s.height * k, 1));
        if (!CGSizeEqualToSize(layer.drawableSize, want)) { layer.contentsScale = k; layer.drawableSize = want; }
        id<CAMetalDrawable> d = [layer nextDrawable];
        if (!d) return;
        // Keep the picture's shape, with black bars where the screen has another one.
        double pic = (double)pw / ph, scr = want.width / want.height;
        float fit[2] = { scr > pic ? pic / scr : 1, scr > pic ? 1 : scr / pic };
        MTLRenderPassDescriptor *p = [MTLRenderPassDescriptor new];
        p.colorAttachments[0].texture = d.texture;
        p.colorAttachments[0].loadAction = MTLLoadActionClear;
        p.colorAttachments[0].storeAction = MTLStoreActionStore;
        id<MTLCommandBuffer> c = [queue commandBuffer];
        id<MTLRenderCommandEncoder> e = [c renderCommandEncoderWithDescriptor:p];
        [e setRenderPipelineState:pipe_];
        [e setVertexBytes:fit length:sizeof fit atIndex:0];
        [e setFragmentTexture:t atIndex:0];
        [e drawPrimitives:MTLPrimitiveTypeTriangleStrip vertexStart:0 vertexCount:4];
        [e endEncoding];
        [c presentDrawable:d];
        [c commit];
    }
}

// ---- sound ----

enum { RING = 1 << 17 };
static int16_t ring[RING * 2];
static _Atomic uint64_t written, played;
static _Atomic uint64_t mark_frame, mark_time;
static _Atomic int going;
static AudioUnit unit;
static mach_timebase_info_data_t base;

static OSStatus render(void *u, AudioUnitRenderActionFlags *f, const AudioTimeStamp *ts, UInt32 bus, UInt32 n, AudioBufferList *io) {
    int16_t *o = io->mBuffers[0].mData;
    uint64_t p = played, w = written;
    if (!going || p + n > w) { memset(o, 0, n * 4); return noErr; }
    for (UInt32 i = 0; i < n; i++) {
        size_t k = (p + i) % RING;
        o[i * 2] = ring[k * 2];
        o[i * 2 + 1] = ring[k * 2 + 1];
    }
    // The moment these samples reach the speaker. The picture follows it.
    mark_time = ts->mHostTime;
    mark_frame = p;
    played = p + n;
    return noErr;
}

int32_t h7_sound_open(float volume) {
    mach_timebase_info(&base);
    AudioComponentDescription d = { kAudioUnitType_Output, kAudioUnitSubType_DefaultOutput, kAudioUnitManufacturer_Apple, 0, 0 };
    AudioComponent c = AudioComponentFindNext(NULL, &d);
    if (!c || AudioComponentInstanceNew(c, &unit)) return 1;
    AudioStreamBasicDescription a = { 44100, kAudioFormatLinearPCM, kAudioFormatFlagIsSignedInteger | kAudioFormatFlagIsPacked, 4, 1, 4, 2, 16, 0 };
    AURenderCallbackStruct r = { render, NULL };
    if (AudioUnitSetProperty(unit, kAudioUnitProperty_StreamFormat, kAudioUnitScope_Input, 0, &a, sizeof a)) return 2;
    if (AudioUnitSetProperty(unit, kAudioUnitProperty_SetRenderCallback, kAudioUnitScope_Input, 0, &r, sizeof r)) return 3;
    AudioUnitSetParameter(unit, kHALOutputParam_Volume, kAudioUnitScope_Global, 0, volume, 0);
    return AudioUnitInitialize(unit) || AudioOutputUnitStart(unit) ? 4 : 0;
}

/// Samples that fit in the buffer now.
uint32_t h7_sound_room(void) { return (uint32_t)(RING - (written - played)); }

void h7_sound_push(const int16_t *s, size_t n) {
    uint64_t w = written;
    for (size_t i = 0; i < n / 2; i++) {
        size_t k = (w + i) % RING;
        ring[k * 2] = s[i * 2];
        ring[k * 2 + 1] = s[i * 2 + 1];
    }
    written = w + n / 2;
}

void h7_sound_go(uint32_t on) { going = on; }

/// The sample now leaving the speaker.
double h7_sound_at(void) {
    uint64_t f, t;
    do { f = mark_frame; t = mark_time; } while (f != mark_frame);
    if (!t) return 0;
    double s = f, now = (double)mach_absolute_time(), run = (now - (double)t) * base.numer / base.denom * 44100e-9;
    double top = (double)played;
    s += run;
    return s < 0 ? 0 : s > top ? top : s;
}

void h7_close(void) {
    if (unit) AudioOutputUnitStop(unit);
    [win orderOut:nil];
}
