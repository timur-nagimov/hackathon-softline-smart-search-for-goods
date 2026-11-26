"""Frozen corrected punctuation capture; complete bodies, bounded response memory."""
import csv
import gzip
import hashlib
import importlib.util
import json
import os
import re
import sqlite3
import subprocess
from collections.abc import Mapping
from pathlib import Path
from xml.etree import ElementTree as ET

from search.build import load_products
from search.metrics import evaluate
from search.rank import search
from search.understand import is_excluded


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class Responses(Mapping):
    """A true random-access mapping over complete, closed gzip JSONL records."""

    def __init__(self, stream, offsets):
        self.stream, self.offsets = stream, offsets

    def __len__(self):
        return len(self.offsets)

    def __iter__(self):
        return iter(self.offsets)

    def __getitem__(self, key):
        self.stream.seek(self.offsets[key])
        record = json.loads(self.stream.readline())
        assert record['query_id'] == key
        return record['response']


assert os.environ['PYTHONHASHSEED'] == '0'
historical = Path('data/negation')
root = historical / 'verified'
output = historical / 'punctuation-review'
revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
expected = json.loads((root / 'expected.json').read_text())
assert {name: digest(root / name) for name in expected} == expected
originals = {name: {'bytes': int(size), 'sha256': sha} for name, size, sha in re.findall(
    r'^\| ([\w/.-]+) \| (\d+) \| ([0-9a-f]{64}) \|$',
    Path('docs/negation-contract.md').read_text(), re.MULTILINE)}
assert len(originals) == 9


def verify_originals():
    for name, expected_file in originals.items():
        path = historical / name
        assert path.stat().st_size == expected_file['bytes']
        assert digest(path) == expected_file['sha256']


verify_originals()
fixture = Path('tests/fixtures/feed_sample.xml')
assert digest(fixture) == '33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678'
tracked = subprocess.check_output(['git', 'ls-files', '-z'], text=True).split('\0')
inputs = {name: digest(name) for name in tracked if name and Path(name).is_file()}
baseline = module('punctuation_original_rank', output / 'before_rank.py')
original = module('punctuation_original_understand', output / 'before_understand.py')
baseline.understand = original.understand
assert digest(output / 'before_rank.py') == digest('src/search/rank.py')
products = load_products(root / 'index')
assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
assert json.loads((root / 'index/metadata.json').read_text())['source_sha256'] == expected['feed.xml']
with sqlite3.connect((root / 'index/search.sqlite3').resolve().as_uri() + '?mode=ro', uri=True) as db:
    assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    assert db.execute('SELECT count(*) FROM products_fts').fetchone() == (12538,)
by_key = {p.product_key: p for p in products}
queries = ['сервер, не антивирус', 'офис без Microsoft', 'office without Microsoft',
           'AnyDesk without Kaspersky', 'AnyDesk не Microsoft', 'AnyDesk не антивирус',
           'фыекф дштгч без Microsoft', 'КриптоПро CSP5.0 без Microsoft',
           'AnyDesk without office', 'AnyDesk не office suites']
witnesses = json.loads(Path('docs/audits/catalogue-name-sample/witness-source.xml.json').read_text())
cameras = {}
for sku in ('451723', '453857'):
    camera = ET.fromstring(witnesses[sku])
    query = camera.findtext('name') + ' без Microsoft'
    cameras[query] = camera
    queries.append(query)
iru_key = 'url:https://store.softline.ru/iru/400899-68844/'
iru = by_key[iru_key]
assert iru.name == 'ПК IRU City 519 MT, 400899' and any(v.sku == '68844' for v in iru.variants)
punctuation_queries = {f'AnyDesk {marker} {iru.name}': marker
                       for marker in ('не', 'без', 'not', 'without')}
