#!/bin/bash
# Build ratatouille-lv2 .deb for arm64 Debian Trixie.
# Repackages the upstream release binary; nothing is compiled.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="ratatouille-lv2"
UPSTREAM_DIR="${WORKDIR}/Ratatouille.lv2-v${RATATOUILLE_VERSION}"
TARBALL="${WORKDIR}/Ratatouille.lv2-v${RATATOUILLE_VERSION}-linux-arm64.tar.xz"

cache_check

curl -fsSL -o "${TARBALL}" "${RATATOUILLE_URL}"
echo "${RATATOUILLE_SHA256}  ${TARBALL}" | sha256sum -c -
rm -rf "${UPSTREAM_DIR}"
tar -xf "${TARBALL}" -C "${WORKDIR}"

cp -r "${SCRIPT_DIR}/debian" "${UPSTREAM_DIR}/"
cd "${UPSTREAM_DIR}"
dpkg-buildpackage -b -us -uc
move_to_cache
