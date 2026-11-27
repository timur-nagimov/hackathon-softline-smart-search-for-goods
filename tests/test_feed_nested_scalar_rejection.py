"""T-1314: genuine source controls and explicitly synthetic XML mutations."""

import hashlib
import json
import os
import sqlite3
from pathlib import Path

import pytest
from lxml import etree

from search.build import build_index, load_products
from search.feed import parse_feed

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"
ARTIFACTS = ("products.json", "search.sqlite3", "metadata.json")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def genuine_subset(tmp_path):
    provenance = json.loads((FIXTURE.parent / "feed_provenance.json").read_text())
    assert digest(FIXTURE) == provenance["fixture_sha256"]
    tree = etree.parse(str(FIXTURE))
    offers = tree.find("./shop/offers")
    for offer in list(offers):
        if offer.get("id") not in {"504", "2467", "57805"}:
            offers.remove(offer)
    source = tmp_path / "genuine-subset.xml"
    tree.write(str(source), encoding="utf-8", xml_declaration=True)
    return source


def build(source, output):
    return build_index(source, output, aliases_path=source.parent / "absent-aliases.yaml")


def nested_copy(source, field, *, text=None, tag="synthetic-value"):
    tree = etree.parse(str(source))
    offer = tree.find(".//offer[@id='57805']")
    assert offer.findtext("url") == "https://store.softline.ru/bystorm/fdwlist-57805/"
    node = (
        offer.find("param[@name='Разрядность']") if field == "param" else offer.find(field)
    )
    if node is None:
        node = etree.SubElement(offer, field)
    node.text = text
    etree.SubElement(node, tag).text = "EUR" if field == "currencyId" else "64"
    altered = source.with_name("synthetic-nested.xml")
    tree.write(str(altered), encoding="utf-8", xml_declaration=True)
    return altered


@pytest.mark.parametrize("field", ["price", "currencyId", "param"])
def test_a1_reported_shapes_reject_and_preserve_completed_generation(genuine_subset, field):
    source = genuine_subset
    output = source.parent / "index"
    assert build(source, output)["variants"] == 3
    generation = (output / ".current").resolve(strict=True)
    pointer = os.readlink(output / ".current")
    products = load_products(output)
    hashes = {name: digest(output / name) for name in ARTIFACTS}
    altered = nested_copy(source, field)
    inputs = {path: digest(path) for path in (FIXTURE, source, altered)}
    siblings = set(source.parent.iterdir())
    entries = set(output.iterdir())
    for entry_point in (lambda: parse_feed(altered), lambda: build(altered, output)):
        with pytest.raises(ValueError, match=rf"scalar.*<{field}>") as error:
            entry_point()
        assert "57805" in str(error.value)
        if field == "param":
            assert "Разрядность" in str(error.value)
        assert os.readlink(output / ".current") == pointer
        assert {name: digest(output / name) for name in ARTIFACTS} == hashes
        assert load_products(output) == products
        assert set(source.parent.iterdir()) == siblings
        assert set(output.iterdir()) == entries
        assert {path: digest(path) for path in inputs} == inputs
    assert build(source, output)["variants"] == 3
    assert (output / ".current").resolve(strict=True) != generation
    assert {name: digest(generation / name) for name in ARTIFACTS} == hashes
    assert load_products(output) == products
    with sqlite3.connect(output / "search.sqlite3") as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("SELECT count(*) FROM products_fts").fetchone() == (3,)


@pytest.mark.parametrize("field", [
    "name", "url", "oldprice", "categoryId", "vendor", "vendorUrl", "vendorCode",
    "picture", "description", "sales_notes", "delivery", "pickup", "custom-source-field",
])
def test_a2_other_scalar_fields_reject_even_with_valid_leading_text(genuine_subset, field):
    altered = nested_copy(genuine_subset, field, text="1")
    with pytest.raises(ValueError, match=rf"scalar.*<{field}>"):
        parse_feed(altered)
    output = altered.parent / "never-published"
    with pytest.raises(ValueError, match=rf"scalar.*<{field}>"):
        build(altered, output)
    assert not output.exists()


