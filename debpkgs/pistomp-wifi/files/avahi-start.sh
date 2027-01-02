#!/bin/sh
# Starts avahi with publish-aaaa-on-ipv4=no, unless the owner chose a value in /etc.
# Otherwise avahi can mistake its own probe for another pedal when its IPv6 address changes,
# and rename this one to pistomp-2: https://github.com/avahi/avahi/issues/117
CONF="${PISTOMP_AVAHI_CONF:-/etc/avahi/avahi-daemon.conf}"
RUN="${PISTOMP_WIFI_RUN:-/run/pistomp-wifi}"
AVAHI="${PISTOMP_AVAHI:-/usr/sbin/avahi-daemon}"

if ! grep -Eq '^[[:space:]]*publish-aaaa-on-ipv4[[:space:]]*=' "$CONF" &&
    mkdir -p "$RUN" &&
    awk '{ print } /^\[publish\]/ { print "publish-aaaa-on-ipv4=no" }' "$CONF" > "$RUN/avahi-daemon.conf" &&
    grep -q '^publish-aaaa-on-ipv4=no$' "$RUN/avahi-daemon.conf"; then
    set -- -f "$RUN/avahi-daemon.conf"
fi
exec "$AVAHI" -s "$@"
