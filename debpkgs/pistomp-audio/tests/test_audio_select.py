"""Tests for files/pistomp-audio-select.py. Run: python3 -m unittest discover -s tests"""

import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "files" / "pistomp-audio-select.py"

UR22C_STREAM = """Steinberg UR22C at usb-xhci-hcd.0-1, high speed : USB Audio

Playback:
  Status: Stop
  Interface 1
    Altset 1
    Format: S32_LE
    Channels: 2
    Rates: 44100, 48000, 88200, 96000, 176400, 192000
  Interface 1
    Altset 2
    Channels: 4
    Rates: 44100, 48000

Capture:
  Status: Stop
  Interface 2
    Altset 1
    Channels: 2
    Rates: 44100, 48000, 88200, 96000
"""

CONFIG = """[all]
#dtoverlay=audioinjector-wm8731-audio
dtoverlay=iqaudio-codec
#dtoverlay=hifiberry-dacplusadc
dtoverlay=midi-uart0
"""

JACK = 'JACK_SAMPLE_RATE="48000"\nJACK_PERIOD=""\nJACK_DEVICE="hw:0"\nJACK_NPERIODS="2"\n'


class AudioSelect(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("audio_select", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.tmp = tmp
        for d in ("asound", "hats", "boot", "run"):
            (tmp / d).mkdir()
        (tmp / "hats" / "iqaudiocodec.state").write_text("state.IQaudIOCODEC {\n}\n")
        (tmp / "hats" / "hifiberry.state").write_text("state.sndrpihifiberry {\n}\n")
        (tmp / "boot" / "config.txt").write_text(CONFIG)
        (tmp / "jack").write_text(JACK)
        (tmp / "model").write_text("Raspberry Pi 5 Model B Rev 1.0\x00")
        (tmp / "seed.sh").write_text('#!/bin/sh\necho "$1" > "$(dirname "$0")/seeded"\n')
        (tmp / "seed.sh").chmod(0o755)
        self.cards_text = []
        for name, value in [
            ("JACK_DEFAULTS", str(tmp / "jack")),
            ("JACK_BACKEND", str(tmp / "run" / "jack-backend")),
            ("ASOUND", str(tmp / "asound")),
            ("CONFIG_TXT", str(tmp / "boot" / "config.txt")),
            ("HAT_STATES", str(tmp / "hats")),
            ("SEED", str(tmp / "seed.sh")),
            ("MODEL", str(tmp / "model")),
            ("LOCK", str(tmp / "run" / "lock")),
        ]:
            self.enterContext(mock.patch.object(self.m, name, value))
        self.success_exit = "SIGKILL"
        self.can_reload = "no"
        self.status_after_reload = None
        self.systemctl = []
        real_run = self.m.subprocess.run

        def run(args, **kw):
            if args[0] == "systemctl":
                self.systemctl.append(args[1:])
                out = ""
                if args[1] == "show":
                    out = self.can_reload if args[4] == "CanReload" else self.success_exit
                if args[1] == "reload" and self.status_after_reload is not None:
                    self.publish_backend(self.status_after_reload)
                return self.m.subprocess.CompletedProcess(args, 0, out, "")
            return real_run(args, **kw)

        self.enterContext(mock.patch.object(self.m.subprocess, "run", run))
        self.enterContext(mock.patch.object(self.m.os, "geteuid", lambda: 0))

    def card(self, index, card_id, name, stream=None, pcms=("pcm0c", "pcm0p")):
        card = self.tmp / "asound" / f"card{index}"
        card.mkdir()
        (card / "id").write_text(card_id + "\n")
        for p in pcms:
            (card / p).mkdir()
        if stream is not None:
            (card / "stream0").write_text(stream)
        os.symlink(card.name, self.tmp / "asound" / card_id)
        self.cards_text.append(f"{index:2d} [{card_id:<15s}]: Driver - {name}\n{'':22s}{name}\n")
        (self.tmp / "asound" / "cards").write_text("".join(self.cards_text))

    def hat(self):
        self.card(0, "IQaudIOCODEC", "IQaudIOCODEC")

    def ur22c(self, index=1):
        self.card(index, "UR22C", "Steinberg UR22C", UR22C_STREAM)

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = self.m.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def jack(self):
        return (self.tmp / "jack").read_text()

    def publish_backend(self, restart_needed):
        tmp = self.tmp / "run" / "jack-backend.tmp"
        tmp.write_text(f"BACKEND=alsa\nRESTART_NEEDED={restart_needed}\n")
        tmp.replace(self.m.JACK_BACKEND)

    # --- list ---

    def test_list(self):
        self.hat()
        self.ur22c()
        self.card(7, "Probe", "Loopback")  # no stream0: never offered
        code, out, _ = self.run_main("list")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {
            "current": "hw:0",
            "hat": {"overlay": "iqaudio-codec", "detected": True},
            "cards": [{"id": "UR22C", "name": "Steinberg UR22C", "supported": True,
                       "rates": [44100, 48000, 88200, 96000]}],
        })

    def test_list_hat_missing_and_ambiguous_overlay(self):
        (self.tmp / "boot" / "config.txt").write_text("dtoverlay=iqaudio-codec\ndtoverlay=hifiberry-dacplusadc\n")
        _, out, _ = self.run_main("list")
        self.assertEqual(json.loads(out)["hat"], {"overlay": "", "detected": False})

    def test_list_filter(self):
        self.card(1, "OutOnly", "Out", "Playback:\n    Rates: 48000\n")
        self.card(2, "NoCapturePcm", "N", UR22C_STREAM, pcms=("pcm0p",))
        self.card(3, "Cont", "Continuous", "Playback:\n    Rates: 8000 - 48000 (continuous)\n"
                  "Capture:\n    Rates: 44100, 48000, 96000\n")
        _, out, _ = self.run_main("list")
        self.assertEqual(json.loads(out)["cards"],
                         [{"id": "Cont", "name": "Continuous", "supported": True, "rates": [44100, 48000]}])

    def test_list_supported_follows_the_rate(self):
        self.ur22c()
        (self.tmp / "jack").write_text(JACK.replace("48000", "88200"))
        _, out, _ = self.run_main("list")
        self.assertTrue(json.loads(out)["cards"][0]["supported"])
        (self.tmp / "jack").write_text(JACK.replace("48000", "32000"))
        _, out, _ = self.run_main("list")
        self.assertFalse(json.loads(out)["cards"][0]["supported"])

    def test_list_hides_usb_on_a_pi3(self):
        self.ur22c()
        (self.tmp / "model").write_text("Raspberry Pi 3 Model A Plus Rev 1.0\x00")
        _, out, _ = self.run_main("list")
        self.assertEqual(json.loads(out)["cards"], [])

    # --- device ---

    def test_device_writes_and_restarts_with_sigkill(self):
        self.ur22c()
        code, _, err = self.run_main("device", "hw:CARD=UR22C")
        self.assertEqual((code, err), (0, ""))
        self.assertIn('JACK_DEVICE="hw:CARD=UR22C"\n', self.jack())
        self.assertIn('JACK_NPERIODS="2"\n', self.jack())
        self.assertEqual(self.systemctl[2:], [["kill", "-s", "KILL", "jack"], ["--no-block", "restart", "jack"]])

    def test_device_on_an_old_unit_restarts_without_sigkill(self):
        self.ur22c()
        self.success_exit = ""
        self.assertEqual(self.run_main("device", "hw:CARD=UR22C")[0], 0)
        self.assertEqual(self.systemctl[2:], [["--no-block", "restart", "jack"]])

    def test_device_reloads_without_restarting_on_a_compatible_host(self):
        self.ur22c()
        self.can_reload = "yes"
        self.status_after_reload = "0"
        self.assertEqual(self.run_main("device", "hw:CARD=UR22C")[0], 0)
        self.assertIn('JACK_DEVICE="hw:CARD=UR22C"\n', self.jack())
        self.assertEqual(self.systemctl[1:], [["start", "jack"], ["reload", "jack"]])

    def test_refresh_restarts_only_when_the_host_requests_it(self):
        self.can_reload = "yes"
        self.publish_backend("0")
        self.status_after_reload = "1"
        before = self.jack()
        self.assertEqual(self.run_main("refresh")[0], 0)
        self.assertEqual(self.jack(), before)
        self.assertEqual(self.systemctl[1:3], [["start", "jack"], ["reload", "jack"]])
        self.assertEqual(self.systemctl[4:], [["kill", "-s", "KILL", "jack"], ["--no-block", "restart", "jack"]])

    def test_refresh_refuses_stale_restart_status(self):
        self.can_reload = "yes"
        self.publish_backend("1")
        code, _, err = self.run_main("refresh")
        self.assertEqual(code, 1)
        self.assertIn("new backend status", err)
        self.assertEqual(self.systemctl[1:], [["start", "jack"], ["reload", "jack"]])

    def test_refresh_does_not_restart_a_stock_unit(self):
        code, _, err = self.run_main("refresh")
        self.assertEqual(code, 1)
        self.assertIn("cannot reload", err)
        self.assertEqual(len(self.systemctl), 1)

    def test_device_refusals_leave_the_file(self):
        self.ur22c()
        (self.tmp / "jack").write_text(JACK.replace("48000", "32000"))
        before = self.jack()
        for target, msg in [("hw:CARD=Gone", "not connected"), ("hw:CARD=UR22C", "32000"),
                            ("hw:1", "not a device"), ("hw:CARD=../x", "not a device")]:
            code, _, err = self.run_main("device", target)
            self.assertEqual(code, 1, target)
            self.assertIn(msg, err)
        self.assertEqual(self.jack(), before)
        self.assertEqual(self.systemctl, [])

    def test_device_hat_by_id_is_hw0_and_needs_no_card(self):
        (self.tmp / "jack").write_text(JACK.replace('"hw:0"', '"hw:CARD=UR22C"'))
        self.assertEqual(self.run_main("device", "hw:CARD=IQaudIOCODEC")[0], 0)
        self.assertIn('JACK_DEVICE="hw:0"', self.jack())

    def test_reset(self):
        (self.tmp / "jack").write_text(JACK.replace('"hw:0"', '"hw:CARD=UR22C"'))
        self.assertEqual(self.run_main("reset")[0], 0)
        self.assertIn('JACK_DEVICE="hw:0"', self.jack())

    def test_device_on_a_pi3(self):
        self.ur22c()
        (self.tmp / "model").write_text("Raspberry Pi 3 Model A Plus Rev 1.0\x00")
        code, _, err = self.run_main("device", "hw:CARD=UR22C")
        self.assertEqual(code, 1)
        self.assertIn("Pi 3", err)

    def test_missing_defaults_file(self):
        (self.tmp / "jack").unlink()
        code, _, err = self.run_main("reset")
        self.assertEqual(code, 1)
        self.assertIn("firstboot", err)

    # --- rate and period ---

    def test_rate(self):
        self.assertEqual(self.run_main("rate", "96000")[0], 0)
        self.assertIn('JACK_SAMPLE_RATE="96000"', self.jack())
        self.assertEqual(self.run_main("rate", "12345")[0], 1)

    def test_rate_the_external_card_cannot_run(self):
        self.card(1, "Cd", "48k only", "Playback:\n    Rates: 48000\nCapture:\n    Rates: 48000\n")
        (self.tmp / "jack").write_text(JACK.replace('"hw:0"', '"hw:CARD=Cd"'))
        code, _, err = self.run_main("rate", "44100")
        self.assertEqual(code, 1)
        self.assertIn("Cd does not run at 44100", err)

    def test_period(self):
        self.assertEqual(self.run_main("period", "256")[0], 0)
        self.assertIn('JACK_PERIOD="256"', self.jack())
        self.assertEqual(self.run_main("period", "default")[0], 0)
        self.assertIn('JACK_PERIOD=""', self.jack())
        self.assertEqual(self.run_main("period", "100")[0], 1)

    def test_a_missing_key_is_appended(self):
        (self.tmp / "jack").write_text('JACK_SAMPLE_RATE="48000"\n')
        self.run_main("period", "512")
        self.assertEqual(self.jack(), 'JACK_SAMPLE_RATE="48000"\nJACK_PERIOD="512"\n')

    # --- hat ---

    def test_hat(self):
        code, _, err = self.run_main("hat", "hifiberry-dacplusadc")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual((self.tmp / "boot" / "config.txt").read_text(), """[all]
#dtoverlay=audioinjector-wm8731-audio
#dtoverlay=iqaudio-codec
dtoverlay=hifiberry-dacplusadc
dtoverlay=midi-uart0
""")
        self.assertEqual((self.tmp / "seeded").read_text().strip(), "hifiberry-dacplusadc")
        self.assertEqual(self.systemctl, [["--no-block", "reboot"]])

    def test_hat_without_its_line(self):
        (self.tmp / "boot" / "config.txt").write_text("dtoverlay=iqaudio-codec\n")
        code, _, err = self.run_main("hat", "hifiberry-dacplusadc")
        self.assertEqual(code, 1)
        self.assertIn("no dtoverlay=hifiberry-dacplusadc", err)
        self.assertEqual((self.tmp / "boot" / "config.txt").read_text(), "dtoverlay=iqaudio-codec\n")
        self.assertEqual(self.systemctl, [])

    # --- arguments ---

    def test_usage_and_root(self):
        self.assertEqual(self.run_main()[0], 2)
        self.assertEqual(self.run_main("device")[0], 2)
        self.assertEqual(self.run_main("bogus", "x")[0], 2)
        with mock.patch.object(self.m.os, "geteuid", lambda: 1000):
            code, _, err = self.run_main("reset")
        self.assertEqual(code, 1)
        self.assertIn("root", err)


if __name__ == "__main__":
    unittest.main()