@pytest.mark.parametrize("tag", ["category", "offer", "param"])
def test_a2_reserved_nested_tags_cannot_be_consumed_or_cleared_first(genuine_subset, tag):
    altered = nested_copy(genuine_subset, "description", tag=tag)
    with pytest.raises(ValueError, match=r"scalar.*<description>.*57805"):
        parse_feed(altered)


@pytest.mark.parametrize("category_kind", ["functional", "group"])
def test_a2_category_names_require_scalar_text(genuine_subset, category_kind):
    tree = etree.parse(str(genuine_subset))
    offer = tree.find(".//offer[@id='57805']")
    identity = offer.get("group_id") if category_kind == "group" else offer.findtext("categoryId")
    category = tree.find(f".//category[@id='{identity}']")
    etree.SubElement(category, "synthetic-label").text = "lost suffix"
    altered = genuine_subset.with_name("synthetic-category.xml")
    tree.write(str(altered), encoding="utf-8", xml_declaration=True)
    for entry_point in (
        lambda: parse_feed(altered), lambda: build(altered, altered.parent / "never-published")
    ):
        with pytest.raises(ValueError, match=r"scalar.*<category>") as error:
            entry_point()
        assert identity in str(error.value)


@pytest.mark.parametrize("markup", ["<!--synthetic comment-->", "<?synthetic instruction?>"])
def test_a2_nontext_children_cannot_hide_suffixes(genuine_subset, markup):
    altered = genuine_subset.with_name("synthetic-markup.xml")
    altered.write_bytes(genuine_subset.read_bytes().replace(
        b"<price>0.00</price>", f"<price>0.00{markup}64</price>".encode(), 1
    ))
    with pytest.raises(ValueError, match=r"scalar.*<price>"):
        parse_feed(altered)


def test_a2_genuine_rows_and_literal_cdata_repeated_units_roundtrip(genuine_subset):
    original_products = parse_feed(genuine_subset)
    tree = etree.parse(str(genuine_subset))
    offers = tree.findall(".//offer")
    originals = {v.sku: v for p in original_products for v in p.variants}
    for offer in offers:
        variant = originals[offer.get("id")]
        assert variant.name == offer.findtext("name")
        assert variant.url == offer.findtext("url")
        assert variant.price is variant.oldprice is None
        assert variant.currency == offer.findtext("currencyId") == "RUR"
        assert variant.params == [
            {"name": p.get("name"), "value": p.text, "unit": p.get("unit")}
            for p in offer.findall("param")
        ]
    assert [p["value"] for p in originals["2467"].params if p["name"] == "Тип лицензии"] == [
        "Продление", "Подписка CSP",
    ]
    assert {"name": "Разрядность", "value": "32", "unit": "bit"} in originals["57805"].params

    # Labelled synthetic positives: markup-looking scalar strings are valid XML text.
    offer = tree.find(".//offer[@id='57805']")
    literal = 'Литерально <synthetic-value>64</synthetic-value> &entity; &amp;'
    offer.find("description").text = etree.CDATA(literal)
    offer.find("name").text = literal
    for value, unit in [("8 < 16", "ГБ"), ("8192 & 1", "МБ"), ("", None)]:
        param = etree.SubElement(offer, "param", name="synthetic repeated")
        if unit is not None:
            param.set("unit", unit)
        param.text = etree.CDATA(value)
    controlled = genuine_subset.with_name("synthetic-valid-literals.xml")
    tree.write(str(controlled), encoding="utf-8", xml_declaration=True)
    products = parse_feed(controlled)
    assert [p.product_key for p in products] == [p.product_key for p in original_products]
    variant = next(v for p in products for v in p.variants if v.sku == "57805")
    assert variant.name == variant.description == literal
    assert variant.url == originals["57805"].url
    assert variant.params[:-3] == originals["57805"].params
    assert variant.params[-3:] == [
        {"name": "synthetic repeated", "value": "8 < 16", "unit": "ГБ"},
        {"name": "synthetic repeated", "value": "8192 & 1", "unit": "МБ"},
        {"name": "synthetic repeated", "value": "", "unit": None},
    ]
    assert variant.raw_fields["fields"]["price"] == ["0.00"]
    assert variant.price is variant.oldprice is None
    output = genuine_subset.parent / "index"
    build(controlled, output)
    assert load_products(output) == products
