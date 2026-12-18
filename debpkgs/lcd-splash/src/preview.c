/*
 * lcd-splash-preview — render a boot story to a PPM file on the host.
 *
 * Same story and render code as the device; only the output differs. The
 * framebuffer is RGB565, so the preview shows the panel's colour depth.
 *
 * usage: lcd-splash-preview <events-file> <now-seconds> <out.ppm> [root]
 *        root: a tree with var/lib/dpkg/status and etc/apt/sources.list.d/, for
 *        the version and channel corner; without it the corner is empty.
 *        lcd-splash-preview --legacy <image-name> [message]   (print mapped events)
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "render.h"
#include "story.h"

int main(int argc, char *argv[])
{
    if (argc >= 3 && !strcmp(argv[1], "--legacy")) {
        struct legacy_event ev[2];
        int n = legacy_events(argv[2], argc > 3 ? argv[3] : NULL, ev);
        if (n == 0) puts("(unknown image: painted as a picture)");
        for (int i = 0; i < n; i++)
            printf("%s %s%s%s\n", ev[i].verb, ev[i].stage,
                   ev[i].text ? " " : "", ev[i].text ? ev[i].text : "");
        return 0;
    }
    if (argc != 4 && argc != 5) {
        fprintf(stderr, "usage: lcd-splash-preview <events> <now-seconds> <out.ppm> [root]\n");
        return 1;
    }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror(argv[1]); return 1; }
    static char buf[65536];
    long len = (long)fread(buf, 1, sizeof(buf), f);
    fclose(f);

    struct story s;
    story_init(&s);
    story_apply_buf(&s, buf, len);

    struct release rel;
    if (argc == 5)
        release_read(&rel, argv[4]);

    static uint16_t fb[LCD_PIXELS];
    render_story(fb, &s, argc == 5 ? &rel : NULL, (int64_t)(atof(argv[2]) * 1000.0), 1);

    FILE *o = fopen(argv[3], "wb");
    if (!o) { perror(argv[3]); return 1; }
    fprintf(o, "P6\n%d %d\n255\n", LCD_W, LCD_H);
    for (int i = 0; i < LCD_PIXELS; i++) {
        uint16_t p = fb[i];
        unsigned char rgb[3] = {
            (unsigned char)(((p >> 11) & 0x1F) * 255 / 31),
            (unsigned char)(((p >> 5) & 0x3F) * 255 / 63),
            (unsigned char)((p & 0x1F) * 255 / 31),
        };
        fwrite(rgb, 1, 3, o);
    }
    fclose(o);
    return 0;
}
