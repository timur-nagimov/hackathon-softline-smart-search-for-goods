"""Public export regressions; adversarial URLs and text are SYNTHETIC controls."""

import hashlib
import json
import shutil
import subprocess
import sys
from copy import deepcopy
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import pytest
from lxml import html

from search.build import build_index, load_products
from search.export_session import build_session, render_session
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
HOSTILE = 'SYNTHETIC & " <script>bad()</script><img src=x onerror="bad()">'
SKU = 'SYNTHETIC <sku> & "selected"'
NOTE = '  SYNTHETIC от 19 до 23 шт. & <условия>  '
SAFE = 'https://example.invalid/sku/%40?x=%00&y=%0a&email=a@b#part:@'
USERINFO = [
    'https://@example.invalid/sku', 'https://:@example.invalid/sku',
    'https://user:@example.invalid/sku', 'https://:secret@example.invalid/sku',
    'https://%00@example.invalid/sku', 'https://:%0a@example.invalid/sku',
    'https://%40:%3A@example.invalid/sku', 'https://@@example.invalid/sku',
    'HTTPS://:@[2001:db8::7]:443/sku?x=1#part',
]
INVALID = [
    'https://example.invalid/\rsku', 'https://\t@example.invalid/sku',
    'https://example.invalid/\x1fsku', 'https://example.invalid/\\sku',
    'javascript:bad()', 'https:///sku', 'https://[broken',
]
VALID = [SAFE, 'https://example.invalid/sku?x="quoted"&y=<literal>#фрагмент',
         'https://[2001:db8::7]:443/sku?x=%3A%40#@', 'http://example.invalid/sku']


def document(text):
    tree = html.fromstring(text)
    assert not tree.xpath('//script|//img|//iframe|//object|//form|//*[@onerror]')
    for anchor in tree.xpath('//a'):
        parsed = urlsplit(anchor.get('href'))
        assert parsed.scheme in {'http', 'https'} and parsed.hostname
        assert parsed.username is None and parsed.password is None
        assert '@' not in parsed.netloc
        assert anchor.get('rel') == 'noreferrer noopener'
    return tree


@pytest.fixture(scope='module')
def synthetic_session():
    product = Product('group:synthetic-userinfo', HOSTILE, variants=[
        Variant(SKU, HOSTILE, SAFE, price=7654321.09, available=True,
                raw_fields={'fields': {'sales_notes': [NOTE]}})])
    original = deepcopy(product.to_dict())
    session = build_session([HOSTILE], [product])
    assert product.to_dict() == original
    return session


@pytest.mark.parametrize('url', USERINFO + INVALID + VALID)
@pytest.mark.parametrize('sink', [
    'product', 'understanding', 'badge', 'sources', 'source',
    'recommendation-product', 'recommendation-source',
])
def test_a1_a2_every_sink_keeps_userinfo_inert(synthetic_session, url, sink):
    session = deepcopy(synthetic_session)
    response = session['queries'][0]['response']
    card = response['results'][0]
    card.update(url=None, sources=[], badges=[])
    response['understanding']['sources'] = []
    response['recommendations'] = []
    evidence = {'source_url': url, 'verified_on': HOSTILE}
    if sink == 'product':
        card['url'] = url
    elif sink == 'understanding':
        response['understanding']['sources'] = [evidence]
    elif sink == 'badge':
        card['badges'] = [dict(evidence, label=HOSTILE, conditions=HOSTILE)]
    elif sink == 'sources':
        card['sources'] = [evidence]
    elif sink == 'source':
        card.update(source=url, date=HOSTILE)
    else:
        recommendation = deepcopy(card)
        if sink == 'recommendation-product':
            recommendation['url'] = url
        else:
            recommendation.update(source=url, date=HOSTILE)
        response['recommendations'] = [recommendation]
    original = deepcopy(session)
    rendered = render_session(session)
    tree = document(rendered)
    assert session == original
    assert tree.xpath('//a/@href') == ([url] if url in VALID else [])
    if url in USERINFO:
        parsed = urlsplit(url)
        assert '@' in parsed.netloc and parsed.username is not None
    if sink not in {'product', 'recommendation-product'}:
        # HTML parsers normalize literal CR to LF; assert original serialized bytes too.
        assert escape(url, quote=True) in rendered
        assert tree.xpath('//p[@class="evidence"]')[0].text_content() == (
            'Источник: ' + url.replace('\r', '\n') + ' · ' + HOSTILE)
    for article in tree.xpath('//article'):
        assert article.xpath('.//h4')[0].text_content() == HOSTILE
        assert 'Выбранный SKU: ' + SKU in article.text_content()
        assert article.xpath('.//p[@class="price"]/text()') == ['7654321.09 RUR']
        assert article.xpath('.//p[@class="quantity-condition"]/span/text()') == [NOTE]
        assert 'Страница варианта в магазине' in article.text_content()


