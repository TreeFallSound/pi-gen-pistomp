# pi-gen-pistomp

Builds the OS that [pi-Stomp](https://github.com/TreeFallSound/pi-stomp) runs on: a bootable Raspberry Pi OS image (debian trixie) with real-time kernel, the [MOD audio](https://github.com/TreeFallSound/mod-ui) stack, and pi-Stomp! (hardware controller) application pre-installed.

## Quick start

If you just built your pi-Stomp! and are looking for the official software, you've come to the right place.

1. Open [Raspberry Pi Imager](https://github.com/raspberrypi/rpi-imager/releases) (v2.0.11 or newer required for customization).
2. Click **App Options** → **Content Repository** → **EDIT**.
3. Enable **Use custom URL** and enter:
   ```
   https://treefallsound.github.io/pi-gen-pistomp/imager/pistomp-stable.json
   ```
4. Click **APPLY & RESTART**.
5. Select the appropriate Raspberry Pi device from the list (v3 ships with a Pi 5).
6. Choose the pi-Stomp OS, which is the first on the list, then select your microSD card.
7. Proceed to Customization to set WiFi, hostname, password, and SSH keys.

Write to wipe and flash the card with OS and your customizations applied.

### Pre-release images

Two pre-release URLs are available if you want to help us test new changes:

```
# the next stable image
https://treefallsound.github.io/pi-gen-pistomp/imager/pistomp-rc.json

# pre-release packages + OTA testing channel
https://treefallsound.github.io/pi-gen-pistomp/imager/pistomp-testing.json
```

## Installing the card and first boot

The microSD card slot on the pi-Stomp is on the mainboard inside the enclosure. Remove the four chassis screws, insert the flashed card, close the enclosure, and power on.

**First boot can take up to a minute** to complete, depending on the speed of your microSD card.

## Updates and Release Channels

Pedals update over the air from an apt repository this repo publishes, through the "Update packages" menu in recovery or with standard debian practices (e.g. `sudo apt-get update && sudo apt-get upgrade`).

If you followed the directions above, you're on the stable release channel. To try pre-release packages, change channels in the Recovery app (available via the System menu). See [`docs/OTA.md`](./docs/OTA.md) for more information on release channels.

## Contributing

[`AGENTS.md`](./AGENTS.md) is the front page for people and coding agents alike: how the repo fits together, its rules, and which doc to read before changing each part.

## Advanced topics

### Alternative installation: manual download + pistomp.conf

Download your chosen pi-Stomp OS release from the Releases section of this repository, then flash it using your preferred method. All customization is done via `pistomp.conf` on the boot partition after flashing:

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

### JACK settings after first boot

JACK parameters are always read from `/etc/default/jack` (written once by `firstboot.sh`, defaults filled by `jackdrc` at every boot). To change them:

```bash
sudo nano /etc/default/jack
# edit JACK_SAMPLE_RATE, JACK_PERIOD, JACK_DEVICE, etc.
sudo systemctl restart jack
```

Any key left empty in `/etc/default/jack` falls back to a per-model default in `jackdrc` — you only need to set what you want to override.

### Building an image from scratch

You need Docker and about 20 GB of free disk. On x86_64 Linux, also install `qemu-user-static` and `binfmt-support`.

```bash
./build-docker.sh -f && ./compress-img.sh
```

This takes 60–90 minutes and leaves a dated `.img.xz` in `deploy/`, which you flash like a release. It uses our published kernel and packages; [`docs/building.md`](./docs/building.md) covers changing either, and what to do when a build fails.

To change what goes into the image:

- **Default settings**: `stage2/05-pistomp/files/pistomp.conf`
- **Debian packages**: `stage*/*/00-packages`
- **Our own packages**: [`debpkgs/`](./debpkgs/README.md)
- **Sources and versions**: `debpkgs/<pkg>/source` and `config.sh`
- **pi-stomp**: `./build-package-docker.sh pi-stomp --source <your checkout>`
