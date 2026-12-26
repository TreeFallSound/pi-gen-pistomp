/* The bundle's lv2:binary: loads the build of the plugin that suits this CPU. */
#define _GNU_SOURCE
#include <asm/hwcap.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/auxv.h>

/* Everything -mcpu=cortex-a76 lets the compiler use, not only what the current
 * rpi5 build does use: a missing one is a SIGILL that takes down mod-host. */
#define A76_HWCAPS (HWCAP_CRC32 | HWCAP_ATOMICS | HWCAP_ASIMDRDM | HWCAP_LRCPC | \
                    HWCAP_ASIMDDP | HWCAP_FPHP | HWCAP_ASIMDHP)

typedef const void *(*descriptor_fn)(uint32_t);

static descriptor_fn load(const char *name)
{
    Dl_info self;
    char path[4096];

    if (!dladdr((void *)load, &self))
        return NULL;
    const char *slash = strrchr(self.dli_fname, '/');
    int dir = slash ? (int)(slash - self.dli_fname) + 1 : 0;
    if (snprintf(path, sizeof path, "%.*s%s", dir, self.dli_fname, name) >= (int)sizeof path)
        return NULL;

    void *lib = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    descriptor_fn fn = lib ? (descriptor_fn)dlsym(lib, "lv2_descriptor") : NULL;
    if (!fn)
        fprintf(stderr, "nam-lv2: %s\n", dlerror());
    return fn;
}

__attribute__((visibility("default"))) const void *lv2_descriptor(uint32_t index)
{
    static descriptor_fn fn;

    if (!fn && (getauxval(AT_HWCAP) & A76_HWCAPS) == A76_HWCAPS)
        fn = load("neural_amp_modeler-rpi5.so");
    if (!fn)
        fn = load("neural_amp_modeler-rpi4.so");
    return fn ? fn(index) : NULL;
}
