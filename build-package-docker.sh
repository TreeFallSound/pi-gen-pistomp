#!/usr/bin/env bash
# Build a single debpkgs/<pkg> inside the pi-gen Docker container.
# The built .deb is placed in overrides/; the next image build will prefer
# it over the published GitHub Pages version via a high-priority apt override.
# Remove the .deb from overrides/ to revert to the released package.
#
# Note: if the package's changelog version contains '~' (a pre-release),
# build-docker.sh refuses to build a production image while it sits in
# overrides/ — pass --pre or remove it.
#
# --source builds your working tree instead of the repo in debpkgs/<pkg>/source,
# uncommitted changes included.
#
# Usage: ./build-package-docker.sh <pkg> [--source <dir>]
#   e.g. ./build-package-docker.sh jack2-pistomp
#        ./build-package-docker.sh pi-stomp --source ../pi-stomp
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: $0 <pkg> [--source <dir>]"
    echo "  e.g. $0 jack2-pistomp"
    exit 1
fi

PKG="$1"
SOURCE_DIR=""
if [ $# -gt 1 ]; then
    if [ "$2" != "--source" ] || [ $# -ne 3 ]; then
        echo "Usage: $0 <pkg> [--source <dir>]"
        exit 1
    fi
    SOURCE_DIR="$(cd "$3" && pwd)"
fi
DIR="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"

if [ ! -d "${DIR}/debpkgs/${PKG}" ]; then
    echo "Error: debpkgs/${PKG} not found."
    exit 1
fi

if [ -n "${SOURCE_DIR}" ] && [ ! -f "${DIR}/debpkgs/${PKG}/source" ]; then
    echo "Error: --source needs a package with a debpkgs/${PKG}/source file."
    exit 1
fi

DOCKER=${DOCKER:-docker}

# Ensure the pi-gen image exists
if ! ${DOCKER} image inspect pi-gen &>/dev/null; then
    echo "Building pi-gen Docker image..."
    ${DOCKER} build -t pi-gen "${DIR}"
fi

mkdir -p "${DIR}/overrides" "${DIR}/cache"

LOCAL_SOURCE=""
if [ -n "${SOURCE_DIR}" ]; then
    # What git would track, so a venv or build output stays out of the package.
    # Without .git: a worktree's points at a path the container does not have.
    staged="${DIR}/cache/local-source/${PKG}"
    rm -rf "${staged}"
    mkdir -p "${staged}"
    (
        cd "${SOURCE_DIR}"
        git ls-files -z --cached --others --exclude-standard \
            | while IFS= read -r -d '' f; do
                if [ -e "$f" ] || [ -L "$f" ]; then printf '%s\0' "$f"; fi
            done \
            | tar -cf - --null -T -
    ) | tar -xf - -C "${staged}"
    LOCAL_SOURCE="/pistomp-cache/local-source/${PKG}"
fi

# Mount cache/ at /pistomp-cache and overrides/ at /pistomp-overrides (same as
# build-docker.sh). Repo is mounted rw because lcd-splash and
# libfluidsynth2-compat write into debpkgs/<pkg>/debian/ as their dpkg-deb
# staging tree.
echo "==> Building ${PKG} in Docker container..."
TTY_FLAG=""
if [ -t 0 ]; then
    TTY_FLAG="-it"
fi
${DOCKER} run --rm ${TTY_FLAG} \
    --volume "${DIR}/cache":/pistomp-cache:rw \
    --volume "${DIR}/overrides":/pistomp-overrides:rw \
    --volume "${DIR}":/pistomp:rw \
    -e "CACHE_DIR=/pistomp-overrides" \
    -e "WORKDIR=/tmp/build-pkg" \
    -e "LOCAL_SOURCE=${LOCAL_SOURCE}" \
    -e "UV_CACHE_DIR=/pistomp-cache/uv-cache" \
    -e "UV_PYTHON_INSTALL_DIR=/pistomp-cache/uv-python" \
    -e "PIP_CACHE_DIR=/pistomp-cache/pip-cache" \
    pi-gen \
    bash -c '
        set -e
        mkdir -p /tmp/build-pkg

        # dpkg -s exits 0 for a package that is merely *known* to dpkg
        # ("install ok not-installed"), so match the status field instead.
        is_installed() {
            [ "$(dpkg-query -W -f="\${db:Status-Status}" "$1" 2>/dev/null)" = "installed" ]
        }

        # The Build-Depends field of the package we are building, flattened to one
        # line. Cached debs outside this set are installed opportunistically; only
        # a failure inside it is fatal.
        export SOURCE_TREE=$(bash /pistomp/scripts/source-tree.sh '"${PKG}"')
        control=$SOURCE_TREE/debian/control
        build_deps=$(awk "/^Build-Depends:/{f=1} f{print} f&&!/^(Build-Depends:| )/{exit}" "$control" | tr "\n," "  ")
        is_build_dep() {
            case " $build_deps " in *" $1 "*|*" $1("*) return 0 ;; *) return 1 ;; esac
        }

        # Install cached debs for build dependencies (CI: build-package.yml).
        # dpkg -i may fail on conflicts; || true + apt-get -f resolves what it can.
        # Install every override in one dpkg run. One at a time fails as soon as an
        # override depends on another that sorts later (jack2-pistomp needs
        # lcd-splash, which sorts after it), and apt -f cannot help because the
        # dependency is not in any suite — only in this directory.
        debs=""
        for deb in /pistomp-overrides/*_arm64.deb; do
            [ -f "$deb" ] || continue
            dep=$(basename "$deb" | sed "s/_.*//")
            [ "$dep" = "'"${PKG}"'" ] && continue
            is_installed "$dep" && continue
            debs="$debs $deb"
        done
        if [ -n "$debs" ]; then
            echo "Installing:$debs"
            dpkg -i $debs 2>/dev/null || true
            apt-get install -f -y -qq 2>/dev/null || true
        fi
        for deb in /pistomp-overrides/*_arm64.deb; do
            [ -f "$deb" ] || continue
            dep=$(basename "$deb" | sed "s/_.*//")
            [ "$dep" = "'"${PKG}"'" ] && continue
            is_installed "$dep" && continue
            if is_build_dep "$dep"; then
                echo "ERROR: build dependency $dep failed to install from $deb" >&2
                dpkg -i "$deb" || true
                exit 1
            fi
            echo "Skipped: $dep (not a build dependency of '"${PKG}"')"
        done
        # Our own build dependencies that overrides/ lacks come from the published
        # repo, pinned below Debian so nothing else does.
        missing=""
        for dep in $build_deps; do
            if [ -d "/pistomp/debpkgs/$dep" ] && ! is_installed "$dep"; then missing="$missing $dep"; fi
        done
        if [ -n "$missing" ]; then
            echo "Installing from the published repo:$missing"
            (
                . /pistomp/config.sh
                echo "deb [arch=$APT_REPO_ARCH trusted=yes] $APT_REPO_URL $APT_REPO_SUITE $APT_REPO_COMPONENT" > /etc/apt/sources.list.d/pistomp.list
                host="${APT_REPO_URL#https://}"
                printf "Package: *\nPin: origin %s\nPin-Priority: 100\n" "${host%%/*}" > /etc/apt/preferences.d/pistomp
            )
            apt-get update -qq
            apt-get install -y -qq --no-install-recommends $missing > /dev/null
        fi
        exec bash /pistomp/scripts/build-deb.sh '"${PKG}"'
    '

echo "==> Done. Package is in overrides/."
echo "    The next image build will prefer it over the published version."
echo "    Remove it from overrides/ to revert to the released package."
