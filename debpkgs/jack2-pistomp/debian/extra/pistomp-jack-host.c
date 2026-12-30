/* SPDX-License-Identifier: GPL-2.0-or-later */
#define _POSIX_C_SOURCE 200809L

#include "pistomp-jack-host.h"

#include <errno.h>
#include <inttypes.h>
#include <jack/control.h>
#include <jack/jack.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <systemd/sd-daemon.h>
#include <time.h>

#define WATCH_USEC 250000
#define CAPTURE_PREFIX "system:capture_"
#define PLAYBACK_PREFIX "system:playback_"

struct host {
    jackctl_server_t *server;
    jackctl_driver_t *alsa;
    jack_client_t *client;
    struct config running;
    struct backend active;
    bool opened, restart_needed, mixed_counts;
};

struct connection {
    struct connection *next;
    const char *dst;
    char src[];
};

static atomic_bool quiet_xruns;

static bool has_prefix(const char *name, const char *prefix)
{
    return strncmp(name, prefix, strlen(prefix)) == 0;
}

static bool is_xrun(const char *message)
{
    return atomic_load_explicit(&quiet_xruns, memory_order_relaxed) &&
           (has_prefix(message, "JackEngine::XRun:") ||
            strcmp(message, "JackAudioDriver::ProcessGraphAsyncMaster: Process error") == 0 ||
            has_prefix(message, "ALSA XRun wait_status = ") ||
            has_prefix(message, "Jack: ALSA XRun wait_status = "));
}

static void jack_error_log(const char *message)
{
    if (!is_xrun(message))
        fprintf(stderr, "%s\n", message);
}

static void jack_info_log(const char *message)
{
    if (!is_xrun(message))
        puts(message);
}

static void notify(const char *state)
{
    int rc = sd_notify(0, state);
    if (rc < 0)
        fprintf(stderr, "pistomp-jack-host: sd_notify: %s\n", strerror(-rc));
}

static int64_t monotonic_usec(void)
{
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) < 0) {
        perror("pistomp-jack-host: clock_gettime");
        return -1;
    }
    return (int64_t)now.tv_sec * 1000000 + now.tv_nsec / 1000;
}

static bool set_server_params(jackctl_server_t *server, const struct config *cfg)
{
    const struct {
        const char *name;
        jackctl_param_type_t type;
        union jackctl_parameter_value value;
    } params[] = {
        {"realtime", JackParamBool, {.b = true}},
        {"realtime-priority", JackParamInt, {.i = (int32_t)cfg->rtprio}},
        {"port-max", JackParamUInt, {.ui = cfg->port_max}},
        {"client-timeout", JackParamInt, {.i = 2000}},
    };
    for (size_t i = 0; i < sizeof(params) / sizeof(*params); ++i) {
        const JSList *node = jackctl_server_get_parameters(server);
        while (node && strcmp(jackctl_parameter_get_name(node->data), params[i].name) != 0)
            node = node->next;
        if (!node || jackctl_parameter_get_type(node->data) != params[i].type ||
            !jackctl_parameter_set_value(node->data, &params[i].value)) {
            fprintf(stderr, "pistomp-jack-host: cannot set JACK parameter %s\n", params[i].name);
            return false;
        }
    }
    return true;
}

static jackctl_driver_t *find_alsa(jackctl_server_t *server)
{
    for (const JSList *node = jackctl_server_get_drivers_list(server); node; node = node->next)
        if (strcmp(jackctl_driver_get_name(node->data), "alsa") == 0)
            return node->data;
    fprintf(stderr, "pistomp-jack-host: ALSA driver not found\n");
    return NULL;
}

