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
# This only opens the devices: no ioctl, no transfer, no GPIO. The speed, mode
# and pins stay with the processes that drive the bus.
set -eu
exec 3<>/dev/spidev0.0 4<>/dev/spidev0.1
exec sleep infinity
