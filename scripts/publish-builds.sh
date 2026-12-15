#!/usr/bin/env bash
# Turn packages.yml's build artifacts into GitHub Release assets:
#
#   release   a debpkg/<pkg>/<ver> Release (prerelease when the version has a
#             '~'), with the .deb and <pkg>.inputs.json. Any snapshot of the
#             package is removed from the `unstable` release: this supersedes it.
#   snapshot  replaces the package's assets on the rolling `unstable` release.
#
# Then removes the plan's `drop` packages from `unstable`. Builds that failed
# have no artifact and are skipped; the next run plans them again.
#
# Usage: publish-builds.sh <plan.json> <artifacts-dir>
# Needs gh (authenticated), jq, and GITHUB_SHA.
set -euo pipefail

plan="$1" artifacts="$2"
UNSTABLE_TAG=unstable

unstable_assets() {
    gh release view "${UNSTABLE_TAG}" --json assets --jq '.assets[].name' 2>/dev/null || true
}

drop_snapshot() {
    local pkg="$1" name
    for name in $(unstable_assets); do
        case "${name}" in
            "${pkg}.inputs.json"|"${pkg}"_snapshot_*.deb)
                gh release delete-asset "${UNSTABLE_TAG}" "${name}" -y ;;
        esac
    done
}

ensure_unstable() {
    gh release view "${UNSTABLE_TAG}" >/dev/null 2>&1 && return
    gh release create "${UNSTABLE_TAG}" --prerelease --target "${GITHUB_SHA}" \
        --title "Unstable snapshots (main)" \
        --notes "Rolling store for the trixie-unstable apt suite: one .deb and one .inputs.json per package whose inputs on main differ from its latest release. Maintained by packages.yml; never download from here directly."
}

changelog_stanza() {
    awk 'NR > 1 && /^[^ ]/ { exit } { print }' "debpkgs/$1/debian/changelog"
}

failed=0
while read -r build; do
    pkg="$(jq -r .pkg <<<"${build}")"
    kind="$(jq -r .kind <<<"${build}")"
    version="$(jq -r .version <<<"${build}")"
    channel="$(jq -r .channel <<<"${build}")"
    dir="${artifacts}/deb-${channel}-${pkg}"

    deb="$(ls "${dir}"/*.deb 2>/dev/null | head -1 || true)"
    if [ -z "${deb}" ]; then
        echo "::warning::${pkg} ${version}: no artifact (build failed or skipped); not published"
        continue
    fi

    if [ "${kind}" = release ]; then
        tag="debpkg/${pkg}/${version//\~/_}"
        prerelease=()
        [[ "${version}" == *"~"* ]] && prerelease=(--prerelease)
        notes="$(mktemp)"
        changelog_stanza "${pkg}" > "${notes}"
        if gh release create "${tag}" "${deb}" "${dir}/${pkg}.inputs.json" \
            --title "${pkg} ${version}" --notes-file "${notes}" \
            --target "${GITHUB_SHA}" "${prerelease[@]}"; then
            echo "==> released ${tag}"
            drop_snapshot "${pkg}"
        else
            echo "::error::could not create release ${tag}"
            failed=1
        fi
    else
        ensure_unstable
        arch="${deb##*_}"
        staged="$(mktemp -d)/${pkg}_snapshot_${arch}"
        cp "${deb}" "${staged}"
        gh release upload "${UNSTABLE_TAG}" "${staged}" "${dir}/${pkg}.inputs.json" --clobber
        for name in $(unstable_assets); do
            case "${name}" in
                "${pkg}"_snapshot_*.deb) [ "${name}" = "$(basename "${staged}")" ] || gh release delete-asset "${UNSTABLE_TAG}" "${name}" -y ;;
            esac
        done
        echo "==> snapshot ${pkg} ${version}"
    fi
done < <(jq -c '.builds[]' "${plan}")

for pkg in $(jq -r '.drop[]' "${plan}"); do
    echo "==> dropping ${pkg} from ${UNSTABLE_TAG}: inputs match its release again"
    drop_snapshot "${pkg}"
done

exit "${failed}"