static bool configure_alsa(jackctl_driver_t *driver, const struct config *cfg, struct backend *backend)
{
    for (const JSList *node = jackctl_driver_get_parameters(driver); node; node = node->next) {
        if (!jackctl_parameter_reset(node->data)) {
            fprintf(stderr, "pistomp-jack-host: cannot reset ALSA parameter %s\n",
                    jackctl_parameter_get_name(node->data));
            return false;
        }
    }
    if (backend->capture == 0 && backend->playback == 0) {
        fprintf(stderr, "pistomp-jack-host: %s has no audio channels\n", backend->pcm);
        return false;
    }

    char rate[16], period[16], nperiods[16], capture[16], playback[16];
    snprintf(rate, sizeof(rate), "%u", cfg->rate);
    snprintf(period, sizeof(period), "%u", cfg->period);
    snprintf(nperiods, sizeof(nperiods), "%u", cfg->nperiods);
    char *args[17] = {"alsa", "-r", rate, "-p", period, "-n", nperiods, "-X", "seq", "-s"};
    int argc = 10;
    args[argc++] = backend->capture == 0 ? "-P" : backend->playback == 0 ? "-C" : "-d";
    args[argc++] = backend->pcm;
    if (backend->capture > 0) {
        snprintf(capture, sizeof(capture), "%d", backend->capture);
        args[argc++] = "-i";
        args[argc++] = capture;
    }
    if (backend->playback > 0) {
        snprintf(playback, sizeof(playback), "%d", backend->playback);
        args[argc++] = "-o";
        args[argc++] = playback;
    }
    args[argc] = NULL;
    int rc = jackctl_driver_params_parse(driver, argc, args);
    if (rc != 0)
        fprintf(stderr, "pistomp-jack-host: ALSA argument setup for %s failed: %d\n", backend->pcm, rc);
    return rc == 0;
}

static const char **audio_ports(jack_client_t *client)
{
    return jack_get_ports(client, "^system:(capture_|playback_)", JACK_DEFAULT_AUDIO_TYPE, 0);
}

static void read_counts(jack_client_t *client, int *capture, int *playback)
{
    const char **ports = audio_ports(client);
    *capture = *playback = 0;
    for (const char **p = ports; p && *p; ++p) {
        if (has_prefix(*p, CAPTURE_PREFIX))
            ++*capture;
        else if (has_prefix(*p, PLAYBACK_PREFIX))
            ++*playback;
    }
    jack_free(ports);
}

static void free_wiring(struct connection *wire)
{
    while (wire) {
        struct connection *next = wire->next;
        free(wire);
        wire = next;
    }
}

static bool capture_wiring(jack_client_t *client, struct connection **head)
{
    struct connection *wiring = NULL;
    struct connection **tail = &wiring;
    const char **ports = audio_ports(client);
    for (const char **p = ports; p && *p; ++p) {
        jack_port_t *port = jack_port_by_name(client, *p);
        if (!port)
            continue;
        bool output = has_prefix(*p, CAPTURE_PREFIX);
        const char **peers = jack_port_get_all_connections(client, port);
        for (const char **peer = peers; peer && *peer; ++peer) {
            if (!output && has_prefix(*peer, CAPTURE_PREFIX))
                continue;
            const char *src = output ? *p : *peer;
            const char *dst = output ? *peer : *p;
            size_t src_size = strlen(src) + 1, dst_size = strlen(dst) + 1;
            struct connection *wire = malloc(sizeof(*wire) + src_size + dst_size);
            if (!wire) {
                perror("pistomp-jack-host: recording audio wiring");
                jack_free(peers);
                jack_free(ports);
                free_wiring(wiring);
                return false;
            }
            wire->next = NULL;
            /* JACK's arrays borrow the graph's mutable port names. */
            memcpy(wire->src, src, src_size);
            wire->dst = memcpy(wire->src + src_size, dst, dst_size);
            *tail = wire;
            tail = &wire->next;
        }
        jack_free(peers);
    }
    jack_free(ports);
    *head = wiring;
    return true;
}

static jack_port_t *audio_endpoint(jack_client_t *client, const char *name, int direction)
{
    jack_port_t *port = jack_port_by_name(client, name);
    bool match = port && (jack_port_flags(port) & direction) &&
                 strcmp(jack_port_type(port), JACK_DEFAULT_AUDIO_TYPE) == 0;
    return match ? port : NULL;
}

