#!/usr/bin/env python3
"""Tell a HAT whose probe has failed from one that is still probing.

The HAT's overlay creates a platform device for the sound card (``<soc>:sound``) and an
I2C client for each codec. When the chip on the board is not the one the overlay names,
or there is no HAT, the codec driver's probe fails at once ("probe with driver pcm512x
failed with error -121") and the sound card defers forever, waiting for a codec that
will never bind. pcm-check and jack-prep stop waiting for the card as soon as this says
so, instead of running out their timers.

Once udev's queue is empty (coldplug has loaded every driver it will), the HAT has
failed when:

- there is no sound device: no HAT overlay is enabled. The firmware applies overlays
  before Linux starts, and the kernel creates their devices early in boot, so none can
  appear later;
- the sound device is unbound and not deferred: its own probe returned an error; or
- the sound device is deferred and a codec's I2C client is unbound and not deferred:
  the codec's probe failed.

Anything else is pending, and the caller keeps its timer: a bound card, udev still
busy, or, with a sound device, no devices_deferred to read (no debugfs, or not root).
A device being re-probed drops off the deferred list for a moment, so callers act only
on two failed readings in a row.

As a program: prints the reason and exits 0 when the HAT has failed, else exits 1.
"""

import glob
import os
import re
import subprocess
import sys

PLATFORM_DEVICES = "/sys/bus/platform/devices"
I2C_DEVICES = "/sys/bus/i2c/devices"
DEFERRED = "/sys/kernel/debug/devices_deferred"
I2C_CLIENT = re.compile(r"\d+-[0-9a-f]{4}$")


def bound(dev):
    return os.path.exists(os.path.join(dev, "driver"))


def deferred():
    """Names of the devices waiting for a deferred probe; None when unreadable."""
    try:
        with open(DEFERRED) as f:
            return {line.split()[0] for line in f if line.split()}
    except OSError:
        return None


def udev_settled():
    try:
        done = subprocess.run(["udevadm", "settle", "--timeout=0"], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def failure():
    """Why the HAT's sound card can never appear, or None while it still might."""
    sound = sorted(glob.glob(PLATFORM_DEVICES + "/*:sound"))
    if any(bound(dev) for dev in sound) or not udev_settled():
        return None
    if not sound:
        return "no HAT overlay is enabled"
    waiting = deferred()
    if waiting is None:
        return None
    for dev in sound:
        name = os.path.basename(dev)
        if name not in waiting:
            return "%s failed to probe" % name
    for client in sorted(glob.glob(I2C_DEVICES + "/*")):
        base = os.path.basename(client)
        if I2C_CLIENT.match(base) and not bound(client) and base not in waiting:
            try:
                with open(os.path.join(client, "name")) as f:
                    chip = f.read().strip()
            except OSError:
                chip = "codec"
            return "the overlay's %s at %s did not answer" % (chip, base)
    return None


if __name__ == "__main__":
    reason = failure()
    if reason:
        print(reason)
    sys.exit(0 if reason else 1)
