#!/bin/bash
# pistomp-gen build configuration — source this, do not execute.
# Upstream URLs, branches and version pins, except those in debpkgs/<pkg>/source.
#
# set -a auto-exports every variable so dpkg-buildpackage's make subprocess
# can read them directly in debian/rules without explicit export statements.
set -a

# --- RT Kernel ---
KERNEL_VERSION="6.18.36"
KERNEL_LOCALVERSION="-rpi-v8-rt"  # suffix in uname -r; must contain -rpi- so raspi-firmware's initramfs hook recognises the flavour
LINUX_RPI_COMMIT="954341c412dd48b7c7f8125d81212ec4c0e42ed3"
# Version of the published kernel .debs, and build-kernel.yml's gate: if a
# Release tagged kernel/<this value> exists, the workflow skips the build.
# Bump the revision for local changes that don't change the kernel commit.
KERNEL_DEB_VERSION="6.18.36-1"
KERNEL_ASSETS_URL="https://github.com/TreeFallSound/pi-gen-pistomp/releases/download/kernel/${KERNEL_DEB_VERSION}"

# --- JACK2 ---
# Pin to a commit so a moved fork cannot silently change the package.
JACK2_REPO="https://github.com/TreeFallSound/jack2.git"
JACK2_TAG="c23917cfd854023b28d7f82d710c522d3e4944d1"

# --- lg (lgpio — GPIO library used by lcd-splash) ---
LG_REPO="https://github.com/joan2937/lg.git"
LG_TAG="v0.2.2"

# --- Hylia ---
HYLIA_REPO="https://github.com/falkTX/Hylia.git"
HYLIA_REF="master"  # no stable tag; pin by commit when needed

# --- mod-host ---
MOD_HOST_REPO="https://github.com/TreeFallSound/mod-host.git"
MOD_HOST_BRANCH="master"

# --- mod-ui ---
MOD_UI_REPO="https://github.com/TreeFallSound/mod-ui.git"
MOD_UI_BRANCH="release/3.1-2"  # back to main once 3.1-2 is published

# --- browsepy ---
BROWSEPY_REPO="https://github.com/micahvdm/browsepy.git"
BROWSEPY_REF="master"

# --- touchosc2midi ---
TOUCHOSC2MIDI_REPO="https://github.com/BlokasLabs/touchosc2midi.git"
TOUCHOSC2MIDI_REF="master"

# --- mod-midi-merger ---
MOD_MIDI_MERGER_REPO="https://github.com/mod-audio/mod-midi-merger.git"
MOD_MIDI_MERGER_REF="master"

# --- mod-ttymidi ---
MOD_TTYMIDI_REPO="https://github.com/moddevices/mod-ttymidi.git"
MOD_TTYMIDI_REF="master"

# --- rpi-preseed (Raspberry Pi Imager customisation handler) ---
RPI_PRESEED_REPO="https://github.com/raspberrypi/rpi-preseed.git"
RPI_PRESEED_REF="8afb19fe49232aaff1e39012555f33e8ec2f8738"

# --- Pedalboards / user files ---
PEDALBOARDS_REPO="https://github.com/TreeFallSound/pi-stomp-pedalboards.git"
PEDALBOARDS_BRANCH="master"

USERFILES_REPO="https://github.com/TreeFallSound/pi-stomp-user-files.git"
USERFILES_BRANCH="main"

# --- ffmpeg-pistomp ---
FFMPEG_VERSION="7.1.1"
FFMPEG_URL="https://ffmpeg.org/releases/ffmpeg-${FFMPEG_VERSION}.tar.xz"

# --- sfizz ---
SFIZZ_REPO="https://github.com/sfztools/sfizz-ui.git"
SFIZZ_TAG="1.2.3"

# --- Helm and Temper (headless LV2 rebuilds) ---
HELM_REPO="https://github.com/TreeFallSound/helm.git"
HELM_REF="588c5f0be9fdc6f6b94fed3e362c0cdf251dab4d"
DISTRHO_PORTS_REPO="https://github.com/TreeFallSound/DISTRHO-Ports.git"
DISTRHO_PORTS_REF="d02f5c1d63ac5fd08e60c1336e180fd73e2d28c4"

