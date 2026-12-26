#!/bin/sh
# Once per pedal: move the IQaudio codec off two levels we used to ship. Pedals keep their own
# mixer state, so a better iqaudiocodec.state never reaches them.
#
# Not done in postinst: pi-stomp saves the live mixer, which would undo an edit to the saved
# state, and changing the live mixer there would jump the volume mid-set.
set -u

CARD=IQaudIOCODEC
ASOUND="${PISTOMP_ASOUND:-/proc/asound}"
STATE_FILE="${PISTOMP_ALSA_STATE:-/var/lib/alsa/asound.state}"
MARKER="${PISTOMP_LEVELS_MARKER:-/var/lib/pistomp-audio/codec-levels-1}"

log() {
    echo "codec-levels: $*"
}

get() {
    amixer -c "$CARD" cget "name=$1" 2> /dev/null | sed -n 's/^ *: values=//p'
}

# move <control> <shipped> <new>: leaves any other value alone, because the player chose it.
move() {
    now="$(get "$1")"
    if [ "$now" != "$2" ]; then
        log "$1 is '$now', not our old default; left alone"
        return 0
    fi
    amixer -q -c "$CARD" cset "name=$1" "$3" > /dev/null
    [ "$(get "$1")" = "$3" ] || { log "$1 did not change"; return 1; }
    log "$1: $2 -> $3"
}

[ -e "$MARKER" ] && exit 0
[ -e "$ASOUND/$CARD" ] || exit 0

# udev restores the saved state when the card appears; let it finish first.
udevadm settle --timeout=10

# +1.5 dB clipped anything above -1.5 dBFS. 112 is 0 dB.
move "DAC Volume" 114,114 112,112 || exit 0
# Change input gain where the wave crosses zero, so it does not click.
move "Aux ZC Switch" off,off on,on || exit 0

if alsactl --no-ucm -f "$STATE_FILE" store "$CARD"; then
    mkdir -p "$(dirname "$MARKER")" && : > "$MARKER"
else
    log "could not save the mixer; trying again next boot"
fi
exit 0
