#!/bin/bash
# Build pistomp-memory .deb — zram swap unit + drop-ins + SPI compaction, no compilation.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="pistomp-memory"
VERSION="$(head -1 "${SCRIPT_DIR}/debian/changelog" | sed 's/.*(\(.*\)).*/\1/')"

cache_check

DEB_DIR="${SCRIPT_DIR}/debian/${PKG}"
rm -rf "${DEB_DIR}"
mkdir -p "${DEB_DIR}/DEBIAN"
mkdir -p "${DEB_DIR}/usr/lib/pistomp"
mkdir -p "${DEB_DIR}/usr/lib/systemd/system/mod-ala-pi-stomp.service.d"
mkdir -p "${DEB_DIR}/usr/lib/rpi/swap.conf.d"
mkdir -p "${DEB_DIR}/usr/lib/sysctl.d"

stage_control "${SCRIPT_DIR}/debian/control" "${DEB_DIR}/DEBIAN/control"
cp "${SCRIPT_DIR}/debian/postinst" "${DEB_DIR}/DEBIAN/postinst"
cp "${SCRIPT_DIR}/debian/postrm" "${DEB_DIR}/DEBIAN/postrm"
chmod 755 "${DEB_DIR}/DEBIAN/postinst" "${DEB_DIR}/DEBIAN/postrm"

install -m 755 "${SCRIPT_DIR}/files/zram-start.sh" "${DEB_DIR}/usr/lib/pistomp/zram-start.sh"
install -m 755 "${SCRIPT_DIR}/files/zram-stop.sh" "${DEB_DIR}/usr/lib/pistomp/zram-stop.sh"
install -m 755 "${SCRIPT_DIR}/files/compact-memory.sh" "${DEB_DIR}/usr/lib/pistomp/compact-memory"
install -m 644 "${SCRIPT_DIR}/files/zram.service" "${DEB_DIR}/usr/lib/systemd/system/zram.service"
install -m 644 "${SCRIPT_DIR}/files/mod-ala-pi-stomp-compact.conf" \
    "${DEB_DIR}/usr/lib/systemd/system/mod-ala-pi-stomp.service.d/50-compact-memory.conf"
install -m 644 "${SCRIPT_DIR}/files/90-pistomp-zram.conf" "${DEB_DIR}/usr/lib/rpi/swap.conf.d/90-pistomp-zram.conf"
install -m 644 "${SCRIPT_DIR}/files/70-pistomp-zram.conf" "${DEB_DIR}/usr/lib/sysctl.d/70-pistomp-zram.conf"

dpkg-deb --build --root-owner-group "${DEB_DIR}" "${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"

echo "==> Built ${PKG} → ${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"
