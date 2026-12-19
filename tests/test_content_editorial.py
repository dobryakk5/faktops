import json
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from content.editorial import SCHEMA, collect_wordstat, render_plan, save_drafts, select_idea, validate_seed
from content.providers import ProviderError, wordstat_top


class EditorialPlanTest(unittest.TestCase):
    def setUp(self):
        self.week = "2026-12-21"
        self.seed = validate_seed(json.loads(Path("content/brief.json").read_text(encoding="utf-8")))
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        save_drafts(self.db, self.week, ["213"], self.seed)

    def test_partial_retry_keeps_confirmed_zero_and_deduplicates_queries(self):
        callback, proposal = (cluster["phrase"] for cluster in self.seed["clusters"])
        with patch("content.editorial.wordstat_top", side_effect=[
            (0, {"totalCount": "0"}), ProviderError("Wordstat вернул HTTP 503"),
        ]) as client:
            collect_wordstat(self.db, self.week, ["213"], [callback, callback, proposal], ("folder", "Bearer test"))
        self.assertEqual(client.call_count, 2)
        report = render_plan(self.db, self.week)
        self.assertIn(f"{callback} | 0 |", report)
        self.assertIn(f"{proposal} | Wordstat вернул HTTP 503 |", report)

        with patch("content.editorial.wordstat_top", return_value=(8, {"totalCount": "8"})) as client:
            collect_wordstat(self.db, self.week, ["213"], [callback, proposal], ("folder", "Bearer test"))
        client.assert_called_once_with(proposal, ["213"], "folder", "Bearer test")
        self.assertIn(f"{proposal} | 8 |", render_plan(self.db, self.week))

    def test_regeneration_preserves_selected_idea_and_slice(self):
        select_idea(self.db, self.week, "callback-evidence")
        self.seed["ideas"][0]["title"] = "Новый заголовок"
        save_drafts(self.db, self.week, ["213"], self.seed)
        report = render_plan(self.db, self.week)
        self.assertIn("Менеджер обещал перезвонить", report)
        self.assertNotIn("Новый заголовок", report)
        self.assertIn("выбрано в производство", report)
        with self.assertRaises(ValueError):
            save_drafts(self.db, self.week, [], self.seed)

    def test_missing_total_cannot_be_recorded_as_zero(self):
        with patch("content.providers.post_json", return_value={"results": []}):
            with self.assertRaises(ProviderError):
                wordstat_top("контроль", ["213"], "folder", "Bearer test")
