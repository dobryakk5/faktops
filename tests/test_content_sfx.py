import shutil
import subprocess
import unittest
from array import array
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


@unittest.skipUnless(find_spec("PIL"), "Монтаж требует Pillow")
class SoundEffectsTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg"), "Монтаж требует FFmpeg")
    def test_padding_is_trimmed_before_frame_delay(self):
        from content.conveyer import effect_filter

        for frame, padding in [(36, 0), (36, 500), (606, 350)]:
            with self.subTest(frame=frame, padding=padding):
                samples = array("h", subprocess.check_output([
                    "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    f"sine=f=1100:d=0.1:r=44100,adelay={padding}:all=1",
                    "-filter_complex", effect_filter(0, frame, 0.9, True),
                    "-map", "[sfx0]", "-ac", "1", "-f", "s16le", "-",
                ]))
                onset = next(i for i, sample in enumerate(samples) if abs(sample) > 250)
                self.assertAlmostEqual(onset / 48000, frame / 30, delta=0.001)

    def test_cached_preview_and_legacy_wav(self):
        from content.conveyer import resolve_effect

        with TemporaryDirectory() as tmp, patch("content.freesound.fetch_preview") as download:
            assets = Path(tmp)
            mp3 = assets / "sfx_stamp.mp3"
            wav = mp3.with_suffix(".wav")
            sources = {mp3.name: {"id": 470710, "max_duration": 2}}
            wav.touch()
            self.assertEqual(resolve_effect(assets, mp3.name, sources, False), wav)
            mp3.touch()
            self.assertEqual(resolve_effect(assets, mp3.name, sources, True), mp3)
            download.assert_not_called()
