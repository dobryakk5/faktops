from pathlib import Path
import unittest
from html.parser import HTMLParser
import re
import sys
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'solutions/tools'))
from catalog import load_catalog,LEGACY_ANCHORS

class SiteTests(unittest.TestCase):
    def test_pages(self):
        data=load_catalog(); cards=data['solutions']
        pages=list((ROOT/'public-solutions').rglob('index.html'))
        self.assertEqual(len(pages),len(cards)+len(data['taxonomy']['domains']))
        urls={x.text for x in ET.parse(ROOT/'sitemap.xml').getroot().iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
        for card in cards.values():
            path=card['id'].replace('.','/')
            html=(ROOT/'public-solutions'/path/'index.html').read_text()
            self.assertIn('https://faktops.ru/solutions/'+path+'/',urls)
            self.assertIn('action="/api/lead"',html)
            self.assertIn('src="/site.js"',html)
            self.assertIn('Как проверяется результат',html)
        catalog=(ROOT/'use-cases.html').read_text()
        self.assertEqual(catalog.count('data-catalog-card '),len(cards))
        for anchor in LEGACY_ANCHORS:self.assertIn('id="'+anchor+'"',catalog)
        self.assertNotIn('{{BODY}}',catalog)
if __name__=='__main__':unittest.main()
