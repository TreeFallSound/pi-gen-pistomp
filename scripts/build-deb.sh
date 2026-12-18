#!/bin/bash
# Build one package at debpkgs/<pkg>.
#
# A package's build recipe is either its own debpkgs/<pkg>/build.sh (custom
# build, or a fetch from config.sh) or the default standard-Debian build:
#
#   source root = package root, except src/ when src is a gitlink (submodule)
#   packaging   = the source root's debian/, or debpkgs/<pkg>/debian/ overlaid
#                 into a copy of the source root when the source root has none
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

# Source root is the package root, unless src/ is a gitlink (a nested source
# submodule, for packaging kept in the superproject). The owning git repo is
# the superproject for a normal package dir, or the submodule itself for a
# fully-packaged dependency.
PKG_TOP="$(git -C "${PKG_DIR}" rev-parse --show-toplevel 2>/dev/null || true)"
SRC_DIR="${PKG_DIR}"
if [ -n "${PKG_TOP}" ]; then
    PKG_TOP_REAL="$(cd "${PKG_TOP}" && pwd -P)"
    PKG_DIR_REAL="$(cd "${PKG_DIR}" && pwd -P)"
    if [ "${PKG_DIR_REAL}" = "${PKG_TOP_REAL}" ]; then
        SRC_REL="src"
    else
        SRC_REL="${PKG_DIR_REAL#"${PKG_TOP_REAL}/"}/src"
    fi
    MODE="$(git -C "${PKG_TOP_REAL}" ls-files -s -- "${SRC_REL}" 2>/dev/null | awk 'NR == 1 { print $1 }')"
    if [ "${MODE}" = "160000" ]; then
        SRC_DIR="${PKG_DIR}/src"
    fi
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

if [ ! -d "${BUILD_DIR}/debian" ]; then
    cp -a "${PKG_DIR}/debian" "${BUILD_DIR}/debian"
fi

cd "${BUILD_DIR}"
dpkg-buildpackage -b -us -uc
move_to_cache "${WORKDIR}"
