#!/bin/sh
# Hold the LCD (spidev0.0) and ADC (spidev0.1) devices open for the whole boot.
#
# spidev allocates a device's transfer buffers when its open count goes from 0
# to 1 and frees them when it returns to 0. With spidev.bufsiz=163840 each
# buffer is a 256 KB contiguous block, and every device needs two. On a 512 MB
# Pi 3 those blocks can be gone after a package upgrade, so the app fails with
# ENOMEM when it reopens the devices after recovery. Holding both open from
# early boot allocates the four blocks once, while memory is unfragmented, and
# every later open reuses them.
#
# The holder is PID 1, not this script: it opens both devices, hands the fds
# to the unit's fd store and exits. No process of ours can die and close them,
# and the store survives daemon-reload, daemon-reexec and a restart of the
# unit. Only stopping the unit (or a reboot) closes them.
#
# This only opens the devices: no ioctl, no transfer, no GPIO. The speed, mode
# and pins stay with the processes that drive the bus.
set -eu

# A restart gets the stored fds back in LISTEN_FDS: they are already held, and
# storing them again would only duplicate them.
if [ -n "${LISTEN_FDS:-}" ]; then
    exit 0
fi

exec 3<>/dev/spidev0.0 4<>/dev/spidev0.1
# exec, so the message comes from the unit's main PID (NotifyAccess=main).
# systemd-notify waits until PID 1 has taken the fds before it exits.
exec systemd-notify --fd=3 --fd=4 --fdname=spidev FDSTORE=1
