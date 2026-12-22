# pi-gen-pistomp

Builds the OS that [pi-Stomp](https://github.com/TreeFallSound/pi-stomp) runs on: a bootable Raspberry Pi OS image with real-time kernel, the [MOD audio](https://github.com/TreeFallSound/mod-ui) stack, and pi-Stomp! (hardware controller) application pre-installed.

## Quick start

| Hardware | Image | Release |
| :--  | :--- | :--- |
| v2/v3 | `pistompOS-3.3.3.img.xz` | [Release](https://github.com/TreeFallSound/pi-gen-pistomp/releases/tag/release%2F3.3.3) |

If you just built your pi-Stomp! and are looking for the official software, you've come to the right place.

### Option A — Flash with customization wizard (recommended)

Uses Raspberry Pi Imager's built-in wizard to set WiFi, hostname, and password at flash time, so you don't have to edit any files manually unless you want to change advanced settings.

1. Open [Raspberry Pi Imager](https://github.com/raspberrypi/rpi-imager/releases) (v2.0.11 or newer required for customization).
2. Click **App Options** → **Content Repository** → **EDIT**.
3. Enable **Use custom URL** and enter:
   ```
   https://treefallsound.github.io/pi-gen-pistomp/imager/pistomp-stable.json
   ```
4. Click **APPLY & RESTART**.
5. **Choose OS** → select **pi-Stomp OS** from the list.
6. Click **EDIT SETTINGS** (gear icon) to set WiFi, hostname, password, and SSH keys.
7. **Choose storage** → select your microSD card → **WRITE**.

#### Pre-release images

Two pre-release URLs are available if you want to help us test new changes. Both are likely to have (literal) show-stopper issues, so please don't take them on stage with you.

Release candidates — the next stable image, built from the same packages it will ship with:

```
https://treefallsound.github.io/pi-gen-pistomp/imager/pistomp-rc.json
```

Testing images — also carry pre-release packages, and keep receiving them over the air, and are unlikely to be stable:

```
https://treefallsound.github.io/pi-gen-pistomp/imager/pistomp-testing.json
```

### Option B — Manual download + pistomp.conf

Download the image above and flash it like any other `.img.xz`. All customization is done via `pistomp.conf` on the boot partition after flashing.

1. Open Raspberry Pi Imager.
2. **Choose OS** → **Use custom** → select the `pistompOS-<version>.img.xz` file.
3. **Choose storage** → select your microSD card → **WRITE**.
4. After flashing, the card's boot partition mounts as a small FAT volume. Open `pistomp.conf` on it and edit:

| Setting | Meaning | Default |
| :--- | :--- | :--- |
| `WIFI_SSID` | WiFi network name. Leave blank to skip WiFi. | `""` |
| `WIFI_PASSWORD` | WiFi password (WPA2/WPA3 personal). | `""` |
| `WIFI_COUNTRY` | ISO 3166-1 alpha-2 country code, e.g. `US`, `GB`, `DE`. Controls regulatory domain. | `"US"` |
| `HOSTNAME` | Device hostname on the network (appended with `.local`). | `"pistomp"` |
| `USER_PASSWORD` | Password for the `pistomp` user (SSH and console). | `"pistomp"` |
| `TIMEZONE` | `tz` database timezone, e.g. `US/Central`, `Europe/London`. | `"US/Central"` |
| `SSH_AUTHORIZED_KEY` | Paste your SSH public key here. Leave blank to skip. | `""` |
| `JACK_SAMPLE_RATE` | JACK audio sample rate in Hz. | `"48000"` |
| `JACK_PERIOD` | Buffer frames. Lower = less latency. Powers-of-two: `64`, `128`, `256`. | `128` on Pi 5, `256` otherwise |

### Step 3 — Install the card and boot

The microSD card slot on the pi-Stomp is on the **mainboard inside the enclosure** — you'll need to open the enclosure to access it. Insert the flashed card, close the enclosure, and power on.

**First boot takes up to a minute** to complete. During this time `firstboot.sh` writes your `pistomp.conf` settings to system files, expands the filesystem to fill the card, and initializes audio services. The LCD will update to let you know what it's working on, but keep in mind that the LCD will never turn off as long as there is power, so the display may be stale.

## JACK settings after first boot

JACK parameters are always read from `/etc/default/jack` (written once by `firstboot.sh`, defaults filled by `jackdrc` at every boot). To change them:

```bash
sudo nano /etc/default/jack
# edit JACK_SAMPLE_RATE, JACK_PERIOD, JACK_DEVICE, etc.
sudo systemctl restart jack
```

Any key left empty in `/etc/default/jack` falls back to a per-model default in `jackdrc` — you only need to set what you want to override.

## Building an image from scratch

You need Docker and about 20 GB of free disk. On x86_64 Linux, also install `qemu-user-static` and `binfmt-support`.

```bash
./build-docker.sh -f && ./compress-img.sh
```

This takes 60–90 minutes and leaves a dated `.img.xz` in `deploy/`, which you flash like a release. It uses our published kernel and packages; [`docs/building.md`](./docs/building.md) covers changing either, and what to do when a build fails.

To change what goes into the image:

- **Default settings**: `stage2/05-pistomp/files/pistomp.conf`
- **Debian packages**: `stage*/*/00-packages`
- **Our own packages**: [`debpkgs/`](./debpkgs/README.md)
- **Sources and versions**: `config.sh`
- **pi-stomp version**: `./scripts/update-submodules.sh debpkgs/pi-stomp <ref>`, then `./build-package-docker.sh pi-stomp`

## Updates

Pedals update over the air from an apt repository this repo publishes, through the "Update packages" menu in recovery or with `sudo apt-get update && sudo apt-get upgrade`. To try pre-release packages, run `sudo ~/extras/set-release-channel.sh testing` on the pedal, and `stable` to go back. [`docs/OTA.md`](./docs/OTA.md) explains the channels.

## Contributing

[`AGENTS.md`](./AGENTS.md) is the front page for people and coding agents alike: how the repo fits together, its rules, and which doc to read before changing each part.
