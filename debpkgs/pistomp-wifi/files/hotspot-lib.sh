HOTSPOT_PROFILE="pistomp-hotspot"
HOTSPOT_SSID="pistomp"
HOTSPOT_PSK="pistompwifi"
HOTSPOT_IFACE="wlan0"

hotspot_profile_exists() {
    nmcli connection show "$HOTSPOT_PROFILE" >/dev/null 2>&1
}

ensure_hotspot_profile() {
    if hotspot_profile_exists; then
        return 0
    fi
    nmcli connection add type wifi ifname "$HOTSPOT_IFACE" con-name "$HOTSPOT_PROFILE" \
        autoconnect no ssid "$HOTSPOT_SSID" mode ap \
        -- wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$HOTSPOT_PSK" \
        ipv4.method shared
}
