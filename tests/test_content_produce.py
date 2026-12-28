import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from content.budget import Budget, InsufficientBudget, rub
from content.direction import plan_shot, direct
from content.produce import check_story_clips, subtitles
from content.speech import align


class Production(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.budget = Budget(self.root,"100")
        self.price = dict(currency="RUB",max_charge_amount="60.01")

    def test_story_needs_actor_clip_for_export(self):
        board = dict(motion_profile="story", scenes=[dict(character="boris"), dict(character="none")])
        clips = [self.root/"boris.mp4", self.root/"report.mp4"]
        with self.assertRaisesRegex(ValueError, "boris.mp4"):
            check_story_clips(board, clips)
        check_story_clips(dict(scenes=board["scenes"]), clips)
        clips[0].touch()
        check_story_clips(board, clips)

    def test_limit_with_resumption_and_refresh(self):
        api = Mock(side_effect=[self.price,{"id":"a"},self.price,self.price,{"id":"b"}])
        self.assertEqual(self.budget.submit({"scene":1},api),"a")
        restart = Budget(self.root,100)
        self.assertEqual(restart.submit({"scene":1},api),"a")
        with self.assertRaises(InsufficientBudget):
            restart.submit({"scene":2},api)
        restart.refresh(lambda _: dict(currency="RUB",status="settled",net_amount="39.99"))
        self.assertEqual(restart.submit({"scene":2},api),"b")
        self.assertEqual(api.call_count,5)
        self.assertIn("39.99",restart.summary())

    def test_timeout_keeps_reservation(self):
        api = Mock(side_effect=[self.price,TimeoutError()])
        with self.assertRaises(TimeoutError):
            self.budget.submit({"scene":1},api)
        with self.assertRaises(RuntimeError):
            self.budget.submit({"scene":1},api)
        self.assertEqual(api.call_count,2)
        self.assertIn("60.01",self.budget.summary())

    def test_invalid_budget(self):
        for n in ("NaN","Inf","-1","bad"):
            with self.assertRaises(ValueError):
                rub(n)
        api = Mock()
        with self.assertRaises(InsufficientBudget):
            Budget(self.root,0).submit({},api)
        api.assert_not_called()

    def test_wrong_currency(self):
        api = Mock(return_value=dict(currency="USD",max_charge_amount="1"))
        with self.assertRaises(ValueError):
            self.budget.submit({},api)
        self.assertEqual(api.call_count,1)

    def test_alignment_preserves_script(self):
        source = "Борис открыл СРМ и проверил письма".split()
        heard = [dict(word=w,start=i,end=i+1) for i,w in enumerate(source)]
        aligned = align([dict(narration="Борис открыл CRM и проверил письма.")],heard)
        self.assertEqual(aligned[2]["word"],"CRM")
        self.assertEqual(aligned[2]["start"],2)
        with self.assertRaises(ValueError):
            align([dict(narration="Совсем другой текст")],heard)

    def test_storyboard_autodirection(self):
        scenes = json.loads(Path("content/episodes/002_missing_email/storyboard.json").read_text())["scenes"]
        shots = [dict(file=s["file"],frames=s["frames"],headline=s["headline"]) for s in scenes]
        plan = [plan_shot(s,t,30) for s,t in zip(scenes,shots)]
        self.assertEqual([x["action"] for x in plan],["stamp","dispatch","stamp","compare","reaction","folder"])
        start = 0
        captions = []
        for s in scenes:
            captions.append([start,start+s["frames"],s["narration"]])
            start += s["frames"]
        self.assertIn("00:00:26,700",subtitles(captions,30))
        profile = self.root/"rules.json"
        profile.write_text(json.dumps(dict(scenePlanRequired=list(plan[0]),beatSpacingSeconds=[.5,1])))
        direct(dict(fps=30,scenes=shots,direction=plan,captions=captions),profile)
