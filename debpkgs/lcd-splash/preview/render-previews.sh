#!/bin/bash
# Render every lcd-splash screen to PNG on the host, with no LCD.
#
# usage: render-previews.sh <font-dir> <out-dir>
#
# <font-dir> holds Lat15-TerminusBold22x11.psf.gz, Lat15-Terminus16.psf.gz and
# Lat15-Terminus12x6.psf.gz (console-setup-linux, or /usr/share/consolefonts on
# the pedal). Builds the same story.c and render.c as the device binary.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${HERE}/../src"
FONTS="$1"
OUT="$2"
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT
mkdir -p "${OUT}"

python3 "${SRC}/gen-font-h.py" "${FONTS}/Lat15-TerminusBold22x11.psf.gz" big > "${WORK}/font_big.h"
python3 "${SRC}/gen-font-h.py" "${FONTS}/Lat15-Terminus16.psf.gz" mid > "${WORK}/font_mid.h"
python3 "${SRC}/gen-font-h.py" "${FONTS}/Lat15-Terminus12x6.psf.gz" small > "${WORK}/font_small.h"
python3 "${SRC}/gen-icons.py" "${HERE}/../images/splash-start.png" > "${WORK}/icons.h"
cc -O2 -Wall -Wextra -I"${WORK}" -I"${SRC}" -o "${WORK}/preview" \
    "${SRC}/preview.c" "${SRC}/story.c" "${SRC}/render.c" -lm

# shot <name> <now-seconds>; events on stdin, one per line
shot() {
    cat > "${WORK}/$1.events"
    "${WORK}/preview" "${WORK}/$1.events" "$2" "${WORK}/$1.ppm"
    python3 "${HERE}/ppm2png.py" "${WORK}/$1.ppm" "${OUT}/$1.png"
    echo "${OUT}/$1.png"
}

# Normal boot, Pi 5 timeline (ms since boot).
shot boot-01-card 4.5 <<'EOF'
3100 stage card
EOF
shot boot-02-card-slow 21.4 <<'EOF'
3100 stage card
EOF
shot boot-03-wait-usb 37.2 <<'EOF'
3100 stage card
34500 wait card Steinberg UR22C
EOF
shot boot-04-fallback 42.6 <<'EOF'
3100 stage card
34500 wait card Steinberg UR22C
42500 fallback card Steinberg UR22C
EOF
shot boot-05-engine 36.1 <<'EOF'
3100 stage card
34400 stage engine
EOF
shot boot-06-engine-after-fallback 44.0 <<'EOF'
3100 stage card
34500 wait card Steinberg UR22C
42500 fallback card Steinberg UR22C
43000 stage engine
EOF
shot boot-07-engine-failed 37.0 <<'EOF'
3100 stage card
34400 stage engine
36800 fail engine exit status 1
EOF
shot boot-08-engine-restart 39.5 <<'EOF'
3100 stage card
34400 stage engine
36800 fail engine exit status 1
37900 stage engine
EOF
shot boot-09-plugins 38.0 <<'EOF'
3100 stage card
34400 stage engine
37700 stage plugins
EOF
shot boot-10-webui 39.2 <<'EOF'
3100 stage card
34400 stage engine
37700 stage plugins
38400 stage webui
EOF
shot boot-11-webui-slow 61.0 <<'EOF'
3100 stage card
34400 stage engine
37700 stage plugins
38400 stage webui
EOF
shot boot-12-app-handoff 39.0 <<'EOF'
3100 stage card
34400 stage engine
37700 stage plugins
38400 stage webui
38500 stage app
38600 screen handoff
EOF
shot boot-13-webui-failed 45.0 <<'EOF'
3100 stage card
34400 stage engine
37700 stage plugins
38400 stage webui
44100 fail webui exit status 1
EOF

# First boot.
shot firstboot-01-fs 9.0 <<'EOF'
3100 stage fs
4200 stage fs Expanding filesystem...
EOF
shot firstboot-02-imager-failed 12.0 <<'EOF'
3100 stage fs
4200 stage fs Expanding filesystem...
11000 warn fs Imager setup FAILED
EOF
shot firstboot-03-setup 18.0 <<'EOF'
3100 stage fs
4200 stage fs Expanding filesystem...
16500 stage setup First boot setup...
EOF
shot firstboot-04-wifi 19.5 <<'EOF'
3100 stage fs
16500 stage setup First boot setup...
18800 stage wifi Configuring WiFi...
EOF
shot firstboot-05-finish 26.0 <<'EOF'
3100 stage fs
16500 stage setup First boot setup...
18800 stage wifi Configuring WiFi...
21000 stage finish Finishing setup...
EOF

# Final screens. "now" is far past the event on purpose: the clock must show the
# time the screen was painted, not the time of the render.
shot screen-shutdown 600 <<'EOF'
12800 stage app
20000 screen shutdown
EOF
shot screen-reboot 600 <<'EOF'
12800 stage app
20000 screen reboot
EOF
shot screen-poweroff 600 <<'EOF'
12800 stage app
20000 screen poweroff
EOF
shot screen-fatal 600 <<'EOF'
12800 stage app
20000 screen fatal Fatal: user != pistomp
EOF
