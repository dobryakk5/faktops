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
    for name in ('index.html','use-cases.html','local-ai.html','pilot.html','privacy.html','robots.txt','sitemap.xml','site.js','catalog.js','solutions-site.css'):
        shutil.copy2(ROOT/name, output/name)
    shutil.copytree(ROOT/'public-solutions', output/'solutions')
    print(f'Staged static site in {output}')
if __name__ == '__main__': main()
