#!/bin/bash
case "$1" in
    poweroff|halt)
        # `screen` arrived in lcd-splash 1.0-23; fall back to the 1.0 image form.
        /usr/bin/lcd-splash screen poweroff ||
            /usr/bin/lcd-splash /usr/share/pistomp/splash/splash-poweroff.rgb565 "Safe to power off"
        ;;
esac
