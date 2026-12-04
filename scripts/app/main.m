// Native macOS shell for the WebAgentTester (scripts/studio.py).
// Starts (or reuses) the studio server on 127.0.0.1:<port> and shows it in a WKWebView.
#import <Cocoa/Cocoa.h>
#import <WebKit/WebKit.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>

static const int kPort = 8787;

static BOOL portOpen(int port) {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return NO;
    struct sockaddr_in addr = {0};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    inet_pton(AF_INET, "127.0.0.1", &addr.sin_addr);
    BOOL ok = connect(fd, (struct sockaddr *)&addr, sizeof(addr)) == 0;
    close(fd);
    return ok;
}

static BOOL isProjectDir(NSString *p) {
    return p.length &&
        [[NSFileManager defaultManager] fileExistsAtPath:[p stringByAppendingPathComponent:@"scripts/studio.py"]];
}

// Priority: env STUDIO_PROJECT_DIR > path baked in at build time > ~/projects/mobile-agent-testers
static NSString *findProjectDir(void) {
    NSString *env = NSProcessInfo.processInfo.environment[@"STUDIO_PROJECT_DIR"];
    NSString *baked = [NSBundle.mainBundle objectForInfoDictionaryKey:@"StudioProjectDir"];
    NSString *def = [NSHomeDirectory() stringByAppendingPathComponent:@"projects/mobile-agent-testers"];
    for (NSString *c in @[env ?: @"", baked ?: @"", def]) {
        NSString *p = c.stringByExpandingTildeInPath;
        if (isProjectDir(p)) return p;
    }
    return nil;
}

@interface AppDelegate : NSObject <NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate>
@property (strong) NSWindow *window;
@property (strong) WKWebView *web;
@property (strong) NSTask *server;
@property (strong) NSTimer *poll;
@property (assign) int tries;
@property (assign) BOOL shuttingDown;
@property (assign) BOOL hasRestarted;
@end

@implementation AppDelegate

- (void)applicationDidFinishLaunching:(NSNotification *)n {
    [self buildMenu];
    NSRect frame = NSMakeRect(0, 0, 1280, 860);
    self.window = [[NSWindow alloc] initWithContentRect:frame
        styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable
        backing:NSBackingStoreBuffered defer:NO];
    self.window.title = @"WebAgentTester";
    self.window.releasedWhenClosed = NO;
    [self.window center];
    self.window.frameAutosaveName = @"StudioMain";
    WKWebViewConfiguration *cfg = [[WKWebViewConfiguration alloc] init];
    cfg.websiteDataStore = [WKWebsiteDataStore nonPersistentDataStore];
    self.web = [[WKWebView alloc] initWithFrame:frame configuration:cfg];
    self.web.navigationDelegate = self;
    self.web.UIDelegate = self;
    self.window.contentView = self.web;
    [self.window makeKeyAndOrderFront:nil];
    [NSApp activateIgnoringOtherApps:YES];
    [self showMessage:@"正在啟動 Studio…"];

    if (!portOpen(kPort) && ![self startServer]) return;
    [self pollUntilReady];
}

- (void)pollUntilReady {
    [self.poll invalidate];
    self.tries = 0;
    self.poll = [NSTimer scheduledTimerWithTimeInterval:0.3 repeats:YES block:^(NSTimer *t) {
        self.tries++;
        if (portOpen(kPort)) {
            [t invalidate];
            self.poll = nil;
            NSURL *url = [NSURL URLWithString:[NSString stringWithFormat:@"http://127.0.0.1:%d/", kPort]];
            NSURLRequest *req = [NSURLRequest requestWithURL:url
                                                 cachePolicy:NSURLRequestReloadIgnoringLocalCacheData
                                             timeoutInterval:30.0];
            [self.web loadRequest:req];
        } else if (self.tries > 100 || (self.server && !self.server.isRunning)) {
            [t invalidate];
            self.poll = nil;
            [self showMessage:@"Studio 伺服器無法啟動。詳見 ~/Library/Logs/WebAgentTester.log"];
        }
    }];
}

- (BOOL)startServer {
    NSString *proj = findProjectDir();
    if (!proj) {
        [self showMessage:@"找不到專案目錄 (scripts/studio.py)。請設定環境變數 STUDIO_PROJECT_DIR，或重新執行 scripts/build_app.sh。"];
        return NO;
    }
    NSString *py = [proj stringByAppendingPathComponent:@".venv/bin/python"];
    if (![[NSFileManager defaultManager] isExecutableFileAtPath:py]) py = @"/usr/bin/python3";
    NSMutableDictionary *env = [NSProcessInfo.processInfo.environment mutableCopy];
    NSString *home = NSHomeDirectory();
    NSString *extra = [NSString stringWithFormat:@"/opt/homebrew/bin:/usr/local/bin:%@/.local/bin:%@/.claude/local:%@/.npm-global/bin:%@/.gemini/antigravity/bin:/usr/bin:/bin:/usr/sbin:/sbin:",
                       home, home, home, home];
    env[@"PATH"] = [extra stringByAppendingString:env[@"PATH"] ?: @""];
    env[@"PYTHONUNBUFFERED"] = @"1";
    self.server = [[NSTask alloc] init];
    self.server.executableURL = [NSURL fileURLWithPath:py];
    self.server.arguments = @[[proj stringByAppendingPathComponent:@"scripts/studio.py"],
                              @"--no-browser", @"--port", [NSString stringWithFormat:@"%d", kPort]];
    self.server.currentDirectoryURL = [NSURL fileURLWithPath:proj];
    self.server.environment = env;
    NSString *log = [NSHomeDirectory() stringByAppendingPathComponent:@"Library/Logs/WebAgentTester.log"];
    [[NSFileManager defaultManager] createFileAtPath:log contents:nil attributes:nil];
    NSFileHandle *fh = [NSFileHandle fileHandleForWritingAtPath:log];
    self.server.standardOutput = fh;
    self.server.standardError = fh;
    __weak typeof(self) weakSelf = self;
    self.server.terminationHandler = ^(NSTask *task) {
        dispatch_async(dispatch_get_main_queue(), ^{
            __strong typeof(self) strongSelf = weakSelf;
            if (!strongSelf || strongSelf.shuttingDown) return;
            if (strongSelf.server != task) return;
            if (!strongSelf.hasRestarted) {
                strongSelf.hasRestarted = YES;
                [strongSelf showMessage:@"Studio 伺服器異常退出，正在嘗試重新啟動…"];
                if ([strongSelf startServer]) {
                    [strongSelf pollUntilReady];
                }
            } else {
                [strongSelf showMessage:@"Studio 伺服器意外終止。詳見 ~/Library/Logs/WebAgentTester.log"];
            }
        });
    };
    NSError *err = nil;
    if (![self.server launchAndReturnError:&err]) {
        self.server.terminationHandler = nil;
        [self showMessage:[NSString stringWithFormat:@"無法啟動伺服器：%@", err.localizedDescription]];
        self.server = nil;
        return NO;
    }
    return YES;
}

