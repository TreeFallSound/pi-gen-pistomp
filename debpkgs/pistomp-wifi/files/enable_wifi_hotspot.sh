#!/bin/bash
set -e

source /usr/lib/pistomp-wifi/hotspot-lib.sh

ensure_hotspot_profile
nmcli connection up "$HOTSPOT_PROFILE"
