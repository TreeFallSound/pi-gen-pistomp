"""Tests for files/pistomp-pcm-check.py. Run: python3 -m unittest discover -s tests"""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "files" / "pistomp-pcm-check.py"
# pcm-check imports pistomp_hat from its own directory, as it does when installed.
sys.path.insert(0, str(SCRIPT.parent))


class PcmCheck(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("pcm_check", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (tmp / "sound").mkdir()
        (tmp / "platform").mkdir()
        (tmp / "usb").mkdir()
        (tmp / "hats").mkdir()
        (tmp / "hats" / "iqaudiocodec.state").write_text("state.IQaudIOCODEC {\n}\n")
        self.tmp = tmp
        for name, value in [
            ("SOUND_CLASS", str(tmp / "sound")),
            ("PLATFORM_DRIVERS", str(tmp / "platform")),
            ("JACK_DEFAULTS", str(tmp / "jack")),
            ("CARD_WAIT_SECONDS", 0),
            ("HAT_STATES", str(tmp / "hats")),
        ]:
            self.enterContext(mock.patch.object(self.m, name, value))

    def card(self, index, card_id, drivers):
        card = self.tmp / "sound" / f"card{index}"
        card.mkdir()
        (card / "id").write_text(card_id + "\n")
        driver = self.tmp / drivers / "drv"
        driver.mkdir(exist_ok=True)
        (driver / "bind").write_text("")
        (driver / "unbind").write_text("")
        dev = self.tmp / f"dev{index}"
        dev.mkdir()
        os.symlink(driver, dev / "driver")
        os.symlink(dev, card / "device")

    def main(self, device):
        (self.tmp / "jack").write_text(f'JACK_DEVICE="{device}"\n')
        return self.m.main()

    def test_card_forms_resolve(self):
        self.card(0, "IQaudIOCODEC", "platform")
        self.card(1, "UR22C", "usb")
        for device, index in [("hw:0", 0), ("hw:0,0", 0), ("hw:UR22C", 1),
                              ("hw:CARD=UR22C", 1), ("hw:CARD=UR22C,DEV=0", 1)]:
            with self.subTest(device=device):
                self.assertEqual(self.m.card_index(device), index)
        self.assertIsNone(self.m.card_index("hw:CARD=Helix"))

    def test_absent_external_card_does_not_wait_or_fail(self):
        self.card(0, "IQaudIOCODEC", "platform")
        with mock.patch.object(self.m.time, "sleep", side_effect=AssertionError("waited")):
            for device in ["hw:CARD=UR22C", "hw:UR22C", "hw:UR22C,0"]:
                with self.subTest(device=device):
                    self.assertEqual(self.main(device), 0)

    def test_present_usb_card_is_not_probed(self):
        self.card(1, "UR22C", "usb")
        with mock.patch.object(self.m, "probe_pcm", side_effect=AssertionError("probed")):
            for device in ["hw:CARD=UR22C", "hw:UR22C"]:
                with self.subTest(device=device):
                    self.assertEqual(self.main(device), 0)

    def test_platform_card_named_by_id_is_still_checked(self):
        self.card(0, "IQaudIOCODEC", "platform")
        with mock.patch.object(self.m, "probe_pcm", return_value="ok") as probe:
            self.assertEqual(self.main("hw:CARD=IQaudIOCODEC"), 0)
        probe.assert_called_once_with(0)

    def test_an_absent_hat_named_by_id_keeps_the_wait_and_the_failure(self):
        with self.assertRaises(SystemExit):
            self.main("hw:IQaudIOCODEC")

    def test_a_failed_hat_ends_the_wait_after_two_readings(self):
        self.enterContext(mock.patch.object(self.m, "CARD_WAIT_SECONDS", 30))
        self.enterContext(mock.patch.object(self.m.time, "sleep"))
        failure = self.enterContext(mock.patch.object(
            self.m.pistomp_hat, "failure", return_value="the overlay's pcm5122 at 1-004d did not answer"))
        with self.assertRaises(SystemExit):
            self.main("hw:0")
        self.assertEqual(failure.call_count, 2)

    def test_a_pending_hat_keeps_waiting(self):
        self.enterContext(mock.patch.object(self.m, "CARD_WAIT_SECONDS", 30))
        readings = ["failed", None, "failed", None]
        failure = self.enterContext(mock.patch.object(
            self.m.pistomp_hat, "failure", side_effect=lambda: readings.pop(0) if readings else None))

        def tick(_):
            if not readings:
                self.card(0, "IQaudIOCODEC", "platform")
        self.enterContext(mock.patch.object(self.m.time, "sleep", side_effect=tick))
        with mock.patch.object(self.m, "probe_pcm", return_value="ok"):
            self.assertEqual(self.main("hw:0"), 0)
        self.assertEqual(failure.call_count, 4)

    def repair(self, states):
        """Run a repair where each probe returns the next state. Return the waits and the restore mock."""
        self.card(0, "IQaudIOCODEC", "platform")
        clock = [0.0]
        waits = []

        def sleep(seconds):
            waits.append(seconds)
            clock[0] += seconds
        self.enterContext(mock.patch.object(self.m.time, "sleep", side_effect=sleep))
        self.enterContext(mock.patch.object(self.m.time, "monotonic", side_effect=lambda: clock[0]))
        self.enterContext(mock.patch.object(
            self.m, "probe_pcm", side_effect=lambda _: states.pop(0) if states else "broken"))
        self.rebind = self.enterContext(mock.patch.object(self.m, "rebind"))
        return waits, self.enterContext(mock.patch.object(self.m, "alsa_restore"))

    def test_a_repair_ends_as_soon_as_the_card_opens(self):
        waits, restore = self.repair(["broken", "broken", "broken", "ok"])
        self.assertEqual(self.main("hw:0"), 0)
        self.assertEqual(waits, [self.m.POLL_SECONDS] * 2)
        self.rebind.assert_called_once()
        restore.assert_called_once_with(0)

    def test_a_card_that_stays_broken_gets_every_attempt(self):
        _, restore = self.repair([])
        with self.assertRaises(SystemExit):
            self.main("hw:0")
        self.assertEqual(self.rebind.call_count, self.m.MAX_ATTEMPTS)
        restore.assert_not_called()

    def test_a_missing_index_card_still_fails(self):
        self.card(0, "IQaudIOCODEC", "platform")
        with self.assertRaises(SystemExit):
            self.main("hw:1")


if __name__ == "__main__":
    unittest.main()
