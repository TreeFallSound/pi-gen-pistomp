/*
 * render — layout and drawing for every lcd-splash screen. No I/O.
 *
 * Layout (y): the logo and icon strip where lcd-splash 1.0 drew them (the logo
 * 4 px lower, to clear the release corner), the activity bar and times under the
 * strip, the words centred in the space left below, the boot clock in the
 * top-right corner and the version and apt channel in the top-left one.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "render.h"

#include <stdio.h>
#include <string.h>

#include "font_big.h"
#include "font_mid.h"
#include "font_small.h"
#include "icons.h"

/* ── colours ──────────────────────────────────────────────── */

struct rgb { uint8_t r, g, b; };

static const struct rgb C_WHITE  = { 235, 235, 235 };
static const struct rgb C_TEXT2  = { 150, 150, 150 };
static const struct rgb C_DIM    = {  49,  49,  49 };   /* designer's pending grey */
static const struct rgb C_CLOCK  = {  90,  90,  90 };
static const struct rgb C_OK     = {  40, 200,  70 };
static const struct rgb C_WARN   = { 255, 176,   0 };
static const struct rgb C_FAIL   = { 235,  35,  35 };
static const struct rgb C_BLACK  = {   0,   0,   0 };

/* Apt channels. Not amber: amber already means slow or warning. */
static const struct rgb C_TESTING  = { 160, 110, 255 };  /* violet: no stage uses it */
static const struct rgb C_UNSTABLE = { 200,  30, 115 };

/* Active accents follow the designer's icon colours. */
static const struct rgb accent[ST_COUNT] = {
    [ST_CARD]    = { 120, 230,  80 },
    [ST_ENGINE]  = {   0, 173, 222 },
    [ST_PLUGINS] = { 255,  99,   0 },
    [ST_WEBUI]   = {   0, 255, 255 },
    [ST_APP]     = { 255,   0, 255 },
    [ST_FS]      = {   0, 173, 222 },
    [ST_SETUP]   = { 255,  99,   0 },
    [ST_WIFI]    = {   0, 255, 255 },
    [ST_FINISH]  = { 120, 230,  80 },
};

static const struct art *const stage_art[ST_COUNT] = {
    &art_card, &art_engine, &art_plugins, &art_webui, &art_app,
    &art_fs, &art_setup, &art_wifi, &art_reboot,
};

static uint16_t pack(struct rgb c)
{
    return (uint16_t)(((c.r & 0xF8) << 8) | ((c.g & 0xFC) << 3) | (c.b >> 3));
}

static struct rgb scale(struct rgb c, int num, int den)
{
    return (struct rgb){ (uint8_t)(c.r * num / den), (uint8_t)(c.g * num / den),
                         (uint8_t)(c.b * num / den) };
}

static void blend(uint16_t *px, struct rgb c, unsigned a)
{
    if (a == 0) return;
    if (a >= 255) { *px = pack(c); return; }
    uint16_t d = *px;
    unsigned dr = (d >> 8) & 0xF8, dg = (d >> 3) & 0xFC, db = (d << 3) & 0xF8;
    struct rgb o = {
        (uint8_t)((c.r * a + dr * (255 - a)) / 255),
        (uint8_t)((c.g * a + dg * (255 - a)) / 255),
        (uint8_t)((c.b * a + db * (255 - a)) / 255),
    };
    *px = pack(o);
}

static void fill(uint16_t *fb, int x0, int y0, int w, int h, struct rgb c)
{
    uint16_t v = pack(c);
    for (int y = y0; y < y0 + h; y++)
        for (int x = x0; x < x0 + w; x++)
            if (x >= 0 && x < LCD_W && y >= 0 && y < LCD_H)
                fb[y * LCD_W + x] = v;
}

static void mask(uint16_t *fb, const unsigned char *m, int w, int h, int x0, int y0,
                 struct rgb c)
{
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int X = x0 + x, Y = y0 + y;
            if (X >= 0 && X < LCD_W && Y >= 0 && Y < LCD_H)
                blend(&fb[Y * LCD_W + X], c, m[y * w + x]);
        }
}

