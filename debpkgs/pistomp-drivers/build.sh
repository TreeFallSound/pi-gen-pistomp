#!/bin/bash
# Build pistomp-drivers .deb — patched kernel modules, one set per kernel in ./kernels.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
source "${ROOT_DIR}/scripts/build-common.sh"

PKG="pistomp-drivers"
VERSION="$(dpkg-parsechangelog -l "${SCRIPT_DIR}/debian/changelog" -S Version)"
KERNEL_RELEASES="https://github.com/TreeFallSound/pi-gen-pistomp/releases/download/kernel"
SOURCES="sound/soc/codecs/da7213.c sound/soc/codecs/da7213.h sound/soc/bcm/iqaudio-codec.c"
DRIVERS="snd-soc-da7213 snd-soc-iqaudio-codec"

cache_check

DEB_DIR="${SCRIPT_DIR}/debian/${PKG}"
rm -rf "${DEB_DIR}"
mkdir -p "${DEB_DIR}/DEBIAN" "${DEB_DIR}/usr/lib/pistomp" "${DEB_DIR}/usr/lib/systemd/system"

build_modules() {
    local deb_version="$1" release="$2" commit="$3" sha256="$4"
    local work="${WORKDIR}/${PKG}/${release}" headers deb file driver module soc
    rm -rf "${work}"
    mkdir -p "${work}/linux"

    deb="${work}/headers.deb"
    curl -fsSL --retry 3 -o "${deb}" "${KERNEL_RELEASES}/${deb_version}/linux-headers-${release}_${deb_version}_arm64.deb"
    echo "${sha256}  ${deb}" | sha256sum -c -
    dpkg-deb -x "${deb}" "${work}/headers"
    headers="${work}/headers/usr/src/linux-headers-${release}"

    for file in ${SOURCES}; do
        mkdir -p "${work}/linux/$(dirname "${file}")"
        curl -fsSL --retry 3 -o "${work}/linux/${file}" "https://raw.githubusercontent.com/raspberrypi/linux/${commit}/${file}"
    done
    for file in "${SCRIPT_DIR}"/patches/*.patch; do
        patch -d "${work}/linux" -p1 --fuzz=0 < "${file}"
    done
    # Built in place: iqaudio-codec.c includes ../codecs/da7213.h.
    soc="${work}/linux/sound/soc"
    cp "${SCRIPT_DIR}/files/Kbuild" "${soc}/"

    # modpost checks every symbol against the published kernel's Module.symvers.
    make -C "${headers}" M="${soc}" modules
    for driver in ${DRIVERS}; do
        module="${soc}/${driver}.ko"
        [ "$(modinfo -F vermagic "${module}" | cut -d' ' -f1)" = "${release}" ]
        strip --strip-debug "${module}"

        # The same compression as the kernel's own modules.
        xz --check=crc32 --lzma2=dict=1MiB "${module}"
        install -Dm 644 "${module}.xz" "${DEB_DIR}/usr/lib/modules/${release}/updates/pistomp/${driver}.ko.xz"
    done
}

while read -r deb_version release commit sha256; do
    case "${deb_version}" in "" | \#*) continue ;; esac
    build_modules "${deb_version}" "${release}" "${commit}" "${sha256}"
done < "${SCRIPT_DIR}/kernels"

stage_control "${SCRIPT_DIR}/debian/control" "${DEB_DIR}/DEBIAN/control"
install -m 755 "${SCRIPT_DIR}/debian/postinst" "${SCRIPT_DIR}/debian/postrm" "${DEB_DIR}/DEBIAN/"
install -m 644 "${SCRIPT_DIR}/debian/triggers" "${DEB_DIR}/DEBIAN/triggers"
install -m 755 "${SCRIPT_DIR}/files/driver-guard.sh" "${DEB_DIR}/usr/lib/pistomp/driver-guard"
install -m 644 "${SCRIPT_DIR}/files/pistomp-driver-guard.service" "${DEB_DIR}/usr/lib/systemd/system/"

dpkg-deb --build --root-owner-group "${DEB_DIR}" "${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"

echo "==> Built ${PKG} → ${CACHE_DIR}/${PKG}_${VERSION}_arm64.deb"
