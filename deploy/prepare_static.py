"""Prepare the public HTML tree for a static web root; never include sources or credentials."""
from pathlib import Path
import shutil
import argparse

ROOT = Path(__file__).resolve().parents[1]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New, empty staging directory (not the live web root)')
    args = parser.parse_args()
    output = args.output.resolve()
    if output == ROOT or output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error('Choose a new or empty staging directory')
    output.mkdir(parents=True, exist_ok=True)
    for name in (
        'index.html', 'use-cases.html', 'local-ai.html', 'pilot.html', 'privacy.html',
        'avtomatizaciya-biznes-processov.html', 'kak-vybrat-podryadchika-po-ii.html',
        'kalkulyator-ii.html', 'kalkulyator-ii.js', 'robots.txt', 'sitemap.xml',
        'bezopasnost-ii-agentov.html', 'prompt-injection.html', 'materialy.html',
        'ushcherb-ot-ii-avtomatizacii.html',
        'effekt-ot-vnedreniya-ii.html',
        'diagnostika.html',
        'site.js', 'catalog.js', 'solutions-site.css', 'site-navigation.css', 'site-navigation.js',
    ):
        shutil.copy2(ROOT/name, output/name)
    shutil.copytree(ROOT/'public-solutions', output/'solutions')
    print(f'Staged static site in {output}')
if __name__ == '__main__': main()
