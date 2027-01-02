# Boot, network and system services

## First boot

`firstboot.sh` runs once from the boot partition. It expands the filesystem, applies `pistomp.conf`, writes `/etc/default/jack`, seeds the mixer, renames itself to `firstboot.done` and reboots. `jack.service` is ordered after it.

If the card was flashed with Raspberry Pi Imager's settings, `rpi-preseed` has already applied WiFi, hostname, password and SSH keys, and `firstboot.sh` leaves them alone. The proof is `/var/lib/rpi-preseed/applied`, not `rpi-preseed.toml`, which stays on the card either way.

## The `pistomp` user

The user must be called `pistomp`, with uid 1000. If Imager renamed it, `firstboot.sh` stops the boot with a message on the LCD. `FIRST_USER_NAME` in `config` does not make it configurable; these assume the name or the home directory:

- `firstboot.sh`, the sudoers file, `ps-run`, `banks.json` and the scripts in `~/extras`;
- the service units, and several `postinst` scripts, in `debpkgs/`;
- `modhandler.py`, `settings.py`, `relay.py` and `config/schema_v1.py` in pi-stomp, and `device.py` in pistomp-recovery.

`pistomp-usb-mount` and `stage2/01-sys-tweaks` assume uid 1000. #129 has a search that finds them, and what it would take to make the name configurable.

## SSH

Both rules come from real lockouts.

- **A host key always exists.** Only its uniqueness may depend on a boot step. The image ships with working keys, and `regenerate-ssh-host-keys.service` replaces them on first boot, before sshd starts. If that fails, the pedal keeps the shared keys and tries again next boot. The ssh units use `Wants=`, never `Requires=`.
- **Some login always works.** If sshd would refuse passwords and the user has no key, `firstboot.sh` turns passwords back on and says so on the LCD. It asks `sshd -T` for the effective settings, so it does not matter who wrote them. The drop-in is named `00-…` because sshd uses the first value it reads.

## Network

- **Wired:** DHCP with a 15 s timeout, and a link-local address so that a laptop can connect directly.
- **WiFi:** power saving and scan MAC randomisation are off.
- **Both at once:** `nm-dispatcher-multihome` gives each interface its own routing table. Without it the WiFi address stops answering when both are on the same subnet.
- **Hotspot:** `wifi-check.service` (`pistomp-wifi`) starts it if neither WiFi nor Ethernet is connected after boot.
- **Name:** avahi announces the pedal as `<hostname>.local`, and can mistake its own packets for another pedal and rename it to `<hostname>-2`. `pistomp-wifi` starts avahi with `publish-aaaa-on-ipv4=no`, which prevents most of these, unless `/etc/avahi/avahi-daemon.conf` sets it. `avahi-name.timer` checks every minute and asks for the name back once the addresses are stable. If another device really has the name, it stops until the next boot.

## Bluetooth

Off by default; pi-stomp's menu turns it on and pairs devices. `pistomp-bluetooth` only makes it possible, with a drop-in for `bluetooth.service`: `-E` enables BLE-MIDI, and `-P policy` stops the radio from connecting before pi-stomp has registered its pairing agent. On a Pi 3 or 4, `miniuart-bt` moves Bluetooth to the mini UART, so that DIN MIDI gets the good one.

## Clock

The pedal has no clock battery. systemd starts from the time saved in `/var/lib/systemd/timesync/clock`, which is normally updated only by a network sync or a clean shutdown. `pistomp-audio` therefore saves it every 10 minutes and at shutdown.

When the network corrects the clock, about 30 s after boot, every overdue timer fires at once. Drop-ins run `fstrim`, `logrotate`, `dpkg-db-backup` and `e2scrub_all` at idle priority, to keep them away from audio. Until the correction the journal shows the old time: use `journalctl -o short-monotonic` to debug a boot.

## Memory

`pistomp-memory` holds two fixes for the 512 MB Pi 3A+:

- **zram swap** starts before JACK, and replaces Raspberry Pi OS's own.
- **`spidev-hold`** opens the LCD and ADC devices in early boot and hands them to systemd to keep open. Each needs two 256 KB contiguous buffers, allocated on first open and freed on last close. Later in the boot memory is too fragmented, and pi-stomp failed with `ENOMEM` after a recovery cycle. In tests of that cycle it failed 2 times in 5 without the hold and 0 in 8 with it.
