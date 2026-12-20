/* SPDX-License-Identifier: GPL-2.0-or-later */
#define _POSIX_C_SOURCE 200809L

#include "pistomp-jack-host.h"

#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <limits.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define DEFAULTS "/etc/default/jack"
#define ASOUND "/proc/asound/"
#define RUN "/run/pistomp-jack/"
#define LEGACY_STATE "/var/lib/pistomp-jack/"
#define STATE LEGACY_STATE "live/"
#define HAT_STATES "/usr/lib/pistomp/alsa/*.state"
#define HAT_FALLBACK "/opt/pistomp/pi-stomp/capabilities/hat-fallback"
#define HAT_PROBE "/usr/lib/pistomp/pistomp_hat.py"
#define LOOPBACK "Probe"

extern char **environ;

static char *skip_space(char *s)
{
    while (isspace((unsigned char)*s))
        ++s;
    return s;
}

static char *number(const char *s, unsigned max, unsigned *value)
{
    char *end;
    unsigned long n;

    if (*s < '0' || *s > '9')
        return NULL;
    errno = 0;
    n = strtoul(s, &end, 10);
    if (errno || n > max)
        return NULL;
    *value = (unsigned)n;
    return end;
}

static bool assignment_value(char *s)
{
    char *out = s;
    char quote = '\0';

    for (; *s; ++s) {
        if (!quote && isspace((unsigned char)*s))
            break;
        if (!quote && (*s == '\'' || *s == '"')) {
            quote = *s;
        } else if (quote && *s == quote) {
            quote = '\0';
        } else {
            if (*s == '\\' && (quote == '\0' ||
                (quote == '"' && s[1] && strchr("\\\"$`", s[1])))) {
                if (!s[1] || s[1] == '\n')
                    return false;
                ++s;
            }
            if (*s == '\n' || *s == '\r')
                return false;
            *out++ = *s;
        }
    }
    s = skip_space(s);
    if (quote || (*s && *s != '#'))
        return false;
    *out = '\0';
    return true;
}

static bool is_pi5(void)
{
    char model[256];
    FILE *f = fopen("/proc/device-tree/model", "r");
    if (!f)
        return false;
    size_t n = fread(model, 1, sizeof model - 1, f);
    fclose(f);
    model[n] = '\0';
    return strstr(model, "Pi 5") != NULL;
}

bool read_config(struct config *cfg)
{
    FILE *f = fopen(DEFAULTS, "r");
    if (!f) {
        perror("pistomp-jack-host: " DEFAULTS);
        return false;
    }
    bool pi5 = is_pi5();
    *cfg = (struct config){ .device = "hw:0", .period = pi5 ? 128 : 256,
                           .nperiods = 2, .rtprio = 75, .port_max = pi5 ? 512 : 256 };
    const struct {
        const char *key;
        unsigned *value, default_value;
    } settings[] = {
        { "JACK_SAMPLE_RATE", &cfg->rate, 0 },
        { "JACK_PERIOD", &cfg->period, cfg->period },
        { "JACK_NPERIODS", &cfg->nperiods, cfg->nperiods },
        { "JACK_RTPRIO", &cfg->rtprio, cfg->rtprio },
        { "JACK_PORT_MAX", &cfg->port_max, cfg->port_max },
    };
    char *line = NULL;
    size_t size = 0;
    bool ok = true;
    while (getline(&line, &size, f) >= 0) {
        char *key = skip_space(line);
        if (!*key || *key == '#')
            continue;
        char *eq = strchr(key, '=');
        if (!eq)
            continue;
        char *end = eq;
        while (end > key && isspace((unsigned char)end[-1]))
            --end;
        *end = '\0';
        char *value = skip_space(eq + 1);
        if (value != eq + 1 && *value == '#')
            *value = '\0';
        if (!strcmp(key, "JACK_EXTRA_ARGS") || !strcmp(key, "JACK_DRIVER_ARGS")) {
            if (!assignment_value(value) || *value)
                fprintf(stderr, "pistomp-jack-host: ignoring %s\n", key);
            continue;
        }
        if (!strcmp(key, "JACK_DEVICE")) {
            ok = assignment_value(value);
            if (ok) {
                if (!*value)
                    value = "hw:0";
                ok = strlen(value) < sizeof cfg->device;
                if (ok)
                    strcpy(cfg->device, value);
            }
        } else {
            for (size_t i = 0; i < sizeof settings / sizeof settings[0]; ++i) {
                if (strcmp(key, settings[i].key))
                    continue;
                ok = assignment_value(value);
                if (ok && *value) {
                    char *tail = number(value, UINT_MAX, settings[i].value);
                    ok = tail && !*tail && *settings[i].value != 0;
                } else if (ok) {
                    *settings[i].value = settings[i].default_value;
                }
                break;
            }
        }
        if (!ok) {
            fprintf(stderr, "pistomp-jack-host: invalid %s in %s\n", key, DEFAULTS);
            break;
        }
    }
    if (ok && !feof(f)) {
        perror("pistomp-jack-host: reading " DEFAULTS);
        ok = false;
    }
    free(line);
    fclose(f);
    if (ok && !cfg->rate) {
        fprintf(stderr, "pistomp-jack-host: JACK_SAMPLE_RATE not set in %s\n", DEFAULTS);
        ok = false;
    }
    return ok;
}

