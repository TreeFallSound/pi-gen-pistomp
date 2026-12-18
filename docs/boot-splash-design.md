# Boot splash: the boot story on the LCD

Status: implemented in `debpkgs/lcd-splash/`, with the unit changes in section 6
made. Previews of every screen are in `docs/boot-splash-previews/`.

Evidence labels used below: **[code]** read in code, **[host]** tested on the Mac,
**[pedal]** tested on the pi-Stomp (Pi 5) without the LCD, **[inferred]** not tested.

## 1. Problem

lcd-splash 1.0 paints one picture per call: a designer PNG plus one line of text. Each
unit's `ExecStartPre=` calls it once **[code]**. Two faults follow:

- The longest early stage (the PCM check of the audio card, 3.4 s to 34 s on the Pi 5)
  shows `splash-start`: a white **CPU** icon and "Starting...". Nothing on the screen
  moves, so the pedal looks hung. The stage is really the audio card.
- The screen cannot show time, a wait, a retry or a failure. A player cannot tell which
  subsystem is slow or broken.

## 2. User stories

1. **Player, normal boot.** "I see the pedal is alive and how far it is." The active
   stage moves (activity bar). Finished stages stay lit with a tick.
2. **Player, slow boot.** "I see which part is slow, and that slow is not broken." After
   3 s the active stage shows its elapsed seconds. Above a per-stage limit the time turns
   amber; the colour is the whole signal, and a slow stage says nothing that a normal
   one does not. Finished stages keep their time under the icon, so after boot the strip
   reads as a timeline ("audio card 31 s").
3. **Player with a USB interface.** "I see the pedal waits for my interface, and what it
   did when the interface was missing." "Waiting for Steinberg UR22C", then
   "Steinberg UR22C not found" and a persistent amber large icon: a speaker with a
   slash, in a rounded frame, standing where a desktop puts a large icon. It stays for
   the rest of the boot, including after the card stage is gone from the label.
4. **Player, failure.** "I see which part broke, in words." "Audio engine stopped",
   then "Restarting audio engine / Attempt 2". The subsystem name comes first.
5. **Advanced user.** "I see the unit and the log to read." Second line: unit name,
   elapsed time, exit status, `journalctl -u <unit>`. The full boot story is plain text
   in `/run/lcd-splash/events` with boot-time milliseconds.
6. **Support helper.** "A photo of the screen tells me the stage, the time and the
   error." The top-right corner has the boot clock, which stops when the boot ends.
7. **Maintainer.** "I can change an icon or a label without a designer." The stage
   icons are cut from the 1.0 images; the rest are vector code. Every screen renders
   to PNG on the Mac.

## 3. Prior art (from memory, not verified for this doc)

- **systemd console** "A start job is running for X (12s / 1min 30s)" with a moving
  `[ *** ]`: it says nothing until a job is slow, then names it with its elapsed time
  and limit. This is the model for the elapsed time and the scanner bar.
- **Plymouth**: a theme shows a spinner or a progress bar; the progress is estimated
  from the previous boot. Escape shows the text log. Lesson: one picture for everyone,
  details one step away.
- **Routers and modems**: a row of LEDs, one per subsystem (power, DSL, internet, WiFi).
  Blinking = busy, solid = up, amber or red = fault. The icon strip is this row.
- **Game consoles**: the boot screen hides stages, but on a fault they show a code and
  a short sentence (for example the PS4 safe mode, the Xbox error screens). Lesson: name
  the fault in words, then the code.
- **Audio gear**: modelers such as Line 6 Helix, Neural DSP Quad Cortex and Kemper show
  a logo and a progress bar or a short status text; Fractal units show short status
  lines. Lesson: players accept a short wait when the screen shows progress.

Why no determinate progress bar: stage times vary from 1 s to 30 s (the PCM-check bug)
and up to 8 s more for a USB wait. A bar driven by guesses lies; Plymouth needs the last
boot's times to look honest. The strip is the coarse progress; the scanner bar proves
life. See open question Q4.

## 4. Screen design

Layout (320x240, y in pixels). The screen is two groups, each separated by a gap
wider than the gaps inside it: the strip and the words. The clock and the release
sit apart, in the two top corners.