static void icon(uint16_t *fb, const unsigned char *m, int size, int x, int y, struct rgb c)
{
    mask(fb, m, size, size, x, y, c);
}

/* ── text ─────────────────────────────────────────────────── */

struct font { int w, h, bpg, n; const unsigned char *data; };

static const struct font F_BIG   = { BIG_W, BIG_H, BIG_BPG, BIG_N, &big_data[0][0] };
static const struct font F_MID   = { MID_W, MID_H, MID_BPG, MID_N, &mid_data[0][0] };
static const struct font F_SMALL = { SMALL_W, SMALL_H, SMALL_BPG, SMALL_N, &small_data[0][0] };

static int text_w(const struct font *f, const char *s) { return (int)strlen(s) * f->w; }

static void text(uint16_t *fb, const struct font *f, int x, int y, const char *s,
                 struct rgb c)
{
    uint16_t v = pack(c);
    int bpr = (f->w + 7) / 8;
    for (; *s; s++, x += f->w) {
        unsigned char ch = (unsigned char)*s;
        if (ch >= f->n) continue;
        const unsigned char *g = f->data + (size_t)ch * f->bpg;
        for (int row = 0; row < f->h; row++)
            for (int col = 0; col < f->w; col++)
                if (g[row * bpr + col / 8] & (0x80 >> (col % 8))) {
                    int X = x + col, Y = y + row;
                    if (X >= 0 && X < LCD_W && Y >= 0 && Y < LCD_H)
                        fb[Y * LCD_W + X] = v;
                }
    }
}

static void text_c(uint16_t *fb, const struct font *f, int y, const char *s, struct rgb c)
{
    text(fb, f, (LCD_W - text_w(f, s)) / 2, y, s, c);
}

/* A label is one line when it fits the panel, else two. */
static int text_lines(const struct font *f, const char *s)
{
    return (int)strlen(s) <= LCD_W / f->w - 1 ? 1 : 2;
}

/* The space to break on so the two lines are as even as possible: the last word
 * is not left alone on its own line, and the shorter line carries its share.
 * A split that needs no ellipsis beats one that does. */
static int break_at(const char *s, int len, int max)
{
    int best = 0;
    for (int pass = 0; pass < 2 && best == 0; pass++) {
        int best_err = 0;
        for (int p = 1; p < len; p++) {
            if (s[p] != ' ')
                continue;
            const char *rest = s + p;
            while (*rest == ' ')
                rest++;
            int second = (int)strlen(rest);
            if (p > max || (pass == 0 && second > max))
                continue;
            if (second > max)
                second = max;       /* the second line ends in an ellipsis */
            int err = p > second ? p - second : second - p;
            if (best == 0 || err < best_err) {
                best = p;
                best_err = err;
            }
        }
    }
    return best;
}

/* Centre s in up to two lines; returns the y below the last line. Text past the
 * second line is marked with an ellipsis rather than dropped in silence. */
static int text_wrap(uint16_t *fb, const struct font *f, int y, const char *s, struct rgb c)
{
    int max = LCD_W / f->w - 1;
    char a[96], b[96];
    if (text_lines(f, s) == 1) {
        text_c(fb, f, y, s, c);
        return y + f->h;
    }
    int cut = break_at(s, (int)strlen(s), max);
    if (cut == 0) {         /* one word longer than the panel */
        cut = max;
        while (cut > 0 && s[cut] != ' ')
            cut--;
        if (cut == 0)
            cut = max;
    }
    snprintf(a, sizeof(a), "%.*s", cut, s);
    const char *rest = s + cut;
    while (*rest == ' ')
        rest++;
    snprintf(b, sizeof(b), "%.*s", max, rest);
    if (strlen(rest) > (size_t)max) {
        size_t n = strlen(b);
        snprintf(b + n - 3, 4, "...");
    }
    text_c(fb, f, y, a, c);
    text_c(fb, f, y + f->h, b, c);
    return y + 2 * f->h;
}

/* ── pieces ───────────────────────────────────────────────── */