static bool audio_connected(jack_client_t *client, jack_port_t *src, const char *dst)
{
    const char **peers = jack_port_get_all_connections(client, src);
    bool connected = false;
    for (const char **p = peers; p && *p; ++p)
        if (strcmp(*p, dst) == 0) {
            connected = true;
            break;
        }
    jack_free(peers);
    return connected;
}

static void restore_wiring(jack_client_t *client, const struct connection *wire)
{
    size_t restored = 0, present = 0, missing = 0, failed = 0;
    for (; wire; wire = wire->next) {
        jack_port_t *src = audio_endpoint(client, wire->src, JackPortIsOutput);
        if (!src || !audio_endpoint(client, wire->dst, JackPortIsInput)) {
            ++missing;
            continue;
        }
        if (audio_connected(client, src, wire->dst)) {
            ++present;
            continue;
        }
        int rc = jack_connect(client, wire->src, wire->dst);
        if (rc == 0 || rc == EEXIST) {
            ++restored;
        } else {
            ++failed;
            fprintf(stderr, "pistomp-jack-host: cannot reconnect %s -> %s: %d\n", wire->src, wire->dst, rc);
        }
    }
    fprintf(stderr, "pistomp-jack-host: audio wiring restored=%zu present=%zu missing=%zu failed=%zu\n",
            restored, present, missing, failed);
}

static void report_backend(const struct host *host)
{
    if (!publish_backend(&host->active, host->restart_needed))
        fprintf(stderr, "pistomp-jack-host: cannot publish active JACK backend\n");
}

static bool close_server(struct host *host)
{
    bool ok = true;
    if (host->client) {
        int rc = jack_client_close(host->client);
        if (rc != 0) {
            fprintf(stderr, "pistomp-jack-host: jack_client_close failed: %d\n", rc);
            ok = false;
        }
        host->client = NULL;
    }
    if (host->opened) {
        if (!jackctl_server_stop(host->server)) {
            fprintf(stderr, "pistomp-jack-host: jackctl_server_stop failed\n");
            ok = false;
        }
        if (!jackctl_server_close(host->server)) {
            fprintf(stderr, "pistomp-jack-host: jackctl_server_close failed\n");
            ok = false;
        }
        host->opened = false;
    }
    return ok;
}

static bool open_server(struct host *host)
{
    atomic_store_explicit(&quiet_xruns, host->active.loopback, memory_order_relaxed);
    if (!jackctl_server_open(host->server, host->alsa)) {
        fprintf(stderr, "pistomp-jack-host: cannot open %s\n", host->active.pcm);
        return false;
    }
    host->opened = true;
    if (!jackctl_server_start(host->server)) {
        fprintf(stderr, "pistomp-jack-host: cannot start %s\n", host->active.pcm);
        return false;
    }
    return true;
}

static bool start_server(struct host *host)
{
    if (!read_config(&host->running) || !choose_backend(&host->running, true, &host->active))
        return false;
    host->server = jackctl_server_create2(NULL, NULL, NULL);
    if (!host->server) {
        fprintf(stderr, "pistomp-jack-host: cannot create JACK server\n");
        return false;
    }
    if (!set_server_params(host->server, &host->running) || !(host->alsa = find_alsa(host->server)) ||
        !configure_alsa(host->alsa, &host->running, &host->active))
        return false;
    if (!open_server(host)) {
        if (!host->active.external || host->active.loopback || !close_server(host))
            return false;
        int capture = host->active.capture;
        int playback = host->active.playback;
        use_loopback(&host->active, capture < 0 ? 2 : capture, playback < 0 ? 2 : playback, "open-failed");
        if (!configure_alsa(host->alsa, &host->running, &host->active) || !open_server(host))
            return false;
    }

    jack_status_t status = 0;
    host->client = jack_client_open("pistomp-jack-host", JackNoStartServer | JackUseExactName, &status);
    if (!host->client) {
        fprintf(stderr, "pistomp-jack-host: jack_client_open failed: status=0x%x\n", (unsigned)status);
        return false;
    }
    host->running.rate = jack_get_sample_rate(host->client);
    host->running.period = jack_get_buffer_size(host->client);
    read_counts(host->client, &host->active.capture, &host->active.playback);
    report_backend(host);
    fprintf(stderr, "pistomp-jack-host: ready on %s at %u Hz, period %u, ports %d/%d\n",
            host->active.pcm, host->running.rate, host->running.period,
            host->active.capture, host->active.playback);
    notify("READY=1");
    return true;
}

