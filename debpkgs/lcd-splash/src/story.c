/*
 * story — fold boot events into screen state. No I/O, no hardware.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "story.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const struct stage_info stage_info[ST_COUNT] = {
    [ST_CARD]    = { "card",    "Initializing audio card", "Audio card",
                     "pistomp-pcm-check", "pistomp-pcm-check", "jack.service", 10 },
    [ST_ENGINE]  = { "engine",  "Starting audio engine",   "Audio engine",
                     "jack.service", "jack", NULL, 10 },
    [ST_PLUGINS] = { "plugins", "Starting plugin host",    "Plugin host",
                     "mod-host.service", "mod-host", NULL, 10 },
    [ST_WEBUI]   = { "webui",   "Starting web interface",  "Web interface",
                     "mod-ui.service", "mod-ui", NULL, 20 },
    [ST_APP]     = { "app",     "Loading pedalboard",      "pi-Stomp app",
                     "mod-ala-pi-stomp.service", "mod-ala-pi-stomp", NULL, 30 },
    [ST_FS]      = { "fs",      "Expanding filesystem",    "Filesystem",
                     "firstboot.service", "firstboot", NULL, 60 },
    [ST_SETUP]   = { "setup",   "Applying settings",       "Settings",
                     "firstboot.service", "firstboot", NULL, 30 },
    [ST_WIFI]    = { "wifi",    "Configuring WiFi",        "WiFi",
                     "firstboot.service", "firstboot", NULL, 30 },
    [ST_FINISH]  = { "finish",  "Finishing setup",         "Setup",
                     "firstboot.service", "firstboot", NULL, 60 },
};

int flow_first(enum flow f) { return f == FLOW_BOOT ? ST_CARD : ST_FS; }
int flow_last(enum flow f)  { return f == FLOW_BOOT ? ST_APP : ST_FINISH; }

int stage_lookup(const char *key)
{
    for (int i = 0; i < ST_COUNT; i++)
        if (strcmp(stage_info[i].key, key) == 0)
            return i;
    return -1;
}

void story_init(struct story *s)
{
    memset(s, 0, sizeof(*s));
    s->current = -1;
}

static void set_text(char *dst, const char *src)
{
    snprintf(dst, STORY_TEXT, "%s", src ? src : "");
}

static void close_current(struct story *s, int64_t t)
{
    if (s->current < 0)
        return;
    struct stage *c = &s->st[s->current];
    if (c->state == SS_ACTIVE) {
        c->state = SS_DONE;
        c->t_end = t;
    }
}

/* Enter stage i: earlier stages are done, later ones pending again. Entering a
 * stage that already ran is a restart of its unit, or of the whole chain. */
static void enter(struct story *s, int i, int64_t t)
{
    enum flow f = i >= ST_FS ? FLOW_FIRSTBOOT : FLOW_BOOT;
    if (f != s->flow) {
        story_init(s);
        s->flow = f;
    }
    if (s->current != i)
        close_current(s, t);
    s->final = FIN_NONE;        /* a stage after a handoff is a restarted chain */
    s->t_final = 0;

    for (int j = flow_first(f); j <= flow_last(f); j++) {
        struct stage *o = &s->st[j];
        if (j < i && o->state == SS_PENDING) {
            o->state = SS_DONE;
            o->t_start = o->t_end = -1;     /* skipped: no duration known */
        } else if (j > i && o->state != SS_PENDING) {
            memset(o, 0, sizeof(*o));
        }
    }

    struct stage *c = &s->st[i];
    if (c->sub == SUB_FAIL)
        c->attempts++;
    else if (c->state != SS_ACTIVE)
        c->attempts = 1;        /* a clean stop, or never run */
    if (c->state != SS_ACTIVE)
        c->t_start = t;
    c->state = SS_ACTIVE;
    if (c->sub == SUB_FAIL)
        c->sub = SUB_NONE;
    s->current = i;
}

