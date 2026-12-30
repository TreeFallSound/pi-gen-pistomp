#!/usr/bin/python3
"""Choose pi-Stomp's audio device, sample rate, period and HAT. Runs as root (sudo -n).

  list                     JSON: the current JACK_DEVICE, the HAT, and the external cards
  device <hw:0|hw:CARD=id> set JACK_DEVICE, then reload or restart the sound
  refresh                  apply the current device on a reload-capable JACK unit
  rate <hz>                set JACK_SAMPLE_RATE, then restart the sound
  period <frames|default>  set JACK_PERIOD, then restart the sound
  hat <overlay>            enable the HAT's overlay in config.txt, seed its mixer state, reboot
  reset                    device hw:0

A failed command prints one line on stderr and exits 1; bad arguments exit 2.
Nothing here stamps recovery: a choice becomes the checkpoint only once pi-stomp has run on it.
"""

import fcntl
import json
import os
import re
import subprocess
import sys
from pathlib import Path

JACK_DEFAULTS = "/etc/default/jack"
JACK_BACKEND = "/run/pistomp/jack-backend"
ASOUND = "/proc/asound"
CONFIG_TXT = "/boot/firmware/config.txt"
HAT_STATES = "/usr/lib/pistomp/alsa"
SEED = "/usr/lib/pistomp/alsa/seed.sh"
MODEL = "/proc/device-tree/model"
LOCK = "/run/pistomp/audio-select.lock"

# Keep in step with seed.sh and pistomp-recovery's AUDIO_CARD_OVERLAYS.
HAT_OVERLAYS = ("audioinjector-wm8731-audio", "iqaudio-codec", "hifiberry-dacplusadc")
RATES = (44100, 48000, 88200, 96000)
PERIODS = (32, 64, 128, 256, 512, 1024, 2048)
CARD_RE = re.compile(r"hw:CARD=([A-Za-z_][A-Za-z0-9_]*)")


class Refused(Exception):
    pass


# --- reading ---------------------------------------------------------------------------


def jack_value(key: str) -> str:
    try:
        text = Path(JACK_DEFAULTS).read_text()
    except OSError:
        return ""
    for line in text.splitlines():
        m = re.match(rf'\s*{key}=(["\']?)(.*)\1\s*$', line)
        if m:
            return m.group(2)
    return ""


def hat_ids() -> set[str]:
    ids: set[str] = set()
    for state in Path(HAT_STATES).glob("*.state"):
        ids.update(re.findall(r"^state\.([A-Za-z0-9_]+) ", state.read_text(), re.M))
    return ids


def present(card_id: str) -> bool:
    return (Path(ASOUND) / card_id).exists()


def active_overlay(config: str) -> str:
    """The one enabled HAT overlay; empty when none or several are enabled."""
    on = {o for o in HAT_OVERLAYS if re.search(rf"^\s*dtoverlay={re.escape(o)}\s*(,|$)", config, re.M)}
    return on.pop() if len(on) == 1 else ""


def _rates(section: list[str]) -> set[int]:
    """Rates of every altset in one stream0 section; a continuous range keeps the RATES inside it."""
    out: set[int] = set()
    for line in section:
        line = line.strip()
        if not line.startswith("Rates:"):
            continue
        body = line[len("Rates:"):]
        m = re.match(r"\s*(\d+)\s*-\s*(\d+)", body)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            out.update(r for r in RATES if lo <= r <= hi)
        else:
            out.update(int(v) for v in re.findall(r"\d+", body))
    return out


