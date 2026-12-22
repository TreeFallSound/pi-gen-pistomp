#!/bin/bash -e

# Bind-mount the host /pistomp-cache into the chroot so apt can see any local
# package overrides.
mkdir -p "${ROOTFS_DIR}/pistomp-cache"
mount --bind /pistomp-cache "${ROOTFS_DIR}/pistomp-cache"

# The later package list cannot identify these earlier installs, so record them for recovery here.
EARLY_PACKAGES="jack2-pistomp lg-pistomp pistomp-audio"

# Verify the pre-release suite here, on the build container. Failure is fatal
# rather than a warning, so we don't waste CI time building a testing image that
# would ship stable packages.
if [ "${IMG_CHANNEL:-stable}" = "testing" ]; then
    TESTING_RELEASE_URL="${APT_REPO_URL}/dists/${APT_REPO_TESTING_SUITE}/Release"
    echo "==> Verifying pre-release suite: ${TESTING_RELEASE_URL}"
    if ! curl -fsS --head "${TESTING_RELEASE_URL}" >/dev/null; then
        echo "ERROR: IMG_CHANNEL=testing but the ${APT_REPO_TESTING_SUITE} suite is not reachable at" >&2
        echo "         ${TESTING_RELEASE_URL}" >&2
        echo "       Refusing to build a testing image that would ship stable packages." >&2
        echo "       Publish a pre-release package (./scripts/bump-version.sh --pre ...) so" >&2
        echo "       publish-apt-repo.yml creates the suite, or build without --pre." >&2
        exit 1
    fi
    echo "==> Pre-release suite confirmed."
fi

on_chroot << EOF
# Purge any half-installed packages left from a previous failed build
# (e.g. stage2/05-pistomp/02-run.sh that was interrupted).
dpkg --purge --force-all \$(dpkg -l 2>/dev/null | awk '/^iU|^iF|^iH/{print \$2}') 2>/dev/null || true
apt-get install -f -y

# Primary apt source: the GitHub Pages OTA repo (same URL devices use).
echo "deb [arch=${APT_REPO_ARCH} trusted=yes] ${APT_REPO_URL} ${APT_REPO_SUITE} ${APT_REPO_COMPONENT}" \
    > /etc/apt/sources.list.d/pistomp.list

# Testing-channel image (./build-docker.sh --pre): also enable the pre-release
# suite. This is used at build time AND deliberately left in the image (05-run.sh
# does not remove it), so a device flashed from a --pre image keeps tracking
# pre-release packages over OTA. apt picks the highest version across both
# suites, and '~' pre-release versions sort below their final release, so the
# device converges back to production packages once the real release ships.
# Leave the channel by deleting this file.
if [ "${IMG_CHANNEL:-stable}" = "testing" ]; then
    echo "deb [arch=${APT_REPO_ARCH} trusted=yes] ${APT_REPO_URL} ${APT_REPO_TESTING_SUITE} ${APT_REPO_COMPONENT}" \
        > /etc/apt/sources.list.d/pistomp-testing.list
fi

# Optional: local override for packages built via build-package-docker.sh.
# When overrides/ contains .deb files, setup-apt-repo.sh has already
# populated /pistomp-cache/apt-repo; add it as a higher-priority source.
if ls /pistomp-cache/apt-repo/pool/main/*.deb >/dev/null 2>&1; then
    echo "deb [arch=${APT_REPO_ARCH} trusted=yes] file:/pistomp-cache/apt-repo ${APT_REPO_SUITE} ${APT_REPO_COMPONENT}" \
        > /etc/apt/sources.list.d/pistomp-local.list
    cat > /etc/apt/preferences.d/pistomp-local << 'PREF'
Package: *
Pin: origin ""
Pin-Priority: 1001
PREF
fi

# Build only; 05-run.sh removes it. The Raspberry Pi archive's rpi-preseed
# 0.2.1 outranks the fork and drops Imager's SSH keys (fixed upstream in
# afdccc8c, not released). OTA needs no pin: rpi-preseed acts only at first boot.
cat > /etc/apt/preferences.d/pistomp-build-rpi-preseed << 'PREF'
Package: rpi-preseed
Pin: release o=pistomp
Pin-Priority: 990
PREF

apt-get update -qq

# Install early so later stages can assert their files exist
# (stage2/05-pistomp/01-run.sh), and jack2-pistomp's Provides satisfy
# stage2/04-python's libjack dependency.
apt-get install -y -qq ${EARLY_PACKAGES}
mkdir -p /etc/pistomp
printf '%s\n' ${EARLY_PACKAGES} > /etc/pistomp/factory-early-package-names.list
EOF
