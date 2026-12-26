import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from catalog import ROOT, LEGACY_ANCHORS, CatalogError, load_catalog, export_catalog, read_yaml, capability_closure
from export_matrix import matrix

class TestCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load_catalog()

    def test_inventory(self):
        cards=self.data['solutions']
        self.assertGreaterEqual(len(cards),33)
        self.assertGreaterEqual(len(self.data['taxonomy']['domains']),6)
        self.assertGreaterEqual(len(self.data['capabilities']),17)
        self.assertEqual({c['legacy_anchor'] for c in cards.values() if 'legacy_anchor' in c},LEGACY_ANCHORS)
        self.assertTrue({'contact_audit','obligation_control','sales_funnel'} <= self.data['pilot_formats'].keys())

    def test_export_two_levels(self):
        export=export_catalog(self.data)
        cards=[c for d in export['domains'] for c in d['solutions']]
        self.assertEqual(len(cards),len({c['id'] for c in cards}))
        self.assertEqual(set(c['id'] for c in cards),set(self.data['solutions']))
        self.assertTrue(all(c['domain']==d['id'] for d in export['domains'] for c in d['solutions']))
        self.assertIn('industries',export['facets'])
        self.assertIn('capabilities',export)
        json.dumps(export,ensure_ascii=False)

    def test_public_allowlist(self):
        export=export_catalog(self.data,public=True)
        cards=[c for d in export['domains'] for c in d['solutions']]
        allowed={sid for sid,c in self.data['solutions'].items() if c['publication_status'] in {'existing','approved'}}
        self.assertEqual({c['id'] for c in cards},allowed)
        self.assertEqual({c['legacy_anchor'] for c in cards if 'legacy_anchor' in c},LEGACY_ANCHORS)
        for c in cards:
            self.assertFalse(set(c)&{'priority','maturity_note','evidence','capabilities','capability_closure','related_solutions','publication_status'})
            self.assertIn('offer_note',c)
        self.assertNotIn('capabilities',export)
        self.assertNotIn('taxonomy',export)
        drafts={sid for sid,c in self.data['solutions'].items() if c['publication_status']=='draft'}
        self.assertFalse(drafts & {c['id'] for c in cards})

    def test_dependency_closure(self):
        modules=self.data['capabilities']
        result=capability_closure(['reconciliation'],modules)
        self.assertEqual(set(result),{'data_connectors','entity_resolution','business_rules','reconciliation'})
        self.assertIn('Матрица применимости',matrix(self.data))
        self.assertIn('Математическая оптимизация',matrix(self.data))

    def test_bad_catalog(self):
        def edit(path, mutate):
            content=read_yaml(path);mutate(content);path.write_text(yaml.safe_dump(content,allow_unicode=True,sort_keys=False),encoding='utf-8')
        cases=[
            ('catalog.yaml',lambda d:d['solutions'].append(d['solutions'][0]),'duplicate index entry'),
            ('domains/sales/callbacks.yaml',lambda d:d['industries'].append('no_such_sector'),'unknown refs'),
            ('domains/sales/callbacks.yaml',lambda d:d.update(maturity='deployed',evidence=[e for e in d['evidence'] if e['kind']=='website_offer']),'maturity requires evidence'),
            ('domains/sales/tender_analysis.yaml',lambda d:d.update(publication_status='approved',delivery_scope='discovery'),'research-only offer'),
            ('domains/sales/callbacks.yaml',lambda d:d.pop('legacy_anchor'),'legacy_anchor'),
            ('domains/sales/callbacks.yaml',lambda d:d['pilot']['metrics'].append({'id':d['pilot']['metrics'][0]['id'],'measurement':'Другой метод'}),'duplicate reference'),
            ('domains/sales/callbacks.yaml',lambda d:d.update(related_solutions=['sales.missing']),'unknown refs'),
            ('capabilities/modules.yaml',lambda d:d['capabilities']['data_connectors']['requires'].append('reconciliation'),'dependency cycle'),
            ('domains/sales/callbacks.yaml',lambda d:d.update(name=''),'schema'),
        ]
        for path,modify,expected in cases:
            with self.subTest(path=path,expected=expected), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)/'solutions';shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('__pycache__'))
                edit(root/path,modify)
                with self.assertRaises(CatalogError) as cm:load_catalog(root)
                if expected=='schema': self.assertIn('name:',str(cm.exception))
                else:self.assertIn(expected,str(cm.exception))

    def test_duplicate_yaml_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'duplicate.yaml';p.write_text('name: first\nname: second\n')
            with self.assertRaisesRegex(CatalogError,'Duplicate YAML key'):read_yaml(p)

    def test_unindexed_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'solutions';shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copyfile(root/'domains/sales/callbacks.yaml',root/'domains/sales/orphan.yaml')
            with self.assertRaisesRegex(CatalogError,'unlisted'):load_catalog(root)

    def test_missing_site_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'solutions';shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('__pycache__'))
            (root.parent/'use-cases.html').write_text('<article class="use-card" id="callbacks"></article>')
            with self.assertRaisesRegex(CatalogError,'absent on the current site'):load_catalog(root)

if __name__=='__main__': unittest.main()
