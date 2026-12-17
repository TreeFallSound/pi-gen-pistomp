"""Tests for files/pistomp-audio-irq.py's channel lookup. Run: python3 -m unittest discover -s tests"""

import importlib.util
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "files" / "pistomp-audio-irq.py"


class AudioIrqChannels(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("audio_irq", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_two_channels_are_used_at_once(self):
        channels = {"dma2chan4": "1f000a4000.i2s", "dma2chan5": "1f000a4000.i2s"}
        with mock.patch.object(self.m, "find_audio_channels", return_value=channels) as find:
            self.assertEqual(self.m.audio_channels(), channels)
        find.assert_called_once()

    def test_no_channels_stop_without_waiting(self):
        # pcm-check already waited for the HAT; no card leaves nothing to raise.
        with mock.patch.object(self.m, "find_audio_channels", return_value={}) as find:
            with self.assertRaises(SystemExit):
                self.m.audio_channels()
        find.assert_called_once()


if __name__ == "__main__":
    unittest.main()
