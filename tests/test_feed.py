"""Real fixture checks and explicitly synthetic edge cases for ingestion."""

from pathlib import Path

import pytest
from lxml import etree

from search.feed import parse_feed

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def test_a2_genuine_fixture_preserves_every_sku_and_versions():
    products = parse_feed(FIXTURE)
    xml = etree.parse(str(FIXTURE))
    offers = xml.findall(".//offer")
    variants = [v for p in products for v in p.variants]
    assert len(variants) == len(offers) == 2263
    assert {v.sku for v in variants} == {o.get("id") for o in offers}
    by_sku = {v.sku: v for v in variants}
    for offer in offers:
        variant = by_sku[offer.get("id")]
        assert variant.name == offer.findtext("name")
        assert variant.url == offer.findtext("url")
        assert variant.params == [
            {"name": p.get("name"), "value": p.text or "", "unit": p.get("unit")}
            for p in offer.findall("param")
        ]
        if offer.findtext("price") == "0":
            assert variant.price is None
    csp = next(p for p in products if p.product_key == "group:22268")
    assert csp.name == xml.find(".//category[@id='22268']").text
    assert "КриптоПро CSP 5.0" in csp.name
    assert any("4.0" in v.name for v in csp.variants)
    assert any("5.0" in v.name for v in csp.variants)
    assert sum(p.raw_fields["complete_server"] for p in products) == 22
    assert all(p.product_type == "электроника" for p in products if p.raw_fields["complete_server"])


def synthetic_feed(tmp_path, offers):
    path = tmp_path / "synthetic.xml"
    path.write_text(
        '<yml_catalog><shop><categories><category id="1">Root</category>'
        '<category id="86563" parentId="1">Rack-серверы</category>'
        '<category id="2" parentId="1">Long untruncated product</category>'
        "</categories><offers>" + offers + "</offers></shop></yml_catalog>",
        encoding="utf-8",
    )
    return path


def test_a2_synthetic_duplicate_urls_params_prices_and_vendor(tmp_path):
    offers = "".join(
        f'<offer id="{sku}" available="{available}"><name>Truncated</name>'
        "<vendor> Программы и лицензии Microsoft Corporation </vendor>"
        "<url>https://example.test/A%2Fb/?x=1</url><categoryId>86563</categoryId>"
        f"<price>{price}</price><oldprice>30</oldprice><sales_notes>Not a promo</sales_notes>"
        '<param name="Тип продукта">электроника</param>'
        '<param name="Memory" unit="GB">8</param><param name="Memory" unit="GB">16</param>'
        "</offer>"
        for sku, available, price in [("a", "true", 0), ("b", "false", 10)]
    )
    products = parse_feed(synthetic_feed(tmp_path, offers))
    assert len(products) == 1
    product = products[0]
    assert product.product_key == "url:https://example.test/A%2Fb/?x=1"
    assert product.vendor == "Microsoft Corporation"
    assert product.raw_fields["vendor"].startswith(" Программы")
    assert product.category_path == ["Root", "Rack-серверы"]
    assert product.available and product.min_price == 10
    assert [p["value"] for p in product.variants[0].params[1:]] == ["8", "16"]
    assert product.variants[0].raw_fields["fields"]["sales_notes"] == ["Not a promo"]


@pytest.mark.parametrize(
    "document",
    [
        '<!DOCTYPE yml_catalog [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        "<yml_catalog>&x;</yml_catalog>",
        '<!DOCTYPE yml_catalog SYSTEM "https://example.test/external.dtd"><yml_catalog/>',
        "<html/>",
        "<yml_catalog><shop>",
    ],
)
def test_a3_reject_unsafe_or_malformed_xml(tmp_path, document):
    path = tmp_path / "unsafe.xml"
    path.write_text(document)
    with pytest.raises((ValueError, etree.XMLSyntaxError)):
        parse_feed(path)


@pytest.mark.parametrize(
    "fragment",
    [
        "<categoryId>999</categoryId>",
        "",
        "<categoryId>1</categoryId><price>NaN</price>",
    ],
)
def test_a3_invalid_offer_does_not_silently_drop_data(tmp_path, fragment):
    offer = (
        '<offer id="a" group_id="2"><name>SKU</name>'
        "<url>https://example.test/sku</url>" + fragment + "</offer>"
    )
    with pytest.raises(ValueError):
        parse_feed(synthetic_feed(tmp_path, offer))


def test_a1_a3_genuine_standard_doctype_is_inert(tmp_path):
    path = synthetic_feed(
        tmp_path,
        '<offer id="a" group_id="2"><name>SKU</name>'
        "<url>https://example.test/sku</url><categoryId>1</categoryId></offer>",
    )
    # This deliberately invalid external DTD would fail if the parser loaded it.
    (tmp_path / "shops.dtd").write_text("THIS MUST NEVER BE PARSED AS A DTD")
    path.write_text('<!DOCTYPE yml_catalog SYSTEM "shops.dtd">' + path.read_text())
    assert parse_feed(path)[0].name == "Long untruncated product"
    path.write_text(
        path.read_text().replace(
            'SYSTEM "shops.dtd">', 'SYSTEM "shops.dtd" [<!ENTITY x "injected">]>'
        )
    )
    with pytest.raises(ValueError, match="inert"):
        parse_feed(path)
