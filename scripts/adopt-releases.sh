#!/usr/bin/env bash
# Attach main's input record to releases made before .inputs.json existed, so
# packages.yml's next run sees them as current and drops their snapshots from
# trixie-unstable. Run it only for packages whose release is what main builds
# today; see `channels.py adopt`.
#
# Usage: scripts/adopt-releases.sh <pkg>...
# Needs gh (authenticated) and a checkout of the main the releases should match.
set -euo pipefail

cd "$(dirname "$0")/.."
out="$(mktemp -d)"
trap 'rm -rf "${out}"' EXIT

GH_TOKEN="${GH_TOKEN:-$(gh auth token)}" python3 scripts/channels.py adopt --out "${out}" "$@" > "${out}/plan.tsv"
while IFS=$'\t' read -r tag path; do
    gh release upload "${tag}" "${path}"
    echo "==> adopted ${tag}"
done < "${out}/plan.tsv"
echo "Run packages.yml (gh workflow run packages.yml --ref main) to drop the snapshots."
