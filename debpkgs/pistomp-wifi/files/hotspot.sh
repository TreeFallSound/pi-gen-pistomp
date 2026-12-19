#!/bin/bash
# Changes the setup hotspot's SSID and password.
# Usage: sudo ~/extras/hotspot.sh [show|set <ssid> <password>|reset]
set -euo pipefail

source /usr/lib/pistomp-wifi/hotspot-lib.sh

usage() {
    echo "Usage: $0 [show|set <ssid> <password>|reset]" >&2
    exit 1
}

if [ "$EUID" -ne 0 ]; then
    echo "Please run as root" >&2
    exit 1
fi

validate_credentials() {
    local ssid="$1"
    local psk="$2"
    local ssid_len
    local psk_len

    ssid_len="$(printf '%s' "$ssid" | wc -c)"
    psk_len="$(printf '%s' "$psk" | wc -c)"
    if [ "$ssid_len" -lt 1 ] || [ "$ssid_len" -gt 32 ]; then
        echo "SSID must be 1 to 32 bytes." >&2
        exit 1
    fi
    if [ "$psk_len" -lt 8 ] || [ "$psk_len" -gt 63 ]; then
        echo "Password must be 8 to 63 bytes." >&2
        exit 1
    fi
}

apply_credentials() {
    local ssid="$1"
    local psk="$2"

    ensure_hotspot_profile
    nmcli connection modify "$HOTSPOT_PROFILE" \
        802-11-wireless.ssid "$ssid" \
        wifi-sec.key-mgmt wpa-psk \
        wifi-sec.psk "$psk"
    if nmcli -t -f NAME connection show --active | grep -Fxq "$HOTSPOT_PROFILE"; then
        nmcli connection down "$HOTSPOT_PROFILE"
        nmcli connection up "$HOTSPOT_PROFILE"
    fi
}

show_credentials() {
    local ssid
    local psk

    ensure_hotspot_profile
    ssid="$(nmcli -g 802-11-wireless.ssid connection show "$HOTSPOT_PROFILE")"
    psk="$(nmcli -s -g 802-11-wireless-security.psk connection show "$HOTSPOT_PROFILE")"
    printf 'SSID: %s\nPassword: %s\n' "$ssid" "$psk"
}

case "${1:-}" in
    show)
        [ "$#" -eq 1 ] || usage
        show_credentials
        ;;
    set)
        [ "$#" -eq 3 ] || usage
        validate_credentials "$2" "$3"
        apply_credentials "$2" "$3"
        ;;
    reset)
        [ "$#" -eq 1 ] || usage
        apply_credentials "$HOTSPOT_SSID" "$HOTSPOT_PSK"
        ;;
    *)
        usage
        ;;
esac
