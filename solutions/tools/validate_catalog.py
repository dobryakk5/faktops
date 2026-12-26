"""CLI: python solutions/tools/validate_catalog.py [--root solutions]"""
import argparse
import sys
from pathlib import Path
from catalog import ROOT, CatalogError, load_catalog

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    args = p.parse_args()
    try:
        data = load_catalog(args.root)
    except CatalogError as exc:
        print(f'INVALID: {exc}', file=sys.stderr)
        return 1
    cards = list(data['solutions'].values())
    print(f'OK: {len(cards)} solutions, {len(data["taxonomy"]["domains"])} domains, {len(data["capabilities"])} modules, {sum(c["publication_status"]=="existing" for c in cards)} migrated offers.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
