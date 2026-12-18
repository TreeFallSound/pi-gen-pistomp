/*
 * release — the pi-stomp version and apt channel, for the splash corner.
 *
 * The channel is the opt-in a device makes by adding a sources file
 * (CLAUDE.md, "Following testing or unstable on a device"); leaving a channel
 * is deleting that file, so the file's presence is the whole answer. Unstable
 * also needs testing, so unstable is checked first.
 *
 * The version comes from dpkg's status file, read once per process: no fork
 * of dpkg-query in early boot.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "release.h"

#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define SOURCES     "/etc/apt/sources.list.d/"
#define DPKG_STATUS "/var/lib/dpkg/status"
#define PACKAGE     "pi-stomp"

static int exists(const char *root, const char *path)
{
    char p[256];
    snprintf(p, sizeof(p), "%s%s", root, path);
    return access(p, F_OK) == 0;
}

void release_display(char *out, size_t n, const char *version)
{
    const char *snap = strstr(version, "+snap");
    if (snap) {
        const char *d = snap + 5;
        int digits = 0;
        while (digits < 8 && d[digits] >= '0' && d[digits] <= '9')
            digits++;
        if (digits == 8) {
            snprintf(out, n, "%.4s-%.2s-%.2s", d, d + 4, d + 6);
            return;
        }
    }
    snprintf(out, n, "%s", version);
}

/* The Version of an installed PACKAGE stanza, or "". */
static void installed_version(const char *root, char *out, size_t n)
{
    char path[256], line[512], ver[128] = "";
    int pkg = 0, installed = 0;
    out[0] = 0;
    snprintf(path, sizeof(path), "%s%s", root, DPKG_STATUS);
    FILE *f = fopen(path, "r");
    if (!f)
        return;
    int bol = 1;                /* the chunk fgets returned starts a line */
    for (;;) {
        char *got = fgets(line, sizeof(line), f);
        int starts = bol;
        bol = got && strchr(line, '\n') != NULL;
        if (got && !starts)
            continue;           /* the tail of a line longer than the buffer */
        if (!got || line[0] == '\n') {     /* a stanza ends at a blank line or EOF */
            if (pkg && installed && ver[0]) {
                snprintf(out, n, "%s", ver);
                break;
            }
            pkg = installed = 0;
            ver[0] = 0;
            if (!got) break;
            continue;
        }
        line[strcspn(line, "\n")] = 0;
        if (!strncmp(line, "Package: ", 9))
            pkg = !strcmp(line + 9, PACKAGE);
        else if (!strncmp(line, "Status: ", 8)) {
            size_t len = strlen(line);
            installed = len >= 10 && !strcmp(line + len - 10, " installed");
        } else if (!strncmp(line, "Version: ", 9))
            snprintf(ver, sizeof(ver), "%.127s", line + 9);
    }
    fclose(f);
}

void release_read(struct release *r, const char *root)
{
    char ver[128];
    if (!root) root = "";
    if (exists(root, SOURCES "pistomp-unstable.list"))
        r->channel = CH_UNSTABLE;
    else if (exists(root, SOURCES "pistomp-testing.list"))
        r->channel = CH_TESTING;
    else
        r->channel = CH_STABLE;
    installed_version(root, ver, sizeof(ver));
    release_display(r->version, sizeof(r->version), ver);
}
