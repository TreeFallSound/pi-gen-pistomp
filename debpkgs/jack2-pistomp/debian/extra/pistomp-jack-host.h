/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef PISTOMP_JACK_HOST_H
#define PISTOMP_JACK_HOST_H

#include <stdbool.h>

struct config {
    char device[128];
    unsigned rate, period, nperiods, rtprio, port_max;
};

struct backend {
    char pcm[128], card_id[32], card_name[128];
    int capture, playback; /* -1: let ALSA determine the count */
    const char *reason;
    bool external, loopback;
};

bool read_config(struct config *cfg);
bool choose_backend(const struct config *cfg, bool starting, struct backend *backend);
void use_loopback(struct backend *backend, int capture, int playback, const char *reason);
bool publish_backend(const struct backend *backend, bool restart_needed);

#endif
