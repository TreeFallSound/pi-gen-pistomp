#!/bin/sh
# Tests for debian/extra/jack-prep and its use in jackdrc. Run: sh tests/test-jack-prep.sh
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(mktemp -d)"
trap 'rm -rf "$ROOT"' EXIT
fail=0

check() { # name expected actual
    [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2] got [$3]" >&2; fail=1; }
}

# Fresh sandbox: defaults file naming device $2, an empty /proc/asound, a fake modprobe.
new_case() {
    C="$ROOT/$1"; A="$C/asound"; R="$C/run"; S="$C/state"
    mkdir -p "$A" "$C/bin" "$C/hats"
    : > "$C/hat-fallback"
    printf 'state.IQaudIOCODEC {\n}\n' > "$C/hats/iqaudiocodec.state"
    printf 'JACK_SAMPLE_RATE="48000"\nJACK_DEVICE="%s"\n' "$2" > "$C/jack"
    printf '#!/bin/sh\necho "$*" >> %s/modprobe.log\n[ "${FAKE_MODPROBE_FAILS:-0}" = 1 ] && exit 1\nmkdir -p %s/card7; ln -sfn card7 %s/Probe\n' \
        "$C" "$A" "$A" > "$C/bin/modprobe"
    chmod +x "$C/bin/modprobe"
}

# A UR22C-like USB card with two altsets each way: JACK opens the larger one.
add_card() {
    mkdir -p "$A/card1"
    printf ' 1 [UR22C          ]: USB-Audio - Steinberg UR22C\n' > "$A/cards"
    printf 'Dev : USB Audio\n\nPlayback:\n  Channels: 2\n  Channels: 4\n\nCapture:\n  Channels: 2\n  Channels: 8\n' > "$A/card1/stream0"
    ln -sfn card1 "$A/UR22C"
}

add_hat() {
    mkdir -p "$A/card0"
    ln -sfn card0 "$A/IQaudIOCODEC"
}

prep() {
    PISTOMP_JACK_DEFAULTS="$C/jack" PISTOMP_ASOUND="$A" PISTOMP_RUN_DIR="$R" PISTOMP_STATE_DIR="$S" \
        PISTOMP_HAT_STATES="$C/hats" PISTOMP_HAT_FALLBACK="$C/hat-fallback" PISTOMP_MODPROBE="$C/bin/modprobe" PISTOMP_BOOT_WAIT="${WAIT:-0}" PISTOMP_HAT_PROBE="${PROBE:-$C/no-probe}" sh "$HERE/../debian/extra/jack-prep" 2> /dev/null
}

get() { sed -n "s/^$1=//p" "$R/jack-backend"; }
flat() { tr '\n' ' ' < "$1" | sed 's/ $//'; }

untouched() { # name
    check "[$1] external" 0 "$(get EXTERNAL)"
    check "[$1] backend" "alsa " "$(get BACKEND) $(get REASON)"
    check "[$1] driver file empty" 0 "$(wc -c < "$R/jack-driver" | tr -d ' ')"
    check "[$1] no module load" no "$([ -e "$C/modprobe.log" ] && echo yes || echo no)"
}

# The HAT, by index or by id, when it is present.
for dev in hw:0 hw:0,0 hw:CARD=0 hw:IQaudIOCODEC hw:CARD=IQaudIOCODEC,DEV=0; do
    new_case hat "$dev"; add_hat; prep; untouched "$dev"
done

# Device strings that must never fall back or load a module.
for dev in hw:1 hw:CARD=1 hw:1,0 plughw:CARD=UR22C plughw:0 "hw:CARD=a b" hw:CARD=../x; do
    new_case odd "$dev"; prep; untouched "$dev"
done

# No HAT card (a wrong or missing HAT): a 2x2 loopback, not an external card.
for dev in hw:0 hw:0,0 hw:CARD=IQaudIOCODEC; do
    new_case nohat "$dev"; prep
    check "[$dev] hat missing" "loopback hat-missing 0  2 2" \
        "$(get BACKEND) $(get REASON) $(get EXTERNAL) $(get CARD_ID) $(get CAPTURE) $(get PLAYBACK)"
    check "[$dev] hat missing jackd args" "JACK_PCM='hw:CARD=Probe,DEV=0' JACK_CHANNELS='-i 2 -o 2'" "$(flat "$R/jack-driver")"
done

# Another card at index 0 is not the HAT.
new_case usb0 hw:0; mkdir -p "$A/card0"; ln -sfn card0 "$A/UR22C"; prep
check "usb card at index 0" "loopback hat-missing" "$(get BACKEND) $(get REASON)"

# Without pistomp-audio's HAT states there is no HAT check.
new_case nostates hw:0; rm -r "$C/hats"; prep; untouched "no HAT states"

# Without a pi-stomp that handles hat-missing, a missing HAT goes through: jackd fails, recovery starts.
for dev in hw:0 hw:CARD=IQaudIOCODEC; do
    new_case nomarker "$dev"; rm "$C/hat-fallback"; prep; untouched "[$dev] no hat-fallback marker"
done

# The HAT that appears during the first start's wait is used.
new_case hatwait hw:0
( sleep 1; add_hat ) &
WAIT=5 prep; wait
check "HAT found during wait" "alsa " "$(get BACKEND) $(get REASON)"

