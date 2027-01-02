/*
 * lcd-splash — ILI9341 boot screen for pi-Stomp
 *
 * Drives the 320x240 SPI LCD directly (spidev + lgpio) with no
 * Python/interpreter overhead. Units post boot events to an append-only
 * log in /run/lcd-splash; the screen is drawn from that log. A daemon
 * keeps the screen alive (activity bar, elapsed time). Without the daemon,
 * every command paints one frame itself.
 *
 * Usage:
 *   lcd-splash stage|wait|fallback|warn|fail|ok <stage> [text]
 *   lcd-splash exited <stage>         (ExecStopPost: reads $SERVICE_RESULT)
 *   lcd-splash screen shutdown|reboot|poweroff|recovery|fatal [text]
 *   lcd-splash handoff                (the app takes the LCD next)
 *   lcd-splash daemon [first-stage]
 *   lcd-splash <image.rgb565> [message]   (1.0 call sites, mapped to events)
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/file.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <linux/spi/spidev.h>
#include <lgpio.h>

#include "release.h"
#include "render.h"
#include "story.h"

/* ── display constants ────────────────────────────────────── */

#define LCD_FB_SIZE     (LCD_PIXELS * 2)

#define SPI_DEVICE      "/dev/spidev0.0"
#define SPI_SPEED_HZ    80000000
#define SPI_MODE        SPI_MODE_0
#define SPI_BPW         8

#define DC_PIN          6           /* GPIO6 = data/command */
#define CS_PIN          8           /* GPIO8 = CE0 (active low) */

/* ILI9341 commands */
#define CMD_SLPOUT      0x11
#define CMD_GAMSET      0x26
#define CMD_DISPON      0x29
#define CMD_CASET       0x2A
#define CMD_PASET       0x2B
#define CMD_RAMWR       0x2C
#define CMD_MADCTL      0x36
#define CMD_PIXFMT      0x3A
#define CMD_FRMCTR1     0xB1
#define CMD_DISCTRL     0xB6
#define CMD_PWCTR1      0xC0
#define CMD_PWCTR2      0xC1
#define CMD_VMCTR1      0xC5
#define CMD_VMCTR2      0xC7
#define CMD_PGAMCTRL    0xE0
#define CMD_NGAMCTRL    0xE1

/* MADCTL for landscape, BGR panel.
 * v2 (pi-Stomp Core: Pi 2/3/4, Zero, CM3/CM4, flip): MV=1, BGR=1 → 0x28
 * v3 (pi-Stomp Tre: Pi 5/CM5/500 and newer, no flip): MY=1, MX=1, MV=1, BGR=1 → 0xE8 */
#define MADCTL_V3 0xE8
#define MADCTL_V2 0x28

/* Max bytes per spidev write() — kernel default bufsiz */
#define SPI_CHUNK       4096

/* Stamp file: presence means display is already initialised this boot */
#define INIT_STAMP      "/run/lcd.init"

/* Boot story. Not under /run/pistomp: jack.service owns that as RuntimeDirectory
 * and systemd removes it when jack stops. */
#ifndef RUN_DIR
#define RUN_DIR         "/run/lcd-splash"
#endif
#define EVENTS          RUN_DIR "/events"
#define LOCK            RUN_DIR "/daemon.lock"

#define TICK_MS         100
#define DAEMON_MAX_MS   (15 * 60 * 1000)
#define WAIT_DAEMON_MS  3000

/* ── globals ──────────────────────────────────────────────── */

static int spi_fd  = -1;
static int gpio_h  = -1;
static volatile sig_atomic_t stop_requested;

/* ── SPI / GPIO helpers ───────────────────────────────────── */

static void cs_assert(void)   { lgGpioWrite(gpio_h, CS_PIN, 0); }
static void cs_release(void)  { lgGpioWrite(gpio_h, CS_PIN, 1); }
static void dc_command(void)  { lgGpioWrite(gpio_h, DC_PIN, 0); }
static void dc_data(void)     { lgGpioWrite(gpio_h, DC_PIN, 1); }

static void spi_write_chunk(const uint8_t *buf, size_t len)
{
    while (len > 0) {
        size_t n = len < SPI_CHUNK ? len : SPI_CHUNK;
        ssize_t r = write(spi_fd, buf, n);
        if (r < 0) {
            perror("spi write");
            return;
        }
        buf += r;
        len -= (size_t)r;
    }
}