queries.extend(punctuation_queries)
controls = []
for sqlite in (False, True):
    index = root / 'index' if sqlite else None
    for query in queries:
        before, after = baseline.search(query, products, index), search(query, products, index)
        exclusions = after['understanding']['constraints']['excluded_entities']
        assert len(after['results']) >= 4
        assert all(not is_excluded(by_key[c['product_key']], exclusions) for c in after['results'])
        assert all('excluded_entities' not in c['constraint_status'] for c in after['results'])
        if query.startswith('сервер'):
            assert after['understanding']['intent'] == 'hardware_category'
            assert all(c['relevant'] and c['product_type'] == 'электроника'
                       for c in after['results'][:4])
        if query.startswith(('офис', 'office')):
            assert after['understanding']['intent'] == 'software_category'
            assert any(c['relevant'] for c in after['results'])
        if query.startswith('AnyDesk'):
            assert after['results'][0]['product_key'] == 'group:306539'
        if 'CSP5.0' in query:
            assert after['understanding']['constraints']['version'] == '5.0'
            assert after['results'][0]['constraint_status']['version'] == 'match'
        if query in cameras:
            assert 'version' not in after['understanding']['constraints']
            camera, card = cameras[query], after['results'][0]
            assert card['selected_sku'] == camera.get('id')
            assert card['url'] == camera.findtext('url')
            assert card['price'] == float(camera.findtext('price'))
        if query in punctuation_queries:
            assert before['results'][0]['product_key'] == iru_key
            assert not before['understanding']['constraints'].get('excluded_entities')
            assert exclusions == [{'kind': 'product', 'target': iru_key,
                                   'matched': f'{punctuation_queries[query]} {iru.name}'}]
            assert {e.get('product_key') for e in after['understanding']['entities']} == {'group:306539'}
            assert iru_key not in {c['product_key'] for c in after['results']}
        controls.append({'backend': 'sqlite' if sqlite else 'memory', 'query': query,
                         'before': before, 'after': after})
assert len(controls) == 32
with gzip.open(output / 'controls.json.gz', 'wt', compresslevel=9) as stream:
    json.dump(controls, stream, ensure_ascii=False, allow_nan=False)
del controls, before, after
print('All32 full-source controls passed', flush=True)
with Path('data/eval/queries.csv').open() as stream:
    rows = [r for r in csv.DictReader(stream) if r['split'] == 'dev']
assert len(rows) == 466
offsets = {'before': {}, 'after': {}}
changes, hashes = [], []
with gzip.open(output / 'before-dev.jsonl.gz', 'wb', compresslevel=9) as left, \
        gzip.open(output / 'after-dev.jsonl.gz', 'wb', compresslevel=9) as right:
    for i, row in enumerate(rows):
        pair = {'before': baseline.search(row['query'], products, root / 'index'),
                'after': search(row['query'], products, root / 'index')}
        record = {'query_id': row['query_id']}
        for arm, stream in (('before', left), ('after', right)):
            body = pair[arm]
            encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False)
            record[arm] = hashlib.sha256(encoded.encode()).hexdigest()
            offsets[arm][row['query_id']] = stream.tell()
            stream.write((json.dumps({'query_id': row['query_id'], 'response': body},
                                     ensure_ascii=False, allow_nan=False) + '\n').encode())
        hashes.append(record)
        if pair['before'] != pair['after']:
            changes.append({'query_id': row['query_id'], 'query': row['query'],
                            'before': record['before'], 'after': record['after']})
        if (i + 1) % 25 == 0:
            print(f'Captured {i + 1}/466 complete pairs', flush=True)
del pair, body
metadata = {p.product_key: p.to_dict() for p in products}
metrics = {}
for arm in ('before', 'after'):
    with gzip.open(output / f'{arm}-dev.jsonl.gz', 'rb') as stream:
        metrics[arm] = evaluate(rows, Responses(stream, offsets[arm]), products=metadata)
assert {name: digest(root / name) for name in expected} == expected
assert {name: digest(name) for name in inputs} == inputs
verify_originals()
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() == revision
report = {'expected_and_observed': expected, 'runtime_inputs': inputs,
          'application_revision': revision, 'baseline_revision': '2405300', 'seed': 0,
          'dev_pairs': 466, 'baseline_understand_sha256': digest(output / 'before_understand.py'),
          'baseline_rank_sha256': digest(output / 'before_rank.py'),
          'capture_script_sha256': digest(__file__), 'guard_script_sha256': digest(output / 'guard.py'),
          'changes': changes, 'response_sha256': hashes,
          'metrics': {arm: value['aggregate'] for arm, value in metrics.items()},
          'official_evaluation': metrics, 'controls_count': 32, 'historical_originals': originals,
          'files': {name: {'bytes': (output / name).stat().st_size,
                           'sha256': digest(output / name)}
                    for name in ('controls.json.gz', 'before-dev.jsonl.gz', 'after-dev.jsonl.gz')}}
(output / 'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
print(json.dumps({'changes': changes, 'metrics': report['metrics']}, ensure_ascii=False), flush=True)
assert metrics['before'] == metrics['after']
