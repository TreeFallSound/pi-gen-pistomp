#!/bin/sh
# Tests for files/avahi-start.sh and files/avahi-name.sh. Run: dash debpkgs/pistomp-wifi/tests/test-avahi.sh
set -u
FILES="$(cd "$(dirname "$0")/.." && pwd)/files"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
fails=0

check() { # name, expected, actual
    if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: expected '$2', got '$3'"; fails=$((fails + 1)); fi
}
has() { grep -c "$1" "$T/log"; }

export PISTOMP_AVAHI_CONF="$T/conf" PISTOMP_WIFI_RUN="$T/run" PISTOMP_AVAHI="$T/bin/avahi" \
    PISTOMP_AVAHI_PID="$T/pid" PISTOMP_PROC="$T/proc" PATH="$T/bin:$PATH"

title() { printf 'avahi-daemon: %s [%s.local]\0' "$1" "$2" > "$T/proc/7/cmdline"; }

# A pedal called pistomp. Stubs append to $T/calls; busctl leaves avahi with the name in $T/after.
setup() {
    rm -rf "$T/run" "$T/addr"
    mkdir -p "$T/bin" "$T/proc/7" "$T/proc/sys/kernel"
    printf '[server]\nuse-ipv6=yes\n\n[publish]\n#publish-aaaa-on-ipv4=yes\npublish-workstation=yes\n' > "$T/conf"
    echo 7 > "$T/pid"; echo pistomp > "$T/proc/sys/kernel/hostname"; echo pistomp > "$T/after"
    title running pistomp
    : > "$T/calls"
    printf '#!/bin/sh\necho "$*"\n' > "$T/bin/avahi"
    printf '#!/bin/sh\necho "sleep $*" >> "%s/calls"\n' "$T" > "$T/bin/sleep"
    # The address changes on each call while $T/addr has lines left.
    printf '#!/bin/sh\necho ip >> "%s/calls"\n[ -s "%s/addr" ] && { wc -l < "%s/addr"; sed 1d "%s/addr" > "%s/addr2"; mv "%s/addr2" "%s/addr"; }\nexit 0\n' "$T" "$T" "$T" "$T" "$T" "$T" "$T" > "$T/bin/ip"
    printf '#!/bin/sh\necho "busctl $*" >> "%s/calls"\nprintf "avahi-daemon: running [%%s.local]\\0" "$(cat "%s/after")" > "%s/proc/7/cmdline"\n' "$T" "$T" "$T" > "$T/bin/busctl"
    chmod +x "$T/bin/"*
}
start() { dash "$FILES/avahi-start.sh" 2>/dev/null; }
name() { dash "$FILES/avahi-name.sh" > "$T/log" 2>&1; status=$?; }
asked() { grep -c '^busctl .*SetHostName s pistomp$' "$T/calls"; }

setup
check "start: uses our copy" "-s -f $T/run/avahi-daemon.conf" "$(start)"
check "start: copy adds one line" "> publish-aaaa-on-ipv4=no" "$(diff "$T/conf" "$T/run/avahi-daemon.conf" | grep '^[<>]')"
check "start: copy adds it to [publish]" "publish-aaaa-on-ipv4=no" "$(sed -n '/^\[publish\]/{n;p;}' "$T/run/avahi-daemon.conf")"
setup; echo 'publish-aaaa-on-ipv4 = yes' >> "$T/conf"
check "start: the owner's choice wins" "-s" "$(start)"
setup; rm "$T/conf"
check "start: no config, stock avahi" "-s" "$(start)"
setup; echo '[server]' > "$T/conf"
check "start: no [publish] section, stock avahi" "-s" "$(start)"
setup; : > "$T/run"
check "start: /run not writable, stock avahi" "-s" "$(start)"

setup; name
check "name: right name, starts nothing" "" "$(cat "$T/calls")"
setup; title running pistomp-2; name
check "name: renamed, asks once" 1 "$(asked)"
check "name: says so" 1 "$(has 'pistomp.local again')"
check "name: may ask again after a later rename" no "$([ -e "$T/run/name-taken" ] && echo yes || echo no)"
setup; title running pistomp-2; echo pistomp-2 > "$T/after"; name
check "name: a real conflict, asks once" 1 "$(asked)"
check "name: a real conflict, stops until reboot" yes "$([ -e "$T/run/name-taken" ] && echo yes || echo no)"
check "name: a real conflict, says so" 1 "$(has 'another device is called pistomp.local')"
setup; title running pistomp-2; printf 'a\nb\nc\n' > "$T/addr"; name
check "name: waits until the addresses are stable" "ip sleep 10 ip sleep 10 ip sleep 10 ip sleep 10 ip " "$(sed '/busctl/,$d' "$T/calls" | tr '\n' ' ')"
check "name: then asks" 1 "$(asked)"
setup; title running pistomp-2; printf 'a\nb\nc\nd\ne\nf\ng\nh\ni\n' > "$T/addr"; name
check "name: addresses never stable, tries next time" 0 "$(asked)"
setup; title running pistomp-2; echo 'host-name=pistomp' >> "$T/conf"; name
check "name: the owner's host-name, leaves it alone" 0 "$(asked)"
for t in "registering pistomp-2" "running pistomp-live" "running other-2"; do
    setup; title ${t% *} ${t#* }; name
    check "name: '$t', leaves it alone" 0 "$(asked)"
done
setup; echo pistomp-2 > "$T/proc/sys/kernel/hostname"; title running pistomp-2; name
check "name: a pedal called pistomp-2, starts nothing" "" "$(cat "$T/calls")"
setup; echo pistomp-2 > "$T/proc/sys/kernel/hostname"; title running pistomp-3; name
check "name: a pedal called pistomp-2 became -3, asks" 1 "$(grep -c 'SetHostName s pistomp-2$' "$T/calls")"
setup; rm "$T/pid"; name
check "name: avahi not running" "0 " "$status $(cat "$T/calls" "$T/log")"

[ "$fails" -eq 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