static const char *id_end(const char *s)
{
    for (; (*s >= 'A' && *s <= 'Z') || (*s >= 'a' && *s <= 'z') ||
           (*s >= '0' && *s <= '9') || *s == '_'; ++s)
        ;
    return s;
}

static bool present(const char *id)
{
    char path[sizeof ASOUND + sizeof ((struct backend *)0)->card_id];
    snprintf(path, sizeof path, ASOUND "%s", id);
    return access(path, F_OK) == 0;
}

typedef char card_id[sizeof ((struct backend *)0)->card_id];

static bool read_hat_ids(card_id **ids, size_t *count)
{
    glob_t paths = {0};
    int rc = glob(HAT_STATES, GLOB_NOSORT, NULL, &paths);
    size_t capacity = 0, size = 0;
    char *line = NULL;
    bool ok = rc == 0 || rc == GLOB_NOMATCH;

    for (size_t i = 0; rc == 0 && ok && i < paths.gl_pathc; ++i) {
        FILE *f = fopen(paths.gl_pathv[i], "r");
        if (!f)
            continue;
        while (getline(&line, &size, f) >= 0) {
            if (strncmp(line, "state.", 6))
                continue;
            const char *id = line + 6;
            const char *end = id_end(id);
            size_t len = (size_t)(end - id);
            if (!len || len >= sizeof **ids || !isspace((unsigned char)*end))
                continue;
            if (*count == capacity) {
                capacity = capacity ? capacity * 2 : 4;
                card_id *next = realloc(*ids, capacity * sizeof **ids);
                if (!next) {
                    ok = false;
                    break;
                }
                *ids = next;
            }
            memcpy((*ids)[*count], id, len);
            (*ids)[(*count)++][len] = '\0';
        }
        if (ok && !feof(f))
            ok = false;
        fclose(f);
    }
    free(line);
    globfree(&paths);
    if (!ok)
        fprintf(stderr, "pistomp-jack-host: cannot read HAT state ids\n");
    return ok;
}

static bool hat_probe_failed(void)
{
    posix_spawn_file_actions_t actions;
    if (posix_spawn_file_actions_init(&actions))
        return false;
    char *argv[] = { HAT_PROBE, NULL };
    pid_t pid;
    int error = posix_spawn_file_actions_addopen(&actions, STDOUT_FILENO,
                                                 "/dev/null", O_WRONLY, 0);
    if (!error)
        error = posix_spawn_file_actions_adddup2(&actions, STDOUT_FILENO, STDERR_FILENO);
    if (!error)
        error = posix_spawn(&pid, HAT_PROBE, &actions, NULL, argv, environ);
    posix_spawn_file_actions_destroy(&actions);
    if (error)
        return false;
    int status;
    pid_t result;
    do {
        result = waitpid(pid, &status, 0);
    } while (result == -1 && errno == EINTR);
    return result == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0;
}

static bool cards_present(card_id *ids, size_t count)
{
    for (size_t i = 0; i < count; ++i)
        if (present(ids[i]))
            return true;
    return false;
}

static bool await_cards(card_id *ids, size_t count, bool first_start, bool hat)
{
    if (cards_present(ids, count))
        return true;
    if (!first_start)
        return false;

    struct timespec now, start;
    clock_gettime(CLOCK_MONOTONIC, &start);
    bool probe = hat && access(HAT_PROBE, X_OK) == 0;
    int failures = 0;
    long long next_probe_ms = 0;
    do {
        clock_gettime(CLOCK_MONOTONIC, &now);
        long long elapsed_ms = (now.tv_sec - start.tv_sec) * 1000LL +
                               (now.tv_nsec - start.tv_nsec) / 1000000;
        if (elapsed_ms >= 8000)
            break;
        if (probe && elapsed_ms >= next_probe_ms) {
            next_probe_ms = elapsed_ms + 500;
            failures = hat_probe_failed() ? failures + 1 : 0;
            if (failures == 2)
                return cards_present(ids, count);
        }
        nanosleep(&(struct timespec){ .tv_nsec = 100000000 }, NULL);
    } while (!cards_present(ids, count));
    return cards_present(ids, count);
}

