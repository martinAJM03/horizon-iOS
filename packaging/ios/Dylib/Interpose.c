// The injected touch-layout library.
//
// A dylib injected into HorizonGame.app loads before the game's first frame, but
// the game finds its launcher with dlopen on the framework path in its own bundle
// (crates/horizon-ios-launcher). Interpose dlopen so that one path resolves to
// this library, which carries the same C exports as HorizonLauncherKit (the
// launcher and its touch layout editor). Every other dlopen passes through.
//
// Both install routes work: injected into the app's main executable, or renamed
// over Frameworks/HorizonLauncherKit.framework/HorizonLauncherKit.

#include <dlfcn.h>
#include <stddef.h>
#include <string.h>

static void *(*real_dlopen)(const char *, int);

void *horizon_dlopen(const char *path, int mode) {
    if (real_dlopen == NULL) {
        real_dlopen = (void *(*)(const char *, int))dlsym(RTLD_DEFAULT, "dlopen");
        if (real_dlopen == NULL) {
            real_dlopen = (void *(*)(const char *, int))dlsym(RTLD_NEXT, "dlopen");
        }
        if (real_dlopen == NULL) {
            return NULL;
        }
    }
    if (path != NULL && strstr(path, "HorizonLauncherKit.framework/HorizonLauncherKit") != NULL) {
        Dl_info info;
        if (dladdr((const void *)&horizon_dlopen, &info) != 0 && info.dli_fname != NULL) {
            void *self = real_dlopen(info.dli_fname, RTLD_LAZY | RTLD_NOLOAD);
            if (self != NULL) {
                return self;
            }
            return real_dlopen(info.dli_fname, mode);
        }
    }
    return real_dlopen(path, mode);
}

// dyld rewrites every dlopen binding in the process to horizon_dlopen.
__attribute__((used)) static struct {
    const void *replacement;
    const void *replacee;
} _interpose_dlopen __attribute__((section("__DATA,__interpose"))) = {
    (const void *)&horizon_dlopen,
    (const void *)&dlopen,
};
