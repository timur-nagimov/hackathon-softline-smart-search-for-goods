"""T-1339: hand-authored synthetic XML, independently decoded with stdlib ET."""

import hashlib
import json
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest
from lxml import etree

from search.build import build_index, load_products
from search.feed import parse_feed


def document():
    # Literal CRLF is normalized by XML; referenced CR/tab in attributes is preserved.
    offer = '''<offer id="sku-&#x1D11E;" group_id="unicode" available="true">
<name>  Cafe&#769; / Caf&#233; &#119070;  </name>
<url>https://example.test/synthetic/%CC%81?mark=&#x1D11E;&amp;n=2</url>
<categoryId>root</categoryId><price>19.25</price>
<vendor>  Atelier e&#x301;  </vendor><vendorCode> A&#9;B&#13;C </vendorCode>
<description>  A\r\nB&#13;C&#9;D&#160;E&#x200D;F&#x10FFFF;  </description>
<future>first&#x301;</future><future>second&#x1D11E;</future>
<param name="Тип продукта">софт</param>
<param name=" e&#769;&#9; " unit="m&#178;&#13;">  1&#9;2\r\n3  </param>
<param name=" e&#769;&#9; " unit="">&#x1D11E;&#xFE0F;</param>
<param name=" e&#769;&#9; ">e&#769; / &#233;</param>
</offer>'''
    # Two variants prove SKU order and parameter isolation survive grouping.
    return (
        '<yml_catalog date="2026-11-26"><shop><categories>'
        '<category id="root">  Racine&#160; / e&#769;  </category>'
        '<category id="unicode" parentId="root">  Noe&#x308;l &#x1D11E;  </category>'
        '</categories><offers>' + offer + offer.replace('sku-&#x1D11E;', 'sku-second')
        + '</offers></shop></yml_catalog>'
    )


def source_bytes(encoding="utf-8"):
    declaration = 'utf-16' if encoding == 'utf-16-be' else encoding
    data = (f'<?xml version="1.0" encoding="{declaration}"?>' + document()).encode(encoding)
    return b'\xfe\xff' + data if encoding == 'utf-16-be' else data


def assert_decoded(products, source):
    """Compare unmodified decoded fields, never a production helper's output."""
    root = ET.fromstring(source)
    categories = root.findall('./shop/categories/category')
    (product,) = products
    assert product.name == categories[1].text
    assert product.category_path == [categories[0].text]
    assert product.raw_fields['vendor'] == '  Atelier e\u0301  '
    offers = root.findall('./shop/offers/offer')
    assert [v.sku for v in product.variants] == [o.get('id') for o in offers]
    for variant, offer in zip(product.variants, offers, strict=True):
        fields = {}
        for child in offer:
            if child.tag != 'param':
                fields.setdefault(child.tag, []).append(child.text or '')
        assert variant.raw_fields == {'attributes': dict(offer.attrib), 'fields': fields}
        assert variant.params == [
            {'name': p.get('name'), 'value': p.text or '', 'unit': p.get('unit')}
            for p in offer.findall('param')
        ]
        assert variant.name == '  Cafe\u0301 / Café 𝄞  '
        assert variant.description == '  A\nB\rC\tD\u00a0E\u200dF\U0010ffff  '
        assert variant.vendor_code == ' A\tB\rC '
        assert variant.url == offer.findtext('url')
        assert variant.params[1] == {
            'name': ' e\u0301\t ', 'value': '  1\t2\n3  ', 'unit': 'm²\r',
        }
        assert [p['unit'] for p in variant.params[1:]] == ['m²\r', '', None]


def cli(source, output, aliases):
    return subprocess.run(
        [sys.executable, '-m', 'search.build', str(source), '--output', str(output),
         '--aliases', str(aliases)],
        capture_output=True, text=True, timeout=30, check=False,
    )


@pytest.mark.parametrize('encoding', ['utf-8', 'utf-16', 'utf-16-be'])
def test_a1_a2_valid_unicode_exact_public_roundtrip(tmp_path, encoding):
    data = source_bytes(encoding)
    source = tmp_path / 'synthetic.xml'
    source.write_bytes(data)
    # Pin oracle semantics with hand-derived code points, including XML line endings.
    assert_decoded(parse_feed(source), data)
    output = tmp_path / 'index'
    result = cli(source, output, tmp_path / 'absent-aliases.yaml')
    assert result.returncode == 0, result.stderr
    stats = json.loads(result.stdout)
    assert (stats['products'], stats['variants']) == (1, 2)
    assert stats['source_sha256'] == hashlib.sha256(data).hexdigest()
    assert source.read_bytes() == data
    for path in (output, output / 'products.json'):
        assert_decoded(load_products(path), data)
    persisted = json.loads((output / 'products.json').read_text(encoding='utf-8'))
    assert persisted == [p.to_dict() for p in parse_feed(source)]
    with sqlite3.connect(output / 'search.sqlite3') as db:
        assert db.execute('SELECT name,description FROM products_fts').fetchall() == [
            (persisted[0]['name'], persisted[0]['description']),
        ]


@pytest.mark.parametrize('damage', [
    'null-reference', 'surrogate-reference', 'above-unicode', 'forbidden-fffe',
    'overlong-utf8', 'truncated-utf16',
])
def test_a1_a2_invalid_xml_keeps_existing_generation(tmp_path, damage):
    good = source_bytes()
    bad = {
        'null-reference': good.replace(b'&#119070;', b'&#0;'),
        'surrogate-reference': good.replace(b'&#119070;', b'&#xD800;'),
        'above-unicode': good.replace(b'&#119070;', b'&#x110000;'),
        'forbidden-fffe': good.replace(b'&#119070;', b'&#xFFFE;'),
        'overlong-utf8': good.replace(b'&#119070;', b'\xc0\xaf'),
        'truncated-utf16': source_bytes('utf-16')[:-1],
    }[damage]
    # These are illegal XML/encoding, unlike combining marks and astral characters.
    with pytest.raises(ET.ParseError):
        ET.fromstring(bad)
    source = tmp_path / 'synthetic.xml'
    source.write_bytes(good)
    output = tmp_path / 'index'
    aliases = tmp_path / 'absent-aliases.yaml'
    build_index(source, output, aliases_path=aliases)
    before = {p.name: p.read_bytes() for p in output.iterdir() if p.is_file()}
    generation = (output / '.current').resolve()
    source.write_bytes(bad)
    with pytest.raises(etree.XMLSyntaxError, match=r'line \d+'):
        parse_feed(source)
    with pytest.raises(etree.XMLSyntaxError, match=r'line \d+'):
        build_index(source, output, aliases_path=aliases)
    result = cli(source, output, aliases)
    assert result.returncode != 0
    assert 'XMLSyntaxError' in result.stderr
    assert 'line ' in result.stderr
    assert not result.stdout.strip()
    assert (output / '.current').resolve() == generation
    assert {p.name: p.read_bytes() for p in output.iterdir() if p.is_file()} == before
    assert_decoded(load_products(output), good)
    assert source.read_bytes() == bad
