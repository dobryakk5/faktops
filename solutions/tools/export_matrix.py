"""Print an internal Markdown capability × business-domain matrix (direct + inherited counts)."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path
from catalog import ROOT, CatalogError, load_catalog, capability_closure


def matrix(data: dict) -> str:
    domains, modules = data['taxonomy']['domains'], data['capabilities']
    groups = {d:[c for c in data['solutions'].values() if c['domain']==d] for d in domains}
    closures = {c['id']:set(capability_closure(c['capabilities'], modules)) for c in data['solutions'].values()}
    lines = ['# Матрица применимости технологических модулей', '',
             'Ячейка: число решений с прямой ссылкой на модуль / число решений с учётом зависимостей. Это архитектурные потребности, не подтверждённая готовность.', '',
             '| Модуль | '+ ' | '.join(v['name'] for v in domains.values()) +' |',
             '|---|' + ('---:|' * len(domains))]
    for key, module in modules.items():
        cells = []
        for cards in groups.values():
            direct = sum(key in c['capabilities'] for c in cards)
            inherited = sum(key in closures[c['id']] for c in cards)
            cells.append(f'{direct}/{inherited}')
        lines.append('| ' + module['name'] + ' | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    try:
        result=matrix(load_catalog(args.root))
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(result,encoding='utf-8')
        else:
            print(result,end='')
    except (CatalogError,OSError) as exc:
        print(f'Matrix export failed: {exc}',file=sys.stderr)
        return 1
    return 0

if __name__=='__main__':
    sys.exit(main())