static void copy_name(char *dest, size_t size, const char *src)
{
    while (*src && size > 1) {
        unsigned char ch = (unsigned char)*src++;
        if (ch >= ' ' && ch != 127) {
            *dest++ = (char)ch;
            --size;
        }
    }
    *dest = '\0';
}

static void read_card_name(struct backend *b)
{
    FILE *f = fopen(ASOUND "cards", "r");
    if (!f)
        return;
    char *line = NULL;
    size_t size = 0;
    while (getline(&line, &size, f) >= 0) {
        char *s = skip_space(line);
        s += strspn(s, "0123456789");
        s = skip_space(s);
        if (*s++ != '[')
            continue;
        size_t len = strlen(b->card_id);
        if (strncmp(s, b->card_id, len))
            continue;
        s = skip_space(s + len);
        if (strncmp(s, "]:", 2))
            continue;
        s = skip_space(s + 2);
        s = strstr(s, " - ");
        if (s) {
            copy_name(b->card_name, sizeof b->card_name, s + 3);
            break;
        }
    }
    free(line);
    fclose(f);
}

struct rate_info {
    bool reported, supported;
};

static void read_rates(char *s, unsigned rate, struct rate_info *info)
{
    for (;;) {
        unsigned low, high;
        s = number(skip_space(s), UINT_MAX, &low);
        if (!s)
            return;
        high = low;
        s = skip_space(s);
        if (*s == '-') {
            s = number(skip_space(s + 1), UINT_MAX, &high);
            if (!s)
                return;
            s = skip_space(s);
        }
        info->reported = true;
        info->supported |= low <= rate && rate <= high;
        if (*s != ',')
            return;
        ++s;
    }
}

static bool read_stream(struct backend *b, unsigned rate, bool *unsupported)
{
    char path[sizeof ASOUND + sizeof b->card_id + sizeof "/stream0"];
    snprintf(path, sizeof path, ASOUND "%s/stream0", b->card_id);
    FILE *f = fopen(path, "r");
    if (!f)
        return false;

    struct rate_info rates[2] = {0};
    int counts[] = { -1, -1 };
    int dir = -1;
    char *line = NULL;
    size_t size = 0;
    while (getline(&line, &size, f) >= 0) {
        if (!isspace((unsigned char)*line)) {
            if (!strncmp(line, "Capture:", 8))
                dir = 0;
            else if (!strncmp(line, "Playback:", 9))
                dir = 1;
            else
                dir = -1;
        } else if (dir >= 0) {
            char *s = skip_space(line);
            if (!strncmp(s, "Channels:", 9)) {
                unsigned n;
                if (number(skip_space(s + 9), INT_MAX, &n) && n && (int)n > counts[dir])
                    counts[dir] = (int)n;
            } else if (!strncmp(s, "Rates:", 6)) {
                read_rates(s + 6, rate, &rates[dir]);
            }
        }
    }
    bool ok = feof(f) && !ferror(f);
    free(line);
    fclose(f);
    if (ok) {
        b->capture = counts[0];
        b->playback = counts[1];
        *unsupported = (rates[0].reported && !rates[0].supported) ||
                       (rates[1].reported && !rates[1].supported);
    }
    return ok;
}

static int cached_count(char *s)
{
    unsigned n;
    char *end = number(s, INT_MAX, &n);
    return end && !*skip_space(end) ? (int)n : -1;
}

static bool read_cache(const char *path, struct backend *b)
{
    FILE *f = fopen(path, "r");
    if (!f)
        return false;
    char *line = NULL;
    size_t size = 0;
    while (getline(&line, &size, f) >= 0) {
        if (!strncmp(line, "CAPTURE=", 8))
            b->capture = cached_count(line + 8);
        else if (!strncmp(line, "PLAYBACK=", 9))
            b->playback = cached_count(line + 9);
        else if (!strncmp(line, "NAME=", 5))
            copy_name(b->card_name, sizeof b->card_name, line + 5);
    }
    free(line);
    fclose(f);
    return true;
}

static bool write_atomic(const char *path, const char *contents)
{
    char tmp[sizeof STATE + sizeof (struct backend) + sizeof ".tmp.XXXXXX"];
    snprintf(tmp, sizeof tmp, "%s.tmp.XXXXXX", path);
    int fd = mkstemp(tmp);
    if (fd < 0) {
        perror(path);
        return false;
    }
    FILE *f = fdopen(fd, "w");
    bool ok = f && fputs(contents, f) != EOF && fchmod(fd, 0644) == 0;
    if (f) {
        if (fclose(f) == EOF)
            ok = false;
    } else {
        close(fd);
    }
    if (ok && rename(tmp, path) == 0)
        return true;
    perror(path);
    unlink(tmp);
    return false;
}