def export_cli(index, knowledge, tmp_path, query):
    paths = [p for directory in (index, knowledge) for p in directory.rglob('*') if p.is_file()]
    originals = {p: p.read_bytes() for p in paths}
    output, snapshot = tmp_path / 'session.html', tmp_path / 'session.json'
    run = subprocess.run([
        sys.executable, '-m', 'search.export_session', '--index', str(index),
        '--knowledge', str(knowledge), '--query', query, '--output', str(output),
        '--json-output', str(snapshot),
    ], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert 'Saved 1 queries' in run.stdout
    session = json.loads(snapshot.read_text(encoding='utf-8'))
    for path, digest in session['source']['file_sha256'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    assert {p: p.read_bytes() for p in originals} == originals
    return session, document(output.read_text(encoding='utf-8'))


@pytest.mark.parametrize('url', USERINFO[:2] + [USERINFO[6], SAFE])
def test_a1_a2_real_cli_synthetic_userinfo(tmp_path, url):
    feed = tmp_path / 'SYNTHETIC-feed.xml'
    catalog = ET.Element('yml_catalog', date='2026-11-25 14:12')
    shop = ET.SubElement(catalog, 'shop')
    categories = ET.SubElement(shop, 'categories')
    ET.SubElement(categories, 'category', id='1').text = 'SYNTHETIC software'
    ET.SubElement(categories, 'category', id='2', parentId='1').text = HOSTILE
    offer = ET.SubElement(ET.SubElement(shop, 'offers'), 'offer',
                          id=SKU, group_id='2', available='true')
    for tag, value in [('name', HOSTILE), ('url', url), ('price', '7654321.09'),
                       ('currencyId', 'RUR'), ('categoryId', '1'), ('sales_notes', NOTE)]:
        ET.SubElement(offer, tag).text = value
    ET.SubElement(offer, 'param', name='Тип продукта').text = 'софт'
    feed.write_bytes(ET.tostring(catalog, encoding='utf-8', xml_declaration=True))
    original = feed.read_bytes()
    index = tmp_path / 'index'
    knowledge = tmp_path / 'knowledge'
    shutil.copytree(ROOT / 'knowledge', knowledge)
    build_index(feed, index)
    session, tree = export_cli(index, knowledge, tmp_path, HOSTILE)
    assert feed.read_bytes() == original
    assert session['source']['build_metadata']['source_sha256'] == hashlib.sha256(
        original).hexdigest()
    card = session['queries'][0]['response']['results'][0]
    assert (card['selected_sku'], card['price'], card['url']) == (SKU, 7654321.09, url)
    assert tree.xpath('//a/@href') == ([url] if url == SAFE else [])
    assert tree.xpath('//h4/text()') == [HOSTILE]
    assert 'Выбранный SKU: ' + SKU in tree.text_content()
    assert tree.xpath('//p[@class="price"]/text()') == ['7654321.09 RUR']
    assert tree.xpath('//p[@class="quantity-condition"]/span/text()') == [NOTE]


def test_a2_genuine_copied_fixture_cli_and_public_render(tmp_path):
    source = ROOT / 'tests/fixtures/feed_sample.xml'
    feed = tmp_path / 'feed-copy.xml'
    shutil.copyfile(source, feed)
    original = source.read_bytes()
    assert feed.read_bytes() == original
    knowledge = tmp_path / 'knowledge'
    shutil.copytree(ROOT / 'knowledge', knowledge)
    index = tmp_path / 'index'
    build_index(feed, index)
    products = load_products(index)
    before = [p.to_dict() for p in products]
    public = build_session(['astra linux'], products, index, knowledge)
    session, tree = export_cli(index, knowledge, tmp_path, 'astra linux')
    assert session['queries'] == public['queries']
    assert tree.xpath('//a/@href') == document(render_session(public)).xpath('//a/@href')
    assert tree.xpath('//a')
    for card in session['queries'][0]['response']['results']:
        assert card['url'] in tree.xpath('//a/@href')
        assert card['selected_sku'] in tree.text_content()
    assert [p.to_dict() for p in products] == before
    assert source.read_bytes() == feed.read_bytes() == original
