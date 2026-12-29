#!/usr/bin/env bash
# Publish every package's changelog beside a built apt repo, where the
# `Changelogs:` field this adds to each Release file sends `apt-get changelog`.
#
# Usage: publish-changelogs.sh <site> <base-url>
set -euo pipefail

site="$1" base="$2"
root="$(cd "$(dirname "$0")/.." && pwd)"

while read -r deb; do
    read -r pkg src version < <(dpkg-deb -W --showformat '${Package} ${source:Package} ${source:Version}\n' "${deb}")
    # apt's @CHANGEPATH@: the pool directory, then <source>_<source version>.
    out="${site}/changelogs/$(dirname "${deb#"${site}/pool/"}")/${src}_${version}"
    mkdir -p "$(dirname "${out}")"
    dpkg-deb --fsys-tarfile "${deb}" \
        | tar -xO --wildcards './usr/share/doc/*/changelog.Debian*.gz' 2>/dev/null \
        | gzip -dc > "${out}" 2>/dev/null || true
    # Packages built without debhelper ship none, but their entry here has one.
    if [ ! -s "${out}" ] && [ -f "${root}/debpkgs/${pkg}/debian/changelog" ]; then
        awk -v v="(${version})" '$2 == v { found = 1 } found' \
            "${root}/debpkgs/${pkg}/debian/changelog" > "${out}"
    fi
    if [ ! -s "${out}" ]; then
        rm -f "${out}"
        echo "::warning::no changelog for ${pkg} ${version}"
    fi
done < <(find "${site}/pool" -name '*.deb' | sort)

for release in "${site}"/dists/*/Release; do
    sed -i "1i Changelogs: ${base}/changelogs/@CHANGEPATH@" "${release}"
done
