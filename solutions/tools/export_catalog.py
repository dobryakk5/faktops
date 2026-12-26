"""CLI: export a validated two-level catalog to JSON; public output by default."""
import argparse
import json
import sys
from pathlib import Path
from catalog import ROOT, CatalogError, load_catalog, export_catalog

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--mode', choices=['public','internal'], default='public')
    p.add_argument('--output', type=Path, help='JSON path; stdout if omitted')
    args = p.parse_args()
    try:
        data = export_catalog(load_catalog(args.root), public=args.mode=='public')
        payload = json.dumps(data, ensure_ascii=False, indent=2)+'\n'
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload, encoding='utf-8')
        else:
            print(payload, end='')
    except (CatalogError, OSError) as exc:
        print(f'Export failed: {exc}', file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
