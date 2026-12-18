#!/usr/bin/env bash
# List the releases the staged submodule pins would publish: each fully
# packaged debpkgs/<pkg> gitlink whose top debian/changelog version differs
# between the committed pin and the staged one. One line per release:
#
#   <pkg> <old-version> <new-version>     (old is "-" for a new package)
#
# A source-only pin (debpkgs/<pkg>/src) never appears: its changelog lives in
# this repo, and a pin move alone does not change it.
#
# Usage: ./scripts/pin-releases.sh   (after scripts/update-submodules.sh)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

top_version() {
    local path="$1" sha="$2"
    git -C "${path}" show "${sha}:debian/changelog" 2>/dev/null \
        | head -1 | sed -n 's/^[^ ]* (\([^)]*\)).*/\1/p'
}

git diff --cached --raw --no-abbrev -- debpkgs \
    | while IFS=$'\t' read -r meta path; do
        read -r _ new_mode old_sha new_sha _ <<< "${meta}"
        [ "${new_mode}" = "160000" ] || continue
        [[ "${path}" =~ ^debpkgs/[^/]+$ ]] || continue
        new="$(top_version "${path}" "${new_sha}")"
        [ -n "${new}" ] || continue
        old="$(top_version "${path}" "${old_sha}")"
        [ "${old}" = "${new}" ] && continue
        echo "${path#debpkgs/} ${old:--} ${new}"
    done
