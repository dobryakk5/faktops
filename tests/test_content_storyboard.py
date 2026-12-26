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
    def test_invalid_input(self):
        self.assertTrue(mod.validate({'scenes':[{}]})[0])

if __name__ == '__main__':
    unittest.main()
