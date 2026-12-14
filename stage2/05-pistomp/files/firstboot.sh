#!/bin/bash
# Runs once on first boot via firstboot.service
set -e

CONF="/boot/firmware/pistomp.conf"
LCD="/usr/bin/lcd-splash"
SPLASH_DIR="/usr/share/pistomp/splash"
# First-boot progress is a stage of the same story the daemon is drawing, so it
# posts an event rather than a picture with a caption. `stage` arrived in
# lcd-splash 1.0-22; a device still carrying 1.0-21 treats the first argument as
# an image path, fails, and exits non-zero, so fall back to the image form it
# understands. Never let a splash failure stop first boot.
# Stage key -> the image lcd-splash 1.0 knows it by. A key with no entry is its
# own image name.
splash_for() {
    case "$1" in
        fs) echo splash-expandfs ;;
        setup) echo splash-firstboot ;;
        finish) echo splash-reboot ;;
        *) echo "splash-$1" ;;
    esac
}
lcd() {
    "$LCD" stage "$1" ${2:+"$2"} 2>/dev/null && return 0
    "$LCD" "${SPLASH_DIR}/$(splash_for "$1").rgb565" "$2" 2>/dev/null || true
}
# A FAILED message is an amber warning, not a stage label.
warn() {
    "$LCD" warn "$1" "$2" 2>/dev/null && return 0
    "$LCD" "${SPLASH_DIR}/$(splash_for "$1").rgb565" "$2" 2>/dev/null || true
}

# ---------- fatal guard: the name of uid 1000 must be pistomp ----------
# Many parts of the system use the name "pistomp" for uid 1000.
# rpi-preseed can change this name, executing `usermod -l` to give
# uid 1000 a new name. It also moves /home/pistomp to /home/<name>.
# The build-time flag DISABLE_FIRST_BOOT_USER_RENAME stops only the interactive
# rename. It has no effect on this flow. A different name is an error: the image
# is bad. Exiting with a non-zero exit code triggers pistomp-fatal.service,
# which shows the pistomp-fatal message as the last LCD frame.
ACTUAL_USER="$(getent passwd 1000 | cut -d: -f1)"
if [[ "${ACTUAL_USER}" != "pistomp" ]]; then
    echo "firstboot: FATAL: uid 1000 is '${ACTUAL_USER:-<none>}', not 'pistomp'." \
         "rpi-preseed/Imager likely renamed the user. Reflash and keep the" \
         "default username 'pistomp'." >&2
    # pistomp-fatal.service reads this message and shows it after the isolate.
    echo "Fatal: user != pistomp" > /run/pistomp-fatal.msg
    exit 1
fi

# ---------- expand root partition to fill SD card ----------

lcd fs "Expanding filesystem..."
if command -v growpart &>/dev/null; then
    ROOT_DEV="$(findmnt -n -o SOURCE /)"
    DISK="/dev/$(lsblk -no PKNAME "${ROOT_DEV}")"
    PARTNUM="$(echo "${ROOT_DEV}" | grep -o '[0-9]*$')"
    growpart "${DISK}" "${PARTNUM}" || true
    resize2fs "${ROOT_DEV}" || true
fi

# ---------- Imager (rpi-preseed) awareness ----------
# If the user flashed via Raspberry Pi Imager 2.x with the customization wizard,
# Imager wrote /boot/firmware/rpi-preseed.toml and the rpi-preseed package's
# systemd oneshot applied it. Detect that and skip the OS-level settings it
# already handled, so pistomp.conf doesn't override the user's Imager choices.
#
# Success is the /var/lib/rpi-preseed/applied stamp, NOT the presence or absence
# of the TOML: rpi-preseed redacts the TOML's secrets in place and leaves the file
# on the boot partition, so the TOML is still there after a successful apply.
PRESEED_TOML="/boot/firmware/rpi-preseed.toml"
PRESEED_APPLIED="/var/lib/rpi-preseed/applied"

IMAGER_APPLIED=false
if [[ -f "${PRESEED_APPLIED}" ]]; then
    IMAGER_APPLIED=true
