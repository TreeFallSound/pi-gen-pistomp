/*
 * render — layout and drawing for every lcd-splash screen. No I/O.
 *
 * Layout (y): logo 10..51, icon strip 62..101, times 106..117, activity bar
 * 121..123, label 132.., advanced line, hint, notice 200..215, footer 226..237.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "render.h"

#include <math.h>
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
static const struct rgb C_FOOT   = {  90,  90,  90 };
static const struct rgb C_OK     = {  40, 200,  70 };
static const struct rgb C_WARN   = { 255, 176,   0 };
static const struct rgb C_FAIL   = { 235,  35,  35 };
static const struct rgb C_BLACK  = {   0,   0,   0 };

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

static const unsigned char *const stage_icon[ST_COUNT] = {
    icon_card, icon_engine, icon_plugins, icon_webui, icon_app,
    icon_fs, icon_setup, icon_wifi, icon_reboot,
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

/* Centre s in up to two lines; returns the y below the last line. */
static int text_wrap(uint16_t *fb, const struct font *f, int y, const char *s, struct rgb c)
{
    int max = LCD_W / f->w - 1;
    int len = (int)strlen(s);
    char a[64], b[64];
    if (len <= max) {
        text_c(fb, f, y, s, c);
        return y + f->h;
    }
    int cut = max;
    while (cut > 0 && s[cut] != ' ') cut--;
    if (cut == 0) cut = max;
    snprintf(a, sizeof(a), "%.*s", cut, s);
    const char *rest = s + cut;
    while (*rest == ' ') rest++;
    snprintf(b, sizeof(b), "%.*s", max, rest);
    text_c(fb, f, y, a, c);
    text_c(fb, f, y + f->h, b, c);
    return y + 2 * f->h;
}

/* ── pieces ───────────────────────────────────────────────── */

#define LOGO_Y      10
#define STRIP_Y     62
#define ICON        40
#define GAP         22
#define TIMES_Y     106
#define BAR_Y       121
#define LABEL_Y     132
#define NOTICE_Y    203
#define FOOTER_Y    226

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

static void strip(uint16_t *fb, const struct story *s, int64_t now)
{
    int first = flow_first(s->flow), last = flow_last(s->flow);
    int n = last - first + 1;
    int x0 = (LCD_W - (n * ICON + (n - 1) * GAP)) / 2;

    for (int i = first; i <= last; i++) {
        const struct stage *st = &s->st[i];
        int x = x0 + (i - first) * (ICON + GAP);
        int64_t elapsed = -1;
        struct rgb ic = C_DIM, tc = C_TEXT2;

        switch (st->state) {
        case SS_PENDING:
            break;
        case SS_ACTIVE: {
            /* Breathe between 70% and 100%: the active stage never looks static. */
            double ph = (double)(now % 1600) / 1600.0;
            int lvl = 70 + (int)(30.0 * (0.5 + 0.5 * cos(ph * 2.0 * M_PI)));
            ic = scale(accent[i], lvl, 100);
            elapsed = now - st->t_start;
            if (elapsed < 3000) elapsed = -1;
            if (elapsed / 1000 >= stage_info[i].slow_s) tc = C_WARN;
            break;
        }
        case SS_DONE:
            ic = C_WHITE;
            if (st->t_start >= 0 && st->t_end >= st->t_start)
                elapsed = st->t_end - st->t_start;
            if (elapsed >= 0 && elapsed / 1000 >= stage_info[i].slow_s) tc = C_WARN;
            break;
        case SS_FAILED:
            ic = C_FAIL;
            tc = C_FAIL;
            elapsed = st->t_end - st->t_start;
            break;
        }
        if (st->warned && st->state == SS_DONE) ic = C_WARN;

        icon(fb, stage_icon[i], ICON, x, STRIP_Y, ic);

        int bx = x + ICON - ICON_BADGE_OK_SIZE + 3, by = STRIP_Y + ICON - ICON_BADGE_OK_SIZE + 3;
        if (st->state == SS_FAILED)
            badge(fb, icon_badge_alert, bx, by, C_FAIL);
        else if (st->warned && st->state != SS_PENDING)
            badge(fb, icon_badge_alert, bx, by, C_WARN);
        else if (st->state == SS_DONE)
            badge(fb, icon_badge_ok, bx, by, C_OK);

        if (elapsed >= 0) {
            char t[16];
            fmt_secs(t, sizeof(t), elapsed);
            text(fb, &F_SMALL, x + (ICON - text_w(&F_SMALL, t)) / 2, TIMES_Y, t, tc);
        }

        if (st->state == SS_ACTIVE) {
            /* Scanner segment, as the systemd console's "[ *** ]" start job. */
            fill(fb, x, BAR_Y, ICON, 3, scale(accent[i], 30, 100));
            int seg = 14, span = ICON - seg;
            int p = (int)(now % 1400) * 2 * span / 1400;
            if (p > span) p = 2 * span - p;
            fill(fb, x + p, BAR_Y, seg, 3, accent[i]);
        } else if (st->state == SS_FAILED) {
            fill(fb, x, BAR_Y, ICON, 3, C_FAIL);
        }

        if (i < last) {
            struct rgb cc = s->st[i + 1].state == SS_PENDING ? C_DIM : C_WHITE;
            icon(fb, icon_chevron, ICON_CHEVRON_SIZE, x + ICON + (GAP - ICON_CHEVRON_SIZE) / 2,
                 STRIP_Y + (ICON - ICON_CHEVRON_SIZE) / 2, cc);
        }
    }
}

