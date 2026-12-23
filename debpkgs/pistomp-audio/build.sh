#!/bin/bash
# Build pistomp-audio .deb — resolver + unit + rtirq config, no compilation.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="pistomp-audio"
VERSION="$(dpkg-parsechangelog -l "${SCRIPT_DIR}/debian/changelog" -S Version)"

cache_check

DEB_DIR="${SCRIPT_DIR}/debian/${PKG}"
rm -rf "${DEB_DIR}"
mkdir -p "${DEB_DIR}/DEBIAN"
mkdir -p "${DEB_DIR}/usr/lib/pistomp"
mkdir -p "${DEB_DIR}/usr/lib/systemd/system"

stage_control "${SCRIPT_DIR}/debian/control" "${DEB_DIR}/DEBIAN/control"
cp "${SCRIPT_DIR}/debian/postinst" "${DEB_DIR}/DEBIAN/postinst"
chmod 755 "${DEB_DIR}/DEBIAN/postinst"

install -m 755 "${SCRIPT_DIR}/files/pistomp-audio-irq.py" \
    "${DEB_DIR}/usr/lib/pistomp/pistomp-audio-irq.py"
install -m 644 "${SCRIPT_DIR}/files/pistomp-audio-irq.service" \
    "${DEB_DIR}/usr/lib/systemd/system/pistomp-audio-irq.service"
install -m 755 "${SCRIPT_DIR}/files/pistomp-pcm-check.py" \
    "${DEB_DIR}/usr/lib/pistomp/pistomp-pcm-check.py"
# Imported by pcm-check from its own directory; jack-prep (jack2-pistomp) runs it.
install -m 755 "${SCRIPT_DIR}/files/pistomp_hat.py" "${DEB_DIR}/usr/lib/pistomp/pistomp_hat.py"
install -m 644 "${SCRIPT_DIR}/files/pistomp-pcm-check.service" \
    "${DEB_DIR}/usr/lib/systemd/system/pistomp-pcm-check.service"
install -m 755 "${SCRIPT_DIR}/files/pistomp-codec-levels.sh" \
    "${DEB_DIR}/usr/lib/pistomp/pistomp-codec-levels"
install -m 644 "${SCRIPT_DIR}/files/pistomp-codec-levels.service" \
    "${DEB_DIR}/usr/lib/systemd/system/pistomp-codec-levels.service"

# Clock: keep the saved time current, and keep maintenance timers off the audio path.
install -m 755 "${SCRIPT_DIR}/files/pistomp-clock-save.sh" \
    "${DEB_DIR}/usr/lib/pistomp/pistomp-clock-save"
install -m 644 "${SCRIPT_DIR}/files/pistomp-clock-save.service" \
    "${DEB_DIR}/usr/lib/systemd/system/pistomp-clock-save.service"
install -m 644 "${SCRIPT_DIR}/files/pistomp-clock-save.timer" \
    "${DEB_DIR}/usr/lib/systemd/system/pistomp-clock-save.timer"
install -m 644 "${SCRIPT_DIR}/files/pistomp-clock-save-shutdown.service" \
    "${DEB_DIR}/usr/lib/systemd/system/pistomp-clock-save-shutdown.service"
for unit in fstrim logrotate dpkg-db-backup e2scrub_all; do
    mkdir -p "${DEB_DIR}/usr/lib/systemd/system/${unit}.service.d"
    install -m 644 "${SCRIPT_DIR}/files/10-pistomp-idle.conf" \
        "${DEB_DIR}/usr/lib/systemd/system/${unit}.service.d/10-pistomp-idle.conf"
done

# The player's audio choices; pi-stomp runs it with sudo -n.
mkdir -p "${DEB_DIR}/usr/sbin"
install -m 755 "${SCRIPT_DIR}/files/pistomp-audio-select.py" "${DEB_DIR}/usr/sbin/pistomp-audio-select"
for unit in mod-ui mod-ala-pi-stomp; do
    mkdir -p "${DEB_DIR}/usr/lib/systemd/system/${unit}.service.d"
    install -m 644 "${SCRIPT_DIR}/files/20-pistomp-start-limit.conf" \
        "${DEB_DIR}/usr/lib/systemd/system/${unit}.service.d/20-pistomp-start-limit.conf"
done

# postinst writes /etc/default/rtirq from this template (rtirq-init owns
# that conffile path; see debian/postinst).
install -m 644 "${SCRIPT_DIR}/files/rtirq.conf" "${DEB_DIR}/usr/lib/pistomp/rtirq.conf"

# Known-good per-card ALSA mixer state
mkdir -p "${DEB_DIR}/usr/lib/pistomp/alsa"
install -m 755 "${SCRIPT_DIR}/files/seed.sh" \
    "${DEB_DIR}/usr/lib/pistomp/alsa/seed.sh"
for state in iqaudiocodec hifiberry audioinjector; do
    install -m 644 "${SCRIPT_DIR}/files/${state}.state" \
        "${DEB_DIR}/usr/lib/pistomp/alsa/${state}.state"
done

dpkg-deb --build --root-owner-group "${DEB_DIR}" "${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"

echo "==> Built ${PKG} → ${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"
