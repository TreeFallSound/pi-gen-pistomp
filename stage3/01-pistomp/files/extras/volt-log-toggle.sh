#!/bin/bash
# Logs the Pi 5 5V input rail to the journal (journalctl -t volt-log): each
# sample below 4.70V, and the min/max of each minute.
#
# Usage: ./volt-log-toggle.sh [on|off]

set -euo pipefail

UNIT=/etc/systemd/system/pistomp-volt-log.service

run() {
    echo "boot rsts=0x$(od -An -tx4 --endian=big /proc/device-tree/chosen/bootloader/rsts | tr -d ' ')"
    while :; do
        vcgencmd pmic_read_adc EXT5V_V
        sleep 0.5
    # mawk block-buffers a pipe without -W interactive.
    done | mawk -W interactive -F= '{
        v = $2 + 0
        if (n == 0 || v < mn) mn = v
        if (n == 0 || v > mx) mx = v
        if (v < 4.70) printf "<4>sag %.3fV\n", v
        if (++n == 120) { printf "min %.3fV max %.3fV\n", mn, mx; n = 0 }
        fflush()
    }'
}

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 [on|off]"
    exit 1
fi

if [[ "$1" == "run" ]]; then
    run
    exit
fi

if [ "$EUID" -ne 0 ]; then
    echo "Please run as root"
    exit 1
fi

case "$1" in
    on)
        cat > "$UNIT" <<EOF
[Unit]
Description=Log the 5V input rail

[Service]
ExecStart=$(readlink -f "$0") run
SyslogIdentifier=volt-log
Nice=19
Restart=always

[Install]
WantedBy=multi-user.target
EOF
        systemctl daemon-reload
        systemctl enable --now pistomp-volt-log
        ;;
    off)
        systemctl disable --now pistomp-volt-log 2>/dev/null || true
        rm -f "$UNIT"
        systemctl daemon-reload
        ;;
    *)
        echo "Usage: $0 [on|off]"
        exit 1
        ;;
esac
