#!/bin/bash
# Build one package: its own debpkgs/<pkg>/build.sh if it has one, otherwise
# dpkg-buildpackage in the tree scripts/source-tree.sh prepares.
#
# SOURCE_TREE=<dir> builds a tree that script already prepared.
#
# Usage: scripts/build-deb.sh <pkg>
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="${1:?usage: build-deb.sh <pkg>}"

if [ -f "${ROOT_DIR}/debpkgs/${PKG}/build.sh" ]; then
    exec bash "${ROOT_DIR}/debpkgs/${PKG}/build.sh"
fi

TREE="${SOURCE_TREE:-$("${ROOT_DIR}/scripts/source-tree.sh" "${PKG}")}"
cd "${TREE}"
dpkg-buildpackage -b -us -uc
move_to_cache "$(dirname "${TREE}")"