- (void)showMessage:(NSString *)msg {
    NSString *html = [NSString stringWithFormat:
        @"<body style='font:16px -apple-system;display:flex;align-items:center;justify-content:center;height:90vh;color:#888'><p>%@</p></body>", msg];
    [self.web loadHTMLString:html baseURL:nil];
}

- (void)stopServer {
    self.shuttingDown = YES;
    [self.poll invalidate];
    self.poll = nil;
    NSTask *t = self.server;
    if (!t) return;
    t.terminationHandler = nil;
    if (t.isRunning) {
        [t terminate];
        for (int i = 0; i < 30 && t.isRunning; i++) usleep(100000);
        if (t.isRunning) kill(t.processIdentifier, SIGKILL);
    }
    self.server = nil;
}

- (void)applicationWillTerminate:(NSNotification *)n { [self stopServer]; }
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)s { return YES; }

// Open target=_blank links and non-local URLs in the default browser.
- (WKWebView *)webView:(WKWebView *)w createWebViewWithConfiguration:(WKWebViewConfiguration *)c
   forNavigationAction:(WKNavigationAction *)a windowFeatures:(WKWindowFeatures *)f {
    if (a.request.URL) [NSWorkspace.sharedWorkspace openURL:a.request.URL];
    return nil;
}

- (void)webView:(WKWebView *)w decidePolicyForNavigationAction:(WKNavigationAction *)a
decisionHandler:(void (^)(WKNavigationActionPolicy))h {
    NSURL *u = a.request.URL;
    BOOL local = !u.host || [u.host isEqualToString:@"127.0.0.1"] || [u.host isEqualToString:@"localhost"];
    if (a.navigationType == WKNavigationTypeLinkActivated && !local) {
        [NSWorkspace.sharedWorkspace openURL:u];
        h(WKNavigationActionPolicyCancel);
    } else {
        h(WKNavigationActionPolicyAllow);
    }
}

- (void)webView:(WKWebView *)w runOpenPanelWithParameters:(WKOpenPanelParameters *)p
initiatedByFrame:(WKFrameInfo *)f completionHandler:(void (^)(NSArray<NSURL *> *))h {
    NSOpenPanel *panel = [NSOpenPanel openPanel];
    panel.allowsMultipleSelection = p.allowsMultipleSelection;
    [panel beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse r) {
        h(r == NSModalResponseOK ? panel.URLs : nil);
    }];
}

- (void)reload:(id)s { [self.web reloadFromOrigin]; }

- (void)buildMenu {
    NSMenu *bar = [[NSMenu alloc] init];
    NSMenuItem *appItem = [[NSMenuItem alloc] init];
    [bar addItem:appItem];
    NSMenu *app = [[NSMenu alloc] init];
    [app addItemWithTitle:@"結束 WebAgentTester" action:@selector(terminate:) keyEquivalent:@"q"];
    appItem.submenu = app;
    NSMenuItem *viewItem = [[NSMenuItem alloc] init];
    [bar addItem:viewItem];
    NSMenu *view = [[NSMenu alloc] initWithTitle:@"檢視"];
    [view addItemWithTitle:@"重新整理" action:@selector(reload:) keyEquivalent:@"r"];
    viewItem.submenu = view;
    NSMenuItem *editItem = [[NSMenuItem alloc] init];
    [bar addItem:editItem];
    NSMenu *edit = [[NSMenu alloc] initWithTitle:@"編輯"];
    [edit addItemWithTitle:@"剪下" action:@selector(cut:) keyEquivalent:@"x"];
    [edit addItemWithTitle:@"拷貝" action:@selector(copy:) keyEquivalent:@"c"];
    [edit addItemWithTitle:@"貼上" action:@selector(paste:) keyEquivalent:@"v"];
    [edit addItemWithTitle:@"全選" action:@selector(selectAll:) keyEquivalent:@"a"];
    editItem.submenu = edit;
    NSApp.mainMenu = bar;
}
@end

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        app.activationPolicy = NSApplicationActivationPolicyRegular;
        AppDelegate *d = [[AppDelegate alloc] init];
        app.delegate = d;
        [app run];
    }
    return 0;
}
