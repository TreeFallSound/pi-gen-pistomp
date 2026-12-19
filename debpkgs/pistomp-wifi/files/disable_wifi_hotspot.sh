#!/bin/bash

source /usr/lib/pistomp-wifi/hotspot-lib.sh

nmcli connection down "$HOTSPOT_PROFILE" 2>/dev/null || true
