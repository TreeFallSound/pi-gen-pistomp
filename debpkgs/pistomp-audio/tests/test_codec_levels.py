"""Tests for files/pistomp-codec-levels.sh. Run: python3 -m unittest discover -s tests"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

FILES = Path(__file__).resolve().parent.parent / "files"
DAC, ZC = "DAC Volume", "Aux ZC Switch"

# A mixer kept in one file per control.
AMIXER = """#!/bin/sh
for a in "$@"; do
    case "$a" in cget|cset) verb=$a ;; name=*) f="$MIXER/${a#name=}" ;; esac
    last=$a
done
[ "$verb" = cset ] && [ ! -e "$MIXER/stuck" ] && printf %s "$last" > "$f"
echo "  : values=$(cat "$f")"
"""
ALSACTL = """#!/bin/sh
[ -e "$MIXER/full" ] && exit 1
echo "$@" > "$MIXER/stored"
"""


class CodecLevels(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for d in ("bin", "mixer", "asound/IQaudIOCODEC"):
            (self.tmp / d).mkdir(parents=True)
        for name, body in (("amixer", AMIXER), ("alsactl", ALSACTL), ("udevadm", "#!/bin/sh\n")):
            (self.tmp / "bin" / name).write_text(body)
            (self.tmp / "bin" / name).chmod(0o755)
        self.marker = self.tmp / "state" / "done"
        self.set(DAC, "114,114")
        self.set(ZC, "off,off")

    def set(self, control, value):
        (self.tmp / "mixer" / control).write_text(value)

    def run_it(self):
        env = {
            **os.environ,
            "PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}",
            "MIXER": str(self.tmp / "mixer"),
            "PISTOMP_ASOUND": str(self.tmp / "asound"),
            "PISTOMP_ALSA_STATE": str(self.tmp / "asound.state"),
            "PISTOMP_LEVELS_MARKER": str(self.marker),
        }
        done = subprocess.run(["sh", str(FILES / "pistomp-codec-levels.sh")], env=env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def levels(self):
        return [(self.tmp / "mixer" / c).read_text() for c in (DAC, ZC)]

    def stored(self):
        return (self.tmp / "mixer" / "stored").exists()

    def test_moves_the_old_defaults_and_saves(self):
        self.run_it()
        self.assertEqual(self.levels(), ["112,112", "on,on"])
        self.assertTrue(self.stored() and self.marker.exists())

    def test_leaves_a_level_the_player_chose(self):
        self.set(DAC, "100,100")
        self.run_it()
        self.assertEqual(self.levels(), ["100,100", "on,on"])
        self.assertTrue(self.marker.exists())

    def test_runs_once(self):
        self.run_it()
        self.set(DAC, "114,114")
        self.run_it()
        self.assertEqual(self.levels()[0], "114,114")

    def test_waits_for_the_iqaudio_card(self):
        (self.tmp / "asound" / "IQaudIOCODEC").rmdir()
        self.run_it()
        self.assertEqual(self.levels(), ["114,114", "off,off"])
        self.assertFalse(self.marker.exists())

    def test_tries_again_if_it_cannot_change_or_save(self):
        for trouble in ("stuck", "full"):
            with self.subTest(trouble=trouble):
                self.set(DAC, "114,114")
                (self.tmp / "mixer" / trouble).touch()
                self.run_it()
                self.assertFalse(self.marker.exists())
                (self.tmp / "mixer" / trouble).unlink()

    def test_new_pedals_ship_the_new_levels(self):
        blocks = (FILES / "iqaudiocodec.state").read_text().split("\n\tcontrol.")
        for control, value in ((DAC, "112"), (ZC, "true"), ("Aux Volume", "50")):
            block = next(b for b in blocks if f"name '{control}'" in b)
            self.assertIn(f"value.0 {value}\n", block)
            self.assertIn(f"value.1 {value}\n", block)
        for band in range(1, 6):  # +9 dB is unity: see docs/audio.md
            block = next(b for b in blocks if f"name 'DAC EQ{band} Volume'" in b)
            self.assertIn("dbvalue.0 900\n", block)


if __name__ == "__main__":
    unittest.main()
