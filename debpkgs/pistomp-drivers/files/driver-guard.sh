#!/bin/sh
# Load each driver pistomp-drivers replaces, and go back to the kernel's own copy if ours
# fails. Without a codec driver there is no sound card, so JACK and the whole UI stay down.
set -u

MODULES="${PISTOMP_MODULES:-/usr/lib/modules/$(uname -r)}"
DEVICE_TREE="${PISTOMP_DEVICE_TREE:-/proc/device-tree}"
MODPROBE="${PISTOMP_MODPROBE:-modprobe}"
INSMOD="${PISTOMP_INSMOD:-insmod}"
DEPMOD="${PISTOMP_DEPMOD:-depmod}"

log() {
    echo "driver-guard: $*" >&2
}

# guard <module> <compatible>: skip a driver whose chip is not fitted.
guard() {
    file="$(echo "$1" | tr _ -).ko.xz"
    ours="$MODULES/updates/pistomp/$file"
    # .disabled: an earlier fallback, which may have lost power before depmod finished.
    [ -e "$ours" ] || [ -e "$ours.disabled" ] || return 0
    grep -rqs --include=compatible "$2" "$DEVICE_TREE/" || return 0

    if "$MODPROBE" "$1"; then
        log "$1 loaded"
        return 0
    fi

    log "$1 failed to load; using the kernel's own"
    # insmod by path first: it works even if the disk is read-only.
    stock="$(find "$MODULES/kernel" -name "$file" 2> /dev/null | head -n 1)"
    [ -n "$stock" ] && "$INSMOD" "$stock"
    [ -e "$ours" ] && mv -f "$ours" "$ours.disabled"
    "$DEPMOD" "$(basename "$MODULES")"
    "$MODPROBE" "$1" || log "$1 does not load at all"
}

guard snd_soc_da7213 dlg,da721
guard snd_soc_iqaudio_codec iqaudio,iqaudio-codec
exit 0