static void send_cmd(uint8_t cmd)
{
    dc_command();
    cs_assert();
    (void)!write(spi_fd, &cmd, 1);
    cs_release();
}

static void send_data(const uint8_t *data, size_t len)
{
    dc_data();
    cs_assert();
    spi_write_chunk(data, len);
    cs_release();
}

static void send_data8(uint8_t val)
{
    send_data(&val, 1);
}

/* ── hardware detection ───────────────────────────────────── */

/* Same classification as firstboot.sh:
 *   grep -qE 'Raspberry Pi ([234]|Zero|Compute Module [34])' /proc/device-tree/model
 * Match → v2 (Core); anything else, including a missing model file → v3 (Tre). */
static uint8_t detect_madctl(void)
{
    FILE *f = fopen("/proc/device-tree/model", "r");
    if (!f)
        return MADCTL_V3;

    char model[128] = {0};
    (void)!fgets(model, sizeof(model), f);
    fclose(f);

    if (strstr(model, "Raspberry Pi 2") ||
        strstr(model, "Raspberry Pi 3") ||
        strstr(model, "Raspberry Pi 4") ||
        strstr(model, "Raspberry Pi Zero") ||
        strstr(model, "Raspberry Pi Compute Module 3") ||
        strstr(model, "Raspberry Pi Compute Module 4"))
        return MADCTL_V2;

    return MADCTL_V3;
}

/* ── ILI9341 init ─────────────────────────────────────────── */

static void lcd_init(uint8_t madctl)
{
    if (access(INIT_STAMP, F_OK) != 0) {
        /* First call this boot: wake display */
        send_cmd(CMD_SLPOUT);
        usleep(120000);
        send_cmd(CMD_DISPON);

        int fd = creat(INIT_STAMP, 0644);
        if (fd >= 0) close(fd);
    }

    /* Full init matching the Adafruit ILI9341 driver sequence so the panel
     * state is identical before and after pi-stomp takes over. */

    /* Undocumented manufacturer power/timing sequence */
    send_cmd(0xEF); send_data((const uint8_t[]){ 0x03, 0x80, 0x02 }, 3);
    send_cmd(0xCF); send_data((const uint8_t[]){ 0x00, 0xC1, 0x30 }, 3);
    send_cmd(0xED); send_data((const uint8_t[]){ 0x64, 0x03, 0x12, 0x81 }, 4);
    send_cmd(0xE8); send_data((const uint8_t[]){ 0x85, 0x00, 0x78 }, 3);
    send_cmd(0xCB); send_data((const uint8_t[]){ 0x39, 0x2C, 0x00, 0x34, 0x02 }, 5);
    send_cmd(0xF7); send_data8(0x20);
    send_cmd(0xEA); send_data((const uint8_t[]){ 0x00, 0x00 }, 2);

    /* Power Control 1 — GVDD = 4.60 V; reset default 0x26 = 4.75 V shifts gamma */
    send_cmd(CMD_PWCTR1); send_data8(0x23);
    /* Power Control 2 */
    send_cmd(CMD_PWCTR2); send_data8(0x10);

    /* VCOM voltage — affects contrast and colour balance */
    send_cmd(CMD_VMCTR1);
    send_data((const uint8_t[]){ 0x3E, 0x28 }, 2);
    send_cmd(CMD_VMCTR2);
    send_data8(0x86);

    /* Pixel format and orientation */
    send_cmd(CMD_PIXFMT);
    send_data8(0x55);
    send_cmd(CMD_MADCTL);
    send_data8(madctl);

    /* Frame rate ~79 Hz */
    send_cmd(CMD_FRMCTR1);
    send_data((const uint8_t[]){ 0x00, 0x18 }, 2);
    /* Display Function Control */
    send_cmd(CMD_DISCTRL);
    send_data((const uint8_t[]){ 0x08, 0x82, 0x27 }, 3);
    /* 3-Gamma disable */
    send_cmd(0xF2); send_data8(0x00);

    /* Gamma correction */
    send_cmd(CMD_GAMSET);
    send_data8(0x01);
    send_cmd(CMD_PGAMCTRL);
    send_data((const uint8_t[]){
        0x0F, 0x31, 0x2B, 0x0C, 0x0E, 0x08, 0x4E, 0xF1,
        0x37, 0x07, 0x10, 0x03, 0x0E, 0x09, 0x00 }, 15);
    send_cmd(CMD_NGAMCTRL);
    send_data((const uint8_t[]){
        0x00, 0x0E, 0x14, 0x03, 0x11, 0x07, 0x31, 0xC1,
        0x48, 0x08, 0x0F, 0x0C, 0x31, 0x36, 0x0F }, 15);
}

