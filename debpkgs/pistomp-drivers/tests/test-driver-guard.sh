#!/bin/sh
# Tests for files/driver-guard.sh. Run: dash debpkgs/pistomp-drivers/tests/test-driver-guard.sh
set -u
GUARD="$(cd "$(dirname "$0")/.." && pwd)/files/driver-guard.sh"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
fails=0

check() { # name, expected, actual
    if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: expected '$2', got '$3'"; fails=$((fails + 1)); fi
}

# A pedal with our modules and the kernel's, and only the da7213 in its device tree.
# Stubs append to $T/calls.
setup() {
    rm -rf "$T/m" "$T/dt" "$T/calls" "$T"/broken-* "$T/stale"
    mkdir -p "$T/m/6.18/updates/pistomp" "$T/m/6.18/kernel/sound" "$T/dt/i2c/codec" "$T/bin"
    for module in snd-soc-da7213 snd-soc-iqaudio-codec; do
        : > "$T/m/6.18/updates/pistomp/$module.ko.xz"
        : > "$T/m/6.18/kernel/sound/$module.ko.xz"
    done
    printf 'dlg,da7213\0' > "$T/dt/i2c/codec/compatible"
    : > "$T/calls"
    # modprobe fails while our module is enabled and $T/broken-<module> exists, and while
    # $T/stale exists: an index that still names a module we disabled. depmod clears that.
    cat > "$T/bin/modprobe" << EOF
#!/bin/sh
echo "modprobe \$*" >> "$T/calls"
[ -e "$T/stale" ] && exit 1
[ -e "$T/broken-\$1" ] && [ -e "$T/m/6.18/updates/pistomp/\$(echo "\$1" | tr _ -).ko.xz" ] && exit 1
exit 0
EOF
    printf '#!/bin/sh\necho "insmod $*" >> "%s/calls"\n' "$T" > "$T/bin/insmod"
    printf '#!/bin/sh\necho "depmod $*" >> "%s/calls"\nrm -f "%s/stale"\n' "$T" "$T" > "$T/bin/depmod"
    chmod +x "$T/bin/"*
}

run() {
    PISTOMP_MODULES="$T/m/6.18" PISTOMP_DEVICE_TREE="$T/dt" PISTOMP_MODPROBE="$T/bin/modprobe" \
        PISTOMP_INSMOD="$T/bin/insmod" PISTOMP_DEPMOD="$T/bin/depmod" sh "$GUARD" 2> "$T/log"
    status=$?
}
calls() { tr '\n' ';' < "$T/calls"; }
ours() { [ -e "$T/m/6.18/updates/pistomp/${1:-snd-soc-da7213}.ko.xz" ] && echo enabled || echo disabled; }
fit_iqaudio() { mkdir -p "$T/dt/sound"; printf 'iqaudio,iqaudio-codec\0' > "$T/dt/sound/compatible"; }

setup; run
check "good driver: only loads it" "modprobe snd_soc_da7213;" "$(calls)"
check "good driver: stays enabled" enabled "$(ours)"

setup; : > "$T/broken-snd_soc_da7213"; run
check "broken driver: stock, disable, reindex, load" \
    "modprobe snd_soc_da7213;insmod $T/m/6.18/kernel/sound/snd-soc-da7213.ko.xz;depmod 6.18;modprobe snd_soc_da7213;" "$(calls)"
check "broken driver: disabled for the next boot" disabled "$(ours)"
check "broken driver: boot goes on" 0 "$status"

setup; mv "$T/m/6.18/updates/pistomp/snd-soc-da7213.ko.xz" "$T/m/6.18/updates/pistomp/snd-soc-da7213.ko.xz.disabled"; run
check "after a fallback: only loads the kernel's" "modprobe snd_soc_da7213;" "$(calls)"

setup; mv "$T/m/6.18/updates/pistomp/snd-soc-da7213.ko.xz" "$T/m/6.18/updates/pistomp/snd-soc-da7213.ko.xz.disabled"; : > "$T/stale"; run
check "fallback cut short last boot: finishes it" \
    "modprobe snd_soc_da7213;insmod $T/m/6.18/kernel/sound/snd-soc-da7213.ko.xz;depmod 6.18;modprobe snd_soc_da7213;" "$(calls)"

setup; printf 'cirrus,wm8731\0' > "$T/dt/i2c/codec/compatible"; run
check "another HAT: nothing loaded" "" "$(calls)"

setup; rm "$T/m/6.18/updates/pistomp/snd-soc-da7213.ko.xz"; run
check "no module of ours: nothing loaded" "" "$(calls)"

setup; : > "$T/broken-snd_soc_da7213"; chmod 555 "$T/m/6.18/updates/pistomp"; run
[ "$(id -u)" = 0 ] || check "read-only disk: stock still loaded" yes "$(grep -q '^insmod' "$T/calls" && echo yes)"
check "read-only disk: boot goes on" 0 "$status"
chmod 755 "$T/m/6.18/updates/pistomp"

setup; fit_iqaudio; run
check "IQaudio codec: loads both" "modprobe snd_soc_da7213;modprobe snd_soc_iqaudio_codec;" "$(calls)"

setup; fit_iqaudio; : > "$T/broken-snd_soc_iqaudio_codec"; run
check "broken iqaudio: only its stock is used" \
    "modprobe snd_soc_da7213;modprobe snd_soc_iqaudio_codec;insmod $T/m/6.18/kernel/sound/snd-soc-iqaudio-codec.ko.xz;depmod 6.18;modprobe snd_soc_iqaudio_codec;" "$(calls)"
check "broken iqaudio: disabled" disabled "$(ours snd-soc-iqaudio-codec)"
check "broken iqaudio: da7213 stays enabled" enabled "$(ours)"

setup; fit_iqaudio; : > "$T/broken-snd_soc_da7213"; run
check "broken da7213: iqaudio still loaded" \
    "modprobe snd_soc_da7213;insmod $T/m/6.18/kernel/sound/snd-soc-da7213.ko.xz;depmod 6.18;modprobe snd_soc_da7213;modprobe snd_soc_iqaudio_codec;" "$(calls)"
check "broken da7213: iqaudio stays enabled" enabled "$(ours snd-soc-iqaudio-codec)"

[ "$fails" = 0 ] || exit 1
