# Audio

At boot: `pistomp-driver-guard` → `pistomp-pcm-check` → `pistomp-audio-irq` → `jack` → `mod-host` → `mod-ui` → `mod-ala-pi-stomp`. If JACK fails, `pistomp-recovery` takes over the LCD.

| Package | Owns |
| --- | --- |
| `jack2-pistomp` | `jackd`, `jack.service`, `jack-prep`, `jackdrc`, `wait-for-jack.sh` |
| `pistomp-drivers` | Patched codec driver, and the fallback to the kernel's own |
| `pistomp-audio` | Mixer state per card, IRQ priority, the bind check, `pistomp-audio-select`; also the clock (`boot.md`) |

JACK itself builds from our fork, `TreeFallSound/jack2`, pinned by commit in `config.sh`. Fixes go in the fork; `debian/patches` is for packaging only.

Tests: `debpkgs/jack2-pistomp/tests`, `debpkgs/pistomp-audio/tests` and `debpkgs/pistomp-drivers/tests`.

## JACK settings

`firstboot.sh` copies the user's settings from `pistomp.conf` to `/etc/default/jack`. After that the file belongs to the user, and no package touches it.

**Defaults live in `jackdrc`, not in `firstboot.sh`.** A key the user left unset is written empty, and `jackdrc` fills it in at every boot. A better default can then ship over OTA, and a card moved to another Pi model gets the right one. On a Pi 5 the default period is 128 and the port limit 512; elsewhere both are 256.

`JACK_EXTRA_ARGS` and `JACK_DRIVER_ARGS` add options to the server half and the driver half of the `jackd` command. To change the unit itself, use a drop-in in `/etc/systemd/system/jack.service.d/`.

**The port limit costs memory.** JACK locks about 34 KB of RAM per possible port, whatever the period. Upstream's limit of 2048 cost 102 MB in all, 22% of a Pi 3A+. A fixed part comes from `--clients` and `--ports-per-application` in `debpkgs/jack2-pistomp/debian/rules`; 64 and 512 bring it from 36 MB to 8 MB.

`jackd` accepts clients some time after `jack.service` counts as started. A service that needs it runs `wait-for-jack.sh` first.

## Choosing the device

`JACK_DEVICE=hw:0` is the HAT. `hw:CARD=<id>` is a USB interface, by its ALSA id. An index such as `hw:1` is passed through with no fallback, because a USB card becomes `hw:0` when the HAT is gone.

`jack-prep` runs before `jackd` and picks what it opens:

- **The card is there:** use it.
- **A named USB card is missing:** run on a loopback card with the port counts the card had last time, or 2x2. The player gets no sound, but the UI starts and boards stay editable.
- **The HAT is missing:** run on a 2x2 loopback, but only if pi-stomp ships `capabilities/hat-fallback`, which means it can tell the player. Otherwise let JACK fail into recovery, because unexplained silence is worse.

The fallback is `snd-aloop`, not JACK's dummy driver, because only the ALSA driver provides the `system:midi_*` ports. Without them mod-ui drops MIDI connections from a board saved in that state.

`/run/pistomp/jack-backend` tells pi-stomp what is running. The first start after power-on waits up to 8 s for the card.

**Nothing restarts JACK on its own**, because a restart reloads the board and loses unsaved edits. When the player asks for one, use `systemctl kill -s KILL jack` and then `systemctl --no-block restart jack`: a plain restart blocks on a dead driver. `SuccessExitStatus=SIGKILL` in the unit keeps the kill from starting recovery.

`pistomp-audio-select` makes the changes a player picks in pi-stomp: device, rate, period or HAT. It refuses a USB card that is not connected, and any USB card on a Pi 3, where USB audio shares its bus with Ethernet.

## Supported HATs

