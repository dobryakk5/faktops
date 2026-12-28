import copy
import json
from pathlib import Path
import tempfile
import unittest

from content import validate_storyboard as mod

BASE = Path(__file__).resolve().parents[1] / 'content'

class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((BASE/'episodes/001_missing_clients/storyboard.json').read_text())
    def duplicate_composition(self, dst, src):
        for key in mod.FIELDS:
            self.data['scenes'][dst][key] = self.data['scenes'][src][key]
    def test_example(self):
        self.assertEqual(mod.validate(self.data), ([], []))
    def test_adjacent_duplicate(self):
        self.duplicate_composition(1,0)
        self.assertTrue(mod.validate(self.data)[0])
    def test_nonadjacent_same_hero(self):
        self.duplicate_composition(4,0)
        self.assertTrue(any('одного героя' in x for x in mod.validate(self.data)[0]))
    def test_intentional_repeat(self):
        self.duplicate_composition(4,0)
        self.data['scenes'][4].update(intentional_repeat=True,repeat_reason='Закольцовка')
        self.assertEqual(mod.validate(self.data)[0], [])
    def test_composition_reference_reason(self):
        self.data['scenes'][0]['references'].append({'role':'composition','path':'old.png'})
        self.assertTrue(mod.validate(self.data)[0])
    def test_history(self):
        previous = copy.deepcopy(self.data)
        previous.update(episode_id='000',status='published')
        self.assertTrue(mod.validate(self.data,{'episodes':[previous]})[1])
        previous['status']='draft'
        self.assertFalse(mod.validate(self.data,{'episodes':[previous]})[1])
    def test_missing_references(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertTrue(mod.validate(self.data,assets_root=root)[0])
    def test_invalid_motion(self):
        self.data['scenes'][0]['motion']=['one','two','three']
        self.assertTrue(mod.validate(self.data)[0])
    def test_story_motion(self):
        board = json.loads((BASE/'episodes/003_missing_invoice/storyboard-v2.json').read_text())
        scene = board['scenes'][0]
        scene['motion'] = ['read_phone', 'raise_brows', 'squint']
        self.assertEqual(mod.validate(board)[0], [])
        for motion in ([], ['Steam', 'blink']):
            scene['motion'] = motion
            self.assertIn('сюжетное действие', mod.validate(board)[0][0])
        scene['motion'] = ['read_phone']
        scene.pop('video_prompt')
        self.assertIn('video_prompt', mod.validate(board)[0][0])
    def test_boris_ending(self):
        board = json.loads((BASE/'episodes/003_missing_invoice/storyboard-v4.json').read_text())
        self.assertIn('ending', board)
        self.assertEqual(mod.validate(board)[0], [])
        board['ending']['reward'] = ' '
        self.assertIn('ending', mod.validate(board)[0][0])
        board['ending']['reward'] = 'Форель'
        board['scenes'][-1]['character'] = 'ginger_manager'
        self.assertIn('Бориса', mod.validate(board)[0][0])

    def test_refreshments(self):
        board = json.loads((BASE/'episodes/003_missing_invoice/storyboard-v5.json').read_text())
        self.assertEqual(mod.validate(board)[0], [])
        for scene in board['scenes']:
            if scene['surface'] != 'boris_desk':
                scene['refreshments'] = True
                self.assertIn('личном столе Бориса', mod.validate(board)[0][0])
                scene['refreshments'] = False
        board['scenes'][0]['refreshments'] = 'false'
        self.assertIn('refreshments', mod.validate(board)[0][0])

    def test_invalid_input(self):
        self.assertTrue(mod.validate({'scenes':[{}]})[0])

if __name__ == '__main__':
    unittest.main()
