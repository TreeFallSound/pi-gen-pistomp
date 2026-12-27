#!/usr/bin/env bash
# Add provenance fields to a built .deb's control file, so `apt show` on a
# device says what it was built from:
#
#   Pistomp-Inputs           input hash from scripts/channels.py
#   Pistomp-Source-Commit    pi-gen-pistomp commit
#   Pistomp-Upstream-Commit  upstream commit, for git-backed packages
#
# Usage: stamp-deb.sh <deb> <provenance.json> <source-commit>
set -euo pipefail

deb="$1" prov="$2" commit="$3"

hash="$(jq -r .hash "${prov}")"
upstream="$(jq -r '.inputs.upstream.sha // empty' "${prov}")"

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT
dpkg-deb -R "${deb}" "${work}/root"

control="${work}/root/DEBIAN/control"
sed -i '/^Pistomp-\(Inputs\|Source-Commit\|Upstream-Commit\):/d' "${control}"
{
    echo "Pistomp-Inputs: ${hash}"
    echo "Pistomp-Source-Commit: ${commit}"
    [ -z "${upstream}" ] || echo "Pistomp-Upstream-Commit: ${upstream}"
} >> "${control}"

# dpkg buffers whole 24 MB blocks of its default xz: 124 MB to unpack pi-stomp, more than
# a 512 MB Pi can spare. zstd takes 10 MB; its default level makes debs 40% bigger.
dpkg-deb --build --root-owner-group -Zzstd -z19 "${work}/root" "${deb}" >/dev/null
dpkg-deb -f "${deb}" Package Version Pistomp-Inputs
