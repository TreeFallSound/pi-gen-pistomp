#!/usr/bin/env bash
# Advance submodule pins in the superproject.
#
# Usage:
#   ./scripts/update-submodules.sh --all
#   ./scripts/update-submodules.sh <path> [<ref>]
#
# --all advances every submodule whose .gitmodules entry has `branch = ...`
# to the tip of that branch. Pinned submodules (no branch) are left alone;
# use the explicit form for those:
#
#   ./scripts/update-submodules.sh debpkgs/pistomp-recovery 0a1b2c3
#   ./scripts/update-submodules.sh debpkgs/<pkg>/src           # tracked branch
#
# The updated gitlink is staged in the superproject, not committed. A fully
# packaged submodule lives at debpkgs/<pkg>; a source-only dependency keeps
# its packaging in the superproject and pins upstream at debpkgs/<pkg>/src.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

usage() {
    sed -n '3,13p' "$0" | sed 's/^# \{0,1\}//'
}

# Initialize any missing submodule working trees without moving HEAD.
git submodule update --init --recursive

check_path() {
    local path="$1"
    git config --file .gitmodules --get-regexp '^submodule\..*\.path$' 2>/dev/null \
        | awk '{print $2}' | grep -qxF "${path}" || {
            echo "ERROR: ${path} is not a submodule in .gitmodules" >&2
            exit 1
        }
}

update_to() {
    local path="$1" ref="$2"
    local dir="${ROOT_DIR}/${path}"
    if [ ! -d "${dir}" ]; then
        git submodule update --init --recursive -- "${path}"
    fi
    if [[ "${ref}" =~ ^[0-9a-f]{40}$ ]] && git -C "${dir}" cat-file -e "${ref}^{commit}" 2>/dev/null; then
        git -C "${dir}" -c advice.detachedHead=false checkout --force "${ref}"
    else
        git -C "${dir}" fetch --force origin "${ref}"
        git -C "${dir}" -c advice.detachedHead=false checkout --force FETCH_HEAD
    fi
    git -C "${ROOT_DIR}" add -- "${path}"
}

branch_for() {
    local path="$1" name
    name="$(git config --file .gitmodules --get-regexp '^submodule\..*\.path$' \
        | awk -v p="${path}" '$2 == p { sub(/^submodule\./, "", $1); sub(/\.path$/, "", $1); print $1; exit }')"
    [ -n "${name}" ] || return 0
    git config --file .gitmodules --get "submodule.${name}.branch" 2>/dev/null || true
}

if [ $# -eq 0 ]; then
    usage >&2
    exit 1
fi

if [ "$1" = "--all" ]; then
    [ $# -eq 1 ] || { usage >&2; exit 1; }
    paths="$(git config --file .gitmodules --get-regexp '^submodule\..*\.path$' 2>/dev/null | awk '{print $2}' || true)"
    while IFS= read -r path; do
        [ -n "${path}" ] || continue
        branch="$(branch_for "${path}")"
        [ -n "${branch}" ] || continue
        update_to "${path}" "${branch}"
    done <<< "${paths}"
else
    [ $# -le 2 ] || { usage >&2; exit 1; }
    path="$1"
    ref="${2:-}"
    check_path "${path}"
    if [ -z "${ref}" ]; then
        ref="$(branch_for "${path}")"
        if [ -z "${ref}" ]; then
            echo "ERROR: ${path} has no branch in .gitmodules; pass a ref" >&2
            exit 1
        fi
    fi
    update_to "${path}" "${ref}"
fi

if git diff --cached --quiet; then
    echo "==> No submodule changes."
else
    echo "==> Staged submodule updates:"
    git diff --cached --name-only
    releases="$("${ROOT_DIR}/scripts/pin-releases.sh")"
    if [ -n "${releases}" ]; then
        echo "==> Merging these pins releases:"
        while read -r pkg old new; do
            echo "    ${pkg} ${old} -> ${new}"
        done <<< "${releases}"
    fi
fi