| Group | Element | y |
|---|---|---|
| strip | logo (cut from `splash-start.png`), 4 px below 1.0 to clear the release corner | 31-72 |
| | stage icons (40 px); first boot 107-146 | 104-143 |
| | activity bar under the active icon | 148-150 |
| | the running stage's seconds, 12x6 | 154-165 |
| words | label, Terminus Bold 22x11, one or two lines | centred in 166-239, raised 2 px |
| | advanced line, Terminus 16x8 (faults only) | 6 px under the label |
| | hint, Terminus 16x8 | 4 px under the advanced line |
| corner | boot clock, Terminus 12x6, 6 px from the top and right edges | 6-17 |
| | same clock on the final screens, stopped | 6-17 |
| corner | pi-stomp version, Terminus 12x6, 6 px from the top and left edges; clock grey, or the channel colour | 6-17 |

The logo and the strip sit where the 1.0 artwork drew them: same icon size, same
row, the same gaps between icons. A boot with nothing to report then looks like the
1.0 splash, not a crowded top half over an empty bottom. The words are one block,
centred in the space under the strip, so the margin above them equals the margin
below; when a fault adds lines the label moves up to make room.

**Services are named only when something breaks.** A unit name is not something a
player can act on, and it costs a row of text on every frame, so it appears with an
exit status and a `journalctl -u <unit>` hint only when a unit stopped. Likewise a
stage shows its seconds only while it is still running. A stage that ran past its limit keeps an
amber "!" after it finishes, so "that took too long" survives without a number
printed under every completed icon.

A wrapped label breaks on the space that makes the two lines closest in length; it is
never left with one word on the second line, and anything past the second line ends in
an ellipsis rather than being dropped.

