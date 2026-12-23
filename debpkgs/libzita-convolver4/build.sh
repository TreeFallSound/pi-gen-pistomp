#!/bin/bash
# Republishes Debian's .deb byte for byte. apt compares same-version packages by
# content, so a rebuilt one would look like an update to pedals that have Debian's.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="libzita-convolver4"
VERSION="$(dpkg-parsechangelog -l "${SCRIPT_DIR}/debian/changelog" -S Version)"
DEB="$(echo "${SCRIPT_DIR}/${PKG}"_*_arm64.deb)"

if [ "${VERSION}" = "$(dpkg-deb -f "${DEB}" Version)" ]; then
    cp "${DEB}" "${CACHE_DIR}/"
else
    # A snapshot build must carry the snapshot's version.
    STAGE="$(mktemp -d)"
    trap 'rm -rf "${STAGE}"' EXIT
    dpkg-deb -R "${DEB}" "${STAGE}/root"
    sed -i "s/^Version: .*/Version: ${VERSION}/" "${STAGE}/root/DEBIAN/control"
    dpkg-deb --build --root-owner-group "${STAGE}/root" "${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"
fi
echo "==> Built ${PKG} → ${CACHE_DIR}"
