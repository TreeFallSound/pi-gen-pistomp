#!/bin/bash
# Build temper-pistomp .deb for arm64 Debian Trixie.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="temper-pistomp"
VERSION="$(dpkg-parsechangelog -l "${SCRIPT_DIR}/debian/changelog" -S Version)"
UPSTREAM_DIR="${WORKDIR}/distrho-ports-src"

cache_check

sync_upstream "${DISTRHO_PORTS_REPO}" "${DISTRHO_PORTS_REF}" "${UPSTREAM_DIR}"
# Only JUCE 5: the repo's other JUCE submodules are large and unused here.
git -C "${UPSTREAM_DIR}" submodule update --init --depth 1 libs/juce5/source

cp -r "${SCRIPT_DIR}/debian" "${SCRIPT_DIR}/modgui-bundle" "${UPSTREAM_DIR}/"
cd "${UPSTREAM_DIR}"
dpkg-buildpackage -b -us -uc
move_to_cache