static const char *count_text(int count, char buf[static 16])
{
    if (count < 0)
        return "";
    snprintf(buf, 16, "%d", count);
    return buf;
}

static void cache_card(const char *path, const struct backend *b)
{
    char contents[sizeof b->card_name + 64], capture[16], playback[16];
    snprintf(contents, sizeof contents, "CAPTURE=%s\nPLAYBACK=%s\nNAME=%s\n",
             count_text(b->capture, capture), count_text(b->playback, playback), b->card_name);
    write_atomic(path, contents);
}

static int loopback_count(int count)
{
    return count < 0 ? 2 : count > 32 ? 32 : count;
}

void use_loopback(struct backend *b, int capture, int playback, const char *reason)
{
    strcpy(b->pcm, "hw:CARD=" LOOPBACK ",DEV=0");
    b->capture = loopback_count(capture);
    b->playback = loopback_count(playback);
    b->reason = reason;
    b->loopback = true;
}

bool choose_backend(const struct config *cfg, bool starting, struct backend *b)
{
    *b = (struct backend){ .capture = -1, .playback = -1, .reason = "" };
    strcpy(b->pcm, cfg->device);
    bool first_start = false;
    if (starting) {
        const char *marker = RUN "jack-prep.seen";
        int fd = open(marker, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0644);
        if (fd >= 0) {
            close(fd);
            first_start = access("/run/pistomp/jack-prep.seen", F_OK) != 0;
        } else if (errno != EEXIST) {
            perror(marker);
            return false;
        }
    }
    if (strncmp(cfg->device, "hw:", 3))
        return true;
    const char *id = cfg->device + 3;
    if (!strncmp(id, "CARD=", 5))
        id += 5;
    size_t len = strcspn(id, ",");
    bool hat = len == 1 && *id == '0';
    bool named = len && (*id < '0' || *id > '9') && id_end(id) == id + len;
    if (!hat && !named)
        return true;
    if (named && len >= sizeof b->card_id) {
        fprintf(stderr, "pistomp-jack-host: ALSA card id too long: %.*s\n", (int)len, id);
        return false;
    }

    card_id *hats = NULL;
    size_t count = 0;
    bool marker = access(HAT_FALLBACK, F_OK) == 0;
    if ((named || marker) && !read_hat_ids(&hats, &count)) {
        free(hats);
        return false;
    }
    for (size_t i = 0; named && i < count; ++i) {
        if (strlen(hats[i]) == len && !memcmp(hats[i], id, len)) {
            hat = true;
            break;
        }
    }
    if (hat) {
        b->capture = b->playback = 2;
        if (marker && count && !await_cards(hats, count, first_start, true))
            use_loopback(b, 2, 2, "hat-missing");
    }
    free(hats);

    if (!hat && named) {
        b->external = true;
        memcpy(b->card_id, id, len);
        b->card_id[len] = '\0';
        char path[sizeof STATE + sizeof b->card_id];
        snprintf(path, sizeof path, STATE "%s", b->card_id);
        if (await_cards(&b->card_id, 1, first_start, false)) {
            bool unsupported = false;
            read_card_name(b);
            if (read_stream(b, cfg->rate, &unsupported))
                cache_card(path, b);
            if (unsupported)
                use_loopback(b, b->capture, b->playback, "rate-unsupported");
        } else {
            if (!read_cache(path, b)) {
                snprintf(path, sizeof path, LEGACY_STATE "%s", b->card_id);
                read_cache(path, b);
            }
            use_loopback(b, b->capture, b->playback, "absent");
        }
    }
    if (b->loopback && !present(LOOPBACK)) {
        fprintf(stderr, "pistomp-jack-host: loopback card " LOOPBACK " is missing (%s)\n", b->reason);
        return false;
    }
    return true;
}

bool publish_backend(const struct backend *b, bool restart_needed)
{
    char contents[sizeof b->card_id + sizeof b->card_name + 256], capture[16], playback[16];
    snprintf(contents, sizeof contents,
             "BACKEND=%s\nEXTERNAL=%d\nCARD_ID=%s\nCARD_NAME=%s\nCAPTURE=%s\nPLAYBACK=%s\n"
             "REASON=%s\nRESTART_NEEDED=%d\n",
             b->loopback ? "loopback" : "alsa", b->external, b->card_id, b->card_name,
             count_text(b->capture, capture), count_text(b->playback, playback),
             b->reason, restart_needed);
    return write_atomic(RUN "jack-backend", contents);
}
