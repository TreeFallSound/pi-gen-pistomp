/*
 * render — layout and drawing for every lcd-splash screen. No I/O.
 *
 * Layout (y): logo 10..51, icon strip 60..99, times 104..115, activity bar
 * 119..121, label 128.., advanced line, hint, then the bottom band: a 40 px
 * plaque for a missing device and the footer 224..235.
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

/* Three groups, each with a gap wider than the gaps inside it: the stage strip
 * (icons, times, activity bar), the words, and the bottom band (large icon
 * plaque on the left, footer on the right). */
#define LOGO_Y      10      /* logo 10..51 */
#define STRIP_Y     76      /* icons 76..115 */
#define ICON        40
#define GAP         22
#define BAR_Y       120     /* activity bar 120..122, under its icon */
#define TIMES_Y     126     /* the active stage's seconds, 126..137 */

#define LABEL_Y     150     /* the words hang from here, at a fixed y, so the */
#define ADV_GAP     6       /* label never moves as the lines under it change */
#define HINT_GAP    4
#define TEXT_BOTTOM 220     /* nothing may run past this into the footer */

#define BAND_Y      196     /* plaque and footer share this band */
#define PLAQUE      40
#define FOOTER_Y    224     /* 224..235 */

#define FINAL_TOP   52      /* final screens centre one block in 52..216, above */
#define FINAL_BOTTOM 216    /* the stopped boot clock at 224..235 */
#define FINAL_GAP   6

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

/* Left edge of the icon strip: the plaque sits in the first stage's column. */
static int strip_x0(enum flow f)
{
    int n = flow_last(f) - flow_first(f) + 1;
    return (LCD_W - (n * ICON + (n - 1) * GAP)) / 2;
}

/* A device that was asked for is absent: a large icon in a rounded frame, the
 * desktop's "large icon" feedback. It stands in for the line of text that used
 * to sit here, and stays for the rest of the boot. */
static void plaque(uint16_t *fb, const struct story *s)
{
    int x = strip_x0(s->flow);
    icon(fb, icon_plaque, PLAQUE, x, BAND_Y, C_WARN);
    icon(fb, icon_no_audio, ICON_NO_AUDIO_SIZE, x + (PLAQUE - ICON_NO_AUDIO_SIZE) / 2,
         BAND_Y + (PLAQUE - ICON_NO_AUDIO_SIZE) / 2, C_WARN);
}

static void strip(uint16_t *fb, const struct story *s, int64_t now)
{
    int first = flow_first(s->flow), last = flow_last(s->flow);
    int x0 = strip_x0(s->flow);

    for (int i = first; i <= last; i++) {
        const struct stage *st = &s->st[i];
        int x = x0 + (i - first) * (ICON + GAP);
        int64_t elapsed = -1;
        int slow = 0;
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

        icon(fb, stage_icon[i], ICON, x, STRIP_Y, ic);

        int bx = x + ICON - ICON_BADGE_OK_SIZE + 3, by = STRIP_Y + ICON - ICON_BADGE_OK_SIZE + 3;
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

/* Draws the words and returns the y below the last line drawn. */
static int words(uint16_t *fb, const struct story *s)
{
    if (s->current < 0)
        return 0;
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

    int y = text_wrap(fb, &F_BIG, LABEL_Y, label, lc);
    if (adv[0]) { y += ADV_GAP; text_c(fb, &F_MID, y, adv, ac); y += F_MID.h; }
    if (hint[0] && y + HINT_GAP + F_MID.h <= TEXT_BOTTOM) {
        y += HINT_GAP;
        text_c(fb, &F_MID, y, hint, hc);
        y += F_MID.h;
    }
    return y;
}

/* The bottom band: the plaque holds the left edge, the footer the right. The
 * plaque is a standing warning about a stage that is over, so it yields to a
 * message that needs its band. */
static void footer(uint16_t *fb, const struct story *s, int64_t clock, int text_end)
{
    char buf[64], t[16];
    if (s->fallback && text_end <= BAND_Y)
        plaque(fb, s);

    /* Just the clock: the strip already shows how far the boot has got. */
    fmt_secs(t, sizeof(t), clock);
    snprintf(buf, sizeof(buf), "boot %s", t);
    text(fb, &F_SMALL, LCD_W - 6 - text_w(&F_SMALL, buf), FOOTER_Y, buf, C_FOOT);
}

static void final_screen(uint16_t *fb, const struct story *s)
{
    const unsigned char *m = icon_big_power;
    struct rgb ic = C_WHITE;
    const char *label = "", *msg = s->final_text, *hint = "";
    int log = 0;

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
        log = 1;
        break;
    default: break;
    }

    /* The screen is one block, centred between the logo and the bottom margin,
     * so the gap above and below it match. When a long message needs the room,
     * the reflash advice goes first and the log line last; nothing is clipped. */
    int lines = text_lines(&F_BIG, label);
    int msg_lines = msg[0] ? text_lines(&F_MID, msg) : 0;
    int hint_lines = hint[0] ? text_lines(&F_MID, hint) : 0;
    int h = ICON_BIG_POWER_SIZE + FINAL_GAP + lines * F_BIG.h;
    if (msg_lines) h += FINAL_GAP + msg_lines * F_MID.h;
    if (hint_lines) h += FINAL_GAP + hint_lines * F_MID.h;
    if (log) h += 4 + F_MID.h;
    if (h > FINAL_BOTTOM - FINAL_TOP && hint_lines)
        h -= FINAL_GAP + hint_lines * F_MID.h, hint_lines = 0;
    if (h > FINAL_BOTTOM - FINAL_TOP && log) h -= 4 + F_MID.h, log = 0;

    int y = FINAL_TOP + (FINAL_BOTTOM - FINAL_TOP - h) / 2;
    icon(fb, m, ICON_BIG_POWER_SIZE, (LCD_W - ICON_BIG_POWER_SIZE) / 2, y, ic);
    y = text_wrap(fb, &F_BIG, y + ICON_BIG_POWER_SIZE + FINAL_GAP, label,
                  s->final == FIN_FATAL ? C_FAIL : C_WHITE);
    if (msg_lines) y = text_wrap(fb, &F_MID, y + FINAL_GAP, msg, C_WHITE);
    if (hint_lines) y = text_wrap(fb, &F_MID, y + FINAL_GAP, hint, C_WHITE);
    if (log) text_c(fb, &F_MID, y + 4, "Log: journalctl -b", C_TEXT2);
}

void render_story(uint16_t *fb, const struct story *s, int64_t now)
{
    memset(fb, 0, LCD_PIXELS * sizeof(uint16_t));
    logo(fb);
    /* Once the story ends its clock stops, so a photograph of the screen still
     * says how long the boot took. */
    int64_t clock = s->final != FIN_NONE ? s->t_final : now;
    if (s->final != FIN_NONE && s->final != FIN_HANDOFF) {
        final_screen(fb, s);
        footer(fb, s, clock, LCD_H);
        return;
    }
    strip(fb, s, now);
    footer(fb, s, clock, words(fb, s));
}

void render_legacy_message(uint16_t *fb, const char *msg)
{
    /* lcd-splash 1.0: one line in the band below y=160 */
    int y = 160 + (LCD_H - 160 - F_BIG.h) / 2;
    fill(fb, 0, 160, LCD_W, LCD_H - 160, C_BLACK);
    text_c(fb, &F_BIG, y, msg, (struct rgb){ 192, 192, 192 });
}