def _sections(stream: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in stream.splitlines():
        m = re.match(r"([A-Za-z]+):\s*$", line)
        if m:
            current = sections.setdefault(m.group(1), [])
        elif current is not None:
            current.append(line)
    return sections


def external_cards(rate: int) -> list[dict[str, object]]:
    """Cards with a capture and a playback PCM and a USB stream0 that has both directions.
    The HAT and the loopback have no stream0."""
    asound = Path(ASOUND)
    try:
        cards_text = (asound / "cards").read_text()
    except OSError:
        return []
    names = dict(re.findall(r"^\s*\d+ \[(\S+)\s*\]: \S+ - (.*)$", cards_text, re.M))
    hats = hat_ids()
    out: list[dict[str, object]] = []
    for card in sorted(asound.glob("card[0-9]*"), key=lambda p: int(p.name[4:])):
        try:
            card_id = (card / "id").read_text().strip()
            stream = (card / "stream0").read_text()
        except OSError:
            continue
        if card_id in hats:
            continue
        pcms = [p.name for p in card.glob("pcm*")]
        if not any(p.endswith("c") for p in pcms) or not any(p.endswith("p") for p in pcms):
            continue
        sections = _sections(stream)
        if "Playback" not in sections or "Capture" not in sections:
            continue
        rates = sorted(_rates(sections["Playback"]) & _rates(sections["Capture"]))
        out.append({"id": card_id, "name": names.get(card_id, card_id).strip(),
                    "supported": rate in rates, "rates": rates})
    return out


def is_pi3() -> bool:
    try:
        return "Pi 3" in Path(MODEL).read_text()
    except OSError:
        return False


def current_rate() -> int:
    value = jack_value("JACK_SAMPLE_RATE")
    return int(value) if value.isdigit() else 48000


def device_list() -> dict[str, object]:
    try:
        overlay = active_overlay(Path(CONFIG_TXT).read_text())
    except OSError:
        overlay = ""
    # USB audio shares the Pi 3's only USB bus with Ethernet; it is not offered there.
    cards = [] if is_pi3() else external_cards(current_rate())
    return {
        "current": jack_value("JACK_DEVICE") or "hw:0",
        "hat": {"overlay": overlay, "detected": any(present(i) for i in hat_ids())},
        "cards": cards,
    }


# --- writing ---------------------------------------------------------------------------


def write_atomic(path: str, text: str) -> None:
    target = Path(path)
    tmp = target.with_name(f".{target.name}.tmp")
    mode = target.stat().st_mode & 0o7777 if target.exists() else 0o644
    with open(tmp, "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, mode)
    os.replace(tmp, target)
    fd = os.open(target.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def set_jack_value(key: str, value: str) -> None:
    try:
        lines = Path(JACK_DEFAULTS).read_text().splitlines()
    except FileNotFoundError:
        raise Refused(f"{JACK_DEFAULTS} is missing; firstboot has not run") from None
    line = f'{key}="{value}"'
    for i, old in enumerate(lines):
        if re.match(rf"\s*{key}=", old):
            lines[i] = line
            break
    else:
        lines.append(line)
    write_atomic(JACK_DEFAULTS, "\n".join(lines) + "\n")


def jack_unit(prop: str) -> str:
    done = subprocess.run(["systemctl", "show", "jack", "-p", prop, "--value"],
                          capture_output=True, text=True, check=False)
    return done.stdout


def restart_sound() -> None:
    """Restart jack; mod-host, mod-ui and pi-stomp follow it. pi-stomp, our caller, goes too."""
    # A plain stop blocks up to TimeoutStopSec on a dead driver. jack2-pistomp from 1.9.22-9
    # accepts SIGKILL as success; an older unit would start recovery on it.
    if re.search(r"\b(SIGKILL|KILL|9)\b", jack_unit("SuccessExitStatus")):
        subprocess.run(["systemctl", "kill", "-s", "KILL", "jack"], check=False)
    subprocess.run(["systemctl", "--no-block", "restart", "jack"], check=True)


def can_reload() -> bool:
    return jack_unit("CanReload").strip() == "yes"


def reload_sound() -> None:
    subprocess.run(["systemctl", "start", "jack"], check=True)
    path = Path(JACK_BACKEND)
    try:
        before = path.stat()
    except FileNotFoundError:
        before = None
    subprocess.run(["systemctl", "reload", "jack"], check=True)
    with path.open() as status:
        after = os.fstat(status.fileno())
        restart_needed = next((line.strip().partition("=")[2] for line in status
                               if line.startswith("RESTART_NEEDED=")), "")
    if before and (before.st_ino, before.st_mtime_ns) == (after.st_ino, after.st_mtime_ns):
        raise Refused("JACK reload did not publish a new backend status")
    if restart_needed == "1":
        restart_sound()
    elif restart_needed != "0":
        raise Refused("JACK reload did not report whether a restart is needed")


def cmd_device(target: str) -> None:
    if target != "hw:0":
        m = CARD_RE.fullmatch(target)
        if not m:
            raise Refused(f"not a device: {target} (hw:0 or hw:CARD=<id>)")
        card_id = m.group(1)
        if card_id in hat_ids():
            target = "hw:0"
        else:
            # Without jack-prep (jack2-pistomp before 1.9.22-9) an absent card fails jackd,
            # so a card is only chosen while it is connected.
            if is_pi3():
                raise Refused("USB audio interfaces are not offered on a Pi 3")
            card = next((c for c in external_cards(current_rate()) if c["id"] == card_id), None)
            if card is None:
                raise Refused(f"{card_id} is not connected or is not a usable audio interface")
            if not card["supported"]:
                raise Refused(f"{card_id} does not run at {current_rate()} Hz")
    set_jack_value("JACK_DEVICE", target)
    if can_reload():
        reload_sound()
    else:
        restart_sound()


def cmd_rate(value: str) -> None:
    if not value.isdigit() or int(value) not in RATES:
        raise Refused(f"not a rate: {value} ({', '.join(map(str, RATES))})")
    m = CARD_RE.fullmatch(jack_value("JACK_DEVICE"))
    if m and present(m.group(1)) and not is_pi3():
        card = next((c for c in external_cards(int(value)) if c["id"] == m.group(1)), None)
        if card is not None and not card["supported"]:
            raise Refused(f"{m.group(1)} does not run at {value} Hz")
    set_jack_value("JACK_SAMPLE_RATE", value)
    restart_sound()


def cmd_period(value: str) -> None:
    if value == "default":
        value = ""
    elif not value.isdigit() or int(value) not in PERIODS:
        raise Refused(f"not a period: {value} ({', '.join(map(str, PERIODS))} or default)")
    set_jack_value("JACK_PERIOD", value)
    restart_sound()


def select_overlay(config: str, overlay: str) -> str:
    """Enable ``overlay`` and comment out the other HAT overlays."""
    if not re.search(rf"^\s*#?\s*dtoverlay={re.escape(overlay)}\s*(,|$)", config, re.M):
        raise Refused(f"{CONFIG_TXT} has no dtoverlay={overlay} line")
    for o in HAT_OVERLAYS:
        name = re.escape(o)
        if o == overlay:
            config = re.sub(rf"^\s*#\s*(dtoverlay={name}\s*(,|$))", r"\1", config, flags=re.M)
        else:
            config = re.sub(rf"^\s*(dtoverlay={name}\s*(,|$))", r"#\1", config, flags=re.M)
    return config


def cmd_hat(overlay: str) -> None:
    if overlay not in HAT_OVERLAYS:
        raise Refused(f"not a HAT overlay: {overlay} ({', '.join(HAT_OVERLAYS)})")
    write_atomic(CONFIG_TXT, select_overlay(Path(CONFIG_TXT).read_text(), overlay))
    done = subprocess.run([SEED, overlay], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise Refused(f"seed.sh {overlay} failed: {done.stderr.strip()}")
    subprocess.run(["systemctl", "--no-block", "reboot"], check=True)


def main(argv: list[str]) -> int:
    commands = {"device": cmd_device, "rate": cmd_rate, "period": cmd_period, "hat": cmd_hat}
    if argv == ["list"]:
        print(json.dumps(device_list()))
        return 0
    if not (argv in (["reset"], ["refresh"]) or (len(argv) == 2 and argv[0] in commands)):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if os.geteuid() != 0:
        print("pistomp-audio-select: run as root (sudo -n)", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("pistomp-audio-select: another change is in progress", file=sys.stderr)
            return 1
        try:
            if argv == ["reset"]:
                cmd_device("hw:0")
            elif argv == ["refresh"]:
                if not can_reload():
                    raise Refused("the JACK unit cannot reload")
                reload_sound()
            else:
                commands[argv[0]](argv[1])
        except (Refused, OSError, subprocess.CalledProcessError) as e:
            print(f"pistomp-audio-select: {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