static bool same_counts(const struct backend *a, const struct backend *b)
{
    return a->capture == b->capture && a->playback == b->playback;
}

static bool fallback_at_running_counts(const struct host *host, struct backend *next, const char *reason)
{
    use_loopback(next, host->active.capture, host->active.playback, reason);
    if (same_counts(next, &host->active))
        return true;
    fprintf(stderr, "pistomp-jack-host: loopback cannot supply running ports %d/%d\n",
            host->active.capture, host->active.playback);
    return false;
}

static bool switch_master(struct host *host, const struct backend *next)
{
    atomic_store_explicit(&quiet_xruns, host->active.loopback || next->loopback, memory_order_relaxed);
    if (!jackctl_server_switch_master(host->server, host->alsa)) {
        fprintf(stderr, "pistomp-jack-host: SwitchMaster failed for %s\n", next->pcm);
        return false;
    }
    atomic_store_explicit(&quiet_xruns, next->loopback, memory_order_relaxed);
    unsigned rate = jack_get_sample_rate(host->client);
    unsigned period = jack_get_buffer_size(host->client);
    int capture, playback;
    read_counts(host->client, &capture, &playback);
    if (rate != host->running.rate || period != host->running.period ||
        capture != next->capture || playback != next->playback) {
        fprintf(stderr, "pistomp-jack-host: %s opened with incompatible rate/period/ports: %u/%u/%d/%d\n",
                next->pcm, rate, period, capture, playback);
        return false;
    }
    return true;
}

static bool change_backend(struct host *host, struct backend *next, bool dead)
{
    struct connection *wiring = NULL;
    if (!configure_alsa(host->alsa, &host->running, next) || !capture_wiring(host->client, &wiring))
        return !dead;

    bool ok = switch_master(host, next);
    if (!ok && !next->loopback)
        ok = fallback_at_running_counts(host, next, "open-failed") &&
             configure_alsa(host->alsa, &host->running, next) && switch_master(host, next);
    if (ok) {
        restore_wiring(host->client, wiring);
        host->active = *next;
        if (!dead)
            host->restart_needed = false;
        report_backend(host);
        fprintf(stderr, "pistomp-jack-host: switched to %s, ports %d/%d\n",
                next->pcm, next->capture, next->playback);
    }
    free_wiring(wiring);
    return ok;
}

static bool reload_backend(struct host *host, int64_t now)
{
    char state[96];
    snprintf(state, sizeof(state), "RELOADING=1\nMONOTONIC_USEC=%" PRId64, now);
    notify(state);
    host->running.rate = jack_get_sample_rate(host->client);
    host->running.period = jack_get_buffer_size(host->client);
    struct config cfg;
    struct backend next;
    if (!read_config(&cfg) || !choose_backend(&cfg, false, &next)) {
        fprintf(stderr, "pistomp-jack-host: keeping active backend after configuration error\n");
    } else if (cfg.rate != host->running.rate || cfg.period != host->running.period ||
               cfg.nperiods != host->running.nperiods || cfg.rtprio != host->running.rtprio ||
               cfg.port_max != host->running.port_max || next.capture < 0 || next.playback < 0 ||
               (!host->mixed_counts && !same_counts(&next, &host->active))) {
        fprintf(stderr, "pistomp-jack-host: restart required: rate/period/nperiods/ports %u/%u/%u/%d/%d -> %u/%u/%u/%d/%d (priority %u -> %u, port-max %u -> %u)\n",
                host->running.rate, host->running.period, host->running.nperiods,
                host->active.capture, host->active.playback, cfg.rate, cfg.period,
                cfg.nperiods, next.capture, next.playback, host->running.rtprio, cfg.rtprio,
                host->running.port_max, cfg.port_max);
        host->restart_needed = true;
        report_backend(host);
    } else if (!change_backend(host, &next, false)) {
        return false;
    }
    notify("READY=1");
    return true;
}

