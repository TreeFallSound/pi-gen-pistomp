#!/usr/bin/env bash
# Print the directory debpkgs/<pkg> builds in, debian/ included.
#
#   build.sh   the package's own directory; build.sh does the rest
#   source     a clean checkout of the repo it names, with our debian/, if there
#              is one, copied over it: our files win, files only upstream has stay
#   neither    a copy of the package's own directory
#
# LOCAL_SOURCE=<dir> stands in for the checkout (build-package-docker.sh --source).
#
# Usage: scripts/source-tree.sh <pkg>
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="${1:?usage: source-tree.sh <pkg>}"
PKG_DIR="${ROOT_DIR}/debpkgs/${PKG}"

if [ ! -d "${PKG_DIR}" ]; then
    echo "ERROR: debpkgs/${PKG} not found" >&2
    exit 1
fi
if [ -f "${PKG_DIR}/build.sh" ]; then
    echo "${PKG_DIR}"
    exit 0
fi

source_key() {
    sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*\([^[:space:]#]*\).*/\1/p" "${PKG_DIR}/source"
}

mkdir -p "${WORKDIR}"
TREE="${WORKDIR}/${PKG}-build"
rm -rf "${TREE}"
if [ ! -f "${PKG_DIR}/source" ]; then
    cp -a "${PKG_DIR}" "${TREE}"
else
    if [ -n "${LOCAL_SOURCE:-}" ]; then
        cp -a "${LOCAL_SOURCE}" "${TREE}"
    else
        ref="$(source_key commit)"
        sync_upstream "$(source_key git)" "${ref:-$(source_key branch)}" "${TREE}" >&2
    fi
    if [ -d "${PKG_DIR}/debian" ]; then
        mkdir -p "${TREE}/debian"
        cp -a "${PKG_DIR}/debian/." "${TREE}/debian/"
    fi
fi

for f in changelog control rules; do
    if [ ! -f "${TREE}/debian/${f}" ]; then
        echo "ERROR: ${PKG} has no build.sh and no debian/${f}" >&2
        exit 1
    fi
done
echo "${TREE}"
