// What Blood's window library doesn't do on a Mac.
#import <AppKit/AppKit.h>
#import <QuartzCore/CAMetalLayer.h>
void *blood_mac_nswindow(uint64_t host);

static CAMetalLayer *metal(CALayer *l) {
    if ([l isKindOfClass:CAMetalLayer.class]) return (CAMetalLayer *)l;
    for (CALayer *s in l.sublayers) { CAMetalLayer *m = metal(s); if (m) return m; }
    return nil;
}

// Metal keeps three pictures of the window, 15 MB each at the first size. Two are enough here.
// The activity keeps the screen on, and macOS from slowing the clock when the window is covered.
// 0 as long as the window has no Metal layer yet.
uint32_t vhi_mac_setup(uint64_t host) {
    static id<NSObject> activity;
    if (!activity) activity = [NSProcessInfo.processInfo beginActivityWithOptions:NSActivityUserInitiated | NSActivityIdleDisplaySleepDisabled reason:@"Shows and streams the hands"];
    NSWindow *w = (__bridge NSWindow *)blood_mac_nswindow(host);
    CAMetalLayer *m = metal(w.contentView.layer);
    m.maximumDrawableCount = 2;
    return m != nil;
}
