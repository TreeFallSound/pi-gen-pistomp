"""Tests for files/pistomp-audio-irq.py's wait. Run: python3 -m unittest discover -s tests"""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "files" / "pistomp-audio-irq.py"
# The script imports pistomp_hat from its own directory, as it does when installed.
sys.path.insert(0, str(SCRIPT.parent))


class AudioIrqWait(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("audio_irq", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.sleep = self.enterContext(mock.patch.object(self.m.time, "sleep"))

    def test_a_failed_hat_ends_the_wait_after_two_readings(self):
        self.enterContext(mock.patch.object(self.m, "find_audio_channels", return_value={}))
        failure = self.enterContext(mock.patch.object(
            self.m.pistomp_hat, "failure", return_value="no HAT overlay is enabled"))
        with self.assertRaises(SystemExit):
            self.m.wait_for_audio_channels()
        self.assertEqual(failure.call_count, 2)
        self.assertEqual(self.sleep.call_count, 1)

    def test_a_pending_hat_keeps_waiting_for_its_channels(self):
        channels = {"dma0chan4": "1f000a0000.i2s", "dma0chan5": "1f000a0000.i2s"}
        found = [{}, {}, {}, channels]
        self.enterContext(mock.patch.object(self.m, "find_audio_channels", side_effect=found))
        self.enterContext(mock.patch.object(self.m.pistomp_hat, "failure", side_effect=["x", None, "x"]))
        self.assertEqual(self.m.wait_for_audio_channels(), channels)

    def test_channels_present_never_ask_the_probe(self):
        channels = {"dma0chan4": "a.i2s", "dma0chan5": "a.i2s"}
        self.enterContext(mock.patch.object(self.m, "find_audio_channels", return_value=channels))
        failure = self.enterContext(mock.patch.object(self.m.pistomp_hat, "failure"))
        self.assertEqual(self.m.wait_for_audio_channels(), channels)
        failure.assert_not_called()


if __name__ == "__main__":
    unittest.main()