#define LOGO_Y      31      /* logo 31..72 */
#define ICON        40
#define BAR_DY      44      /* activity bar, 3 px under its icon */
#define TIMES_DY    50      /* the active stage's seconds, 12 px */
#define STRIP_H     62      /* icons, bar and times */

#define ADV_GAP     6
#define HINT_GAP    4
#define WORDS_RAISE 2       /* the words sit this far above true centre */

#define CLOCK_M     6       /* the clock's margin from the top and right edges */

#define FINAL_TOP   73      /* final screens centre one block in 73..239 */
#define FINAL_BOTTOM LCD_H
#define FINAL_GAP   6
#define FATAL_RAISE 8       /* the fatal block sits this far above true centre */
#define ICON_GAP    12      /* from a final icon's lowest ink to its label */

static void logo(uint16_t *fb)
{
    mask(fb, logo_mask, LOGO_W, LOGO_H, (LCD_W - LOGO_W) / 2, LOGO_Y, C_WHITE);
}

static void fmt_secs(char *buf, size_t n, int64_t ms)
{
    if (ms < 10000)
        snprintf(buf, n, "%d.%ds", (int)(ms / 1000), (int)(ms % 1000 / 100));
    else
        snprintf(buf, n, "%ds", (int)(ms / 1000));
}

static void fmt_clock(char *buf, size_t n, int64_t ms)
{
    int s = (int)(ms / 1000), m = s / 60, h = m / 60, d = h / 24;
    if (d)
        snprintf(buf, n, "%dd%dh%dm", d, h % 24, m % 60);
    else if (h)
        snprintf(buf, n, "%dh%dm", h, m % 60);
    else if (m)
        snprintf(buf, n, "%dm%ds", m, s % 60);
    else
        snprintf(buf, n, "%ds", s);
}

static void lower_first(char *dst, size_t n, const char *src)
{
    snprintf(dst, n, "%s", src);
    if (dst[0] >= 'A' && dst[0] <= 'Z' && dst[1] >= 'a' && dst[1] <= 'z')
        dst[0] = (char)(dst[0] - 'A' + 'a');
}

static void badge(uint16_t *fb, const unsigned char *m, int x, int y, struct rgb c)
{
    icon(fb, icon_badge_ring, ICON_BADGE_RING_SIZE, x - 2, y - 2, C_BLACK);
    icon(fb, m, ICON_BADGE_OK_SIZE, x, y, c);
}

/* Top of the 40 px row that holds each flow's icons in the 1.0 artwork. */
static const int strip_y[] = { [FLOW_BOOT] = 104, [FLOW_FIRSTBOOT] = 107 };

static void art(uint16_t *fb, const struct art *a, int x, int y, struct rgb c)
{
    mask(fb, a->m, a->w, a->h, x, y, c);
}