static void lcd_set_window(uint16_t x0, uint16_t y0, uint16_t x1, uint16_t y1)
{
    send_cmd(CMD_CASET);
    uint8_t ca[4] = { x0 >> 8, x0 & 0xFF, x1 >> 8, x1 & 0xFF };
    send_data(ca, 4);

    send_cmd(CMD_PASET);
    uint8_t pa[4] = { y0 >> 8, y0 & 0xFF, y1 >> 8, y1 & 0xFF };
    send_data(pa, 4);
}

/* ── Hardware setup ───────────────────────────────────────── */

static int open_spi(void)
{
    int fd = open(SPI_DEVICE, O_RDWR);
    if (fd < 0) { perror(SPI_DEVICE); return -1; }

    uint8_t  mode = SPI_MODE;
    uint8_t  bpw  = SPI_BPW;
    uint32_t speed = SPI_SPEED_HZ;

    ioctl(fd, SPI_IOC_WR_MODE, &mode);
    ioctl(fd, SPI_IOC_WR_BITS_PER_WORD, &bpw);
    ioctl(fd, SPI_IOC_WR_MAX_SPEED_HZ, &speed);

    return fd;
}

static int in_use(int h, int pin)
{
    lgLineInfo_t info;
    return lgGpioGetLineInfo(h, pin, &info) == LG_OKAY && (info.lFlags & LG_GPIO_IS_KERNEL);
}

/* Claim DC and CS, or neither; LG_GPIO_BUSY when another process holds either.
 * Look before claiming: pi-stomp releases each pin for a moment to make it an
 * output, and taking one then crashes it. It holds the other meanwhile. */
static int claim_pins(int h)
{
    if (in_use(h, DC_PIN) || in_use(h, CS_PIN))
        return LG_GPIO_BUSY;
    int rc = lgGpioClaimOutput(h, 0, CS_PIN, 1);  /* CS idle high */
    if (rc < 0)
        return rc;
    rc = lgGpioClaimOutput(h, 0, DC_PIN, 0);
    if (rc < 0)
        lgGpioFree(h, CS_PIN);
    return rc < 0 ? rc : 0;
}

static int open_gpio(void)
{
    /* Pi 5 GPIOs are on gpiochip4 (RP1), Pi 3/4 on gpiochip0 */
    int h = lgGpiochipOpen(4);
    if (h < 0)
        h = lgGpiochipOpen(0);
    if (h < 0) {
        fprintf(stderr, "lgGpiochipOpen: %s\n", lguErrorText(h));
        return -1;
    }
    int rc = claim_pins(h);
    if (rc < 0) {
        fprintf(stderr, "lcd-splash: cannot claim the panel pins: %s\n", lguErrorText(rc));
        lgGpiochipClose(h);
        return -1;
    }
    return h;
}

#ifdef NO_LCD
/* Test build: event log, lock and daemon logic without the panel. */
static int lcd_open(void) { fprintf(stderr, "[lcd] open\n"); return 0; }
static void lcd_close(void) { fprintf(stderr, "[lcd] close\n"); }
static int lcd_reclaim(void) { return 0; }
static void lcd_release(void) { }
static void lcd_push(const uint16_t *fb, int x0, int y0, int x1, int y1)
{
    (void)fb;
    fprintf(stderr, "[lcd] push %d,%d..%d,%d\n", x0, y0, x1, y1);
}
#else
static int lcd_open(void)
{
    spi_fd = open_spi();
    if (spi_fd < 0) return -1;
    gpio_h = open_gpio();
    if (gpio_h < 0) { close(spi_fd); spi_fd = -1; return -1; }
    lcd_init(detect_madctl());
    return 0;
}

static void lcd_close(void)
{
    if (gpio_h >= 0) lgGpiochipClose(gpio_h);
    if (spi_fd >= 0) close(spi_fd);
    gpio_h = spi_fd = -1;
}

