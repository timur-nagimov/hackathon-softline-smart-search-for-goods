"""T-1134: explicitly synthetic XML boundaries through public feed/build APIs."""

import socket
import sqlite3

import pytest
from lxml import etree

from search.build import build_index, load_products
from search.feed import parse_feed


@pytest.fixture(autouse=True)
def forbid_external_io(monkeypatch):
    """Block native libxml2 secondary resolution and Python transports.

    Parser options stay unchanged. Even a caught resolution attempt fails at
    teardown. The primary XML input is opened by iterparse before this resolver.
    """
    attempts = []

    class DenyExternal(etree.Resolver):
        def resolve(self, url, public_id, context):
            attempts.append(url)
            raise AssertionError(f"Synthetic XML attempted external resolution: {url}")

    real_iterparse = etree.iterparse

    def guarded_iterparse(*args, **kwargs):
        context = real_iterparse(*args, **kwargs)
        context.resolvers.add(DenyExternal())
        return context

    def deny_network(*args, **kwargs):
        attempts.append("Python network transport")
        raise AssertionError("Synthetic XML attempted network access")

    monkeypatch.setattr(etree, "iterparse", guarded_iterparse)
    monkeypatch.setattr(socket.socket, "connect", deny_network)
    monkeypatch.setattr(socket.socket, "connect_ex", deny_network)
    monkeypatch.setattr(socket, "create_connection", deny_network)
    monkeypatch.setattr(socket, "getaddrinfo", deny_network)
    yield
    assert attempts == []


def synthetic_xml(*, doctype="", description="<![CDATA[Литерально <b>&entity;</b>]]>"):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>' + doctype
        + '<yml_catalog><shop><categories><category id="1">ПО &amp; сервисы</category>'
        '<category id="2" parentId="1">Ёж &amp; &lt;Suite&gt; &amp;amp; &#x1F680;</category>'
        '</categories><offers><offer id="synthetic-1" group_id="2" available="true">'
        '<name>Ёж &amp; &lt;Suite&gt; &quot;Pro&quot; &apos;5&apos; &#128640;</name>'
        '<url>https://example.test/ёж/A%2Fb?x=1&amp;x=2&amp;literal=&amp;amp;#вид</url>'
        '<categoryId>1</categoryId><price>42</price>'
        f'<description>{description}</description>'
        '<param name="Тип продукта">софт</param>'
        '<param name="Память &amp; объём" unit="ГБ">8 &lt; 16</param>'
        '<param name="Память &amp; объём" unit="МБ">8192</param>'
        '<param name="Память &amp; объём">Ё &amp;amp;</param>'
        '</offer></offers></shop></yml_catalog>'
    )


def write_source(tmp_path, document):
    source = tmp_path / "synthetic.xml"
    source.write_text(document, encoding="utf-8")
    return source


def build(source, output):
    return build_index(source, output, aliases_path=source.parent / "no-synthetic-aliases.yaml")


@pytest.mark.parametrize("doctype", ["", '<!DOCTYPE yml_catalog SYSTEM "shops.dtd">'])
def test_a1_escaped_literals_decode_once_through_public_build(tmp_path, doctype):
    # Harmless invalid DTD proves accepted standard declaration remains inert.
    (tmp_path / "shops.dtd").write_text("SYNTHETIC: not a DTD", encoding="utf-8")
    source = write_source(tmp_path, synthetic_xml(doctype=doctype))
    (product,) = parse_feed(source)
    output = tmp_path / "index"
    assert build(source, output)["variants"] == 1
    assert load_products(output) == [product]
    assert product.name == "Ёж & <Suite> &amp; 🚀"
    assert product.category_path == ["ПО & сервисы"]
    (variant,) = product.variants
    assert variant.name == "Ёж & <Suite> \"Pro\" '5' 🚀"
    assert variant.url == "https://example.test/ёж/A%2Fb?x=1&x=2&literal=&amp;#вид"
    assert variant.description == "Литерально <b>&entity;</b>"
    assert variant.params == [
        {"name": "Тип продукта", "value": "софт", "unit": None},
        {"name": "Память & объём", "value": "8 < 16", "unit": "ГБ"},
        {"name": "Память & объём", "value": "8192", "unit": "МБ"},
        {"name": "Память & объём", "value": "Ё &amp;", "unit": None},
    ]
    fields = variant.raw_fields["fields"]
    assert fields["name"] == [variant.name]
    assert fields["url"] == [variant.url]
    assert fields["description"] == [variant.description]
    with sqlite3.connect(output / "search.sqlite3") as db:
        assert db.execute("SELECT name,description FROM products_fts").fetchall() == [
            (product.name, variant.description)
        ]