static void strip(uint16_t *fb, const struct story *s, int64_t now, int animate)
{
    int first = flow_first(s->flow), last = flow_last(s->flow);
    int y0 = strip_y[s->flow];

    for (int i = first; i <= last; i++) {
        const struct stage *st = &s->st[i];
        const struct art *a = stage_art[i];
        int x = a->x + a->w / 2 - ICON / 2;     /* the icon's 40 px column */
        int64_t elapsed = -1;
        int slow = 0;
        struct rgb ic = C_DIM, tc = C_TEXT2;

        switch (st->state) {
        case SS_PENDING:
            break;
        case SS_ACTIVE:
            ic = accent[i];
            elapsed = now - st->t_start;
            if (elapsed < 3000) elapsed = -1;
            if (elapsed / 1000 >= stage_info[i].slow_s) tc = C_WARN;
            break;
        case SS_DONE:
            /* A finished stage keeps no number: only the stage that is still
             * running has a time worth reading. A slow one keeps an amber "!". */
            ic = C_WHITE;
            slow = st->t_start >= 0 && st->t_end >= st->t_start &&
                   st->t_end - st->t_start >= (int64_t)stage_info[i].slow_s * 1000;
            break;
        case SS_FAILED:
            ic = C_FAIL;
            tc = C_FAIL;
            break;
        }
        if (st->warned && st->state == SS_DONE) ic = C_WARN;

        art(fb, a, a->x, a->y, ic);

        int bx = a->x + a->w - ICON_BADGE_OK_SIZE + 3, by = a->y + a->h - ICON_BADGE_OK_SIZE + 3;
        if (st->state == SS_FAILED)
            badge(fb, icon_badge_alert, bx, by, C_FAIL);
        else if (st->warned && st->state != SS_PENDING)
            badge(fb, icon_badge_alert, bx, by, C_WARN);
        else if (slow)
            badge(fb, icon_badge_alert, bx, by, C_WARN);
        else if (st->state == SS_DONE)
            badge(fb, icon_badge_ok, bx, by, C_OK);

        if (elapsed >= 0) {
            char t[16];
            fmt_secs(t, sizeof(t), elapsed);
            text(fb, &F_SMALL, x + (ICON - text_w(&F_SMALL, t)) / 2, y0 + TIMES_DY, t, tc);
        }

        if (st->state == SS_ACTIVE) {
            /* Scanner segment, as the systemd console's "[ *** ]" start job. */
            fill(fb, x, y0 + BAR_DY, ICON, 3, scale(accent[i], 30, 100));
            int seg = 14, span = ICON - seg;
            int p = span / 2;
            if (animate) {
                p = (int)(now % 1400) * 2 * span / 1400;
                if (p > span) p = 2 * span - p;
            }
            fill(fb, x + p, y0 + BAR_DY, seg, 3, accent[i]);
        } else if (st->state == SS_FAILED) {
            fill(fb, x, y0 + BAR_DY, ICON, 3, C_FAIL);
        }

        if (i < last) {
            /* Midway between the two icons, as the 1.0 artwork drew it. */
            const struct art *b = stage_art[i + 1], *c = &art_chevron;
            struct rgb cc = s->st[i + 1].state == SS_PENDING ? C_DIM : C_WHITE;
            art(fb, c, (a->x + a->w + b->x - c->w) / 2,
                (a->y + a->h / 2 + b->y + b->h / 2 - c->h) / 2, cc);
        }
    }
}

static void block(uint16_t *fb, enum flow f, const char *label, struct rgb lc,
                  const char *adv, struct rgb ac, char *hint, struct rgb hc);

static void words(uint16_t *fb, const struct story *s)
{
    if (s->current < 0)
        return;
    int i = s->current;
    const struct stage_info *in = &stage_info[i];
    const struct stage *st = &s->st[i];
    char label[96], adv[96] = "", hint[96] = "", noun[48];
    struct rgb lc = C_WHITE, ac = C_TEXT2, hc = C_TEXT2;

    lower_first(noun, sizeof(noun), in->noun);
    snprintf(label, sizeof(label), "%s", in->label);
    if (st->attempts > 1 && st->state == SS_ACTIVE) {
        snprintf(label, sizeof(label), "Restarting %s", noun);
        snprintf(hint, sizeof(hint), "Attempt %d", st->attempts);
        hc = C_WARN;
    }

    switch (st->sub) {
    case SUB_NONE:
        break;
    case SUB_NOTE:
        snprintf(label, sizeof(label), "%s", st->text);
        break;
    case SUB_WAIT:
        snprintf(label, sizeof(label), "Waiting for %s", st->text[0] ? st->text : "audio interface");
        snprintf(hint, sizeof(hint), "Plug it in, or wait for fallback");
        hc = C_TEXT2;
        break;
    case SUB_FALLBACK:
        snprintf(label, sizeof(label), "%s not found", st->text[0] ? st->text : "Interface");
        lc = C_WARN;
        break;
    case SUB_WARN:
        snprintf(label, sizeof(label), "%s", st->text);
        lc = C_WARN;
        break;
    case SUB_FAIL:
        snprintf(label, sizeof(label), "%s stopped", in->noun);
        lc = C_FAIL;
        snprintf(adv, sizeof(adv), "%s: %s", in->unit, st->text[0] ? st->text : "failed");
        snprintf(hint, sizeof(hint), "Log: journalctl -u %s", in->log);
        ac = C_WHITE;
        hc = C_WHITE;
        break;
    }

    block(fb, s->flow, label, lc, adv, ac, hint, hc);
}

