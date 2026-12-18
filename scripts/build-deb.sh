#!/bin/bash
# Build one package at debpkgs/<pkg>.
#
# A package's build recipe is either its own debpkgs/<pkg>/build.sh (custom
# build, or a fetch from config.sh) or the default standard-Debian build:
#
#   source root = package root, except src/ when src is a gitlink (submodule)
#   packaging   = debpkgs/<pkg>/debian/; with a src/ gitlink it is copied over
#                 the source's own debian/ (ours wins per file, upstream extras
#                 stay), as every `cp -r debian <upstream>` build.sh does
#   then        dpkg-buildpackage -b -us -uc
#
# Packaging may live in the superproject or in a submodule checked out at
# debpkgs/<pkg>; the filesystem path is the same either way.
#
# Usage: scripts/build-deb.sh <pkg>
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="${1:?usage: build-deb.sh <pkg>}"
PKG_DIR="${ROOT_DIR}/debpkgs/${PKG}"

if [ ! -d "${PKG_DIR}" ]; then
    echo "ERROR: ${PKG_DIR} not found (submodules initialized?)" >&2
    exit 1
fi

if [ -f "${PKG_DIR}/build.sh" ]; then
    exec bash "${PKG_DIR}/build.sh"
fi

if [ ! -f "${PKG_DIR}/debian/changelog" ]; then
    echo "ERROR: debpkgs/${PKG} has neither build.sh nor debian/changelog" >&2
    exit 1
fi

# Source root is the package root, unless src/ is a submodule (a source pin,
# for packaging kept in the superproject). Decided from the filesystem, not
# git: in a container the repo's .git may point at a host path (a worktree),
# so git commands cannot be trusted here. An initialized submodule always has
# src/.git; an ordinary src/ directory (lcd-splash) never does. An
# uninitialized submodule is an empty src/.
SRC_DIR="${PKG_DIR}"
if [ -e "${PKG_DIR}/src/.git" ]; then
    SRC_DIR="${PKG_DIR}/src"
elif [ -d "${PKG_DIR}/src" ] && [ -z "$(ls -A "${PKG_DIR}/src")" ]; then
    echo "ERROR: debpkgs/${PKG}/src is empty (submodule not initialized?)" >&2
    exit 1
fi

if [ ! -d "${SRC_DIR}" ]; then
    echo "ERROR: source root ${SRC_DIR} is missing (submodule initialized?)" >&2
    exit 1
fi
if [ ! -f "${SRC_DIR}/debian/control" ] && [ ! -f "${PKG_DIR}/debian/control" ]; then
    echo "ERROR: debpkgs/${PKG} has no build.sh and no debian/control" >&2
    exit 1
fi
if [ ! -f "${SRC_DIR}/debian/rules" ] && [ ! -f "${PKG_DIR}/debian/rules" ]; then
    echo "ERROR: debpkgs/${PKG} has no build.sh and no debian/rules" >&2
    exit 1
fi

mkdir -p "${WORKDIR}"
BUILD_DIR="${WORKDIR}/${PKG}-build"
rm -rf "${BUILD_DIR}"
cp -a "${SRC_DIR}" "${BUILD_DIR}"
rm -rf "${BUILD_DIR}/.git"

if [ "${SRC_DIR}" != "${PKG_DIR}" ]; then
    mkdir -p "${BUILD_DIR}/debian"
    cp -a "${PKG_DIR}/debian/." "${BUILD_DIR}/debian/"
fi

cd "${BUILD_DIR}"
dpkg-buildpackage -b -us -uc
move_to_cache "${WORKDIR}"
