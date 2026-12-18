/*
 * render — draw a boot story into a 320x240 RGB565 framebuffer (native order).
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#ifndef RENDER_H
#define RENDER_H

#include <stdint.h>
#include "release.h"
#include "story.h"

#define LCD_W       320
#define LCD_H       240
#define LCD_PIXELS  (LCD_W * LCD_H)

/* now_ms drives elapsed times and, with animate, the activity bar. A frame that
 * nothing repaints sets animate to 0: its bar sits centred, not frozen mid-sweep.
 * rel, if not NULL, puts the version and the apt channel in the top-left corner. */
void render_story(uint16_t *fb, const struct story *s, const struct release *rel,
                  int64_t now_ms, int animate);

/* Paint a legacy message over a pre-rendered image, as lcd-splash 1.0 did. */
void render_legacy_message(uint16_t *fb, const char *msg);

#endif
