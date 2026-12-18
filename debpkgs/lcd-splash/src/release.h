/*
 * release — what this pedal runs: the pi-stomp version and the apt channel it
 * follows. Read from files only, so the host preview and tests can point it at
 * a fixture tree.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#ifndef RELEASE_H
#define RELEASE_H

#include <stddef.h>

enum channel { CH_STABLE, CH_TESTING, CH_UNSTABLE };

struct release {
    char version[48];       /* as shown: a snapshot is its date, YYYY-MM-DD; "" if unknown */
    enum channel channel;
};

/* root is prepended to every path ("" on the pedal). */
void release_read(struct release *r, const char *root);

/* The version as the splash shows it: "+snapYYYYMMDDHHMM" becomes "YYYY-MM-DD". */
void release_display(char *out, size_t n, const char *version);

#endif