elif [[ -f "${PRESEED_TOML}" ]]; then
    # The user asked Imager to customize this card, but rpi-preseed did not apply
    # it — so their WiFi, hostname, password and SSH key are all missing and they
    # have no way to reach the device. Say so on the LCD rather than booting into a
    # silently-unconfigured system, then carry on with the pistomp.conf fallback.
    #
    # lcd-splash renders one unwrapped line in a 11px-wide font on a 320px LCD, so
    # a message is hard-clipped at both ends past 29 characters. Hence two frames.
    echo "firstboot: ${PRESEED_TOML} present but ${PRESEED_APPLIED} missing;" \
         "rpi-preseed did not apply the Imager customization." \
         "Falling back to ${CONF}." >&2
    systemctl status rpi-preseed.service --no-pager >&2 2>&1 || true

    warn fs "Imager setup FAILED"
    sleep 3
    lcd fs "Continuing w/ defaults"
    sleep 3
fi

# ---------- apply pistomp.conf ----------

if [[ "${IMAGER_APPLIED}" == "true" ]]; then
    lcd setup "Applying pi-Stomp settings..."
else
    lcd setup "First boot setup..."
fi

if [[ -f "${CONF}" ]]; then
    source "${CONF}"


    # OS-level settings: only apply if Imager/rpi-preseed didn't already handle them
    if [[ "${IMAGER_APPLIED}" != "true" ]]; then
        lcd wifi "Configuring WiFi..."

        printf 'options cfg80211 ieee80211_regdom=%s\n' "${WIFI_COUNTRY:-US}" \
            > /etc/modprobe.d/cfg80211.conf
        iw reg set "${WIFI_COUNTRY:-US}" 2>/dev/null || true

        if [[ -n "${WIFI_SSID:-}" ]]; then
            # wpa-psk covers WPA2 + WPA3-transition APs.
            # WPA3-only (SAE) networks are not supported by firstboot;
            # connect via "Nearby networks..." instead which detects them.
            nmcli connection delete "preconfigured" 2>/dev/null || true
            nmcli connection add type wifi ifname wlan0 con-name "preconfigured" \
                ssid "${WIFI_SSID}" \
                wifi-sec.key-mgmt wpa-psk wifi-sec.psk "${WIFI_PASSWORD}" \
                wifi-sec.pmf optional \
                ipv4.route-metric 700 ipv6.route-metric 700 \
                connection.autoconnect yes || true
        fi

        if [[ -n "${HOSTNAME:-}" ]]; then
            hostnamectl set-hostname "${HOSTNAME}"
            sed -i "s/pistomp/${HOSTNAME}/g" /etc/hosts
        fi

        if [[ -n "${USER_PASSWORD:-}" ]]; then
            echo "pistomp:${USER_PASSWORD}" | chpasswd
        fi

        if [[ -n "${TIMEZONE:-}" ]]; then
            ln -sf "/usr/share/zoneinfo/${TIMEZONE}" /etc/localtime
            timedatectl set-ntp true
        fi

        if [[ -n "${SSH_AUTHORIZED_KEY:-}" ]]; then
            mkdir -p /home/pistomp/.ssh
            grep -qxF "${SSH_AUTHORIZED_KEY}" /home/pistomp/.ssh/authorized_keys 2>/dev/null \
                || echo "${SSH_AUTHORIZED_KEY}" >> /home/pistomp/.ssh/authorized_keys
            chmod 700 /home/pistomp/.ssh
            chmod 600 /home/pistomp/.ssh/authorized_keys
            chown -R pistomp:pistomp /home/pistomp/.ssh
        fi
    fi
fi

