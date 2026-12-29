#!/bin/sh
# Asks avahi for the pedal's name back after avahi renamed it: pistomp to pistomp-2, or
# pistomp-2 to pistomp-3.
# This runs every minute, so the usual case must not start another program.
CONF="${PISTOMP_AVAHI_CONF:-/etc/avahi/avahi-daemon.conf}"
RUN="${PISTOMP_WIFI_RUN:-/run/pistomp-wifi}"
PID_FILE="${PISTOMP_AVAHI_PID:-/run/avahi-daemon/pid}"
PROC="${PISTOMP_PROC:-/proc}"

# avahi's process title is "avahi-daemon: running [pistomp-2.local]".
renamed() {
    pid='' title='' name=''
    { read -r pid < "$PID_FILE" && read -r title < "$PROC/$pid/cmdline"; } 2>/dev/null
    case "$title" in *" running ["*) name="${title#*\[}" name="${name%%.*}" ;; esac
    if [ "$name" = "$host" ]; then return 1; fi
    case "$name" in "$stem"-[0-9]*) return 0 ;; esac
    return 1
}

read -r host < "$PROC/sys/kernel/hostname"
host="${host%%.*}"
case "${host##*-}" in *[!0-9]*) stem="$host" ;; *) stem="${host%-*}" ;; esac
if [ -z "$host" ] || ! renamed; then exit 0; fi
if grep -Eq '^[[:space:]]*host-name[[:space:]]*=' "$CONF"; then exit 0; fi
was="$name"

# Claiming the name while an address changes can lose it again.
tries=0
before="$(ip -br addr)"
while sleep 10; after="$(ip -br addr)"; [ "$before" != "$after" ]; do
    before="$after"
    tries=$((tries + 1))
    if [ "$tries" -ge 6 ]; then exit 0; fi
done
renamed || exit 0

busctl --quiet call org.freedesktop.Avahi / org.freedesktop.Avahi.Server SetHostName s "$host" || exit 0
sleep 5
if renamed; then
    # Another device really has the name. Asking again would take both off the network each time.
    mkdir -p "$RUN" && : > "$RUN/name-taken"
    echo "<4>another device is called $host.local, so this pedal is $name.local until the next boot"
else
    echo "<5>avahi had renamed this pedal to $was.local; it is $host.local again"
fi