void story_apply(struct story *s, const char *line)
{
    char verb[16], key[16];
    long long t;
    int n = 0;
    if (sscanf(line, "%lld %15s %15s %n", &t, verb, key, &n) < 3)
        return;
    const char *text = line + n;
    char clean[STORY_TEXT];
    set_text(clean, text);
    char *nl = strpbrk(clean, "\r\n");
    if (nl) *nl = 0;

    if (strcmp(verb, "screen") == 0) {
        static const struct { const char *k; enum final_screen f; } map[] = {
            { "handoff", FIN_HANDOFF }, { "shutdown", FIN_SHUTDOWN },
            { "reboot", FIN_REBOOT }, { "poweroff", FIN_POWEROFF },
            { "recovery", FIN_RECOVERY }, { "fatal", FIN_FATAL },
        };
        for (size_t k = 0; k < sizeof(map) / sizeof(map[0]); k++)
            if (strcmp(map[k].k, key) == 0) {
                s->final = map[k].f;
                s->t_final = t;         /* the boot clock stops here */
                set_text(s->final_text, clean);
            }
        /* Leaving recovery is a fresh start, not another attempt. */
        if (s->final == FIN_RECOVERY)
            for (int j = 0; j < ST_COUNT; j++)
                if (s->st[j].sub == SUB_FAIL)
                    s->st[j].sub = SUB_NONE;
        return;
    }

    int i = stage_lookup(key);
    if (i < 0)
        return;
    /* First boot ends in a reboot, so a normal-boot unit that runs before
     * firstboot.service (pcm-check) must not take the screen from it. */
    if (s->flow == FLOW_FIRSTBOOT && s->current >= 0 && i < ST_FS)
        return;
    struct stage *c = &s->st[i];

    if (strcmp(verb, "stage") == 0) {
        enter(s, i, t);
        if (clean[0]) {
            c->sub = SUB_NOTE;
            set_text(c->text, clean);
        } else {
            c->t_start = t;     /* no text: the unit started, maybe again */
            if (c->sub == SUB_NOTE)
                c->sub = SUB_NONE;
        }
    } else if (strcmp(verb, "wait") == 0) {
        if (s->current != i) enter(s, i, t);
        c->sub = SUB_WAIT;
        c->t_sub = t;
        set_text(c->text, clean);
    } else if (strcmp(verb, "fallback") == 0) {
        if (s->current != i) enter(s, i, t);
        c->sub = SUB_FALLBACK;
        c->t_sub = t;
        c->warned = 1;
        set_text(c->text, clean);
    } else if (strcmp(verb, "warn") == 0) {
        if (s->current != i) enter(s, i, t);
        c->sub = SUB_WARN;
        c->t_sub = t;
        c->warned = 1;
        set_text(c->text, clean);
    } else if (strcmp(verb, "fail") == 0) {
        if (c->state == SS_PENDING) enter(s, i, t);
        for (int j = i + 1; j <= flow_last(s->flow); j++)
            memset(&s->st[j], 0, sizeof(s->st[j]));     /* they need this one */
        s->current = i;
        c->state = SS_FAILED;
        c->sub = SUB_FAIL;
        c->t_end = t;
        set_text(c->text, clean);
    } else if (strcmp(verb, "ok") == 0) {
        if (c->state == SS_ACTIVE) {
            c->state = SS_DONE;
            c->t_end = t;
        }
    }
}

void story_apply_buf(struct story *s, const char *buf, long len)
{
    char line[160];
    long start = 0;
    for (long k = 0; k < len; k++) {
        if (buf[k] != '\n')
            continue;
        long l = k - start;
        if (l > (long)sizeof(line) - 1) l = sizeof(line) - 1;
        memcpy(line, buf + start, (size_t)l);
        line[l] = 0;
        story_apply(s, line);
        start = k + 1;
    }
}

static int has(const char *s, const char *needle) { return s && strstr(s, needle) != NULL; }

/* Normal-boot messages are the stock captions and are dropped; first-boot
 * messages carry facts and become the label. */
int legacy_events(const char *image, const char *msg, struct legacy_event ev[2])
{
    const char *base = strrchr(image, '/');
    base = base ? base + 1 : image;
    char name[64];
    snprintf(name, sizeof(name), "%s", base);
    char *dot = strstr(name, ".rgb565");
    if (dot) *dot = 0;

#define EV(i, v, st, tx) (ev[i] = (struct legacy_event){ v, st, tx })
    if (!strcmp(name, "splash-start") || !strcmp(name, "splash"))
        return EV(0, "stage", "card", NULL), 1;
    if (!strcmp(name, "splash-jack"))     return EV(0, "stage", "engine", NULL), 1;
    if (!strcmp(name, "splash-mod-host")) return EV(0, "stage", "plugins", NULL), 1;
    if (!strcmp(name, "splash-mod-ui"))   return EV(0, "stage", "webui", NULL), 1;
    if (!strcmp(name, "splash-pedalboard"))
        return EV(0, "stage", "app", NULL), EV(1, "screen", "handoff", NULL), 2;
    if (!strcmp(name, "splash-poweroff")) return EV(0, "screen", "poweroff", NULL), 1;
    if (!strcmp(name, "splash-shutdown")) {
        if (has(msg, "Shutting down")) return EV(0, "screen", "shutdown", NULL), 1;
        if (has(msg, "Rebooting"))     return EV(0, "screen", "reboot", NULL), 1;
        return EV(0, "screen", "fatal", msg), 1;
    }

    const char *stage = !strcmp(name, "splash-expandfs")  ? "fs"
                      : !strcmp(name, "splash-firstboot") ? "setup"
                      : !strcmp(name, "splash-wifi")      ? "wifi"
                      : !strcmp(name, "splash-reboot")    ? "finish" : NULL;
    if (!stage)
        return 0;
    if (!msg || !msg[0] || has(msg, "Starting..."))
        return EV(0, "stage", stage, NULL), 1;
    return EV(0, has(msg, "FAILED") ? "warn" : "stage", stage, msg), 1;
#undef EV
}