# --- fluidsynth-headless ---
FLUIDSYNTH_VERSION="2.5.2"
FLUIDSYNTH_URL="https://github.com/FluidSynth/fluidsynth/archive/v${FLUIDSYNTH_VERSION}.tar.gz"

# --- jack-capture ---
JACK_CAPTURE_REPO="https://github.com/kmatheussen/jack_capture.git"
# Upstream master (commit a539d444, 2023-01-04) contains all post-0.9.73 fixes.
# The tag 0.9.73 (2017) is missing ARM build fixes, C99 compatibility, and more.
JACK_CAPTURE_REF="a539d444d388c4cfed7279e385830e7767d59c41"

# --- VeJa Cabinet Simulator LV2 plugin (pistomp fork) ---
CABSIM_LV2_REPO="https://github.com/VeJa-Plugins/Cabinet-Simulator.git"
CABSIM_LV2_REF="master"

# --- VeJa Bass Cabinets LV2 plugin (pistomp fork) ---
VEJA_BASS_CAB_REPO="https://github.com/VeJa-Plugins/Bass-Cabinets.git"
VEJA_BASS_CAB_REF="master"

# --- VeJa Marshall 1960 Cabinet LV2 plugin (pistomp fork) ---
VEJA_1960_CAB_REPO="https://github.com/VeJa-Plugins/Marshall-1960.git"
VEJA_1960_CAB_REF="master"

# --- Ratatouille LV2 plugin (upstream prebuilt arm64 binary) ---
RATATOUILLE_VERSION="0.9.12"
RATATOUILLE_URL="https://github.com/brummer10/Ratatouille.lv2/releases/download/v${RATATOUILLE_VERSION}/Ratatouille.lv2-v${RATATOUILLE_VERSION}-linux-arm64.tar.xz"
RATATOUILLE_SHA256="9eba7b230e0258e83571ba377ac940b621cf1e9f1d38061047cc27ebf7f609b6"

# --- Neural Amp Modeler LV2 plugin (upstream prebuilt binary) ---
# The rpi4 build. The rpi5 one uses instructions the Pi 3 and 4 do not have.
NAM_LV2_VERSION="0.2.5"
NAM_LV2_URL="https://github.com/mikeoliphant/neural-amp-modeler-lv2/releases/download/v${NAM_LV2_VERSION}/neural_amp_modeler_lv2_rpi4.tgz"
NAM_LV2_SHA256="8f5d67c1ad845a868a51bf843fc9f08708c89fa8964684e3b4cfcad9ef130705"

# --- Parametric Amp LV2 plugin ---
PARAMETRIC_AMP_REPO="https://github.com/sastraxi/parametric-amp-lv2.git"
PARAMETRIC_AMP_REF="4b25b734d9d1cc63368eed52d618af86de05524e"

# --- LV2 plugins tarball ---
LV2_PLUGINS_URL="https://www.treefallsound.com/downloads/lv2plugins.tar.gz"
LV2_PLUGINS_SHA256=""

# --- NAM reamp signal (tone3000 redirects to S3; stable canonical URL) ---
NAM_REAMP_URL="https://www.tone3000.com/T3K-sweep-v3.wav"

# --- Python (uv-managed, for mod-ui venv only) ---
MOD_UI_PYTHON_VERSION="3.11"

# --- apt repo (GitHub Pages) ---
# Base URL of the GitHub Pages site serving the OTA apt repo. The device's
# /etc/apt/sources.list.d/pistomp.list is built from this in
# stage2/05-pistomp/05-run.sh. Must match the Pages URL of the repo that
# publishes via .github/workflows/publish-apt-repo.yml.
# Suite names must match SUITES in scripts/channels.py.
APT_REPO_URL="https://treefallsound.github.io/pi-gen-pistomp"
APT_REPO_SUITE="trixie"
APT_REPO_TESTING_SUITE="trixie-testing"    # images: only when IMG_CHANNEL=testing
APT_REPO_UNSTABLE_SUITE="trixie-unstable"  # main HEAD snapshots; no image ships it
APT_REPO_COMPONENT="main"
APT_REPO_ARCH="arm64"
