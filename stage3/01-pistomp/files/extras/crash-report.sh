#!/bin/bash
# Writes a crash report to send to the pi-Stomp team. Earlier boots appear only
# with persistent logging (journal-toggle.sh on); voltage history needs
# volt-log-toggle.sh on.
#
# Usage: ./crash-report.sh [boots]     (default 5)

set -uo pipefail

BOOTS="${1:-5}"
OUT="$HOME/crash-report-$(date +%Y%m%d-%H%M%S).txt"

section() { printf '\n===== %s =====\n' "$1"; }

report() {
    section "system"
    date
    uptime
    tr -d '\0' < /proc/device-tree/model; echo
    uname -a
    head -1 /boot/firmware/issue.txt
    grep -m1 '^version' "$HOME/pi-stomp/pyproject.toml"
    echo "bootloader $(vcgencmd bootloader_version | head -1)"
    echo "rsts=0x$(od -An -tx4 --endian=big /proc/device-tree/chosen/bootloader/rsts | tr -d ' ')"

    section "power"
    vcgencmd get_throttled
    vcgencmd measure_temp
    vcgencmd pmic_read_adc
    for f in /proc/device-tree/chosen/power/*; do
        [ "${f##*/}" = name ] || echo "${f##*/}=$(od -An -tx1 "$f" | tr -d ' \n')"
    done
    grep -vE '^[[:space:]]*(#|$)' /boot/firmware/config.txt
    vcgencmd bootloader_config | grep -vE '^(\[|#|$)'

    section "logging"
    if [ -d /var/log/journal ]; then echo "persistent journal: on"; else echo "persistent journal: OFF (only this boot is logged)"; fi
    echo "volt-log: $(systemctl is-active pistomp-volt-log)"
    systemd-analyze cat-config systemd/journald.conf | grep -E '^[A-Z]'

    section "usb"
    lsusb

    section "boots"
    journalctl --list-boots --no-pager

    section "this boot: failed units"
    systemctl --failed --no-legend

    section "this boot: warnings"
    journalctl -b 0 -q -p warning --no-pager | tail -150

    for b in $(journalctl --list-boots --no-pager | awk '$1 ~ /^-[0-9]+$/ {print $1}' | tail -n "$BOOTS"); do
        if journalctl -b "$b" -q -o cat _PID=1 -g '^Reached target .*(Shutdown|Power-Off|Reboot|Halt)' >/dev/null; then
            section "boot $b: clean shutdown"
        else
            section "boot $b: ABRUPT END"
        fi
        echo "undervoltage events: $(journalctl -b "$b" -q -k -o cat -g 'Undervoltage detected' | wc -l)"
        journalctl -b "$b" -q -t volt-log -o cat -g '^boot rsts'
        echo "--- volt-log tail"
        journalctl -b "$b" -q -t volt-log --no-pager | tail -20
        echo "--- warnings tail"
        journalctl -b "$b" -q -p warning --no-pager | tail -50
        echo "--- tail"
        journalctl -b "$b" -q --no-pager | tail -100
    done
}

report > "$OUT" 2>&1
grep -E '^(===== boot|persistent journal|rsts|throttled)' "$OUT"
echo
echo "Report written to $OUT"