| Overlay in `config.txt` | ALSA card id | Mixer state |
| --- | --- | --- |
| `iqaudio-codec` (default) | `IQaudIOCODEC` | `iqaudiocodec.state` |
| `hifiberry-dacplusadc` | `sndrpihifiberry` | `hifiberry.state` |
| `audioinjector-wm8731-audio` | `audioinjectorpi` | `audioinjector.state` |

The enabled `dtoverlay=` line is the only source of truth for which HAT is fitted. If it is wrong, the real card never appears, so there is nothing to detect.

**Mixer state must be right before JACK starts.** The IQaudio codec powers up with its playback path off, and JACK then times out. `seed.sh <overlay>` writes the known-good state; first boot, a HAT change and Factory Reset call it. A normal boot restores the user's own state.

**A new default level does not reach existing pedals**, because each keeps its own mixer state. `pistomp-codec-levels` runs once, before JACK, and moves the IQaudio codec off two levels we used to ship: the DAC at +1.5 dB, which clipped, and input gain changes that clicked. It leaves any other value alone. For another change like it, add a step with a new marker.

**The IQaudio EQ is at unity with every band at +9 dB, not 0.** Measured on a v3, all bands at 0 dB cut the whole signal by 12 dB. At +9 dB it is within 1 dB from 100 Hz to 3 kHz, and 3 dB down at 15 kHz.

The list of overlays is repeated in `seed.sh`, `pistomp-audio-select.py`, `firstboot.sh`, recovery's `constants.py` and pi-stomp's `change-audio-card.sh`. Change them together.

## Patched drivers

OTA never updates a pedal's kernel, so `pistomp-drivers` ships replacement modules in `/usr/lib/modules/<release>/updates/pistomp`. `updates/` takes priority over the kernel's own copy, which stays in place.

`snd-soc-da7213` is the only one so far. The IQaudio codec's output amp runs from half its supply until the signal is loud, and the chip's default switches it over only after it has clipped. Between about -5.5 and -1.5 dBFS at 0 dB output volume that adds up to 15% distortion. The patch sets the threshold and hold time the datasheet recommends.

A second patch keeps the codec's automatic resync on. The driver had the wrong reset value for `PC_COUNT` and switched it off by accident, so a codec that started out of step stayed that way: every In1 sample arrived with the previous sample's sign, heard as harsh distortion with a red In1 LED. `amixer` and the driver's register dump both look normal during that fault. Record the input and check the sign bit instead, with a signal playing.

- **Add a line to `debpkgs/pistomp-drivers/kernels` when the kernel changes, and keep the old ones.** The package builds for every kernel listed there. Removing one takes the fix away from the pedals that still run it.
- **A driver that fails to load must not leave the pedal silent.** `pistomp-driver-guard` loads ours before anything needs the card. If that fails it loads the kernel's copy and disables ours until the package is next installed. If power is lost halfway, the next boot finishes the job.
- **The codec keeps its registers through a warm reboot.** To compare drivers, power the pedal off.
- Ship a package built for a new kernel before the kernel itself, or build the patch into that kernel.
- The kernel `.deb` ships its own `modules.dep`, so a dpkg trigger runs `depmod` again whenever a kernel is installed. Images install the kernel after this package.

## Interrupt priority

`pistomp-audio-irq` raises the audio DMA interrupt threads to priority 90, above `jackd`. On a Pi 5 it hands over to `rtirq`, which finds the thread by name. On older Pis every DMA channel has the same name, `DMA IRQ`, so the script works out the audio lines from sysfs and the device tree. Use `--dry-run` to see what it finds. USB interfaces are not raised; `rtirq.conf` says why.

`postinst` writes `/etc/default/rtirq` because `rtirq-init` owns that path. It also masks `rtirq.service`, which systemd would otherwise generate outside our ordering.

`pistomp-pcm-check` must run first: its repair recreates the interrupt threads at their old priority. It works around a kernel race that leaves a card listed but impossible to open; see `silent-card-bcm2835-i2s-bind-race.md`.