/* One block, centred in the space under the strip; the hint goes first when the
 * block does not fit. */
static void block(uint16_t *fb, enum flow f, const char *label, struct rgb lc,
                  const char *adv, struct rgb ac, char *hint, struct rgb hc)
{
    int top = strip_y[f] + STRIP_H, room = LCD_H - top;
    int h = text_lines(&F_BIG, label) * F_BIG.h;
    if (adv[0]) h += ADV_GAP + F_MID.h;
    if (hint[0] && h + HINT_GAP + F_MID.h <= room) h += HINT_GAP + F_MID.h;
    else hint[0] = 0;

    int y = text_wrap(fb, &F_BIG, top + (room - h) / 2 - WORDS_RAISE, label, lc);
    if (adv[0]) { y += ADV_GAP; text_c(fb, &F_MID, y, adv, ac); y += F_MID.h; }
    if (hint[0]) { y += HINT_GAP; text_c(fb, &F_MID, y, hint, hc); }
}

static void boot_clock(uint16_t *fb, int64_t clock)
{
    char t[16];
    /* Just the clock: the strip already shows how far the boot has got. */
    fmt_clock(t, sizeof(t), clock);
    text(fb, &F_SMALL, LCD_W - CLOCK_M - text_w(&F_SMALL, t), CLOCK_M, t, C_CLOCK);
}

/* The release corner mirrors the clock: same type, same margin, top-left. The
 * version (a snapshot's date) in the clock's grey; under it, on a testing or
 * unstable device, the channel in its colour. A stable device shows only the
 * version. The corner is drawn on every screen, so a photograph of a failed
 * boot says what it ran. */
static void release_corner(uint16_t *fb, const struct release *rel)
{
    if (!rel)
        return;
    char v[40];
    int y = CLOCK_M;
    if (rel->version[0]) {
        snprintf(v, sizeof(v), "%.36s", rel->version);  /* stops short of the clock */
        text(fb, &F_SMALL, CLOCK_M, y, v, C_CLOCK);
        y += F_SMALL.h + 1;
    }
    if (rel->channel == CH_TESTING)
        text(fb, &F_SMALL, CLOCK_M, y, "TESTING", C_TESTING);
    else if (rel->channel == CH_UNSTABLE)
        text(fb, &F_SMALL, CLOCK_M, y, "UNSTABLE", C_UNSTABLE);
}

static const struct art big_check = { icon_big_check, ICON_BIG_CHECK_SIZE, ICON_BIG_CHECK_SIZE, 0, 0 };
static const struct art big_warning = { icon_big_warning, ICON_BIG_WARNING_SIZE, ICON_BIG_WARNING_SIZE, 0, 0 };

/* Reboot, shutdown and power off share the strip screens' layout: one icon centred
 * on the strip row, the label where the words go. The reboot that ends first boot
 * shows that flow's strip, finished, as 1.0 did. */
static void row_screen(uint16_t *fb, const struct story *s, int64_t now, int animate)
{
    const struct art *m = &art_reboot;
    struct rgb ic = C_WHITE;
    const char *label = "Rebooting";
    if (s->final == FIN_SHUTDOWN) {
        m = &art_power;
        label = "Shutting down";
    } else if (s->final == FIN_POWEROFF) {
        m = &big_check;
        ic = C_OK;
        label = "Safe to power off";
    }

    if (s->final == FIN_REBOOT && s->flow == FLOW_FIRSTBOOT) {
        struct story done = *s;
        for (int i = flow_first(FLOW_FIRSTBOOT); i <= flow_last(FLOW_FIRSTBOOT); i++)
            if (done.st[i].state == SS_ACTIVE) {
                done.st[i].state = SS_DONE;
                done.st[i].t_end = s->t_final;
            }
        strip(fb, &done, now, animate);
    } else {
        int cy = art_reboot.y + art_reboot.h / 2;
        art(fb, m, (LCD_W - m->w) / 2, cy - m->h / 2, ic);
    }
    char hint[1] = "";
    block(fb, FLOW_FIRSTBOOT, label, C_WHITE, "", C_TEXT2, hint, C_TEXT2);
}

