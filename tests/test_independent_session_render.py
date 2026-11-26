"""Independent structural audit; all adversarial values are SYNTHETIC controls."""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from search.build import build_index
from search.export_session import build_session, render_session
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
HOSTILE = ('SYNTHETIC \u202eRTL\u202c \u2066LTR\u2069 & "double" \'single\' '
           '<script>alert("audit")</script><img src=x onerror="alert(1)">')
SAFE_URL = 'https://example.invalid/лицензия?sku=chosen&note="quoted"&literal=<img>#часть'
SKU = 'SYNTHETIC-SKU " & <selected> \u2066A\u2069'
NOTE = '  SYNTHETIC от 13 до 17 шт. & "условия" ' + HOSTILE + '  '


class Node:
    def __init__(self, tag, attrs=()):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []

    @property
    def text(self):
        return ''.join(child if isinstance(child, str) else child.text for child in self.children)

    def find(self, tag=None, class_name=None):
        found = []
        for child in self.children:
            if isinstance(child, Node):
                if ((tag is None or child.tag == tag)
                        and (class_name is None or child.attrs.get('class') == class_name)):
                    found.append(child)
                found.extend(child.find(tag, class_name))
        return found


class DOM(HTMLParser):
    """Use stdlib parsing, independent of renderer helpers and existing lxml tests."""

    def __init__(self, document):
        super().__init__(convert_charrefs=True)
        self.root = Node('document')
        self.stack = [self.root]
        self.feed(document)
        self.close()
        assert len(self.stack) == 1

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in {'meta', 'br', 'hr', 'img', 'input', 'link', 'source', 'wbr'}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        assert self.stack[-1].tag == tag, (tag, self.stack[-1].tag)
        self.stack.pop()

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def inert_dom(document):
    root = DOM(document).root
    forbidden = {'script', 'img', 'iframe', 'object', 'embed', 'svg', 'math', 'form', 'base'}
    for node in root.find():
        assert node.tag not in forbidden
        assert not any(key.lower().startswith('on') for key in node.attrs)
        assert 'src' not in node.attrs and 'srcdoc' not in node.attrs
    policies = [n for n in root.find('meta')
                if n.attrs.get('http-equiv') == 'Content-Security-Policy']
    assert len(policies) == 1
    assert "default-src 'none'" in policies[0].attrs['content']
    return root


@pytest.fixture(scope='module')
def synthetic_session():
    product = Product('group:synthetic-independent', HOSTILE, variants=[
        Variant(SKU, HOSTILE, SAFE_URL, price=1234567.89, available=True,
                raw_fields={'fields': {'sales_notes': [NOTE]}}),
    ], raw_fields={'catalog_date': '2026-11-25 14:12'})
    before = deepcopy(product.to_dict())
    session = build_session([HOSTILE], [product])
    assert product.to_dict() == before
    return session


def test_a1_nested_evidence_text_and_selected_variant_fidelity(synthetic_session):
    session = deepcopy(synthetic_session)
    entry = session['queries'][0]
    response = entry['response']
    card = response['results'][0]
    response['understanding']['constraints'] = {'os': [HOSTILE], 'edition': HOSTILE}
    response['understanding']['sources'] = [{'source_url': SAFE_URL, 'verified_on': HOSTILE}]
    card.update(section=HOSTILE, explanation=HOSTILE,
                badges=[{'label': HOSTILE, 'conditions': HOSTILE,
                         'source_url': SAFE_URL, 'verified_on': HOSTILE}],
                sources=[{'source': SAFE_URL, 'date': HOSTILE}])
    recommendation = deepcopy(card)
    recommendation.update(source=SAFE_URL, date=HOSTILE)
    response['recommendations'] = [recommendation]
    session['source']['catalog_dates'] = [HOSTILE]
    session['source']['file_sha256'] = {HOSTILE: HOSTILE}
    session['source']['build_metadata']['source_sha256'] = HOSTILE
    original = deepcopy(session)
    root = inert_dom(render_session(session))
    assert session == original
    assert root.find('h2')[0].text == 'Запрос: ' + HOSTILE
    assert len(root.find('article')) == 2
    for article in root.find('article'):
        assert article.find('h4')[0].text == HOSTILE
        assert article.find('p', 'section')[0].text == HOSTILE
        assert article.find('p', 'price')[0].text == '1234567.89 RUR'
        assert article.find('p', 'badge')[0].text == HOSTILE
        assert article.find('p', 'quantity-condition')[0].find('span')[0].text == NOTE
        assert 'Выбранный SKU: ' + SKU in article.text
        for evidence in article.find('p', 'evidence'):
            assert evidence.text == 'Источник: ' + SAFE_URL + ' · ' + HOSTILE
    assert len(root.find('a')) == 8
    assert {n.attrs['href'] for n in root.find('a')} == {SAFE_URL}
    assert all(n.attrs['rel'] == 'noreferrer noopener' for n in root.find('a'))
    assert HOSTILE in root.find('details')[0].text


