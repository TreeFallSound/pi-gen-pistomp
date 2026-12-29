#!/bin/bash
# Build pistomp-wifi .deb — brcmfmac modprobe override, hotspot helpers and network name fixes.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="pistomp-wifi"
VERSION="$(dpkg-parsechangelog -l "${SCRIPT_DIR}/debian/changelog" -S Version)"

cache_check

DEB_DIR="${SCRIPT_DIR}/debian/${PKG}"
rm -rf "${DEB_DIR}"
mkdir -p "${DEB_DIR}/DEBIAN"
mkdir -p "${DEB_DIR}/etc/modprobe.d"
mkdir -p "${DEB_DIR}/usr/lib/pistomp-wifi"
mkdir -p "${DEB_DIR}/usr/lib/systemd/system/avahi-daemon.service.d"

stage_control "${SCRIPT_DIR}/debian/control" "${DEB_DIR}/DEBIAN/control"
cp "${SCRIPT_DIR}/debian/conffiles" "${DEB_DIR}/DEBIAN/conffiles"
cp "${SCRIPT_DIR}/debian/postinst" "${DEB_DIR}/DEBIAN/postinst"
cp "${SCRIPT_DIR}/debian/postrm" "${DEB_DIR}/DEBIAN/postrm"
chmod 755 "${DEB_DIR}/DEBIAN/postinst" "${DEB_DIR}/DEBIAN/postrm"

install -m 644 "${SCRIPT_DIR}/files/rpi-brcmfmac.conf" "${DEB_DIR}/etc/modprobe.d/rpi-brcmfmac.conf"
install -m 644 "${SCRIPT_DIR}/files/hotspot-lib.sh" "${DEB_DIR}/usr/lib/pistomp-wifi/hotspot-lib.sh"
install -m 755 "${SCRIPT_DIR}/files/enable_wifi_hotspot.sh" "${DEB_DIR}/usr/lib/pistomp-wifi/enable_wifi_hotspot.sh"
install -m 755 "${SCRIPT_DIR}/files/disable_wifi_hotspot.sh" "${DEB_DIR}/usr/lib/pistomp-wifi/disable_wifi_hotspot.sh"
install -m 755 "${SCRIPT_DIR}/files/wifi-check.sh" "${DEB_DIR}/usr/lib/pistomp-wifi/wifi-check.sh"
install -m 755 "${SCRIPT_DIR}/files/hotspot.sh" "${DEB_DIR}/usr/lib/pistomp-wifi/hotspot.sh"
install -m 644 "${SCRIPT_DIR}/files/wifi-check.service" "${DEB_DIR}/usr/lib/systemd/system/wifi-check.service"
install -m 644 "${SCRIPT_DIR}/files/wifi-hotspot.service" "${DEB_DIR}/usr/lib/systemd/system/wifi-hotspot.service"
install -m 755 "${SCRIPT_DIR}/files/avahi-start.sh" "${DEB_DIR}/usr/lib/pistomp-wifi/avahi-start.sh"
install -m 644 "${SCRIPT_DIR}/files/avahi-daemon.conf" "${DEB_DIR}/usr/lib/systemd/system/avahi-daemon.service.d/pistomp-wifi.conf"
install -m 755 "${SCRIPT_DIR}/files/avahi-name.sh" "${DEB_DIR}/usr/lib/pistomp-wifi/avahi-name.sh"
install -m 644 "${SCRIPT_DIR}/files/avahi-name.service" "${DEB_DIR}/usr/lib/systemd/system/avahi-name.service"
install -m 644 "${SCRIPT_DIR}/files/avahi-name.timer" "${DEB_DIR}/usr/lib/systemd/system/avahi-name.timer"

dpkg-deb --build --root-owner-group "${DEB_DIR}" "${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"

echo "==> Built ${PKG} → ${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"
