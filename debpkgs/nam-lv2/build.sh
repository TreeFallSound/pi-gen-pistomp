#!/bin/bash
# Build nam-lv2 .deb for arm64 Debian Trixie.
# Repackages the upstream Pi 4 and Pi 5 binaries, behind a loader that picks one.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="nam-lv2"
UPSTREAM_DIR="${WORKDIR}/nam-lv2-${NAM_LV2_VERSION}"

cache_check

fetch() {  # <rpi4|rpi5> <sha256>
    local tarball="${WORKDIR}/neural_amp_modeler_lv2_$1-${NAM_LV2_VERSION}.tgz"
    curl -fsSL -o "${tarball}" "${NAM_LV2_URL}/neural_amp_modeler_lv2_$1.tgz"
    echo "$2  ${tarball}" | sha256sum -c -
    mkdir -p "${UPSTREAM_DIR}/$1"
    tar -xf "${tarball}" -C "${UPSTREAM_DIR}/$1"
}

rm -rf "${UPSTREAM_DIR}"
fetch rpi4 "${NAM_LV2_RPI4_SHA256}"
fetch rpi5 "${NAM_LV2_RPI5_SHA256}"

cp -r "${SCRIPT_DIR}/debian" "${SCRIPT_DIR}/loader.c" "${UPSTREAM_DIR}/"
cd "${UPSTREAM_DIR}"
dpkg-buildpackage -b -us -uc
move_to_cache