**The release corner says what the pedal runs** (issue #75). The top-left corner
mirrors the clock: the installed `pi-stomp` version, in the clock's grey on a stable
device. On a device that follows a pre-release apt channel the same line takes the
channel's colour: violet for testing, pink for unstable. Amber is not used: it already
means slow or warning. A channel name was tried on a second line and dropped: the
colour, with a `~pre` version or a date, already says it. A snapshot version
(`3.4.2-0~pre1+snap202612141532`) is shown as its build date, `2026-12-14`; the full
string does not fit and the date is what tells one snapshot from the next. The corner is on every screen, so a photograph of a
failed boot says what it ran. `src/release.c` reads it once per process, with no
`dpkg-query` fork in early boot: the channel is the presence of
`/etc/apt/sources.list.d/pistomp-unstable.list` (checked first) or
`pistomp-testing.list`, which is how a device opts in and out; the version is the
`Version:` of the installed `pi-stomp` stanza in `/var/lib/dpkg/status`. With neither
there, the corner is empty.

**The boot clock stops when the story ends.** The clock counts from power-on, in
`29s`, `4m12s`, `1h22m`, `2d5h22m` form, and on a final screen it is frozen at the moment that screen was posted: `screen shutdown`
during a shutdown, `screen fatal` on a failed boot. A photograph of the panel then
still says how long the boot took — the number a support call actually wants, and
one that is gone the moment the clock keeps ticking. Only a new `stage` event restarts
it, because that is a new attempt at the boot.

The fatal screen centres one block in 73-239, raised 8 px: an icon, the label, the message, then "Reflash the SD card" and `Log: journalctl -b`. A
long message drops the reflash advice first and the log line second, so nothing is
clipped at the panel edge.

| State | Icon | Under the icon | Badge |
|---|---|---|---|
| pending | dim grey (designer's 49,49,49) | - | - |
| active | stage accent colour | elapsed after 3 s; amber above limit | - |
| done | white | duration | green tick |
| done with warning | amber | duration | amber "!" |
| failed | red | time to failure | red "!", solid red bar |

The accent colours keep the designer's icon colours (blue engine, orange pedal, cyan
web UI, magenta pedalboard); the audio card is green. The active stage also has a
scanner bar under its icon, like the systemd `[ *** ]`.

### Normal boot stages

| # | Stage key | Trigger (proposed) | Icon | Label | Advanced line | Typical (Pi 5) | Slow at | Failure wording |
|---|---|---|---|---|---|---|---|---|
| 1 | `card` | daemon start; `pistomp-pcm-check` ExecStartPre | audio card (HAT with jacks) | Initializing audio card | `pistomp-pcm-check  12s` | ~1 s (30 s with today's bug) | 10 s | Audio card stopped |
| 1a | `card` wait | jack prep, interface absent | same | Waiting for <name> | `jack.service  2.7s` / "Plug it in, or wait for fallback" | 0-8 s | - | - |
| 1b | `card` fallback | jack prep, wait timed out | amber + "!" | <name> not found | `jack.service`; the card icon stays amber with its "!" on every later screen | - | - | (warning, not failure) |
| 2 | `engine` | `jack.service` ExecStartPre | waveform | Starting audio engine | `jack.service  4s` | ~3 s | 10 s | Audio engine stopped / `jack.service: exit status 1` / `Log: journalctl -u jack` |
| 3 | `plugins` | `mod-host.service` ExecStartPre, after wait-for-jack | stomp pedal | Starting plugin host | `mod-host.service` | <1 s | 10 s | Plugin host stopped |
| 4 | `webui` | `mod-ui.service` ExecStartPre | browser window | Starting web interface | `mod-ui.service` | <1 s | 20 s | Web interface stopped |
| 5 | `app` | `mod-ala-pi-stomp.service` ExecStartPre; ends when pi-stomp claims the pins | pedalboard | Loading pedalboard | `mod-ala-pi-stomp.service` | until pi-stomp paints | 30 s | pi-Stomp app stopped |

A stage that starts again is a restart: the label becomes "Restarting <subsystem>" and
the hint "Attempt N". Starting an earlier stage resets the later ones to pending (the
whole chain restarted, for example after Recovery's "Resume").

### First-boot stages

`fs` (database icon) Expanding filesystem, `setup` (gear) Applying settings, `wifi`
Configuring WiFi, `finish` (reboot arrow) Finishing setup. firstboot.sh messages become
the label; a message with "FAILED" is an amber warning.

### Final screens

Reboot, shutdown and power off are laid out like the strip screens: one icon centred
on the strip row, the label where the words go. "Rebooting" shows the 1.0 reboot arrow;
"Shutting down" a power icon drawn to the arrow's height, so the two screens have the
same extents; "Safe to power off" the 72 px green check. The reboot that ends first boot
shows the first-boot strip, finished, in place of the lone arrow, as 1.0 did.

Fatal: logo, 72 px red warning, "Boot stopped", the message from
`/run/pistomp-fatal.msg`, "Reflash the SD card" and "Log: journalctl -b".

### Previews [host]

All in `docs/boot-splash-previews/`, rendered by `src/preview.c` from the same
`story.c`/`render.c` as the device, through an RGB565 framebuffer:

`boot-01-card`, `boot-02-card-slow`, `boot-03-wait-usb`, `boot-04-fallback`,
`boot-05-engine`, `boot-06-engine-after-fallback`, `boot-07-engine-failed`,
`boot-08-engine-restart`, `boot-09-plugins`, `boot-10-webui`, `boot-11-webui-slow`,
`boot-12-app-handoff`, `boot-13-webui-failed`, `firstboot-01-fs`,
`firstboot-02-imager-failed`, `firstboot-03-setup`, `firstboot-04-wifi`,
`firstboot-05-finish`, `firstboot-06-reboot`, `screen-shutdown`, `screen-reboot`, `screen-poweroff`,
`screen-fatal`, `corner-testing`, `corner-unstable`. All but the last two show a stable
device's corner (`3.4.1-0`). `preview.c` takes an optional fourth argument, a root
directory holding `var/lib/dpkg/status` and `etc/apt/sources.list.d/`, for the corner.

## 5. How the tool is driven

### Options

| | A: one-shot CLI (1.0) | B: event log + optional daemon (chosen) | C: daemon + socket |
|---|---|---|---|
| Liveness, elapsed time | no: a frame per call | yes | yes |
| Works with no daemon | yes | yes: every call paints | no: needs a fallback path anyway |
| Writers as root, jack, pistomp | yes | yes: one `O_APPEND` file, mode 0666 | needs socket permissions |
| Debuggable | no record | `cat /run/lcd-splash/events` is the boot log | needs a client |
| Survives a daemon crash | n/a | yes: state is the file; a restart refolds it | state lost |
| Testable on host | images only | story + time in, PNG out | same as B, more code |

**Choice: B.** The screen is a pure function of the event log and the clock. Units
append one line with one `write()` (`O_APPEND` keeps lines whole). The daemon reads new
bytes every 100 ms and repaints only changed row bands. If no daemon holds
`/run/lcd-splash/daemon.lock`, the caller folds the log and paints one full frame
itself, under that lock, so two one-shot painters never interleave on the SPI bus
(1.0 had that race).

The directory is `/run/lcd-splash`, not `/run/pistomp`: `jack.service` owns
`/run/pistomp` as `RuntimeDirectory=` and systemd removes it when jack stops.

### CLI [code, pedal for the flows in section 9]

```
lcd-splash stage|wait|fallback|warn|fail|ok <stage> [text]
lcd-splash exited <stage>          # ExecStopPost: reads SERVICE_RESULT, EXIT_CODE, EXIT_STATUS
lcd-splash screen shutdown|reboot|poweroff|fatal [text]
lcd-splash handoff                 # waits up to 3 s for the daemon to exit
lcd-splash daemon [first-stage]
lcd-splash <image.rgb565> [message]   # 1.0 form, mapped to events
```

Event line: `<ms since boot (CLOCK_BOOTTIME)> <verb> <stage> [text]`.

### Backward compatibility [code, host for the mapping]

Every 1.0 call site keeps working with no unit change. The image name maps to an event:
`splash-start` -> `stage card`, `splash-jack` -> `stage engine`, `splash-mod-host` ->
`stage plugins`, `splash-mod-ui` -> `stage webui`, `splash-pedalboard` -> `stage app` +
`handoff`, `splash-shutdown` + "Shutting down"/"Rebooting"/other -> shutdown/reboot/fatal
screen, `splash-poweroff` -> poweroff, first-boot images -> first-boot stages with their
message. An unknown image is painted as 1.0 did. So the new package alone fixes fault
(a): the first frame says "Initializing audio card" with the card icon. It does not
animate until the daemon is enabled. A frame painted with no daemon (a restart after
the boot) draws the activity bar centred, not frozen mid-sweep.

## 6. Unit changes

All of these are made. They ship together: the daemon must not run before the
`handoff` in change 2 exists (see section 7).

The lcd-splash package ships the daemon unit, the `99-spidev.rules` tag that gives
it `dev-spidev0.0.device`, and the calls for changes 2 and 4 to 7 as drop-ins
(`/usr/lib/systemd/system/<unit>.d/50-lcd-splash.conf`). A unit's own package then
does not depend on lcd-splash, and the drop-in arrives with the binary that has its
verbs. A drop-in's `ExecStartPre=` runs after the unit's own, so `jack-prep` and
`wait-for-jack.sh` stay ahead of the stage line. pi-stomp keeps its own `stage app`
line and depends on `lcd-splash (>= 1.0-23~pre5)`.

1. `pistomp-lcd-splash.service` (lcd-splash package, enabled by its postinst):
   ```
   [Unit]
   DefaultDependencies=no
   After=dev-spidev0.0.device boot-firmware.mount
   Requires=dev-spidev0.0.device
   Before=sysinit.target
   Conflicts=shutdown.target
   Before=shutdown.target
   [Service]
   Type=exec
   Nice=5
   ExecStart=/bin/sh -c 'if [ -e /boot/firmware/firstboot.sh ]; then first=fs; else first=card; fi; exec /usr/bin/lcd-splash daemon "$first"'
   Restart=no
   ```
   Do **not** add `Conflicts=` against pi-stomp or recovery here: those units are in
   the same boot transaction, and a conflict in one transaction can drop a job.
2. `pistomp-recovery.service` (pistomp-recovery package):
   `ExecStartPre=-+/usr/bin/lcd-splash handoff`.
3. `mod-ala-pi-stomp.service`: `ExecStartPre=-/usr/bin/lcd-splash stage app`, and no
   handoff: the splash animates while pi-stomp loads, and stops when pi-stomp claims
   the panel's pins (section 7).
4. `jack.service`: run the backend prep (USB wait) **before** the stage line, so the
   wait belongs to the card stage. `jack-prep` is added by `feat/usb-audio-fallback`,
   which installs it from this same `debian/rules` step; that branch inserts
   `ExecStartPre=+/usr/lib/pistomp/jack-prep` **above** the line below, with no `-`.
   This branch does not ship the script, so it must not exec it; then
   `ExecStartPre=-+/usr/bin/lcd-splash stage engine` and
   `ExecStopPost=-+/usr/bin/lcd-splash exited engine`. **Still to do on
   `feat/usb-audio-fallback`:** `jack-prep` should call
   `lcd-splash wait card "$CARD_NAME"` when the card is absent at the first look, and
   `lcd-splash fallback card "$CARD_NAME"` when it falls back. Nothing posts those
   two events today, so the card stage simply runs long.
5. `mod-host.service`: put `wait-for-jack.sh` **before** the splash line, so the JACK
   start time shows on the engine stage, not on the plugin host:
   `ExecStartPre=/usr/local/bin/wait-for-jack.sh`, then
   `ExecStartPre=-/usr/bin/lcd-splash stage plugins`, and
   `ExecStopPost=-+/usr/bin/lcd-splash exited plugins`. On its timeout,
   `wait-for-jack.sh` should call `lcd-splash fail engine "not ready after 30s"`.
6. `mod-ui.service`: `stage webui`, `ExecStopPost=-+/usr/bin/lcd-splash exited webui`.
7. `pistomp-pcm-check.service`: `ExecStartPre=-/usr/bin/lcd-splash stage card`
   (optional: the daemon starts on `card`).
8. `pistomp-fatal.service`: `lcd-splash screen fatal "$msg"`. `lcd-shutdown`,
   `lcd-reboot`, `lcd-safe-poweroff.sh`: `lcd-splash screen shutdown|reboot|poweroff`.
9. `firstboot.sh`: `lcd-splash stage fs|setup|wifi|finish [text]`,
   `lcd-splash warn <stage> "Imager setup FAILED"`.

## 7. Handoff to pi-stomp and recovery

Facts **[code]**: pi-stomp (`uilib/lcd_ili9341.py`) and recovery
(`hardware/lcd.py`) adopt the panel when `/run/lcd.init` exists: no reset on v3, so
the last splash frame stays until their first paint, on v2 as on v3. Both claim GPIO 6 and 8 through Blinka; a second claimer gets "busy". Recovery
releases its pins before it starts the stack so `ExecStartPre=` lcd-splash can claim them.

Rules for 2.0:

- The daemon holds the lock for its life, but DC and CS only while it pushes a frame.
  Each tick it claims both; when a claim fails, another process holds the panel and
  the daemon leaves. It also leaves at a `handoff` or `screen` event, on SIGTERM, or
  after 15 minutes. It never clears the panel when it leaves, so the next owner adopts
  the last frame with no flash.
- pi-stomp posts no handoff. Its pin claim can land while the daemon is mid-frame, so
  pi-stomp retries a claim that fails with "GPIO busy" for a short while.
- `lcd-splash handoff` appends the event and waits until the lock is free (up to 3 s,
  measured exit in about 0.1 s **[pedal, NO_LCD build]**). Only then does the unit's
  main process start and claim the panel.
- Recovery is started by `OnFailure=` at any stage. It therefore needs its own
  `ExecStartPre=... handoff` (change 2). **Without it, a running daemon and recovery
  would paint at the same time and recovery could fail to claim GPIO.** This is why
  the daemon unit change must ship with change 2.
- `/run/lcd.init` keeps its 1.0 meaning; lcd-splash creates it on the first panel wake.
- After handoff, a restart of the chain (jack restart, Recovery "Resume") paints one-shot
  frames as 1.0 did; a new `stage` event clears the handoff so the story continues.

## 8. CPU and memory budget

- Full-frame render: **0.08 ms** on the Pi 5 **[pedal, 1000-frame bench in /tmp]**.
  Pi 3A+ is slower; at 10 frames/s it stays well under 1 % of a core **[inferred]**.
- Per tick the daemon pushes only changed row bands: usually the active icon
  (~34x36 px, 2.4 KB) and the bar row; the clock rows once a second. At 80 MHz SPI
  this is well under 1 ms of bus time per tick **[inferred from sizes]**.
- Memory: binary 141 KB unstripped **[pedal]**; four static 150 KB buffers (back,
  front, wire, 1.0 image) of which the daemon touches three, so RSS is under ~1 MB
  **[inferred]**. No heap growth: the event log is read incrementally.
- `Nice=5` so JACK start-up wins any contention. Not `SCHED_IDLE`: under a busy boot
  the bar would freeze and look like a hang.

## 9. What was built and tested

- `src/story.c/.h`: event fold (stages, restarts, waits, fallback, failures, final
  screens), 1.0 image mapping. **[host]**
- `src/render.c/.h`: layout and drawing; fonts from Terminus PSF (PSF1 support added
  to `gen-font-h.py` for the 8x16 and 6x12 sizes). **[host]**
- `src/gen-icons.py`: the logo, the stage icons and the chevron are cut from the 1.0
  images in `images/` as alpha masks, each at the place it had there; the card icon
  replaces the CPU chip. The card, final-screen and badge icons are vector code,
  rasterised with 4x4 supersampling; stdlib only. **[host]**
- `src/lcd-splash.c`: CLI, event log, lock, daemon, 1.0 compatibility. The ILI9341
  init and SPI code are unchanged from 1.0. Compiles with `-Wall -Wextra` and no
  warnings on the pedal (gcc, Debian trixie, arm64) **[pedal]**. A `-DNO_LCD
  -DRUN_DIR=...` test build ran these flows in `/tmp` on the pedal: one-shot paints,
  daemon start, wait, fallback, `exited` with failure and with success (ignored),
  restart, legacy `splash-pedalboard` handoff, SIGTERM, final screen after the daemon
  left **[pedal, no panel]**.
- `src/release.c/.h`: the version and apt channel for the top-left corner, read from
  `/var/lib/dpkg/status` and `/etc/apt/sources.list.d/`; a root prefix lets the
  preview and tests use a fixture tree. **[host]**
- `src/preview.c`: renders an events file to a PPM on the host.
- `build.sh`: generates the three font headers and `icons.h`, links `story.c`,
  `render.c`, `release.c`, `-lm`. The .deb build itself was **not** run.

Not tested: painting on the real panel (2.0 code path), v2 (Pi 3/4) orientation and
timing, the daemon under systemd, the proposed unit changes, the Pi 3A+ budget, the CI
build container (it must have the three Terminus files in console-setup-linux; they are
in the same package as the 1.0 font **[inferred]**).

## 10. Open questions for the owner

- **Q1. Daemon or one-shot only?** The one-shot tier fixes fault (a) with no unit
  change. The daemon adds the moving bar and live elapsed time but needs changes 1 and
  2 shipped together.
- **Q2. Colour meaning.** Proposed: accent = active, white + tick = done, amber = slow
  or warning, red = failure. Alternative: one accent colour for "active" on every stage,
  or keep the designer's multi-colour sprites (then icons stay raster, not vector).
- **Q3. Advanced line always on, or only when slow or failed?** Proposed: always on,
  dim grey. Option: a `pistomp.conf` switch for a verbose mode with the last events.
- **Q4. Progress.** Proposed: strip + scanner, no percentage, no counter — the strip
  *is* the progress. Option: a bar estimated from the previous boot's events
  (Plymouth style, needs a saved file). A `step N/5` counter was tried in the footer
  and removed: it said the same thing as the strip, in the smallest type on the panel.
- **Q5. MIDI and network.** They are not on the critical path today, so they are not
  stages. Options: small status badges in the footer (MIDI devices found, IP address or
  hotspot), or a stage only when a unit orders before pi-stomp.
- **Q6. Slow limits per stage** (10, 10, 10, 20, 30 s now). Separate values for the
  Pi 3A+?
- **Q7. After handoff.** Should pi-stomp continue the same strip while mod-ui loads the
  pedalboard (it holds the LCD then), or is its own first screen enough?
- **Q8. Restart wording and limits.** Show "Attempt 2 of 3" with the unit's
  `StartLimitBurst`? The splash does not know the limit today.
- **Q9. Who writes the USB wait events**: the jack prep script (proposed) or jackdrc?
  The prototype on the pedal does the wait in a root `ExecStartPre=`.
- **Q10. Event file mode 0666.** Any local user can write a fake stage to the LCD.
  Option: group `pistomp-splash` with jack and pistomp in it, or `+` (root) on every
  splash line.
- **Q11. Ship the 1.0 `.rgb565` images still?** Only unknown call sites use them now
  (about 1.6 MB). Proposed: keep for one release.
