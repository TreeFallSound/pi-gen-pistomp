#!/bin/bash
# Build nam-lv2 .deb for arm64 Debian Trixie.
# Repackages the upstream release binary; nothing is compiled.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="nam-lv2"
UPSTREAM_DIR="${WORKDIR}/nam-lv2-${NAM_LV2_VERSION}"
TARBALL="${WORKDIR}/neural_amp_modeler_lv2_rpi4-${NAM_LV2_VERSION}.tgz"

cache_check

curl -fsSL -o "${TARBALL}" "${NAM_LV2_URL}"
echo "${NAM_LV2_SHA256}  ${TARBALL}" | sha256sum -c -
rm -rf "${UPSTREAM_DIR}"
mkdir -p "${UPSTREAM_DIR}"
tar -xf "${TARBALL}" -C "${UPSTREAM_DIR}"

cp -r "${SCRIPT_DIR}/debian" "${UPSTREAM_DIR}/"
cd "${UPSTREAM_DIR}"
dpkg-buildpackage -b -us -uc
move_to_cache