# ---------- SSH lockout guard ----------
# This is a headless appliance with no console: if sshd comes up accepting
# neither passwords nor keys, the card has to be re-flashed. Prevent this by
# ensuring that password authentication is enabled if the pistomp user has no non-empty
# authorized keys file.
if command -v sshd &>/dev/null; then
    SSHD_EFF="$(sshd -T 2>/dev/null || true)"
    PASSAUTH="$(echo "${SSHD_EFF}" | awk '$1=="passwordauthentication"{print $2}')"

    # AuthorizedKeysFile is a space-separated list of patterns, %h-relative unless
    # absolute. Only %h/%u/%% are defined here; anything else we leave alone and
    # let the -s test fail closed (louder is better than a false all-clear).
    FIRST_USER="$(getent passwd 1000 | cut -d: -f1)"
    FIRST_HOME="$(getent passwd 1000 | cut -d: -f6)"
    AKF="$(echo "${SSHD_EFF}" | sed -n 's/^authorizedkeysfile //p')"
    AKF="${AKF:-.ssh/authorized_keys .ssh/authorized_keys2}"

    HAVE_KEYS=false
    for pat in ${AKF}; do
        pat="${pat//%h/${FIRST_HOME}}"
        pat="${pat//%u/${FIRST_USER}}"
        pat="${pat//%%/%}"
        [[ "${pat}" == /* ]] || pat="${FIRST_HOME}/${pat}"
        if [[ -s "${pat}" ]]; then
            HAVE_KEYS=true
            break
        fi
    done

    if [[ "${PASSAUTH}" == "no" ]] && [[ "${HAVE_KEYS}" != "true" ]]; then
        echo "firstboot: sshd has PasswordAuthentication no and ${FIRST_USER} has no" \
             "non-empty authorized keys file (${AKF}). Nothing could authenticate." \
             "Re-enabling password authentication so the device stays reachable." >&2

        # sshd takes the FIRST value it sees for a keyword and Debian's
        # sshd_config Includes sshd_config.d/*.conf at the very top, so a drop-in
        # sorting ahead of every other one wins over both the main file and
        # anything else that landed in the drop-in directory.
        printf 'PasswordAuthentication yes\n' \
            > /etc/ssh/sshd_config.d/00-pistomp-lockout-guard.conf
        systemctl restart ssh || true

        warn wifi "SSH key setup FAILED"
        sleep 3
        lcd wifi "Password login enabled"
        sleep 3
    fi
fi

# ---------- JACK audio configuration ----------

mkdir -p /etc/default

# Unset keys are written empty; jackdrc supplies the default for each at every
# boot so that we can change defaults using OTA updates without touching pistomp.conf.
cat > /etc/default/jack <<EOF
JACK_SAMPLE_RATE="${JACK_SAMPLE_RATE}"
JACK_PERIOD="${JACK_PERIOD:-}"
JACK_DEVICE="${JACK_DEVICE:-}"
JACK_NPERIODS="${JACK_NPERIODS:-}"
JACK_RTPRIO="${JACK_RTPRIO:-}"
JACK_PORT_MAX="${JACK_PORT_MAX:-}"
JACK_EXTRA_ARGS="${JACK_EXTRA_ARGS:-}"
JACK_DRIVER_ARGS="${JACK_DRIVER_ARGS:-}"
EOF

# ---------- ALSA card state ----------
# Per-card settings; keep this overlay list in step with
# pistomp-recovery's AUDIO_CARD_OVERLAYS and pistomp-audio's seed.sh.

SEED="/usr/lib/pistomp/alsa/seed.sh"
ALSA_OVERLAY=""
for card in iqaudio-codec hifiberry-dacplusadc audioinjector-wm8731-audio; do
    if grep -Eq "^[[:space:]]*dtoverlay=${card}([,[:space:]]|$)" /boot/firmware/config.txt; then
        ALSA_OVERLAY="${card}"
        break
    fi
done

if [[ -n "${ALSA_OVERLAY}" && -x "${SEED}" ]]; then
    "${SEED}" "${ALSA_OVERLAY}"
    alsactl --no-ucm restore -f /var/lib/alsa/asound.state || true
else
    echo "firstboot: no known audio dtoverlay enabled; leaving ALSA state as is" >&2
fi

# ---------- hardware setup ----------

lcd finish "Finishing setup..."

chown -R pistomp:pistomp /home/pistomp/

# Hardware version: v2 (pi-Stomp Core) = Pi 3/4/CM4 and other older/smaller Pis.
# v3 (pi-Stomp Tre) = anything newer (Pi 5, CM5, Pi 500, future models).
# v1 is no longer supported.
if grep -qE 'Raspberry Pi ([234]|Zero|Compute Module [34])' /proc/device-tree/model 2>/dev/null; then
    version=2.0
else
    version=3.0
fi
runuser -u pistomp -- /home/pistomp/pi-stomp/util/modify_version.sh "$version" || true

if grep -q 'Pi 5' /proc/cpuinfo 2>/dev/null; then
    runuser -u pistomp -- /home/pistomp/pi-stomp/util/pi5_eeprom_update.sh || true
fi

systemctl disable --now hciuart.service 2>/dev/null || true
systemctl disable --now bluetooth.service 2>/dev/null || true

# ---------- done ----------

mv /boot/firmware/firstboot.sh /boot/firmware/firstboot.done
systemctl disable firstboot.service

# Tell lcd-reboot.service this is the first-boot reboot
touch /run/pistomp-firstboot-reboot

# Clean reboot: resize2fs and the recursive chown above must reach the card.
sync
systemctl reboot || reboot -f
