import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from content.direction import direct


class DirectionTests(unittest.TestCase):
    def setUp(self):
        folder = Path('content/episodes/002_missing_email')
        self.project = json.loads((folder / 'remotion-v3.json').read_text())
        self.base = json.loads((folder / 'remotion-v2.json').read_text())
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.rules = Path(tmp.name) / 'profile.json'
        self.rules.write_text(json.dumps({
            'scenePlanRequired': ['object', 'action', 'assets', 'viewerTakeaway',
                                  'result', 'spokenPhrase', 'beats'],
            'beatSpacingSeconds': [0.5, 1],
        }))

    def test_voice_and_cut_length_preserved(self):
        direct(self.project, self.rules)
        for key in ('audio', 'captions', 'fps'):
            self.assertEqual(self.project[key], self.base[key])
        self.assertEqual([x['frames'] for x in self.project['scenes']],
                         [x['frames'] for x in self.base['scenes']])
        report = self.project['scenes'][3]
        self.assertEqual(report['motion']['times']['stamp'], 153)
        self.assertEqual(report['report']['rows'][2][1], self.project['scenes'][5]['drafts']['count'])

    def test_pause_between_actions(self):
        self.project['direction'][3]['beats']['mark'] = 6.1
        with self.assertRaisesRegex(ValueError, 'ритм'):
            direct(self.project, self.rules)

    def test_wrong_phrase(self):
        self.project['direction'][1]['spokenPhrase'] = 'чужая реплика'
        with self.assertRaisesRegex(ValueError, 'реплика'):
            direct(self.project, self.rules)

    def test_statuses_without_counters(self):
        report = self.project['scenes'][3]['report']
        report.update(mode='statuses', rows=[['Разговор', 'Счёт обещан'],
                      ['Реестр', 'Счёта нет'], ['Есть', 'расхождение']])
        direct(self.project, self.rules)
        report['rows'][1][1] = ''
        with self.assertRaisesRegex(ValueError, 'статуса'):
            direct(self.project, self.rules)

    def test_invoice_review(self):
        manifest = Path('content/episodes/003_missing_invoice/remotion-v1.json')
        episode = json.loads(manifest.read_text())
        direct(episode, self.rules)
        self.assertEqual(episode['scenes'][2]['report']['mode'], 'statuses')
        self.assertTrue(episode['scenes'][3]['still'])
        self.assertTrue(episode['scenes'][4]['stampOnPaper'])
        self.assertEqual(episode['scenes'][4]['motion']['label'], 'ОПЛАЧЕНО')

    def test_invoice_v2_performances(self):
        manifest = Path('content/episodes/003_missing_invoice/remotion-v2.json')
        project = json.loads(manifest.read_text())
        direct(project, self.rules)
        for shot in project['scenes']:
            self.assertFalse(shot.get('still'))
            self.assertTrue(shot['file'].endswith('.mp4'))
        self.assertGreaterEqual(project['scenes'][2]['motion']['times']['paper'], 60)
        total = sum(scene['frames'] for scene in project['scenes'])
        for offset in project['captionOffsets']:
            self.assertTrue(0 <= offset['from'] < offset['to'] <= total)
            self.assertTrue(0 <= offset['bottom'] <= 1234 - 120)
        for shot in project['scenes'][3:]:
            pos = shot['stampPosition']
            width = 300 if shot.get('stampOnPaper') else 670
            self.assertTrue(0 <= pos['left'] <= 834 - width)
            self.assertTrue(0 <= pos['top'] <= 1234 - 120)

    def test_wrong_total(self):
        self.project['scenes'][3]['report']['rows'][0][1] = 39
        with self.assertRaisesRegex(ValueError, 'расхождение'):
            direct(self.project, self.rules)

    def test_legacy_without_profile(self):
        old = json.dumps(self.base)
        direct(self.base, self.rules.with_name('missing.json'))
        self.assertEqual(old, json.dumps(self.base))