/* The daemon holds DC and CS only while it pushes a frame, so the app can take
 * them at any time; its claim is how the daemon learns to stop. */
static int lcd_reclaim(void) { return claim_pins(gpio_h); }

static void lcd_release(void)
{
    lgGpioFree(gpio_h, DC_PIN);
    lgGpioFree(gpio_h, CS_PIN);
}

/* Push a rectangle of a native-order RGB565 framebuffer, big-endian on the wire. */
static void lcd_push(const uint16_t *fb, int x0, int y0, int x1, int y1)
{
    static uint16_t wire[LCD_PIXELS];
    size_t n = 0;
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++)
            wire[n++] = __builtin_bswap16(fb[y * LCD_W + x]);
    lcd_set_window((uint16_t)x0, (uint16_t)y0, (uint16_t)x1, (uint16_t)y1);
    send_cmd(CMD_RAMWR);
    send_data((const uint8_t *)wire, n * 2);
}
#endif

/* ── image loading (1.0 compatibility) ────────────────────── */

static int load_image(const char *path, uint16_t *fb)
{
    int fd = open(path, O_RDONLY);
    if (fd < 0) { perror(path); return -1; }

    struct stat st;
    if (fstat(fd, &st) < 0 || st.st_size != LCD_FB_SIZE) {
        fprintf(stderr, "%s: expected %d bytes\n", path, LCD_FB_SIZE);
        close(fd);
        return -1;
    }
    size_t remaining = LCD_FB_SIZE;
    uint8_t *p = (uint8_t *)fb;
    while (remaining > 0) {
        ssize_t r = read(fd, p, remaining);
        if (r <= 0) { perror(path); close(fd); return -1; }
        p += r;
        remaining -= (size_t)r;
    }
    close(fd);
    for (int i = 0; i < LCD_PIXELS; i++)
        fb[i] = __builtin_bswap16(fb[i]);
    return 0;
}

/* ── event log ────────────────────────────────────────────── */

static int64_t now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_BOOTTIME, &ts);
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

static void ensure_run_dir(void)
{
    (void)mkdir(RUN_DIR, 0755);
}

/* Units run as root, jack and pistomp; every one of them must append. */
static int open_events(int flags)
{
    ensure_run_dir();
    int fd = open(EVENTS, flags | O_CLOEXEC, 0666);
    if (fd >= 0 && (flags & O_CREAT))
        (void)fchmod(fd, 0666);
    return fd;
}

static void format_event(char *line, size_t n, int64_t t, const char *verb,
                         const char *stage, const char *text)
{
    snprintf(line, n, "%lld %s %s%s%.60s\n", (long long)t, verb, stage,
             text && text[0] ? " " : "", text ? text : "");
    for (char *c = line; *c && c[1]; c++)
        if (*c == '\n' || *c == '\r') *c = ' ';
}

/* One write() with O_APPEND, so lines from concurrent writers never interleave. */
static int post(const char *line)
{
    int fd = open_events(O_WRONLY | O_APPEND | O_CREAT);
    if (fd < 0) return -1;
    ssize_t r = write(fd, line, strlen(line));
    close(fd);
    return r < 0 ? -1 : 0;
}

static long read_events(struct story *s, long from)
{
    int fd = open_events(O_RDONLY);
    if (fd < 0) return from;
    struct stat st;
    if (fstat(fd, &st) < 0 || st.st_size <= from) { close(fd); return from; }
    long len = (long)st.st_size - from;
    char *buf = malloc((size_t)len);
    long got = buf ? (long)pread(fd, buf, (size_t)len, from) : -1;
    close(fd);
    if (got <= 0) { free(buf); return from; }
    /* Fold complete lines only; a partial tail is read again next tick. */
    long end = got;
    while (end > 0 && buf[end - 1] != '\n') end--;
    story_apply_buf(s, buf, end);
    free(buf);
    return from + end;
}

static int lock_fd = -1;

/* 0 = we hold the panel lock, 1 = the daemon holds it, -1 = no lock file and no
 * way to make one, so no daemon can exist either. */
