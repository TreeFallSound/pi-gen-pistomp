#!/bin/bash
# Build parametric-amp-lv2 .deb for arm64 Debian Trixie.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="parametric-amp-lv2"
UPSTREAM_DIR="${WORKDIR}/${PKG}-src"

cache_check

UPSTREAM_SUBMODULES=1 \
    sync_upstream "${PARAMETRIC_AMP_REPO}" "${PARAMETRIC_AMP_REF}" "${UPSTREAM_DIR}"

cp -r "${SCRIPT_DIR}/debian" "${UPSTREAM_DIR}/"
cd "${UPSTREAM_DIR}"
dpkg-buildpackage -b -us -uc
move_to_cache
