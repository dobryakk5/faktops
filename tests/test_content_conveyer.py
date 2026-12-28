import json
import shutil
import subprocess
import unittest
from array import array
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


@unittest.skipUnless(find_spec("PIL"), "Монтаж требует Pillow")
class ConveyerTest(unittest.TestCase):
    def test_paper_and_steam_move_in_export_layers(self):
        from PIL import Image, ImageChops
        from content import conveyer

        scenes = json.loads(conveyer.DEFAULT_MANIFEST.read_text())["scenes"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            conveyer.write_steam(root / "steam", 31)
            for scene in scenes:
                if "paper_motion" in scene:
                    conveyer.write_paper_motion(root / scene["file"], 70, scene["paper_motion"])
            for folder in root.iterdir():
                files = sorted(folder.glob("*.png"))
                with Image.open(files[0]) as first, Image.open(files[-1]) as last:
                    delta = ImageChops.difference(first.getchannel("A"), last.getchannel("A"))
                    self.assertIsNotNone(delta.getbbox(), folder.name)

    def test_scene_voice_selection(self):
        from content.conveyer import main

        with TemporaryDirectory() as tmp, patch("content.conveyer.render") as render:
            folder = Path(tmp)
            (folder / "manifest.json").write_text(json.dumps({
                "voiceover": "voice.wav", "scenes": [{"frames": 90}, {"frames": 180}, {"frames": 30}],
            }))
            args = ["--assets", tmp, "--scene", "2"]
            main(args)
            self.assertEqual(render.call_args.kwargs["voice_window"], (90, 300))
            self.assertEqual(render.call_args.args[2], Path("scene_02.mp4"))
            (folder / "voice2.wav").touch()
            main(args)
            self.assertIsNone(render.call_args.kwargs["voice_window"])
            self.assertEqual(render.call_args.args[0]["voiceover"], "voice2.wav")
            main([*args, "--voiceover", str(folder / "other.wav")])
            self.assertEqual(render.call_args.args[0]["voiceover"], str((folder / "other.wav").resolve()))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Нужны FFmpeg и ffprobe")
    def test_cache_ignores_audio_and_repairs_corruption(self):
        from PIL import Image
        from content import conveyer

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "frame.png"
            Image.new("RGB", (90, 160), "white").save(src)
            build = root / "build"
            build.mkdir()
            scene = {"frames": 3, "file": src.name}
            with patch.object(conveyer, "render_scene", wraps=conveyer.render_scene) as encode:
                conveyer.scene_clip(0, scene, src, build, None)
                scene["sfx"] = [{"file": "tick.wav", "volume": 0.3}]
                conveyer.scene_clip(0, scene, src, build, None)
                self.assertEqual(encode.call_count, 1)
                cached = next((root / ".faktops-cache").glob("*.mp4"))
                cached.write_bytes(b"broken")
                conveyer.scene_clip(0, scene, src, build, None)
                self.assertEqual(encode.call_count, 2)
                scene["frames"] += 1
                conveyer.scene_clip(0, scene, src, build, None)
                self.assertEqual(encode.call_count, 3)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Нужны FFmpeg и ffprobe")
    def test_short_voice_stamp_and_end_card(self):
        from PIL import Image, ImageFont
        from content import conveyer

        for name in ("DejaVuSans.ttf", "Arial.ttf", "Arial Bold.ttf"):
            try:
                font = str(Path(ImageFont.truetype(name, 40).path).resolve())
                break
            except OSError:
                continue
        else:
            self.skipTest("Нужен DejaVu Sans или Arial")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "result.mp4"
            Image.new("RGB", (90, 160), "white").save(root / "frame.png")
            for file, source in [("voice.wav", "sine=f=300:d=27"),
                                 ("stamp.wav", "sine=f=3000:d=0.1,adelay=350:all=1")]:
                conveyer.ffmpeg("-f", "lavfi", "-i", source, str(root / file))
            manifest = {
                "voiceover": "voice.wav", "fonts": {"mono": font, "serif": font},
                "freesound": {"missing.mp3": {"id": 1}},
                "scenes": [
                    {"file": "frame.png", "frames": 750, "ai_video": {"out": "animation.mp4"},
                     "sfx": [{"file": "missing.mp3", "volume": 0.1}],
                     "stamp": {"frame": 606, "text": "OK", "sfx": {"file": "stamp.wav", "volume": 1}}},
                    {"file": "frame.png", "frames": 120,
                     "end_card": {"brand": "FaktOps", "tagline": "Test", "url": "test", "stamp": "OK"}},
                ],
            }
            with patch("content.conveyer.generate_video_bettertoken") as paid, \
                    patch("content.freesound.fetch_preview") as download:
                conveyer.render(manifest, root, output, allow_bettertoken=True, fetch_sfx=True, check_only=True)
                paid.assert_not_called()
                download.assert_not_called()
                self.assertFalse(output.exists())
                self.assertFalse((root / ".faktops-cache").exists())
            conveyer.render(manifest, root, output)
            tracks = {s["codec_type"]: s for s in conveyer.probe(output)["streams"]}
            self.assertEqual(int(tracks["video"]["nb_frames"]), 870)
            for track in tracks.values():
                self.assertAlmostEqual(float(track["duration"]), 29, places=3)
            # Sample the stamp and end card immediately before and at their first frame.
            select = "+".join(f"eq(n,{n})" for n in (605, 606, 749, 750, 869))
            pixels = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(output), "-vf",
                f"select='{select}',scale=108:192,format=gray", "-fps_mode", "vfr", "-f", "rawvideo", "-",
            ])
            size = 108 * 192
            self.assertEqual(len(pixels), 5 * size)
            def dark(index, top, bottom):
                return sum(v < 200 for v in pixels[index*size + top*108:index*size + bottom*108])
            self.assertEqual(dark(0, 125, 150), 0)
            self.assertGreater(dark(1, 125, 150), 10)
            self.assertEqual(dark(2, 45, 70), 0)
            for i in (3, 4):
                self.assertGreater(dark(i, 45, 70), 10)
            pcm = array("h", subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(output), "-ac", "1", "-ar", "48000", "-f", "s16le", "-",
            ]))
            # The 3 kHz stamp has much steeper sample changes than the 300 Hz voice.
            hit = 606 * 1600
            onset = next(i for i in range(hit - 1600, hit + 1600) if abs(pcm[i] - pcm[i-1]) > 800)
            self.assertLessEqual(abs(onset - hit), 48)
            self.assertLess(max(map(abs, pcm[27 * 48000 + 2400:])), 20)