static int try_lock(int nonblock)
{
    ensure_run_dir();
    if (lock_fd < 0) {
        lock_fd = open(LOCK, O_RDONLY | O_CREAT | O_CLOEXEC, 0644);
        if (lock_fd < 0) lock_fd = open(LOCK, O_RDONLY | O_CLOEXEC);
        if (lock_fd < 0) return -1;
    }
    if (flock(lock_fd, LOCK_EX | (nonblock ? LOCK_NB : 0)) == 0)
        return 0;
    return errno == EWOULDBLOCK ? 1 : -1;
}

/* ── painting ─────────────────────────────────────────────── */

/* Read once per process: the daemon keeps it for the whole boot. */
static const struct release *release_info(void)
{
    static struct release r;
    static int done;
    if (!done) {
        release_read(&r, "");
        done = 1;
    }
    return &r;
}

static void paint_story(const struct story *s)
{
    static uint16_t fb[LCD_PIXELS];
    render_story(fb, s, release_info(), now_ms(), 0);
    if (lcd_open() < 0) return;
    lcd_push(fb, 0, 0, LCD_W - 1, LCD_H - 1);
    lcd_close();
}

/* No daemon: the caller paints the whole story now. A story that cannot be
 * stored (the dir is root-only and missing) still paints from memory. */
static void paint_now(const char *line)
{
    struct story s;
    story_init(&s);
    if (read_events(&s, 0) == 0)
        story_apply(&s, line);
    paint_story(&s);
}

static int deliver(const char *verb, const char *stage, const char *text)
{
    char line[160];
    format_event(line, sizeof(line), now_ms(), verb, stage, text);
    post(line);

    int final = strcmp(verb, "screen") == 0;
    if (try_lock(1) != 1) {
        if (!(final && strcmp(stage, "handoff") == 0))
            paint_now(line);
        return 0;
    }
    if (!final)
        return 0;               /* the daemon paints it */

    /* The daemon paints a final screen, then exits and frees the lock. */
    for (int waited = 0; waited < WAIT_DAEMON_MS; waited += 20) {
        usleep(20000);
        if (try_lock(1) != 1)
            return 0;
    }
    fprintf(stderr, "lcd-splash: daemon did not exit\n");
    if (strcmp(stage, "handoff") != 0)
        paint_now(line);
    return 0;
}

/* ── daemon ───────────────────────────────────────────────── */

static void on_term(int sig) { (void)sig; stop_requested = 1; }

/* Push each run of changed rows as its own rectangle: the activity bar and the
 * boot clock change every tick, and one bounding box would span the panel. */
static void push_changes(const uint16_t *back, uint16_t *front, int force)
{
    int y = 0;
    while (y < LCD_H) {
        if (!force && memcmp(back + y * LCD_W, front + y * LCD_W, LCD_W * 2) == 0) {
            y++;
            continue;
        }
        int y0 = y, x0 = LCD_W, x1 = -1;
        for (; y < LCD_H; y++) {
            const uint16_t *b = back + y * LCD_W, *f = front + y * LCD_W;
            if (!force && memcmp(b, f, LCD_W * 2) == 0) break;
            for (int x = 0; x < LCD_W; x++)
                if (force || b[x] != f[x]) {
                    if (x < x0) x0 = x;
                    if (x > x1) x1 = x;
                }
        }
        lcd_push(back, x0, y0, x1, y - 1);
    }
    memcpy(front, back, LCD_FB_SIZE);
}