@pytest.mark.parametrize("reference", ["file", "http", "parameter", "external-dtd"])
def test_a1_external_references_fail_without_resolution_or_publication(tmp_path, reference):
    sentinel = tmp_path / "harmless-synthetic-sentinel.txt"
    marker = "SYNTHETIC_SENTINEL_MUST_NOT_ENTER_CATALOG_1134"
    sentinel.write_text(marker, encoding="utf-8")
    target = sentinel.as_uri() if reference in {"file", "parameter"} else (
        "https://example.test/never-request-synthetic-entity"
    )
    if reference == "external-dtd":
        doctype = f'<!DOCTYPE yml_catalog SYSTEM "{target}">'
        description = "unchanged"
    elif reference == "parameter":
        doctype = (
            '<!DOCTYPE yml_catalog SYSTEM "shops.dtd" ['
            f'<!ENTITY % external SYSTEM "{target}">%external;]>'
        )
        description = "unchanged"
    else:
        doctype = (
            '<!DOCTYPE yml_catalog SYSTEM "shops.dtd" ['
            f'<!ENTITY external SYSTEM "{target}">]>'
        )
        description = "prefix &external; suffix"
    source = write_source(tmp_path, synthetic_xml(doctype=doctype, description=description))
    with pytest.raises(ValueError, match="inert standard shops.dtd"):
        parse_feed(source)
    output = tmp_path / "index"
    with pytest.raises(ValueError, match="inert standard shops.dtd"):
        build(source, output)
    assert not output.exists()
    assert sentinel.read_text(encoding="utf-8") == marker
    assert sorted(p.name for p in tmp_path.iterdir()) == [sentinel.name, source.name]


@pytest.mark.parametrize("damage", ["truncated", "mismatch", "bare-ampersand", "undefined-entity"])
def test_a2_invalid_tail_never_publishes_partial_catalog(tmp_path, damage):
    good = synthetic_xml()
    # Force parser iteration beyond its initial read buffer, after a valid offer.
    prefix, suffix = good.split("</offers>")
    prefix += "<!--" + "synthetic padding " * 5000 + "-->"
    tails = {
        "truncated": '<offer id="unfinished"><name>partial',
        "mismatch": "</offers></wrong></yml_catalog>",
        "bare-ampersand": "&not escaped" + "</offers>" + suffix,
        "undefined-entity": "&undeclared;" + "</offers>" + suffix,
    }
    source = write_source(tmp_path, prefix + tails[damage])
    with pytest.raises(etree.XMLSyntaxError, match=r"line \d+"):
        parse_feed(source)
    output = tmp_path / "index"
    before = set(tmp_path.iterdir())
    with pytest.raises(etree.XMLSyntaxError, match=r"line \d+"):
        build(source, output)
    assert set(tmp_path.iterdir()) == before
    assert not output.exists()

    source.write_text(good, encoding="utf-8")
    build(source, output)
    generation = (output / ".current").resolve()
    files = {name: (output / name).read_bytes() for name in (
        "products.json", "search.sqlite3", "metadata.json"
    )}
    products = load_products(output)
    source.write_text(prefix + tails[damage], encoding="utf-8")
    before = set(tmp_path.iterdir())
    with pytest.raises(etree.XMLSyntaxError, match=r"line \d+"):
        build(source, output)
    assert (output / ".current").resolve() == generation
    assert set(tmp_path.iterdir()) == before
    assert {name: (output / name).read_bytes() for name in files} == files
    assert load_products(output) == products