# A HAT whose probe failed (pistomp-audio's probe says so) ends the first start's wait early;
# one that is still probing keeps it.
new_case hatfailed hw:0
printf '#!/bin/sh\necho x >> %s/probe.log\nexit 0\n' "$C" > "$C/probe"; chmod +x "$C/probe"
t0=$(date +%s); WAIT=8 PROBE="$C/probe" prep; t1=$(date +%s)
check "failed HAT falls back" "loopback hat-missing" "$(get BACKEND) $(get REASON)"
check "failed HAT does not wait out the timer" yes "$([ $((t1 - t0)) -le 2 ] && echo yes || echo no)"
check "failed HAT read twice" 2 "$(wc -l < "$C/probe.log" | tr -d ' ')"
new_case hatpending hw:0
printf '#!/bin/sh\nexit 1\n' > "$C/probe"; chmod +x "$C/probe"
( sleep 1; add_hat ) &
WAIT=5 PROBE="$C/probe" prep; wait
check "pending HAT found during wait" "alsa " "$(get BACKEND) $(get REASON)"
# An external card's wait never asks the HAT probe.
new_case extprobe hw:CARD=UR22C
printf '#!/bin/sh\necho x >> %s/probe.log\nexit 0\n' "$C" > "$C/probe"; chmod +x "$C/probe"
( sleep 1; add_card ) &
WAIT=5 PROBE="$C/probe" prep; wait
check "external wait ignores the HAT probe" "alsa no" "$(get BACKEND) $([ -e "$C/probe.log" ] && echo yes || echo no)"

# Every spelling of the id names the same external card.
for dev in hw:CARD=UR22C hw:CARD=UR22C,DEV=0 hw:UR22C hw:UR22C,0; do
    new_case spelling "$dev"; prep
    check "[$dev] external card" "1 UR22C loopback" "$(get EXTERNAL) $(get CARD_ID) $(get BACKEND)"
done

# Present: counts are the largest altset, cached for the next absence.
new_case present hw:UR22C,0; add_card; prep
check "present" "alsa 1 UR22C Steinberg UR22C 8 4 " \
    "$(get BACKEND) $(get EXTERNAL) $(get CARD_ID) $(get CARD_NAME) $(get CAPTURE) $(get PLAYBACK) $(get REASON)"
check "present cache" "CAPTURE=8 PLAYBACK=4 NAME=Steinberg UR22C" "$(flat "$S/UR22C")"

# Absent: loopback with the cached counts (clamped to snd-aloop's 32), 2x2 when never seen.
new_case absent hw:CARD=UR22C; mkdir -p "$S"
printf 'CAPTURE=40\nPLAYBACK=2\nNAME=Steinberg UR22C\n' > "$S/UR22C"; prep
check "absent" "loopback absent 32 2 Steinberg UR22C" "$(get BACKEND) $(get REASON) $(get CAPTURE) $(get PLAYBACK) $(get CARD_NAME)"
check "absent jackd args" "JACK_PCM='hw:CARD=Probe,DEV=0' JACK_CHANNELS='-i 32 -o 2'" "$(flat "$R/jack-driver")"
check "absent modprobe" "-q snd-aloop index=7 id=Probe" "$(cat "$C/modprobe.log")"
new_case unseen hw:CARD=Helix; prep
check "unseen counts" "2 2" "$(get CAPTURE) $(get PLAYBACK)"
new_case nomod hw:CARD=UR22C; FAKE_MODPROBE_FAILS=1 prep
check "loopback that fails to load is fatal" 1 $?

# Boot wait: a card that appears during the first start's wait is used; a later start never waits.
new_case wait hw:CARD=UR22C
( sleep 1; add_card ) &
WAIT=5 prep; wait
check "card found during wait" alsa "$(get BACKEND)"
rm "$A/UR22C"
t0=$(date +%s); WAIT=5 prep; t1=$(date +%s)
check "later start falls back" loopback "$(get BACKEND)"
check "later start does not wait" yes "$([ $((t1 - t0)) -le 1 ] && echo yes || echo no)"

# jackdrc passes what jack-prep chose, and JACK_DEVICE untouched when jack-prep did not run.
jackdrc() {
    printf '#!/bin/sh\necho "$@"\n' > "$C/bin/jackd"; chmod +x "$C/bin/jackd"
    sed -e "s|/usr/bin/jackd|$C/bin/jackd|" -e "s|/run/pistomp|$R|g" -e "s|/etc/default/jack|$C/jack|g" \
        "$HERE/../debian/extra/jackdrc" | sh
}
new_case drc hw:CARD=UR22C; prep
case "$(jackdrc)" in *"-d alsa -d hw:CARD=Probe,DEV=0 -i 2 -o 2 -r 48000 "*) ;; *) check "jackdrc loopback" ok bad ;; esac
rm -rf "$R"
case "$(jackdrc)" in *"-d alsa -d hw:CARD=UR22C -r 48000 "*) ;; *) check "jackdrc without jack-prep" ok bad ;; esac

[ "$fail" = 0 ] && echo "all passed"
exit "$fail"
