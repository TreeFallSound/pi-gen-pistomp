# Boot splash

`lcd-splash` draws the LCD from power-on until pi-stomp takes over. It answers what a player asks during a boot: is it alive, how far is it, and what is broken?

| Slow USB interface | Failure | First boot |
| --- | --- | --- |
| ![](boot-splash-previews/boot-03-wait-usb.png) | ![](boot-splash-previews/boot-07-engine-failed.png) | ![](boot-splash-previews/firstboot-03-setup.png) |

Every screen is in `boot-splash-previews/`. `src/preview.c` renders them; its header has the usage, and `build.sh` shows how to generate the font and icon headers it needs.

## How it works

Units do not draw. Each appends one event to `/run/lcd-splash/events`, and the screen is a function of that log and the clock. `pistomp-lcd-splash.service` repaints what changed, ten times a second. With no daemon running, each command paints one frame itself.

The daemon exits when pi-stomp or recovery takes the LCD. The jack, mod-ui and pi-stomp drop-ins start it again after they post their stage, so a restart of the audio stack animates like a boot. mod-host's does not: its start commands run at FIFO 65, and mod-ui follows at once. It does not start while recovery is running.

```
lcd-splash stage|wait|fallback|warn|fail|ok <stage> [text]
lcd-splash exited <stage>                                  # from ExecStopPost
lcd-splash screen shutdown|reboot|poweroff|recovery|fatal [text]
lcd-splash handoff                                         # another program needs the LCD
```

Boot stages are `card`, `engine`, `plugins`, `webui` and `app`; first boot has `fs`, `setup`, `wifi` and `finish`. The log is also the quickest record of a boot: `cat /run/lcd-splash/events`.

| File in `debpkgs/lcd-splash/` | Role |
| --- | --- |
| `src/story.c` | Events → state: stages, labels, limits |
| `src/render.c` | State → pixels |
| `src/lcd-splash.c` | Commands, the daemon, SPI and GPIO |
| `src/release.c` | The version and channel in the top-left corner |
| `src/preview.c` | Renders an events file to an image on your computer |
| `dropins/` | The calls for jack, mod-host, mod-ui, pi-stomp, the bind check and recovery |

The calls ship as drop-ins here, so that those packages need not depend on `lcd-splash`. pi-stomp makes its own `stage app` call.

## What the screen says

- **Name the subsystem, not the unit.** Unit names, exit codes and `journalctl` hints appear only on a failure.
- **Colour is state:** the stage's own colour is active, white with a tick is done, amber is slow or a warning, red is failed.
- **Slow is not broken.** The running stage shows its seconds after 3 s, and turns amber past its limit.
- **"Attempt N" means it failed.** Only a start that follows a failure counts. A clean restart, or leaving recovery, does not.
- **No percentage.** Stage times vary from 1 s to 30 s, so a progress bar would lie.
- **The clock stops on a final screen**, so a photo shows how long the boot took.
- **The corner shows the pi-stomp version:** grey on stable, violet on testing, pink on unstable.

`jack-prep` does not post `wait` or `fallback` yet, so today a missing USB interface looks like a slow `card` stage.

## Sharing the LCD

Only one process can hold GPIO 6 and 8.

- The daemon claims them only while it pushes a frame. When a claim fails, another program has the LCD and the daemon exits. pi-stomp therefore needs no handoff.
- `lcd-splash screen` and `lcd-splash handoff` wait for the daemon to exit, so the caller can claim the LCD next. Recovery starts with `screen recovery`.
- The last frame stays on the panel. `/run/lcd.init` tells the next program not to reset it, so there is no flash.
- The log is not in `/run/pistomp`, because systemd deletes that directory when JACK stops.
