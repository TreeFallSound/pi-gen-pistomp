/*
 * story — the boot story: an append-only event log folded into screen state.
 *
 * The screen is a pure function of (events, now). The daemon, the one-shot
 * painter and the host preview all fold the same log, so they draw the same frame.
 *
 * Event line: "<ms since boot> <verb> <stage> [text]\n"
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#ifndef STORY_H
#define STORY_H

#include <stdint.h>

#define STORY_TEXT 64

enum flow { FLOW_BOOT, FLOW_FIRSTBOOT };

enum stage_id {
    /* normal boot */
    ST_CARD, ST_ENGINE, ST_PLUGINS, ST_WEBUI, ST_APP,
    /* first boot */
    ST_FS, ST_SETUP, ST_WIFI, ST_FINISH,
    ST_COUNT
};

enum stage_state { SS_PENDING, SS_ACTIVE, SS_DONE, SS_FAILED };

enum sub_state {
    SUB_NONE,
    SUB_WAIT,       /* waiting for a named device */
    SUB_FALLBACK,   /* named device missing, fallback in use */
    SUB_WARN,       /* free-text warning */
    SUB_FAIL,       /* unit stopped with an error */
    SUB_NOTE,       /* free-text label (first-boot messages) */
};

enum final_screen { FIN_NONE, FIN_HANDOFF, FIN_SHUTDOWN, FIN_REBOOT, FIN_POWEROFF, FIN_FATAL };

struct stage_info {
    const char *key;        /* event name */
    const char *label;      /* plain label while active */
    const char *noun;       /* subsystem in words, for failures */
    const char *unit;       /* systemd unit, for the advanced line */
    const char *log;        /* journalctl unit for the hint */
    const char *wait_unit;  /* unit that runs a device wait, if not unit */
    int slow_s;             /* elapsed above this is "slower than usual" */
};

struct stage {
    enum stage_state state;
    enum sub_state sub;
    int warned;             /* a warning stays on the icon after the stage ends */
    int64_t t_start;        /* ms, this attempt */
    int64_t t_end;
    int64_t t_sub;          /* ms, start of the current sub state */
    int attempts;
    char text[STORY_TEXT];
};

struct story {
    enum flow flow;
    int current;            /* stage index, -1 = none */
    struct stage st[ST_COUNT];
    int fallback;                   /* a named device was missing; stays set */
    enum final_screen final;
    char final_text[STORY_TEXT];
    int64_t t_final;        /* ms, the event that ended the story; 0 = still running */
};

extern const struct stage_info stage_info[ST_COUNT];

void story_init(struct story *s);
/* Apply one event line (no newline needed). Unknown lines are ignored. */
void story_apply(struct story *s, const char *line);
/* Apply every complete line of a buffer. */
void story_apply_buf(struct story *s, const char *buf, long len);

int stage_lookup(const char *key);
int flow_first(enum flow f);
int flow_last(enum flow f);

/* lcd-splash 1.0 calls "<image> [message]". Map one to at most two events;
 * 0 means an unknown image, painted as a plain picture. */
struct legacy_event { const char *verb, *stage, *text; };
int legacy_events(const char *image, const char *msg, struct legacy_event ev[2]);

#endif
