## Purpose

Builds the bootable OS image for pi-Stomp hardware.
Based on [pi-gen](https://github.com/RPI-Distro/pi-gen) (Debian/Raspberry Pi OS image builder).

## Ecosystem Context

Produces `pistompOS-<date>.img.xz` flashed to SD cards.
Integrates components:
1. **Base OS**: Raspberry Pi OS Lite (Debian Trixie / Python 3.13).
2. **Kernel**: Realtime (RT) kernel (64-bit ARM), installed from `.deb` at build time.
3. **Audio Engine**: JACK2 (with PI-controller reset fix), MOD-Host, MOD-UI (Stage 2).
4. **Application**: `pi-stomp` Python codebase, LV2 plugins, user data (Stage 3).

## Debugging build failures — start here

When something doesn't work at boot (service hangs, crash loops, missing files), the two highest-signal investigation steps are:

### 1. Read the build logs in `deploy/`

Every build writes a timestamped log to `deploy/build_log_*.log`. These contain the full stdout/stderr of every stage and substage — package installs, `dpkg` output, service file copies, kernel file placement, everything.

```bash
ls -t deploy/build_log_*.log | head -1   # latest build
```

Key things to grep for:
- `dpkg: error`, `dependency problems`, `unmet dependencies` — apt failures
- Package names that shouldn't be there (e.g. `libjack-jackd2-0` from upstream Debian shadowing a custom package)
- `failed`, `error`, `No such file` — stage script failures
- Service file copies (`cp`, `install`) — verify files landed in the right places

### 2. Mount the built image and look around

The uncompressed `.img` in `deploy/` is a full ext4 filesystem with a FAT boot partition. Mount it and inspect what actually ended up on disk:

```bash
# Find partition offsets (sector size is 512)
fdisk -l deploy/*pistompOS-*.img
# Typically: partition 1 (FAT boot) at sector 8192, partition 2 (ext4 root) at sector 1056768

# Mount root partition
sudo mkdir -p /mnt/pistomp-root
sudo mount -o loop,offset=$((1056768*512)) deploy/*pistompOS-*.img /mnt/pistomp-root

# Mount boot partition
sudo mkdir -p /mnt/pistomp-boot
sudo mount -o loop,offset=$((8192*512)) deploy/*pistompOS-*.img /mnt/pistomp-boot
```

Unmount when done:
```bash
sudo umount /mnt/pistomp-root /mnt/pistomp-boot
```

## Architecture

Build process executes ordered stages.

| Stage | Description | Key Contents |
| :--- | :--- | :--- |
| **0–1** | Bootstrap | Base Debian system, bootloader. |
| **2** | System/Audio | RT kernel, custom `.deb` packages (JACK2, MOD-Host, MOD-UI, etc.), networking, system tweaks. |
| **3** | Application | `pi-stomp` repo (via `.deb`), pedalboards, LV2 plugins, `factory-packages.list`. |

### Key stage2 substages

| Substage | Purpose |
| :--- | :--- |
| `01-sys-tweaks` | Packages, groups, SSH, filesystem expansion. |
| `02-net-tweaks` | WiFi country, rfkill defaults. |
| `03-set-timezone` | Timezone. |
| `04-python` | System pip packages (pyliblo3, netifaces2, JACK-Client, …). |
| `05-pistomp` | Custom `.deb` installs (JACK2, MOD-Host, MOD-UI, pi-stomp, pistomp-recovery), networking configs, RT kernel, services. |

### Notable design decisions

- **mod-ui runs in a Python 3.11 venv** (`/opt/pistomp/venvs/mod-ui`) because it requires `tornado==4.3`, which is incompatible with Python 3.13. All other pi-stomp code runs under the system Python 3.13. The venv is built in `debpkgs/mod-ui/debian/rules`.
- **JACK2 is built from source** as a `.deb` from the [`TreeFallSound/jack2`](https://github.com/TreeFallSound/jack2) fork (`JACK2_REPO`/`JACK2_TAG` in `config.sh`, pinned by commit). The fork carries the PI-integrator-windup fix and a Python-3.12-capable `waf` backported from 1.9.23. `debian/patches` holds only Debian-packaging patches (db 5.3, systemd).
- **JACK configuration**: `jackdrc` is a script that sources `/etc/default/jack` and exits with an error if that file is missing. `firstboot.sh` writes `/etc/default/jack` from `pistomp.conf`. `jack.service` has `After=firstboot.service`, so JACK never starts before its configuration exists. `pistomp.conf` is the single source of truth for values a user sets; keys the user leaves unset are written **empty**, and `jackdrc` supplies the default for each.
- **Per-CPU defaults live in `jackdrc`, not `firstboot.sh`.** `firstboot.sh` never bakes a model-derived value (e.g. `JACK_PERIOD`, `JACK_PORT_MAX`) into `/etc/default/jack` — it writes those keys empty unless the user set them in `pistomp.conf`. The per-model default (`grep 'Pi 5' /proc/device-tree/model`) is computed inside `jackdrc` at **every** boot. This is deliberate: `/etc/default/jack` is written once and never touched again, whereas `jackdrc` ships in `jack2-pistomp`. Keeping the defaults in `jackdrc` means (1) updated defaults reach existing devices over OTA, and (2) an SD card moved between Pi models (e.g. Pi 3A+ ↔ Pi 5) picks the right value on the next boot instead of a value frozen at first boot on the other machine. A value explicitly set in `pistomp.conf` is still written through and wins.
- **`jackdrc` and `jack.service` ship in the `jack2-pistomp` package**, not the image, so JACK startup changes reach existing devices over OTA. `jackdrc` lives at `/usr/lib/pistomp/jackdrc` rather than `/etc` so it is not a dpkg conffile — a conffile prompt would hang the unattended `apt-get install -f -y -qq` that `pistomp-recovery` runs. `dh_installsystemd` is a no-op for the same reason it is in the `pi-stomp` package: an upgrade must not restart JACK and take down mod-host, mod-ui and pi-stomp. `postinst` does a `daemon-reload` and renames a pre-existing `/etc/jackdrc` to `/etc/jackdrc.obsolete`; the new unit takes effect at the next boot.
- **Both packaged files are overwritten on upgrade. `/etc/default/jack` is not** — no package owns it, so user edits there are permanent. It carries `JACK_SAMPLE_RATE`, `JACK_PERIOD`, `JACK_DEVICE`, `JACK_NPERIODS`, `JACK_RTPRIO`, `JACK_PORT_MAX`, and the `JACK_EXTRA_ARGS` / `JACK_DRIVER_ARGS` escape hatches (server-half and driver-half of the jackd command line, split at the first `-d`). Any key absent or empty falls back to a default inside `jackdrc`, so `/etc/default/jack` files written before a key existed keep working unchanged. To override the unit rather than its arguments, use a drop-in at `/etc/systemd/system/jack.service.d/`.
- **External USB audio interface.** `JACK_DEVICE=hw:CARD=<id>` (or `hw:<id>`) names an interface by its ALSA card id (recovery writes the first form; `hw:0` is the HAT). An id that is a supported HAT (pistomp-audio ships a `state.<id>` section for each) is resolved to the HAT first, so it never falls back. Index forms (`hw:1`) and plugin forms (`plughw:...`) get no fallback: an absent index has no identity, since a USB card becomes `hw:0` when the HAT is gone. `jack-prep`, run by `jack.service` as root before `jackdrc`, picks the backend. If that card is absent it loads `snd-aloop` (card `Probe`) and jackd runs on it with the card's cached port counts (`/var/lib/pistomp-jack/<id>`, 2x2 if never seen), so mod-host and mod-ui start and boards stay editable. The fallback is a loopback and not the dummy driver because only the ALSA driver provides `-X seq`; without it every `system:midi_*` port vanishes and mod-ui drops the separated-mode MIDI arcs of a board saved in that state. The HAT (`hw:0`, `hw:0,<n>` or a HAT id) gets a 2x2 loopback when no HAT card is present (a wrong overlay or no HAT), so a USB card that took index 0 is never opened as the HAT — but only when `/opt/pistomp/pi-stomp/capabilities/hat-fallback` exists. pi-stomp ships that file in the release that tells the player the HAT is missing; without it jackd fails on the HAT and `OnFailure=` starts recovery, because a loopback the player cannot see is silence with no explanation. The marker, not a `Breaks:`, ties the two together, so either package can ship first. The first start after power-on waits up to 8 s for the card or the HAT. `/run/pistomp/jack-backend` (`BACKEND` alsa|loopback, `EXTERNAL`, `CARD_ID`, `CARD_NAME`, `CAPTURE`, `PLAYBACK`, `REASON` absent|hat-missing|empty) tells pi-stomp what runs. **Nothing restarts jackd on its own**: a restart reloads the saved board and can lose unsaved edits. A dead ALSA driver never reattaches and `systemctl restart jack` blocks on it, so the player's Restart is `systemctl kill -s KILL jack` then `systemctl --no-block restart jack`; `SuccessExitStatus=SIGKILL` keeps that out of `OnFailure=`. `pistomp-audio-select` (pistomp-audio, `/usr/sbin`, run by pi-stomp through `sudo -n`) is the one writer: `list` prints the HAT and the usable external cards as JSON; `device`, `rate` and `period` write `/etc/default/jack` and restart jack that way (a plain restart on a jack unit without `SuccessExitStatus=SIGKILL`); `hat` edits `config.txt`, runs `seed.sh` and reboots. It refuses a card that is not connected, so it is safe without `jack-prep`. It never stamps recovery: pi-stomp stamps once it runs on the choice. pistomp-audio raises `StartLimitBurst` on `mod-ui` and `mod-ala-pi-stomp` to 6 with drop-ins, because each change restarts them. Needs a Pi 4 or 5. Tests: `debpkgs/jack2-pistomp/tests`, `debpkgs/pistomp-audio/tests`.
- **JACK shm sizing**: the segment is `sizeof(JackGraphManager) + 33,808 * port_max` bytes, mlocked and fully resident. Each port carries a fixed `BUFFER_SIZE_MAX` (8192-frame) buffer regardless of `JACK_PERIOD`. `jackdrc` passes `--port-max` — 512 on a Pi 5, else 256 — overridable via `JACK_PORT_MAX` in `/etc/default/jack`. Upstream's 2048 default costs 102MB, 22% of RAM on a 512MB Pi 3A+, against the ~42 ports a loaded pedalboard uses. The fixed base is set by `--clients` and `--ports-per-application` at build time (see `debpkgs/jack2-pistomp/debian/rules`); upstream's 256/2048 defaults cost 36MB before any port exists, and 64/512 brings that to 8MB.
- **SSH host keys: generated at build, replaced at first boot.** The governing rule, learned from two separate lockouts: *the existence of a host key must never depend on a boot-time step succeeding* — only its uniqueness may. `stage2/01-sys-tweaks/01-run.sh` runs `ssh-keygen -A` in the chroot, so every image ships with working keys and sshd can always start. `regenerate-ssh-host-keys.service` then swaps in per-device keys on first boot, ordered `Before=ssh.service ssh.socket` with a `Wants=` (**never** `Requires=`) drop-in on both, so no client ever pins the shared factory key. The script stages new keys in a temp dir under `/etc/ssh` and `mv`s them in — a same-filesystem `rename(2)`, atomic per key — so there is no window with zero keys; on any failure it keeps the factory keys, leaves the stamp, and exits non-zero to land in the journal. Worst case is a shared key, never no key.
- **SSH lockout guard.** `firstboot.sh` asserts, against `sshd -T` (the only source that resolves `Include`, `sshd_config.d` and defaults the way the daemon does), that sshd will accept *something*: if `PasswordAuthentication no` and UID 1000 has no non-empty authorized-keys file, it drops `/etc/ssh/sshd_config.d/00-pistomp-lockout-guard.conf` re-enabling passwords and says so on the LCD. Deliberately phrased as an invariant over the effective config rather than a check for any particular writer — rpi-preseed, `pistomp.conf` and the image's own `sshd_config` edits can each produce that state, and the interesting failures are the unanticipated ones. The `00-` prefix matters: sshd takes the **first** value it sees for a keyword and Debian `Include`s `sshd_config.d/*.conf` at the top of `sshd_config`, so sorting ahead of every other drop-in is what makes it win.
- **Bluetooth is a capability package, not a boot service.** `pistomp-bluetooth` ships a `bluetooth.service` drop-in that starts `bluetoothd -E` (the experimental flag that registers the BLE-MIDI GATT profile) and clears the radio's rfkill soft block. The unit is never enabled or started by the package: `firstboot.sh` disables it, and the pi-Stomp UI owns on/off and pairing at runtime. The drop-in lives under `/usr/lib/systemd/system/`, the vendor location, so `bluetooth.service` updates ship it in place while administrator drop-ins in `/etc` keep winning. `pi-stomp` depends on `pistomp-bluetooth (>= 1.0.0-1)` so already-deployed devices receive it over OTA; publish the package before the dependency. On a Pi 3/4 the `miniuart-bt` overlay keeps Bluetooth on the mini UART and frees the PL011 for DIN MIDI.
- **lilv is installed via apt** (`python3-lilv liblilv-dev`) — no source build needed on Trixie.
- **lcd-splash** is a C binary compiled from source in `debpkgs/lcd-splash/src/`. It uses `lgpio` (linked against the extracted `lg.deb` at build time) to drive the ILI9341 SPI LCD directly. It takes `lcd-splash <image.rgb565> [message]` and each boot stage passes its own artwork. The source artwork lives as PNGs in `debpkgs/lcd-splash/images/`; `build.sh` converts each to a raw 320x240 big-endian RGB565 blob with `src/png2rgb565.py` (stdlib only, no Pillow) and ships them at `/usr/share/pistomp/splash/<name>.rgb565`. The message is drawn in light grey in the band below `MSG_REGION_TOP` (y=160), which the artwork leaves empty.
- **Realtime IRQ tuning** ships in the `pistomp-audio` package (so it reaches deployed devices over OTA), alongside the `rtirq-init` apt package it depends on. `pistomp-audio-irq.service` runs `/usr/lib/pistomp/pistomp-audio-irq.py` (see `docs/audio-dma-irq-inversion.md`): on a Pi 5 the script defers to the init script with the packaged config (postinst writes `/etc/default/rtirq` from `/usr/lib/pistomp/rtirq.conf` — the path is rtirq-init's conffile, so the package cannot own or divert it without a dpkg prompt), exactly as the old `rtirq.service` always did; on a Pi 2/3/4 every bcm2835 DMA channel requests its interrupt with the same label `DMA IRQ`, so name matching cannot tell the audio lines from the SD card and LCD lines — the script instead derives the audio lines from the sysfs `slave` links and the DMA controller's device tree, and raises them itself. The postinst also removes and masks the old stage2-baked `rtirq.service`: rtirq-init's enabled rc links would otherwise let systemd-sysv-generator resurrect it outside the unit's `Before=jack.service` ordering.
- **The SPI buffers are allocated once, at boot.** `spidev.bufsiz=163840` makes each spidev buffer a 256 KB contiguous block (order 6), and each device needs two: one to transmit, one to receive. spidev allocates them when a device's open count goes from 0 to 1 and frees them when it returns to 0. The app opens `spidev0.0` (LCD) and `spidev0.1` (ADC), so it needs four. On a 512 MB Pi 3, mod-ui's and the app's startup leave no free order-6 blocks, and the app failed with ENOMEM on `/dev/spidev0.0` or `/dev/spidev0.1` when it reopened the devices after recovery. Compacting memory first did not help: on psdev the blocks were gone again 14 s later, before the app's open. With the holder the failure is gone: on psdev, a recovery cycle that reinstalled `pi-stomp` and `mod-ui` and handed back failed 2 times in 5 without it and 0 times in 8 with it. `pistomp-memory` ships `spidev-hold.service`, which opens both devices in early boot, alongside `pistomp-lcd-splash`, so the buffers are allocated while memory is unfragmented and every later open reuses them. The holder is PID 1, not a process of ours: the script hands both fds to the unit's fd store (`systemd-notify --fd … FDSTORE=1`) and exits, so there is no holder process that a crash, a stray signal or the OOM killer can take down. The store survives `daemon-reload`, `daemon-reexec` and a restart of the unit; only `systemctl stop spidev-hold` (or a reboot) closes the fds. On psdev, an app restart with no holder made 6 spidev buffer allocations (lcd-splash, then the app); with only PID 1 holding it made 0. Nothing is ordered after it, so a late spidev device can't delay the splash or the boot. The holder makes no ioctl, no transfer and claims no GPIO; opening spidev is not exclusive (recovery already opens one device twice). Its one side effect: the device's default speed is no longer reset to the device-tree maximum when the last user closes it. No client depends on that reset: each sets its speed before its first raw write, and the SPI divider rounds 80 MHz down to the app's 66.7 MHz (v2) or 50 MHz (v3) anyway.
- **The clock has no battery, so it is saved by software.** The Pi 5 RTC reads 1970 after a power loss. systemd restores the time from the mtime of `/var/lib/systemd/timesync/clock`, which timesyncd touches only on a sync or a clean stop; an offline session or a pulled plug leaves it old, and the next boot starts in the past. `pistomp-audio` ships `pistomp-clock-save.timer`, which touches that file every 10 minutes (a monotonic timer, so a clock step cannot make it fire in a burst) and never moves it backwards. `pistomp-clock-save-shutdown.service` saves it once more at shutdown, 10 s ahead of now, so the next boot never starts before its last journal line (journald rotates when it does). When the clock steps forward at the first NTP sync, about 30 s after boot, systemd runs every missed `Persistent=` timer at once. `pistomp-audio` therefore adds vendor drop-ins that run `fstrim`, `logrotate`, `dpkg-db-backup` and `e2scrub_all` at idle CPU and I/O priority. Measured on a Pi 5 with an idle board: the burst took about 4 s and gave no xruns. The journal records the stale time for the first 30 s of such a boot (`dmesg -T` recomputes it), so use `journalctl -o short-monotonic` when you debug a boot.
- **Networking** matches pistomp-arch exactly: wired NM profile with 15 s DHCP timeout + link-local fallback (`eth0`), wifi power-save off, MAC randomization off, multihome policy routing dispatcher.
- **WiFi hotspot** is started on demand by `wifi-check.service` (after NM settles), not via rc.local. It only starts if neither WiFi nor ethernet is connected.
- **The stage2 chroot has no network tools.** At `stage2/00-dummy-packages` the rootfs is a ~11k-file bootstrap — no `wget`, `curl`, or `ca-certificates` (wget arrives ~15s later). Reachability probes belong on the build container, *before* `on_chroot`. A `wget --spider` there silently failed "command not found", skipped the `trixie-testing` source, and shipped stable packages inside a `-rc` image. `scripts/verify-image-packages.sh` now fails the build when installed versions don't match `check-packages.sh`'s pre-flight resolution.
- **QEMU**: not needed. The build runs in a native arm64 Docker container (Apple Silicon, arm64 Linux, arm64 CI). On x86_64 Linux, `dpkg-reconfigure qemu-user-binfmt` inside the container registers QEMU with the `F` flag — no QEMU binary needs to exist inside the rootfs.
- **The main user name must be pistomp**: There are many places where "pistomp" is assumed to be the username or /home/pistomp is assumed. Do not add any new instances of this and see docs/username-pistomp-coupling.md for a list of places in the different repos that do this.

## Hardware Targets

- **Architecture**: `arm64` (64-bit).
- **Devices**: Raspberry Pi 3, 4, 5, Zero 2 W.
- **Audio**: IQAudio DAC+.

## Building

### Prerequisites

- Docker
- ~20 GB free disk space
- On Linux x86_64: `qemu-user-static` and `binfmt-support` installed, binfmt_misc mounted.
- On Linux arm64 / macOS (Apple Silicon): no QEMU needed — the Docker container runs native arm64.

### Step 1 — Build the RT kernel (once, ~20–40 min)

The RT kernel `.deb` files are not checked into git. Build them first and they
are cached in `cache/kernel/` for all subsequent image builds.

```bash
./build-rt-kernel-docker.sh
```

Re-run only when you want to update the kernel version. The script skips the
build and exits immediately if cached packages already exist.

### Step 2 — Build the image

```bash
./build-docker.sh -f
```

The `-f`/`--force` flag removes any existing build container and clears `deploy/` automatically. Omit it if you want the default behaviour (abort when a stale container exists).

Output: `deploy/*pistompOS-*.img.xz` (run `./compress-img.sh` after `build-docker.sh` to produce it; `build-docker.sh` alone leaves the uncompressed `.img` in `deploy/`).

### Build a testing-channel (pre-release) image

```bash
./build-docker.sh -f --pre        # or: IMG_CHANNEL=testing ./build-docker.sh -f
```

`--pre` builds against **both** apt suites (`trixie` + `trixie-testing`), so pre-release (`~` version) packages are installed, and the image ships with `pistomp-testing.list` so flashed devices keep following the pre-release channel over OTA. The image name gets a `-pre` suffix (`<date>-pistompOS-pre.img`). Without `--pre`, the build refuses to proceed if `overrides/` contains any pre-release `.deb` — a `~` version can never leak into a production image.

### Build a single package

Iterate on one `debpkgs/<pkg>` without running the full image build:

```bash
./build-package-docker.sh jack2-pistomp
```

Always rebuilds. Output lands in `overrides/`; the next `./build-docker.sh` run installs it via a high-priority apt override. Remove it from `overrides/` to revert to the published version. Mounts `cache/` at `/pistomp-cache`, `overrides/` at `/pistomp-overrides`, and the repo root at `/pistomp` read-write.

### Resume an interrupted build

If the build container still exists from a previous run:

```bash
CONTINUE=1 ./build-docker.sh
```

### Keep the container for inspection

```bash
PRESERVE_CONTAINER=1 ./build-docker.sh
# then: docker exec -it pigen_work bash
```

### Useful environment variables

| Variable | Default | Effect |
| :--- | :--- | :--- |
| `CONTINUE` | `0` | Resume existing container instead of failing |
| `PRESERVE_CONTAINER` | `0` | Don't delete the container after build |
| `CONTAINER_NAME` | `pigen_work` | Override container name |

## Configuration

### `config`
Build-time settings for the pi-gen image builder: image name, Debian release, compression, locale, keyboard layout, and the `pistomp` user account. Does **not** contain user-facing configuration — that is the old Raspberry Pi Imager 1.x pattern. WiFi, hostname, password, and timezone all live in `pistomp.conf` and are applied by `firstboot.sh` at first boot.

### `config.sh`
All upstream URLs, branches, and version pins for custom packages. `config.sh` uses `set -a`, so every variable is automatically exported into `build.sh`, `fetch-assets.sh`, and every `debian/rules` make subprocess. This makes `config.sh` the single source of truth for repository URLs and branches.

### `stage2/05-pistomp/files/pistomp.conf`
Runtime configuration copied to `/boot/pistomp.conf` on the image. Contains `JACK_SAMPLE_RATE` and `JACK_PERIOD`. `firstboot.sh` reads these and writes `/etc/default/jack`. To change the JACK buffer size, edit this file and rebuild.

## Package Management

Custom packages live at `debpkgs/<pkg>`: an ordinary directory, or a git submodule checked out at that path whose repo owns its own packaging (`pistomp-recovery`). See [`docs/package-submodules.md`](./docs/package-submodules.md). `scripts/build-deb.sh <pkg>` builds any of them. Each has:
- `debian/` — standard Debian packaging directory; `debian/rules` uses exported config.sh vars for any fallback git clone
- `build.sh` (optional) — sets `PKG`/`VERSION`/`UPSTREAM_DIR`, sources `scripts/build-common.sh`, clones/downloads source, calls `dpkg-buildpackage` (or `dpkg-deb` for `lcd-splash` and `libfluidsynth2-compat`). Without one, `build-deb.sh` runs `dpkg-buildpackage` on the package's own tree, or on a source submodule at `debpkgs/<pkg>/src` with `debian/` overlaid.

**`scripts/build-common.sh`** is sourced by every `build.sh` and provides:
- Env setup: `source config.sh`, `CACHE_DIR`, `WORKDIR`, `mkdir -p`
- `cache_check()` — no-op (kept for compatibility; formerly skipped cached builds)
- `sync_upstream <repo> <ref> <dir>` — clean checkout of the upstream at `<ref>`, or at `UPSTREAM_PIN` when CI sets it
- `move_to_cache [dir]` — moves `${PKG}_*.deb` from the build parent dir into `CACHE_DIR`

**`debian/changelog` is the release gate.** A bump is the only thing that releases a package to `trixie` or `trixie-testing`; every other change on `main` reaches `trixie-unstable` automatically. See "OTA updates" → "Channels".

```bash
./scripts/bump-version.sh <pkg> "Description of change."          # production channel
./scripts/bump-version.sh --pre <pkg> "Description of change."    # pre-release channel (trixie-testing)
```

The build reads the version from the changelog via `dpkg-parsechangelog` — no other files need updating. When the changelog lives in a submodule, `bump-version.sh` edits it there and prints the two commits to make: one in the submodule, then the gitlink in this repo. It refuses a package whose repo has its own `tools/release.py` (pi-stomp): that changelog is generated there.

**No `debian/control` has a `Version:` field.** For the `dpkg-deb --build` packages (`lcd-splash`, `libfluidsynth2-compat`, `pistomp-audio`, `pistomp-usb-automount`, `pistomp-wifi`, `pistomp-bluetooth`, `pistomp-memory`), `stage_control()` in `scripts/build-common.sh` writes the binary control. It puts `Version:` from the changelog after `Package:`, and removes `Build-Depends:`. It stops the build if the source control has a `Version:`. Check 4 of `validate-packages.sh` finds one at PR time. A checked-in `Version:` goes stale: `pistomp-bluetooth` showed `1.0.0-1~pre1` while `~pre2` shipped.

### `overrides/` and `cache/` directory structure

`overrides/` (top-level, gitignored) holds locally-built override `.deb` packages from `build-package-docker.sh` — intentional state that changes what the next image build installs. `cache/` is purely regenerable.

| Path | Contents |
| :--- | :--- |
| `overrides/*.deb` | Locally-built override packages (from `build-package-docker.sh`) |
| `cache/apt-repo/` | Generated from `overrides/` by `setup-apt-repo.sh`; only present when overrides exist |
| `cache/kernel/` | RT kernel `.deb` files |
| `cache/apt-cacher/` | apt-cacher-ng persistent cache (Debian packages) |
| `cache/uv-cache/` | uv wheel/sdist cache (`UV_CACHE_DIR`) |
| `cache/uv-python/` | uv-managed Python installs (`UV_PYTHON_INSTALL_DIR`) |
| `cache/pip-cache/` | pip download cache (`PIP_CACHE_DIR`) |

The uv and pip caches persist across builds automatically — `build-docker.sh` and `build-package-docker.sh` both set the relevant env vars to point here.

## Customization

- **Config**: Edit `config` (hostname, password, WiFi country, release).
- **Package pins/URLs**: Edit `config.sh`.
- **Boot config (`config.txt`)**: Edit `stage2/05-pistomp/files/config.txt` — the only one; it is installed last and is what ships.
- **Packages added to image**: Edit `stage*/00-packages`.
- **Services**: Add/edit files in `stage2/05-pistomp/files/services/`.
- **JACK tuning**: Edit `JACK_SAMPLE_RATE` / `JACK_PERIOD` in `stage2/05-pistomp/files/pistomp.conf`.
- **Networking**: Files in `stage2/05-pistomp/files/` — see `NETWORKING.md` for design rationale.

## Kernel Updates

Kernel `.deb`s live in `cache/kernel/` locally; CI downloads them from a GitHub
Release tagged `kernel/<KERNEL_DEB_VERSION>`. To update:

1. Update `KERNEL_VERSION`, `KERNEL_LOCALVERSION`, `LINUX_RPI_COMMIT` in `config.sh`.
2. Bump `KERNEL_DEB_VERSION`.
3. Push to `main` (or Actions → build-kernel → Run workflow), or build locally
   with `./build-rt-kernel-docker.sh` and publish the release it prints.
4. Rebuild the image.

Gotchas:

- **Nothing rebuilds unless `KERNEL_DEB_VERSION` changes.** `build-kernel.yml`
  skips the build when that Release already exists, so editing
  `rt-kernel/diffconfig` alone silently ships the old kernel. `validate-packages.sh`
  check 5 catches this at PR time.
- **Don't rename the `kernel/` tag prefix.** `publish-apt-repo.yml` only publishes
  `debpkg/` tags and the `unstable` release; that's what keeps `linux-image` out of
  the OTA apt suites.
- `stage2/05-pistomp/03-run.sh` needs no edit for a version bump (it globs), but
  the `-rpi-v8-rt` flavour is hardcoded there, so changing `KERNEL_LOCALVERSION`
  does require editing it.
- Kernel `.deb`s must be built against Trixie

## Cutting an image release

A push of a `release/<version>` tag starts `build-image.yml`. The workflow
builds the image and publishes the GitHub Release. Do not create the Release
by hand.

**The Release body is the tag's annotation message.** Write the notes in a
file, then:

```bash
git tag -a --cleanup=verbatim release/3.3.1 -F CHANGELOG.md
git push origin release/3.3.1
```

- `--cleanup=verbatim` is necessary. The default cleanup removes each line
  that starts with `#`. This deletes all Markdown headings and keeps only the
  prose.
- A lightweight tag (`git tag <name>`) has no message. The release job stops
  with an error. It does not publish an empty page.
- The notes file is not committed. The notes are in the tag.
- To correct the notes before the build completes, re-cut the tag
  (`git tag -a --cleanup=verbatim -f ...`) and force-push it. After the build
  completes, use `gh release edit <tag> --notes-file <file>`.
- The tag suffix picks one track, and the track decides the apt suites, the
  GitHub prerelease flag and the manifest URL together:

  | Suffix | Track | apt suites | Release | Manifest |
  | :--- | :--- | :--- | :--- | :--- |
  | *(none)* | `stable` | `trixie` | normal | `pistomp-stable.json` |
  | `-rc<N>` | `rc` | `trixie` | prerelease | `pistomp-rc.json` |
  | `-testing<N>` / `-pre<N>` / `-beta<N>` / `-alpha<N>` | `testing` | `trixie` + `trixie-testing` | prerelease | `pistomp-testing.json` |

  An **rc** image installs exactly what the stable release will install, so it
  tests the image build itself rather than a different rootfs. Only a
  **testing** image carries `~` packages and keeps following `trixie-testing`
  over OTA. `-rc` used to select the testing track; it no longer does.
- **Promote by cutting a new tag on the same commit.** CI builds from source on
  every tag, and a stable or rc build resolves against `trixie` alone, so no `~`
  package can reach it. The commit is not contaminated; only the built testing
  `.img.xz` is. Never rename or re-upload that file under a stable tag.
- What a new tag does *not* carry over is the testing. The stable rebuild
  installs different package versions from the testing image you tried. If you
  were testing a **package**, promote that package and test again. If you were
  testing the **build** — stage scripts, kernel, services — the same commit is
  what you validated, and the rebuild is the artifact to ship.

## Troubleshooting

### apt-cacher-ng crashes with "Could not reach APT_PROXY server"

The build uses `apt-cacher-ng` (container `pigen_apt_cacher`) as a Debian package proxy. If a previous build was interrupted mid-download, the cacher's on-disk cache can contain partial/corrupt files that cause it to exit immediately on restart.

Symptom in build output:
```
Could not reach APT_PROXY server: http://pigen_apt_cacher:3142
```

Check what's wrong:
```bash
docker logs pigen_apt_cacher
```

A corrupt entry looks like:
```
chmod: changing permissions of '/var/cache/apt-cacher-ng/_xstore/rsnap/...': No such file or directory
```

Fix — delete the corrupt subdirectory and remove the crashed container:
```bash
# find and remove the bad path printed in the docker logs
rm -rf cache/apt-cacher/_xstore/rsnap/debrep/dists/<whatever-was-corrupt>
docker rm -f pigen_apt_cacher
```

Then re-run the build normally. The cacher will restart clean and rebuild its index.

## Workflow for pi-stomp code changes

`debpkgs/pi-stomp` is a submodule: pi-stomp owns its `debian/` and `build.sh`, and cuts
its releases with its own `tools/release.py` (steps: pi-stomp's `docs/architecture.md`,
"Shipping a new version"; the submodule model: `docs/package-submodules.md`).

1. Land changes on `TreeFallSound/pi-stomp` `main`. The daily `chore/update-submodules`
   PR advances the pin; merging it publishes a `trixie-unstable` snapshot.
2. To release, cut it in pi-stomp (`tools/release.py cut X.Y.Z`); its CI tags `vX.Y.Z` on
   `main`. Then pin the tag in a PR of its own and merge it:
   `./scripts/update-submodules.sh debpkgs/pi-stomp vX.Y.Z`.
3. Run `./build-package-docker.sh pi-stomp` for a local `.deb`, or `./build-docker.sh -f`.

To test a different branch, pin it: `./scripts/update-submodules.sh debpkgs/pi-stomp <ref>`.

## PR-time package validation (`.github/workflows/validate-packages.yml`)

`scripts/validate-packages.sh` runs on every PR as the `validate` job, and is meant to be a **required status check** on `main`. It catches these landmines, which otherwise occur 20 minutes into an image build or after a merge has published something wrong:

1. A package in `stage2/05-pistomp/02-run.sh`'s `apt-get install` block is not built by any `debpkgs/*/debian/control` — the rpi-preseed landmine (image's `apt-get install` hard-fails).
2. A PR changes a `debian/changelog` version to one that does not sort higher. Changing a package **without** a bump is fine: it reaches `trixie-unstable` on its own.
3. A PR changes the kernel source (`rt-kernel/**` or the pins in `config.sh`) but does not bump `KERNEL_DEB_VERSION`.
4. A `debpkgs/<pkg>/debian/control` has a `Version:` field.
5. `scripts/channels.py` cannot hash a package's inputs (two upstream repos in one package, a build-dependency cycle, or a chain deeper than `packages.yml`'s two build layers).

The job also runs `scripts/tests/` (unit tests for `channels.py`, including a Debian version comparison checked against `dpkg`).

Check 1 reads the `PISTOMP_PACKAGES="..."` block in `02-run.sh`, plus each literal `apt-get install` line. Keep one package name per line. Names no `debian/control` builds under that name (`lg`, a Provides of `lg-pistomp`; `jack-example-tools`, from Trixie) are in the script's `ALLOWLIST`.

Run locally before pushing a PR: `./scripts/validate-packages.sh` (defaults base ref to `origin/main`; set `GITHUB_BASE_REF` to compare against another branch).

To enable branch protection: merge the workflow, open one throwaway PR to let GitHub discover the check, then read the exact name off the PR's checks list (for reusable-workflow callers GitHub renders `<owner> / <job>`; for an inline job like this one it should be just `validate`, but verify before requiring it — a wrong name silently blocks every PR forever on a pending check). Add it under Settings → Branches → `main` → Require status checks.

## OTA updates

Custom `.deb` packages ship on a GitHub Pages-hosted apt repository so devices can `apt upgrade` without reflashing. Full design in [`docs/OTA.md`](./docs/OTA.md); this section is the operator/developer cheat sheet.

### Channels

Three apt suites on the same gh-pages site. Each is a superset of the one before it: a device lists its suite and every suite below it, and apt installs the highest version.

| Suite | Fed by | Example version | Who follows it |
| :--- | :--- | :--- | :--- |
| `trixie` | a `debian/changelog` bump to a plain version | `1.9.22-8` | every device |
| `trixie-testing` | a bump to a `~` version (`bump-version.sh --pre`) | `1.9.22-9~pre1` | test devices, testing images |
| `trixie-unstable` | `main` HEAD, built automatically | `1.9.22-9~pre1+snap202612141532` | opt-in only; no image ships it |

**A changelog bump is the only thing that releases.** Merging a change without a bump puts it on `trixie-unstable` and nowhere else. A snapshot's version is the top changelog entry plus `+snap<UTC YYYYMMDDHHMM>`, which sorts above that entry and below the next bump, `~` or not. So cutting a `~preN` or a release supersedes the snapshots, and a `~preN` still sorts below its release, so test devices converge back onto stable.

**What rebuilds.** `scripts/channels.py` hashes each package's inputs: the git tree of `debpkgs/<pkg>` (a gitlink pin when the package is a submodule; nested source gitlinks are included), `scripts/build-common.sh`, the values of every `config.sh` variable the package's files mention, the resolved upstream commit (`git ls-remote`), and the hashes of its in-repo build dependencies (so a `hylia` change rebuilds `mod-host-pistomp`). A package is snapshotted only when that hash differs from both its release's and its current snapshot's, so a push usually builds one or two packages, not 27. The nightly run picks up upstream branches that moved (mod-ui, ...); submodule pins move through `scripts/update-submodules.sh` (manual or the scheduled `update-submodules` workflow). Releases made before this existed carry no `.inputs.json`, so those packages stay on `trixie-unstable` until their next release. See `docs/package-submodules.md` for the package layout forms.

**Provenance.** Every `.deb` carries `Pistomp-Inputs`, `Pistomp-Source-Commit` and (for git-backed packages) `Pistomp-Upstream-Commit` control fields — `apt show <pkg>` on a device says what it was built from — and its release carries the full input record as `<pkg>.inputs.json`. GitHub rewrites characters such as `~` in asset filenames (`1.9.22-9~pre1` is uploaded as `1.9.22-9.pre1`), so nothing reads a version from one.

**Stale pre-releases.** A `~` version that stable has passed (or a snapshot that a release has passed) is pruned at publish; no device would ever install it. One still above stable is listed, with its age, in the pinned **"Pending promotion"** issue, which `packages.yml` rewrites after every run. The same issue lists each `trixie-unstable` snapshot that no release carries yet, with links to the commits each is missing (pi-gen-pistomp compare, upstream compare, and the commits that touched the package), and each branch-tracked submodule whose branch has moved past its pin.

**A stable image skips a package it has no release for.** `scripts/check-packages.sh` reads all three suites. A package that is not in `overrides/` or the image's suites, but is in `trixie-testing` or `trixie-unstable`, goes to `deploy/testing-only-packages.txt`. `build-docker.sh` sends that list to the container as `SKIP_PACKAGES`, and `stage2/05-pistomp/02-run.sh` drops those names from `PISTOMP_PACKAGES`, because one unavailable package fails the whole `apt-get install`. A package in **no** suite is still an error — that is the rpi-preseed landmine. Do not change that error into a skip. The script also lists, for information only, packages where `main` is ahead of what the image installs.

**Images** have channels too: `./build-docker.sh --pre` (or `IMG_CHANNEL=testing`, or a `release/<ver>-pre1`-style tag in CI) builds from `trixie` + `trixie-testing` and ships `pistomp-testing.list`, so devices flashed from it follow the pre-release channel, and the CI release is flagged prerelease (excluded from `releases/latest`). A `-rc<N>` tag is *not* this: it builds from the stable suite only and ships no testing sources line — see "Cutting an image release". A `release/<version>` tag on the same commit as a `-pre<N>` tag is a valid promotion, because CI rebuilds from the stable suite; only the built testing `.img.xz` carries `~` packages, so never re-upload that file. Promote the packages first if a package is what you were testing.

### Pipeline (`.github/workflows/packages.yml`)

Runs on every push to `main`, nightly, and on PRs (plan and build only):

```
plan       channels.py plan: per package → release | snapshot | skip
build-0/1  build-package.yml per package, in build-dependency layers
release    publish-builds.sh: debpkg/<pkg>/<ver> Releases; snapshots → the rolling `unstable` Release
publish    publish-apt-repo.yml: rebuild all three suites → one force-pushed gh-pages commit
promotion  rewrite the pinned "Pending promotion" issue
```

| File | What it does |
| :--- | :--- |
| `.github/workflows/packages.yml` | The orchestrator above. One queued run at a time on `main`. |
| `.github/workflows/build-package.yml` | Builds one package. In-repo build dependencies come from this run's earlier layer or our apt repo — only from the build's own channel or a more stable one, so a release never links against a snapshot. Snapshots get a generated changelog entry; branch-tracking upstreams are fetched at the exact commit the plan hashed (`UPSTREAM_PIN`). Verifies the built version, stamps provenance (`scripts/stamp-deb.sh`). |
| `.github/workflows/publish-apt-repo.yml` | `scripts/channels.py select` picks each suite's packages from the releases; reprepro builds the repo from scratch; `imager/` is carried forward; the result is force-pushed to `gh-pages` as a single commit, so `.deb`s never accumulate in git history. Shares the `gh-pages` concurrency group with `build-image.yml`'s manifest deploy. Run by hand to rebuild the index alone. |

A failed build publishes nothing for that package and the run shows red; the next run plans it again. If a layer-0 build fails, layer 1 does not build.

### Source of truth: `config.sh`

| Var | Meaning |
| :--- | :--- |
| `APT_REPO_URL` | Base URL of the Pages site (e.g. `https://treefallsound.github.io/pi-gen-pistomp`). Written to `pistomp.list` by `stage2/00-dummy-packages/01-run.sh`. |
| `APT_REPO_SUITE` | Stable suite (`trixie`). |
| `APT_REPO_TESTING_SUITE` | Pre-release suite (`trixie-testing`); images use it only when `IMG_CHANNEL=testing`. |
| `APT_REPO_UNSTABLE_SUITE` | `main` HEAD suite (`trixie-unstable`); no image uses it. |
| `APT_REPO_COMPONENT` | apt component (`main`). |
| `APT_REPO_ARCH` | apt architecture (`arm64`). |

Suite names must match `SUITES` in `scripts/channels.py`.

### Build-time vs runtime apt sources

`stage2/00-dummy-packages/01-run.sh` writes `pistomp.list` pointing at `APT_REPO_URL` as the primary apt source — the same URL devices use for OTA. On `--pre` builds it also writes `pistomp-testing.list` for the `trixie-testing` suite, which is deliberately kept in the final image. If `overrides/` has locally-built `.deb` overrides, `build-docker.sh` generates `cache/apt-repo/` first and `01-run.sh` adds `pistomp-local.list` (Pin-Priority 1001) so those packages win. `stage2/05-pistomp/05-run.sh` removes `pistomp-local.list` and the preferences pin before finalizing the image. Production devices ship with only `pistomp.list` — no dead `file://` URI.

### Following testing or unstable on a device

```bash
URL=https://treefallsound.github.io/pi-gen-pistomp
echo "deb [arch=arm64 trusted=yes] $URL trixie-testing main"  | sudo tee /etc/apt/sources.list.d/pistomp-testing.list
echo "deb [arch=arm64 trusted=yes] $URL trixie-unstable main" | sudo tee /etc/apt/sources.list.d/pistomp-unstable.list  # unstable also needs testing
sudo apt-get update && sudo apt-get upgrade
```

`pistomp-recovery`'s Update packages menu reads every `pistomp*.list`, so it follows the same channels. Leaving a channel is deleting its file; apt does not downgrade, so the device keeps the newer packages until a release passes them.

### One-time setup (GitHub Pages)

1. `publish-apt-repo.yml` creates `gh-pages` on its first run; no need to seed it.
2. Repo Settings → Pages → Source → Deploy from a branch → `gh-pages` / `/(root)`.

### Upgrading an already-flashed device (one-time, for pre-OTA images)

Devices flashed before the `pistomp.list` source was baked in need it added once. After this, `pistomp-recovery`'s Update packages menu (or plain `apt upgrade`) works unattended.

```bash
ssh pistomp@pistomp.local
echo "deb [arch=arm64 trusted=yes] https://treefallsound.github.io/pi-gen-pistomp trixie main" \
  | sudo tee /etc/apt/sources.list.d/pistomp.list
sudo apt-get update
sudo apt-get install --only-upgrade pistomp-recovery   # or whichever package you're shipping
```

If the old `file:/pistomp-cache/apt-repo` source is present from a prior image, remove it first to silence `apt update` warnings:

```bash
sudo rm -f /etc/apt/sources.list.d/pistomp-local.list
```

### Adding a new package

1. Create `debpkgs/<pkg>/` with a `debian/` directory (control, changelog, rules, postinst as needed) and, if it needs a custom build or fetches upstream from `config.sh`, a `build.sh` (template in `docs/package-template/`). A standard Debian source tree builds with the default recipe; a dependency repo can own the whole `debpkgs/<pkg>` as a git submodule, and a source-only dependency can pin upstream at `debpkgs/<pkg>/src` (see `docs/package-submodules.md`). `packages.yml` discovers it; there is no per-package workflow.
2. Add the package to `stage2/05-pistomp/02-run.sh`'s `apt-get install` list (factory baseline).

Its first changelog entry has no release yet, so the merge **releases** it: to `trixie`, or to `trixie-testing` if the version has a `~`. Start at a `~` version (`1.0.0-1~pre1`) to keep it off stable; a stable image skips it until it is released there.