static bool watch_cycles(struct host *host, jack_time_t *last, unsigned *unchanged)
{
    jack_nframes_t frames;
    jack_time_t current, next;
    float period;
    if (jack_get_cycle_times(host->client, &frames, &current, &next, &period) != 0 || current == 0) {
        *last = 0;
        *unchanged = 0;
        return true;
    }
    *unchanged = current == *last ? *unchanged + 1 : 0;
    *last = current;
    if (*unchanged < 2)
        return true;

    fprintf(stderr, "pistomp-jack-host: no cycle since %" PRIu64 "; switching to loopback\n", (uint64_t)current);
    host->running.rate = jack_get_sample_rate(host->client);
    host->running.period = jack_get_buffer_size(host->client);
    struct backend fallback = host->active;
    *last = 0;
    *unchanged = 0;
    return fallback_at_running_counts(host, &fallback, "driver-dead") &&
           change_backend(host, &fallback, true);
}

static int run(struct host *host, const sigset_t *signals)
{
    jack_time_t last = 0;
    unsigned unchanged = 0;
    int64_t now = monotonic_usec();
    if (now < 0)
        return EXIT_FAILURE;
    int64_t deadline = now + WATCH_USEC;
    for (;;) {
        int64_t remaining = deadline > now ? deadline - now : 0;
        struct timespec timeout = {.tv_nsec = remaining * 1000};
        int signal = sigtimedwait(signals, NULL, &timeout);
        int error = errno;
        if (signal == SIGTERM || signal == SIGINT) {
            notify("STOPPING=1");
            return EXIT_SUCCESS;
        }
        if (signal < 0 && error != EAGAIN && error != EINTR) {
            fprintf(stderr, "pistomp-jack-host: sigtimedwait: %s\n", strerror(error));
            return EXIT_FAILURE;
        }
        now = monotonic_usec();
        if (now < 0)
            return EXIT_FAILURE;
        if (signal == SIGUSR1) {
            if (!reload_backend(host, now))
                return EXIT_FAILURE;
            last = 0;
            unchanged = 0;
        } else if (now < deadline) {
            continue;
        } else if (!watch_cycles(host, &last, &unchanged)) {
            return EXIT_FAILURE;
        }
        now = monotonic_usec();
        if (now < 0)
            return EXIT_FAILURE;
        deadline = now + WATCH_USEC;
    }
}

int main(void)
{
    sigset_t signals;
    sigemptyset(&signals);
    sigaddset(&signals, SIGTERM);
    sigaddset(&signals, SIGINT);
    sigaddset(&signals, SIGUSR1);
    if (sigprocmask(SIG_BLOCK, &signals, NULL) < 0) {
        perror("pistomp-jack-host: sigprocmask");
        return EXIT_FAILURE;
    }
    jack_set_error_function(jack_error_log);
    jack_set_info_function(jack_info_log);
    const char *mixed_counts = getenv("PISTOMP_JACK_MIXED_COUNTS");
    struct host host = {.mixed_counts = mixed_counts && strcmp(mixed_counts, "1") == 0};
    int result = start_server(&host) ? run(&host, &signals) : EXIT_FAILURE;
    if (!close_server(&host))
        result = EXIT_FAILURE;
    if (host.server)
        jackctl_server_destroy(host.server);
    return result;
}