/* Blank rows under an icon's ink: the vector icons carry some, cut art none. */
static int blank_below(const struct art *a)
{
    int n = 0;
    for (int y = a->h - 1; y >= 0; y--, n++)
        for (int x = 0; x < a->w; x++)
            if (a->m[y * a->w + x])
                return n;
    return n;
}

static void fatal_screen(uint16_t *fb, const struct story *s)
{
    const struct art *m = &big_warning;
    struct rgb ic = C_FAIL;
    const char *label = "Boot stopped", *msg = s->final_text, *hint = "Reflash the SD card";
    int log = 1;
    if (!msg[0]) msg = "Fatal boot error";

    /* The screen is one block, centred between the logo and the bottom margin,
     * so the gap above and below it match. When a long message needs the room,
     * the reflash advice goes first and the log line last; nothing is clipped. */
    int lines = text_lines(&F_BIG, label);
    int msg_lines = msg[0] ? text_lines(&F_MID, msg) : 0;
    int hint_lines = hint[0] ? text_lines(&F_MID, hint) : 0;
    int ink_h = m->h - blank_below(m);
    int h = ink_h + ICON_GAP + lines * F_BIG.h;
    if (msg_lines) h += FINAL_GAP + msg_lines * F_MID.h;
    if (hint_lines) h += FINAL_GAP + hint_lines * F_MID.h;
    if (log) h += 4 + F_MID.h;
    if (h > FINAL_BOTTOM - FINAL_TOP && hint_lines)
        h -= FINAL_GAP + hint_lines * F_MID.h, hint_lines = 0;
    if (h > FINAL_BOTTOM - FINAL_TOP && log) h -= 4 + F_MID.h, log = 0;

    int y = FINAL_TOP + (FINAL_BOTTOM - FINAL_TOP - h) / 2 - FATAL_RAISE;
    art(fb, m, (LCD_W - m->w) / 2, y, ic);
    y = text_wrap(fb, &F_BIG, y + ink_h + ICON_GAP, label, C_FAIL);
    if (msg_lines) y = text_wrap(fb, &F_MID, y + FINAL_GAP, msg, C_WHITE);
    if (hint_lines) y = text_wrap(fb, &F_MID, y + FINAL_GAP, hint, C_WHITE);
    if (log) text_c(fb, &F_MID, y + 4, "Log: journalctl -b", C_TEXT2);
}

void render_story(uint16_t *fb, const struct story *s, const struct release *rel,
                  int64_t now, int animate)
{
    memset(fb, 0, LCD_PIXELS * sizeof(uint16_t));
    logo(fb);
    release_corner(fb, rel);
    /* Once the story ends its clock stops, so a photograph of the screen still
     * says how long the boot took. */
    int64_t clock = s->final != FIN_NONE ? s->t_final : now;
    if (s->final == FIN_REBOOT || s->final == FIN_SHUTDOWN || s->final == FIN_POWEROFF) {
        row_screen(fb, s, now, animate);
        boot_clock(fb, clock);
        return;
    }
    if (s->final != FIN_NONE && s->final != FIN_HANDOFF) {
        fatal_screen(fb, s);
        boot_clock(fb, clock);
        return;
    }
    strip(fb, s, now, animate);
    words(fb, s);
    boot_clock(fb, clock);
}

void render_legacy_message(uint16_t *fb, const char *msg)
{
    /* lcd-splash 1.0: one line in the band below y=160 */
    int y = 160 + (LCD_H - 160 - F_BIG.h) / 2;
    fill(fb, 0, 160, LCD_W, LCD_H - 160, C_BLACK);
    text_c(fb, &F_BIG, y, msg, (struct rgb){ 192, 192, 192 });
}
