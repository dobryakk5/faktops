"""Load, validate and project the FaktOps catalog (offline, read only)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r'^[a-z][a-z0-9_]*$')
SID = re.compile(r'^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$')
LEGACY_ANCHORS = frozenset('callbacks leads offers repeat service-issue branches paid-access payments renewals sync knowledge routine'.split())
MILESTONE_EVIDENCE = {
    'technical_experiment': 'technical_artifact',
    'prototype': 'technical_artifact',
    'pilot_ready': 'technical_artifact',
    'deployed': 'pilot_protocol',
    'repeatable': 'repeatable_delivery',
}

class CatalogError(ValueError):
    """Catalog is invalid; error contains file/field context."""

class UniqueKeyLoader(yaml.SafeLoader):
    """Do not silently accept duplicated YAML keys."""

def _mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise CatalogError(f'Duplicate YAML key: {key!r}')
        result[key] = loader.construct_object(value_node, deep=deep)
    return result

UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)

def read_yaml(path: Path) -> dict:
    try:
        value = yaml.load(path.read_text(encoding='utf-8'), Loader=UniqueKeyLoader)
    except (OSError, yaml.YAMLError, CatalogError, TypeError) as exc:
        raise CatalogError(f'{path}: {exc}') from exc
    if not isinstance(value, dict):
        raise CatalogError(f'{path}: expected a mapping')
    return value


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CatalogError(message)


def read_registry(data: dict, key: str) -> dict:
    result = data.get(key)
    require(isinstance(result, dict) and bool(result), f'{key}: expected non-empty registry')
    require(all(isinstance(k, str) and SLUG.fullmatch(k) for k in result), f'{key}: invalid id')
    return result


def check_refs(values: list[str], registry: dict, context: str) -> None:
    require(len(values) == len(set(values)), f'{context}: duplicate reference')
    missing = set(values) - registry.keys()
    require(not missing, f'{context}: unknown refs {sorted(missing)}')


def check_dag(modules: dict) -> None:
    seen, active = set(), set()
    def visit(key):
        require(key not in active, f'capabilities: dependency cycle at {key}')
        if key in seen:
            return
        active.add(key)
        for dep in modules[key]['requires']:
            visit(dep)
        active.remove(key)
        seen.add(key)
    for mod in modules:
        visit(mod)


def capability_closure(keys: list[str], modules: dict) -> list[str]:
    included = set()
    def collect(key):
        if key not in included:
            for dep in modules[key]['requires']:
                collect(dep)
            included.add(key)
    for key in keys:
        collect(key)
    return [key for key in modules if key in included]


def load_catalog(root: Path = ROOT, *, verify_site: bool = True) -> dict:
    root = Path(root).resolve()
    taxonomy = read_yaml(root / 'taxonomy.yaml')
    index = read_yaml(root / 'catalog.yaml')
    require(taxonomy.get('version') == index.get('version') == 1, 'Unsupported schema/catalog version')
    for key in ('domains','processes','buyers','data_sources','goals','metrics','maturity','priority','publication_status','delivery_scope','deployment','evidence_kinds'):
        read_registry(taxonomy, key)
    domains = taxonomy['domains']
    for key, value in domains.items():
        require(isinstance(value, dict) and all(isinstance(value.get(f), str) and value[f].strip() for f in ('name','description')), f'domains.{key}: missing name or description')
    industries = read_registry(read_yaml(root/'industries/sectors.yaml'), 'industries')
    modules = read_registry(read_yaml(root/'capabilities/modules.yaml'), 'capabilities')
    pilots = read_registry(read_yaml(root/'pilots.yaml'), 'pilot_formats')
    for key, mod in modules.items():
        require(isinstance(mod, dict), f'capabilities.{key}: expected mapping')
        for field in ('name','kind','output','limitations','implementation_status'):
            require(isinstance(mod.get(field), str) and mod[field].strip() != '', f'capabilities.{key}: missing {field}')
        require(isinstance(mod.get('requires'), list) and all(isinstance(x,str) for x in mod['requires']), f'capabilities.{key}.requires: expected list of IDs')
        check_refs(mod['requires'], modules, f'capabilities.{key}.requires')
    check_dag(modules)
    for key, sector in industries.items():
        require(isinstance(sector, dict) and all(isinstance(sector.get(f),str) and sector[f].strip() for f in ('name','description')), f'industries.{key}: missing name or description')
    for key, pilot in pilots.items():
        require(isinstance(pilot, dict) and all(isinstance(pilot.get(f),str) and pilot[f].strip() for f in ('name','scope','source')), f'pilots.{key}: missing name, scope or source')
    try:
        schema = json.loads((root/'schema.json').read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        raise CatalogError(f'schema.json: {exc}') from exc
    validator = Draft202012Validator(schema)
    cards = {}
    listed_paths = set()
    anchors = {}
    require(isinstance(index.get('solutions'),list) and bool(index['solutions']), 'catalog.solutions: expected non-empty index')
    for item in index['solutions']:
        require(isinstance(item,dict) and set(item) == {'id','path'}, 'catalog entry must contain id and path only')
        sid, path = item['id'], item['path']
        require(isinstance(sid,str) and SID.fullmatch(sid), f'catalog: bad solution id {sid!r}')
        domain, slug = sid.split('.')
        require(domain in domains, f'{sid}: unknown domain')
        # Single canonical location. Also defend against symlink traversal.
        expected = f'domains/{domain}/{slug}.yaml'
        require(path == expected, f'{sid}: expected path {expected}')
        require(sid not in cards and path not in listed_paths, f'{sid}: duplicate index entry')
        file = root/path
        require(file.resolve().is_relative_to(root) and not file.is_symlink(), f'{sid}: unsafe path')
        card = read_yaml(file)
        errors = sorted(validator.iter_errors(card), key=lambda e: tuple(str(x) for x in e.absolute_path))
        if errors:
            e = errors[0]
            raise CatalogError(f'{path}: {".".join(map(str,e.absolute_path)) or "root"}: {e.message}')
        require(card['id'] == sid and card['domain'] == domain, f'{path}: id/domain mismatch')
        for field, library in [('goals',taxonomy['goals']),('industries',industries),('buyers',taxonomy['buyers']),('capabilities',modules),('deployment_options',taxonomy['deployment']),('pilot_formats',pilots)]:
            check_refs(card[field], library, f'{sid}.{field}')
        check_refs([x['source'] for x in card['data_requirements']], taxonomy['data_sources'], f'{sid}.data_requirements')
        check_refs([x['id'] for x in card['pilot']['metrics']], taxonomy['metrics'], f'{sid}.pilot.metrics')
        for field in ('process','maturity','priority','publication_status','delivery_scope'):
            require(card[field] in taxonomy['processes' if field == 'process' else field], f'{sid}.{field}: unknown value {card[field]}')
        for ev in card['evidence']:
            require(ev['kind'] in taxonomy['evidence_kinds'], f'{sid}.evidence: unknown kind {ev["kind"]}')
        kinds = {ev['kind'] for ev in card['evidence']}
        if card['maturity'] in MILESTONE_EVIDENCE:
            acceptable = {MILESTONE_EVIDENCE[card['maturity']]}
            if card['maturity'] == 'deployed':
                acceptable.add('client_case')
            require(bool(kinds & acceptable), f'{sid}: maturity requires evidence {sorted(acceptable)}')
        if card['maturity'] == 'pilot_ready':
            require('pilot_protocol' in kinds, f'{sid}: pilot_ready requires a documented pilot protocol')
        if card['publication_status'] == 'existing':
            anchor = card.get('legacy_anchor')
            require(anchor is not None, f'{sid}: existing offer requires legacy_anchor')
            require(anchor not in anchors, f'{sid}: duplicate legacy anchor')
            require(any(ev['kind']=='website_offer' and ev['reference']==f'use-cases.html#{anchor}' for ev in card['evidence']), f'{sid}: legacy anchor missing matching evidence')
            anchors[anchor] = sid
        else:
            require('legacy_anchor' not in card, f'{sid}: legacy_anchor is reserved for migrated offers')
        require('quality_evaluation' in card['capabilities'], f'{sid}: quality evaluation is required')
        cards[sid] = card
        listed_paths.add(path)
    actual = {p.relative_to(root).as_posix() for p in (root/'domains').rglob('*.yaml')}
    require(actual == listed_paths, f'catalog index mismatch: unlisted {sorted(actual-listed_paths)}, missing {sorted(listed_paths-actual)}')
    require(set(anchors) == LEGACY_ANCHORS, f'legacy coverage mismatch: missing {sorted(LEGACY_ANCHORS-anchors.keys())}, extra {sorted(anchors.keys()-LEGACY_ANCHORS)}')
    if verify_site and (root.parent/'use-cases.html').exists():
        html = (root.parent/'use-cases.html').read_text(encoding='utf-8')
        from html.parser import HTMLParser
        class Cards(HTMLParser):
            ids = set()
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == 'article' and 'use-card' in attrs.get('class','').split():
                    self.ids.add(attrs.get('id'))
        parser = Cards()
        parser.feed(html)
        require(LEGACY_ANCHORS <= parser.ids, 'One or more migrated anchors are absent on the current site; update migration intentionally')
    for sid, card in cards.items():
        check_refs(card['related_solutions'], cards, f'{sid}.related_solutions')
        require(sid not in card['related_solutions'], f'{sid}: related solution cannot refer to itself')
    used_pilots = {p for card in cards.values() for p in card['pilot_formats']}
    require(used_pilots == pilots.keys(), 'At least one pilot format is orphaned')
    require(all(any(c['domain']==d for c in cards.values()) for d in domains), 'Orphan domain')
    return {'version':1,'taxonomy':taxonomy,'industries':industries,'capabilities':modules,'pilot_formats':pilots,'solutions':cards}


def export_catalog(data: dict, *, public: bool = False) -> dict:
    """Two-level tree; facets are references, never duplicate solution records."""
    taxonomy = data['taxonomy']
    allowed = {'existing','approved'}
    cards = [c for c in data['solutions'].values() if not public or c['publication_status'] in allowed]
    # Public export is allow-listed. Do not copy internal notes/evidence/priority or research cards.
    fields = ('id','name','domain','process','problem','approach','deliverables','expected_benefits','goals','industries','buyers','data_requirements','pilot','limitations','deployment_options','deployment_note','delivery_scope','pilot_formats','legacy_anchor')
    def project(card):
        if public:
            out = {k:card[k] for k in fields if k in card}
            out['technology_tags'] = card['capabilities']
            out['offer_note'] = 'Предлагаемый сценарий индивидуального внедрения; готовность и результат проверяются до масштабирования.'
        else:
            out = dict(card)
            out['capability_closure'] = capability_closure(card['capabilities'], data['capabilities'])
        return out
    result = {'schema_version':data['version'],'mode':'public' if public else 'internal','domains':[
        {'id':key,**value,'solutions':[project(card) for card in cards if card['domain']==key]}
        for key,value in taxonomy['domains'].items() if any(card['domain']==key for card in cards)
    ]}
    result['facets'] = {key:taxonomy[key] for key in ('processes','goals','buyers','data_sources','metrics','deployment','delivery_scope')}
    result['facets']['industries'] = data['industries']
    result['facets']['technologies'] = {k:v['name'] for k,v in data['capabilities'].items()}
    # Facet definitions reference cards via IDs, not copied cards. Public pilot data is name only.
    result['pilot_formats'] = {key:({'name':value['name']} if public else value) for key,value in data['pilot_formats'].items()}
    if not public:
        result['taxonomy'] = taxonomy
        result['capabilities'] = data['capabilities']
    return result
