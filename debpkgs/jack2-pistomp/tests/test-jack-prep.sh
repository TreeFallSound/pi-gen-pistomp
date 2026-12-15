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

prep() {
    PISTOMP_JACK_DEFAULTS="$C/jack" PISTOMP_ASOUND="$A" PISTOMP_RUN_DIR="$R" PISTOMP_STATE_DIR="$S" \
        PISTOMP_HAT_STATES="$C/hats" PISTOMP_MODPROBE="$C/bin/modprobe" PISTOMP_BOOT_WAIT="${WAIT:-0}" sh "$HERE/../debian/extra/jack-prep" 2> /dev/null
}

get() { sed -n "s/^$1=//p" "$R/jack-backend"; }
flat() { tr '\n' ' ' < "$1" | sed 's/ $//'; }

# The HAT (by index or by id), and device strings that must never fall back or load a module.
for dev in hw:0 hw:1 hw:CARD=1 hw:1,0 plughw:CARD=UR22C hw:IQaudIOCODEC hw:CARD=IQaudIOCODEC,DEV=0 "hw:CARD=a b" hw:CARD=../x; do
    new_case odd "$dev"; prep
    check "[$dev] external" 0 "$(get EXTERNAL)"
    check "[$dev] driver file empty" 0 "$(wc -c < "$R/jack-driver" | tr -d ' ')"
    check "[$dev] no module load" no "$([ -e "$C/modprobe.log" ] && echo yes || echo no)"
done

# Every spelling of the id names the same external card.
for dev in hw:CARD=UR22C hw:CARD=UR22C,DEV=0 hw:UR22C hw:UR22C,0; do
    new_case spelling "$dev"; prep
    check "[$dev] external card" "1 UR22C loopback" "$(get EXTERNAL) $(get CARD_ID) $(get BACKEND)"
done

# Present: counts are the largest altset, cached for the next absence.
new_case present hw:UR22C,0; add_card; prep
check "present" "alsa 1 UR22C Steinberg UR22C 8 4" \
    "$(get BACKEND) $(get EXTERNAL) $(get CARD_ID) $(get CARD_NAME) $(get CAPTURE) $(get PLAYBACK)"
check "present cache" "CAPTURE=8 PLAYBACK=4 NAME=Steinberg UR22C" "$(flat "$S/UR22C")"

# Absent: loopback with the cached counts (clamped to snd-aloop's 32), 2x2 when never seen.
new_case absent hw:CARD=UR22C; mkdir -p "$S"
printf 'CAPTURE=40\nPLAYBACK=2\nNAME=Steinberg UR22C\n' > "$S/UR22C"; prep
check "absent" "loopback 32 2 Steinberg UR22C" "$(get BACKEND) $(get CAPTURE) $(get PLAYBACK) $(get CARD_NAME)"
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