static void words(uint16_t *fb, const struct story *s, int64_t now)
{
    if (s->current < 0)
        return;
    int i = s->current;
    const struct stage_info *in = &stage_info[i];
    const struct stage *st = &s->st[i];
    char label[96], adv[96] = "", hint[96] = "", noun[48], t[16];
    struct rgb lc = C_WHITE, ac = C_TEXT2, hc = C_TEXT2;
    int64_t elapsed = now - st->t_start;

    lower_first(noun, sizeof(noun), in->noun);
    snprintf(label, sizeof(label), "%s", in->label);
    snprintf(adv, sizeof(adv), "%s", in->unit);
    if (st->state == SS_ACTIVE && elapsed >= 3000) {
        fmt_secs(t, sizeof(t), elapsed);
        snprintf(adv, sizeof(adv), "%s  %s", in->unit, t);
        if (elapsed / 1000 >= in->slow_s) {
            snprintf(hint, sizeof(hint), "Slower than usual. Log: journalctl -u %s", in->log);
            if (strlen(hint) > (size_t)(LCD_W / F_MID.w))
                snprintf(hint, sizeof(hint), "Slower than usual");
            hc = C_WARN;
        }
    }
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
        fmt_secs(t, sizeof(t), now - st->t_sub);
        snprintf(adv, sizeof(adv), "%s  %s", in->wait_unit ? in->wait_unit : in->unit, t);
        snprintf(hint, sizeof(hint), "Plug it in, or wait for fallback");
        hc = C_TEXT2;
        break;
    case SUB_FALLBACK:
        snprintf(label, sizeof(label), "%s not found", st->text[0] ? st->text : "Interface");
        snprintf(adv, sizeof(adv), "%s", in->wait_unit ? in->wait_unit : in->unit);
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

    int y = text_wrap(fb, &F_BIG, LABEL_Y, label, lc);
    if (y < LABEL_Y + 2 * F_BIG.h - 8) {
        /* one-line label: advanced lines sit higher */
        y += 6;
    } else {
        y += 2;
    }
    if (adv[0]) { text_c(fb, &F_MID, y, adv, ac); y += F_MID.h + 2; }
    if (hint[0] && y + F_MID.h <= NOTICE_Y) text_c(fb, &F_MID, y, hint, hc);
}

static void footer(uint16_t *fb, const struct story *s, int64_t now)
{
    char buf[48];
    if (s->notice[0])
        text_c(fb, &F_MID, NOTICE_Y, s->notice, C_WARN);

    if (s->current >= 0) {
        int first = flow_first(s->flow), last = flow_last(s->flow);
        snprintf(buf, sizeof(buf), "step %d/%d", s->current - first + 1, last - first + 1);
        text(fb, &F_SMALL, LCD_W - 6 - text_w(&F_SMALL, buf), FOOTER_Y, buf, C_FOOT);
    }
    char t[16];
    fmt_secs(t, sizeof(t), now);
    snprintf(buf, sizeof(buf), "boot %s", t);
    text(fb, &F_SMALL, 6, FOOTER_Y, buf, C_FOOT);
}

static void final_screen(uint16_t *fb, const struct story *s)
{
    const unsigned char *m = icon_big_power;
    struct rgb ic = C_WHITE;
    const char *label = "", *msg = s->final_text, *hint = "";

    switch (s->final) {
    case FIN_SHUTDOWN: label = "Shutting down"; msg = ""; break;
    case FIN_REBOOT:   label = "Rebooting"; m = icon_big_reboot; msg = ""; break;
    case FIN_POWEROFF: label = "Safe to power off"; m = icon_big_check; ic = C_OK; msg = ""; break;
    case FIN_FATAL:
        label = "Boot stopped";
        m = icon_big_warning;
        ic = C_FAIL;
        if (!msg[0]) msg = "Fatal boot error";
        hint = "Reflash the SD card";
        break;
    default: break;
    }
    icon(fb, m, ICON_BIG_POWER_SIZE, (LCD_W - ICON_BIG_POWER_SIZE) / 2, 66, ic);
    int y = text_wrap(fb, &F_BIG, 150, label, s->final == FIN_FATAL ? C_FAIL : C_WHITE) + 6;
    if (msg[0]) y = text_wrap(fb, &F_MID, y, msg, C_WHITE) + 4;
    if (hint[0]) {
        y = text_wrap(fb, &F_MID, y, hint, C_WHITE);
        text_c(fb, &F_MID, y, "Log: journalctl -b", C_TEXT2);
    }
}

void render_story(uint16_t *fb, const struct story *s, int64_t now)
{
    memset(fb, 0, LCD_PIXELS * sizeof(uint16_t));
    logo(fb);
    if (s->final != FIN_NONE && s->final != FIN_HANDOFF) {
        final_screen(fb, s);
        return;
    }
    strip(fb, s, now);
    words(fb, s, now);
    footer(fb, s, now);
}

void render_legacy_message(uint16_t *fb, const char *msg)
{
    /* lcd-splash 1.0: one line in the band below y=160 */
    int y = 160 + (LCD_H - 160 - F_BIG.h) / 2;
    fill(fb, 0, 160, LCD_W, LCD_H - 160, C_BLACK);
    text_c(fb, &F_BIG, y, msg, (struct rgb){ 192, 192, 192 });
}
