#!/bin/bash
# Build lcd-splash .deb for arm64 Debian Trixie — builds from C source.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="lcd-splash"
VERSION="$(dpkg-parsechangelog -l "${SCRIPT_DIR}/debian/changelog" -S Version)"
SRC_DIR="${SCRIPT_DIR}/src"

cache_check

# Stage files into the debian package tree
DEB_DIR="${SCRIPT_DIR}/debian/${PKG}"
rm -rf "${DEB_DIR}"
mkdir -p "${DEB_DIR}/DEBIAN" "${DEB_DIR}/usr/bin" "${DEB_DIR}/usr/share/pistomp"
stage_control "${SCRIPT_DIR}/debian/control" "${DEB_DIR}/DEBIAN/control"
cp "${SCRIPT_DIR}/debian/postinst" "${DEB_DIR}/DEBIAN/postinst"
cp "${SCRIPT_DIR}/debian/postrm" "${DEB_DIR}/DEBIAN/postrm"
chmod 755 "${DEB_DIR}/DEBIAN/postinst" "${DEB_DIR}/DEBIAN/postrm"

# Generate the font headers from the Terminus console fonts: bold 22px for labels,
# 16px for the advanced lines, 12px for times under the icons.
# Use apt-cache (metadata only, no lock/postinst issues) to get the download
# URL, then wget the .deb and extract with dpkg-deb — avoids the debconf/TTY
# failures that happen when apt-get actually installs console-setup-linux.
FONT_DIR=/usr/share/consolefonts
if [ ! -f "${FONT_DIR}/Lat15-TerminusBold22x11.psf.gz" ]; then
    CSL_EXTRACT="${WORKDIR}/console-setup-linux-extract"
    mkdir -p "${CSL_EXTRACT}"
    CSL_URL=$(apt-cache show console-setup-linux 2>/dev/null \
        | awk '/^Filename:/ { print "http://deb.debian.org/debian/" $2; exit }')
    if [ -z "${CSL_URL}" ]; then
        echo "ERROR: could not determine console-setup-linux download URL" >&2
        exit 1
    fi
    wget -nv -O "${WORKDIR}/console-setup-linux.deb" "${CSL_URL}"
    dpkg-deb -x "${WORKDIR}/console-setup-linux.deb" "${CSL_EXTRACT}"
    FONT_DIR="${CSL_EXTRACT}/usr/share/consolefonts"
fi
python3 "${SRC_DIR}/gen-font-h.py" "${FONT_DIR}/Lat15-TerminusBold22x11.psf.gz" big > "${SRC_DIR}/font_big.h"
python3 "${SRC_DIR}/gen-font-h.py" "${FONT_DIR}/Lat15-Terminus16.psf.gz" mid > "${SRC_DIR}/font_mid.h"
python3 "${SRC_DIR}/gen-font-h.py" "${FONT_DIR}/Lat15-Terminus12x6.psf.gz" small > "${SRC_DIR}/font_small.h"

# The logo and stage icons are cut from the 1.0 images; the rest are vector code.
python3 "${SRC_DIR}/gen-icons.py" "${SCRIPT_DIR}/images" > "${SRC_DIR}/icons.h"

# Extract lg-pistomp .deb for headers and library — not installed into the build
# container, but downloaded to CACHE_DIR by build-package.yml's install-deps step.
LG_DEB="$(find "${CACHE_DIR}" -maxdepth 1 -name 'lg-pistomp_*_arm64.deb' | sort -r | head -1)"
if [[ -z "${LG_DEB}" ]]; then
    echo "ERROR: lg-pistomp .deb not found in ${CACHE_DIR} — build lg-pistomp first" >&2
    exit 1
fi
LG_EXTRACT="${WORKDIR}/lg-pistomp-extract"
dpkg-deb -x "${LG_DEB}" "${LG_EXTRACT}"

# Compile (link against our lgpio; at runtime lg-pistomp provides it)
gcc -O2 -Wall -Wextra \
    -I"${LG_EXTRACT}/usr/include" \
    -L"${LG_EXTRACT}/usr/lib" \
    -o "${DEB_DIR}/usr/bin/lcd-splash" \
    "${SRC_DIR}/lcd-splash.c" "${SRC_DIR}/story.c" "${SRC_DIR}/render.c" \
    "${SRC_DIR}/release.c" \
    -I"${SRC_DIR}" \
    -llgpio -lm

# Convert the source PNGs to the raw RGB565 framebuffers. lcd-splash 2 maps the
# known names to boot events and draws them itself; the files stay for call
# sites that name an image this version does not know.
mkdir -p "${DEB_DIR}/usr/share/pistomp/splash"
for png in "${SCRIPT_DIR}"/images/*.png; do
    name="$(basename "${png}" .png)"
    python3 "${SRC_DIR}/png2rgb565.py" "${png}" \
        "${DEB_DIR}/usr/share/pistomp/splash/${name}.rgb565"
done

# Compat: service files from older packages still point at the single blob, so an
# lcd-splash upgrade landing before theirs must not break the splash.
cp "${DEB_DIR}/usr/share/pistomp/splash/splash-start.rgb565" \
    "${DEB_DIR}/usr/share/pistomp/splash.rgb565"

# The boot daemon, and the spidev tag that gives it dev-spidev0.0.device.
install -Dm 644 "${SCRIPT_DIR}/pistomp-lcd-splash.service" \
    "${DEB_DIR}/usr/lib/systemd/system/pistomp-lcd-splash.service"
install -Dm 644 "${SCRIPT_DIR}/99-spidev.rules" \
    "${DEB_DIR}/usr/lib/udev/rules.d/99-spidev.rules"

# Each unit's splash calls live here, so the units' packages need no lcd-splash.
for dir in "${SCRIPT_DIR}"/dropins/*.service.d; do
    install -Dm 644 "${dir}/50-lcd-splash.conf" \
        "${DEB_DIR}/usr/lib/systemd/system/$(basename "${dir}")/50-lcd-splash.conf"
done

# Generate md5sums so dpkg --verify can detect modified files after install.
(cd "${DEB_DIR}" && find . -type f ! -path './DEBIAN/*' -exec md5sum {} \; \
    | sed 's|^\./||' > DEBIAN/md5sums)

dpkg-deb --build --root-owner-group "${DEB_DIR}" "${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"

echo "==> Built ${PKG} → ${CACHE_DIR}"