static int run_daemon(const char *first)
{
    /* Refuse an unknown stage instead of drawing nothing for 15 minutes: a typo
     * in the unit would otherwise look exactly like a very slow boot. */
    if (first && !*first)
        first = NULL;
    if (first && stage_lookup(first) < 0) {
        fprintf(stderr, "lcd-splash: unknown stage '%s'\n", first);
        return 1;
    }

    /* A one-shot painter may hold the lock for a moment. */
    int got = -1;
    for (int waited = 0; waited < WAIT_DAEMON_MS; waited += 20) {
        got = try_lock(1);
        if (got != 1) break;
        usleep(20000);
    }
    if (got != 0) {
        fprintf(stderr, "lcd-splash: cannot take %s\n", LOCK);
        return 1;
    }
    struct sigaction sa = { .sa_handler = on_term };
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGINT, &sa, NULL);

    struct story s;
    story_init(&s);
    long off = read_events(&s, 0);
    if (s.current < 0 && first) {
        char line[160];
        format_event(line, sizeof(line), now_ms(), "stage", first, NULL);
        post(line);
        off = read_events(&s, off);
        if (s.current < 0) story_apply(&s, line);
    }

    if (lcd_open() < 0) return 1;

    static uint16_t back[LCD_PIXELS], front[LCD_PIXELS];
    int64_t started = now_ms();
    int first_frame = 1;

    while (!stop_requested) {
        off = read_events(&s, off);
        int64_t t = now_ms();
        render_story(back, &s, release_info(), t, 1);
        int rc = first_frame ? 0 : lcd_reclaim();
        if (rc == LG_GPIO_BUSY) {
            fprintf(stderr, "lcd-splash: the panel pins are taken; the app has the panel, leaving\n");
            break;
        }
        if (rc < 0) {
            fprintf(stderr, "lcd-splash: cannot claim the panel pins: %s\n", lguErrorText(rc));
            break;
        }
        push_changes(back, front, first_frame);
        lcd_release();
        first_frame = 0;
        if (s.final != FIN_NONE || t - started > DAEMON_MAX_MS)
            break;
        usleep(TICK_MS * 1000);
    }
    /* Leave the last frame on the panel: no clear, so the next owner adopts it. */
    lcd_close();
    return 0;
}

/* ── 1.0 call sites ───────────────────────────────────────── */

static int legacy(const char *image, const char *msg)
{
    struct legacy_event ev[2];
    int n = legacy_events(image, msg, ev);
    for (int i = 0; i < n; i++)
        deliver(ev[i].verb, ev[i].stage, ev[i].text);
    if (n > 0)
        return 0;

    /* Unknown image: paint it as 1.0 did. */
    static uint16_t fb[LCD_PIXELS];
    if (load_image(image, fb) < 0) return 1;
    if (msg && msg[0]) render_legacy_message(fb, msg);
    if (try_lock(1) == 1) return 0;     /* the daemon owns the panel */
    if (lcd_open() < 0) return 1;
    lcd_push(fb, 0, 0, LCD_W - 1, LCD_H - 1);
    lcd_close();
    return 0;
}

/* ── main ─────────────────────────────────────────────────── */

static void usage(void)
{
    fprintf(stderr,
        "usage: lcd-splash stage|wait|fallback|warn|fail|ok <stage> [text]\n"
        "       lcd-splash exited <stage>\n"
        "       lcd-splash screen shutdown|reboot|poweroff|recovery|fatal [text]\n"
        "       lcd-splash handoff\n"
        "       lcd-splash daemon [first-stage]\n"
        "       lcd-splash <image.rgb565> [message]\n");
}

int main(int argc, char *argv[])
{
    if (argc < 2) { usage(); return 1; }
    const char *cmd = argv[1];
    const char *a2 = argc > 2 ? argv[2] : NULL;
    const char *a3 = argc > 3 ? argv[3] : NULL;

    if (!strcmp(cmd, "daemon"))
        return run_daemon(a2);
    if (!strcmp(cmd, "handoff"))
        return deliver("screen", "handoff", NULL);
    if (!strcmp(cmd, "screen") && a2)
        return deliver("screen", a2, a3);

    if (!strcmp(cmd, "exited") && a2) {
        /* systemd sets these for ExecStopPost=; a clean stop is not news. */
        const char *res = getenv("SERVICE_RESULT");
        if (!res || !strcmp(res, "success")) return 0;
        const char *code = getenv("EXIT_CODE"), *status = getenv("EXIT_STATUS");
        char detail[64];
        if (code && status && !strcmp(code, "exited"))
            snprintf(detail, sizeof(detail), "exit status %s", status);
        else if (code && status)
            snprintf(detail, sizeof(detail), "%s %s", code, status);
        else
            snprintf(detail, sizeof(detail), "%s", res);
        return deliver("fail", a2, detail);
    }

    static const char *const verbs[] = { "stage", "wait", "fallback", "warn", "fail", "ok" };
    for (size_t i = 0; i < sizeof(verbs) / sizeof(verbs[0]); i++)
        if (!strcmp(cmd, verbs[i])) {
            if (!a2 || stage_lookup(a2) < 0) { usage(); return 1; }
            return deliver(cmd, a2, a3);
        }

    if (strchr(cmd, '/') || strstr(cmd, ".rgb565"))
        return legacy(cmd, a2);

    usage();
    return 1;
}
