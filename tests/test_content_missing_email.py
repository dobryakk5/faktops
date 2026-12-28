import json
import unittest
from pathlib import Path


class MissingEmailTest(unittest.TestCase):
    def setUp(self):
        folder = Path("content/episodes/002_missing_email")
        self.timeline = json.loads((folder / "remotion.json").read_text())
        self.story = json.loads((folder / "storyboard.json").read_text())

    def test_drafts_reveal_matches_report_and_last_caption(self):
        scenes = self.timeline["scenes"]
        crm, sent, missing = [row[1] for row in scenes[3]["report"]["rows"]]
        drafts = scenes[-1]["drafts"]
        self.assertEqual(crm - sent, missing)
        self.assertEqual(missing, drafts["count"])
        start, end, _ = self.timeline["captions"][-1]
        reveal = sum(s["frames"] for s in scenes[:-1]) + drafts["from"] + 10
        self.assertGreaterEqual(reveal, start)
        self.assertGreaterEqual(end - reveal, self.timeline["fps"])

    def test_captions_cover_narration_and_duration(self):
        captions = self.timeline["captions"]
        self.assertEqual(" ".join(line for _, _, line in captions),
                         " ".join(s["narration"] for s in self.story["scenes"]))
        cursor = 0
        for start, end, _ in captions:
            self.assertEqual(start, cursor)
            self.assertGreater(end, start)
            cursor = end
        self.assertEqual(cursor, sum(s["frames"] for s in self.timeline["scenes"]))