@pytest.mark.parametrize('url', [
    'javascript:alert(1)', 'JaVaScRiPt:alert(1)',
    'data:text/html,<img src=x onerror=alert(1)>', 'vbscript:msgbox(1)',
    'https://user:pass@example.invalid/sku', 'https://user@example.invalid/sku',
    'https://@example.invalid/sku', 'https://:@example.invalid/sku',
    'https://:pass@example.invalid/sku', '//example.invalid/sku',
    'file:///tmp/session.html', 'https://example.invalid/\tpath',
    'https://example.invalid/\x00path', 'https://example.invalid/\\path',
    'https://[broken',
])
@pytest.mark.parametrize('sink', ['product', 'understanding', 'badge', 'card', 'recommendation'])
def test_a1_unsafe_urls_are_inert_in_every_link_sink(synthetic_session, url, sink):
    session = deepcopy(synthetic_session)
    response = session['queries'][0]['response']
    card = response['results'][0]
    card['url'] = None
    card['sources'] = []
    card['badges'] = []
    response['understanding']['sources'] = []
    response['recommendations'] = []
    evidence = {'source_url': url, 'verified_on': HOSTILE}
    if sink == 'product':
        card['url'] = url
    elif sink == 'understanding':
        response['understanding']['sources'] = [evidence]
    elif sink == 'badge':
        card['badges'] = [dict(evidence, label=HOSTILE, conditions=HOSTILE)]
    elif sink == 'card':
        card['sources'] = [evidence]
    else:
        response['recommendations'] = [dict(card, source=url, date=HOSTILE)]
    root = inert_dom(render_session(session))
    assert not root.find('a'), (sink, url, [n.attrs for n in root.find('a')])
    if sink != 'product':
        assert url in root.find('body')[0].text


@pytest.mark.parametrize('url', [
    SAFE_URL, 'javascript:alert(1)', 'data:text/html,<script>alert(1)</script>',
    'https://user:pass@example.invalid/sku',
    'https://@example.invalid/sku', 'https://:@example.invalid/sku',
])
def test_a1_a2_real_cli_synthetic_feed_preserves_bytes_and_text(tmp_path, url):
    """Build and export a real tiny index; do not inject or mock CLI search output."""
    feed = tmp_path / 'SYNTHETIC-feed.xml'
    catalog = ET.Element('yml_catalog', date='2026-11-25 14:12')
    shop = ET.SubElement(catalog, 'shop')
    categories = ET.SubElement(shop, 'categories')
    ET.SubElement(categories, 'category', id='1').text = 'SYNTHETIC software'
    ET.SubElement(categories, 'category', id='2', parentId='1').text = HOSTILE
    offers = ET.SubElement(shop, 'offers')
    offer = ET.SubElement(offers, 'offer', id=SKU, group_id='2', available='true')
    for tag, value in [('name', HOSTILE), ('url', url), ('price', '1234567.89'),
                       ('currencyId', 'RUR'), ('categoryId', '1'), ('sales_notes', NOTE)]:
        ET.SubElement(offer, tag).text = value
    ET.SubElement(offer, 'param', name='Тип продукта').text = 'софт'
    feed.write_bytes(ET.tostring(catalog, encoding='utf-8', xml_declaration=True))
    index = tmp_path / ('SYNTHETIC-index ' + HOSTILE.replace('/', '_'))
    build_index(feed, index)
    paths = [feed, *(index / n for n in ('products.json', 'search.sqlite3', 'metadata.json')),
             *(ROOT / 'knowledge').iterdir()]
    originals = {p: p.read_bytes() for p in paths if p.is_file()}
    output, snapshot = tmp_path / 'session.html', tmp_path / 'session.json'
    run = subprocess.run([sys.executable, '-m', 'search.export_session', '--index', str(index),
                          '--query', HOSTILE, '--output', str(output),
                          '--json-output', str(snapshot)],
                         capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert 'Saved 1 queries' in run.stdout
    session = json.loads(snapshot.read_text(encoding='utf-8'))
    assert session['queries'][0]['query'] == HOSTILE
    card = session['queries'][0]['response']['results'][0]
    assert (card['selected_sku'], card['price'], card['url']) == (SKU, 1234567.89, url)
    for path, digest in session['source']['file_sha256'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    assert session['source']['build_metadata']['source_sha256'] == hashlib.sha256(
        originals[feed]).hexdigest()
    assert {p: p.read_bytes() for p in originals} == originals
    root = inert_dom(output.read_text(encoding='utf-8'))
    article = root.find('article')[0]
    assert article.find('h4')[0].text == HOSTILE
    assert article.find('p', 'price')[0].text == '1234567.89 RUR'
    assert article.find('p', 'quantity-condition')[0].find('span')[0].text == NOTE
    if url == SAFE_URL:
        assert article.find('a')[0].attrs['href'] == url
    else:
        assert not root.find('a'), [n.attrs for n in root.find('a')]
    assert root.find('h2')[0].text == 'Запрос: ' + HOSTILE
