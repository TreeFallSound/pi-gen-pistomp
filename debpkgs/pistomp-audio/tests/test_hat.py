"""Tests for files/pistomp_hat.py. Run: python3 -m unittest discover -s tests"""

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "files" / "pistomp_hat.py"


class HatProbe(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("pistomp_hat", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for d in ("platform", "i2c", "drivers"):
            (tmp / d).mkdir()
        (tmp / "i2c" / "i2c-1").mkdir()  # an adapter, never a codec
        self.tmp = tmp
        self.deferred = tmp / "devices_deferred"
        self.deferred.write_text("")
        for name, value in [("PLATFORM_DEVICES", str(tmp / "platform")),
                            ("I2C_DEVICES", str(tmp / "i2c")),
                            ("DEFERRED", str(self.deferred))]:
            self.enterContext(mock.patch.object(self.m, name, value))
        self.settled = self.enterContext(mock.patch.object(self.m, "udev_settled", return_value=True))

    def dev(self, bus, name, bound=False, chip=None):
        d = self.tmp / bus / name
        d.mkdir()
        if bound:
            os.symlink(self.tmp / "drivers", d / "driver")
        if chip:
            (d / "name").write_text(chip + "\n")

    def defer(self, *names):
        self.deferred.write_text("".join(f"{n}\t\n" for n in names))

    def test_wrong_overlay_codec_did_not_answer(self):
        # As measured on a Pi 5: hifiberry-dacplusadc on an IQaudIO board.
        self.dev("platform", "soc@107c000000:sound")
        self.dev("i2c", "1-004d", chip="pcm5122")
        self.defer("soc@107c000000:sound")
        self.assertEqual(self.m.failure(), "the overlay's pcm5122 at 1-004d did not answer")

    def test_sound_device_that_failed_its_own_probe(self):
        self.dev("platform", "soc:sound")
        self.dev("i2c", "1-001a", bound=True, chip="da7213")
        self.assertEqual(self.m.failure(), "soc:sound failed to probe")

    def test_bound_card_is_not_a_failure(self):
        self.dev("platform", "soc:sound", bound=True)
        self.dev("i2c", "1-001a", bound=True, chip="da7213")
        self.assertIsNone(self.m.failure())

    def test_codec_still_deferred_is_pending(self):
        self.dev("platform", "soc:sound")
        self.dev("i2c", "1-001a", chip="da7213")
        self.defer("soc:sound", "1-001a")
        self.assertIsNone(self.m.failure())

    def test_card_deferred_behind_a_bound_codec_is_pending(self):
        self.dev("platform", "soc:sound")
        self.dev("i2c", "1-001a", bound=True, chip="da7213")
        self.defer("soc:sound")
        self.assertIsNone(self.m.failure())

    def test_no_sound_device_means_no_overlay(self):
        self.deferred.unlink()  # not needed to tell
        self.assertEqual(self.m.failure(), "no HAT overlay is enabled")

    def test_no_sound_device_while_udev_is_busy_is_pending(self):
        self.settled.return_value = False
        self.assertIsNone(self.m.failure())

    def test_udev_still_busy_is_pending(self):
        self.dev("platform", "soc:sound")
        self.dev("i2c", "1-004d", chip="pcm5122")
        self.defer("soc:sound")
        self.settled.return_value = False
        self.assertIsNone(self.m.failure())

    def test_unreadable_deferred_list_is_pending(self):
        self.dev("platform", "soc:sound")
        self.dev("i2c", "1-004d", chip="pcm5122")
        self.deferred.unlink()
        self.assertIsNone(self.m.failure())


if __name__ == "__main__":
    unittest.main()
