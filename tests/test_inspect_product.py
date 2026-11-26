"""Public CLI checks using genuine CSP evidence and labelled synthetic edge cases."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from lxml import etree, html

from search.build import build_index
from search.models import Product, Variant

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def cli(index, key="group:22268", *args):
    return subprocess.run(
        [sys.executable, "-m", "search.inspect_product", "--index", str(index),
         "--product-key", key, *map(str, args)],
        capture_output=True, text=True, check=False,
    )


@pytest.fixture(scope="module")
def genuine_index(tmp_path_factory):
    index = tmp_path_factory.mktemp("inspection") / "index"
    build_index(FIXTURE, index)
    return index


def test_a1_genuine_csp_every_source_field_in_json_and_html(genuine_index):
    result = cli(genuine_index)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    offers = etree.parse(str(FIXTURE)).findall(".//offer[@group_id='22268']")
    assert report["schema_version"] == 1
    assert report["variant_count"] == len(offers) == 42
    assert report["source"]["catalog_date"] == "2026-11-25 14:12"
    payload = (genuine_index / "products.json").read_bytes()
    assert report["source"]["products_sha256"] == hashlib.sha256(payload).hexdigest()
    rows = json.loads(payload)
    assert report["source"]["product_count"] == len(rows)
    assert report["product"] == next(p for p in rows if p["product_key"] == "group:22268")
    rendered = cli(genuine_index, "group:22268", "--format", "html")
    assert rendered.returncode == 0, rendered.stderr
    page = html.fromstring(rendered.stdout)
    articles = page.xpath("//article")
    assert len(articles) == 42
    triples = zip(offers, report["product"]["variants"], articles, strict=True)
    for offer, variant, article in triples:
        expected = [{"name": p.get("name"), "value": p.text or "", "unit": p.get("unit")}
                    for p in offer.findall("param")]
        assert variant["params"] == expected
        assert variant["sku"] == offer.get("id")
        assert variant["name"] == offer.findtext("name")
        assert variant["url"] == offer.findtext("url")
        price = float(offer.findtext("price") or "0") or None
        assert variant["price"] == price
        assert variant["available"] == (offer.get("available") == "true")
        assert article.xpath(".//a/@href") == [variant["url"]]
        assert variant["name"] in article.xpath("./h3")[0].text_content()
        actual_rows = [tr.xpath("./td/text()") for tr in article.xpath(".//tbody/tr")]
        assert actual_rows == [[str(i), p["name"], p["value"], p["unit"] or "unknown"]
                               for i, p in enumerate(expected)]
        assert price is not None  # All 42 genuine CSP fixture prices are known.
    assert "Omitted: 0" in page.text_content()


def synthetic_index(tmp_path, *, count=1, hostile=False):
    """Novel synthetic licence rows, deliberately contradictory and repeated."""
    params = [
        {"name": "Entitlement window", "value": "18", "unit": "months"},
        {"name": "Entitlement window", "value": "24", "unit": "months"},
        {"name": "Entitlement window", "value": "18", "unit": "months"},
        {"name": "Entitlement window", "value": "perpetual", "unit": None},
    ]
    if hostile:
        params.append({"name": '<img src=x onerror="alert(1)">',
                       "value": "</td><script>alert(2)</script>", "unit": '<svg onload="x">'})
    product = Product(
        product_key="group:synthetic", name='<script>alert("name")</script>',
        category_path=["<b>raw category</b>"], raw_fields={"vendor": "<iframe src=x>"},
        variants=[Variant(sku=str(i), name="Synthetic licence", params=params,
                          url="javascript:alert(3)" if hostile else "https://example.test/?a=1&b=2",
                          price=None if i == 0 else 29, available=bool(i % 2))
                  for i in range(count)],
    )
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps([product.to_dict()]), encoding="utf-8")
    return path, product


def test_a1_synthetic_repeats_conflicts_units_and_unknown_date(tmp_path):
    path, product = synthetic_index(tmp_path)
    result = cli(path, product.product_key, "--limit", "1")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["product"] == product.to_dict()
    assert report["source"]["catalog_date"] is None
    assert report["variant_dimensions"] == [{
        "name": "Entitlement window", "occurrences": [
            {"variant_index": 0, "sku": "0", "parameter_index": i,
             "value": p["value"], "unit": p["unit"]}
            for i, p in enumerate(product.variants[0].params)
        ],
    }]
    page = html.fromstring(cli(path, product.product_key, "--format", "html").stdout)
    assert page.xpath("//tbody/tr/td[3]/text()") == ["18", "24", "18", "perpetual"]
    assert "Catalogue source date: unknown" in page.text_content()
    assert "unknown — цена по запросу" in page.text_content()
    assert "Stock: unavailable" in page.text_content()


@pytest.mark.parametrize("limit,displayed,omitted", [(None, 50, 3), (2, 2, 51), (80, 53, 0)])
def test_a2_html_cap_and_unlimited_json(tmp_path, limit, displayed, omitted):
    path, product = synthetic_index(tmp_path, count=53)
    args = [] if limit is None else ["--limit", str(limit)]
    result = cli(path, product.product_key, "--format", "html", *args)
    assert result.returncode == 0, result.stderr
    page = html.fromstring(result.stdout)
    assert len(page.xpath("//article")) == displayed
    assert len(page.xpath("//tbody/tr")) == displayed * 4
    assert f"Total variants: 53. Displayed: {displayed}. Omitted: {omitted}." in page.text_content()
    json_report = json.loads(cli(path, product.product_key, *args).stdout)
    assert len(json_report["product"]["variants"]) == 53
    assert len(json_report["variant_dimensions"][0]["occurrences"]) == 53 * 4


@pytest.mark.parametrize("url,clickable", [
    ("javascript:alert(1)", False), ("data:text/html,<script>x</script>", False),
    ("//evil.test/x", False), ("file:///etc/passwd", False),
    ("https://example.test/\nonload=x", False), ("https://[invalid", False),
    ('https://example.test/\"onclick=\"alert(1)', True),
    ("https://example.test/?a=1&b=2", True),
])
def test_a2_hostile_fields_and_safe_links(tmp_path, url, clickable):
    path, product = synthetic_index(tmp_path, hostile=True)
    product.variants[0].url = url
    path.write_text(json.dumps([product.to_dict()]), encoding="utf-8")
    result = cli(path, product.product_key, "--format", "html")
    assert result.returncode == 0, result.stderr
    page = html.fromstring(result.stdout)
    assert not page.xpath("//script|//img|//svg|//iframe")
    assert not page.xpath("//*[@onclick or @onerror or @onload]")
    assert page.xpath("//a/@href") == ([url] if clickable else [])
    assert '<script>alert("name")</script>' in page.text_content()
    assert "</td><script>alert(2)</script>" in page.text_content()
    assert "default-src 'none'" in page.xpath("//meta[@http-equiv]/@content")[0]


@pytest.mark.parametrize("bad", [
    "{", "{}", "null", '[{"name": "missing key"}]',
    '[{"product_key":"x","name":"x","variants":{}}]',
    '[{"product_key":"x","name":"x","variants":[{"sku":"s","name":"s",'
    '"url":"x","params":[{"name":"n","value":[] ,"unit":null}]}]}]',
    '[{"product_key":"x","name":"x","min_price":NaN}]',
    '[{"product_key":"x","name":"x","available":"yes"}]',
    '[{"product_key":"x","name":"first","name":"silently replaced"}]',
    '[{"product_key":"x","name":"x"},{"product_key":"x","name":"duplicate"}]',
])
def test_a2_malformed_index_preserves_output(tmp_path, bad):
    path = tmp_path / "bad.json"
    path.write_text(bad)
    output = tmp_path / "keep.html"
    output.write_text("keep previous result")
    result = cli(path, "x", "--output", output)
    assert result.returncode != 0
    assert "Product inspection failed:" in result.stderr
    assert "Traceback" not in result.stderr
    assert not result.stdout
    assert output.read_text() == "keep previous result"


def test_a2_unknown_missing_and_output_protection(tmp_path, genuine_index):
    output = tmp_path / "keep.json"
    output.write_text("keep")
    result = cli(genuine_index, "group:absent", "--output", output)
    assert result.returncode != 0 and "Unknown product key" in result.stderr
    assert output.read_text() == "keep"
    result = cli(tmp_path / "missing", "x", "--output", output)
    assert result.returncode != 0 and "Product inspection failed" in result.stderr
    assert output.read_text() == "keep"
    source = genuine_index / "products.json"
    before = source.read_bytes()
    result = cli(genuine_index, "group:22268", "--output", source)
    assert result.returncode != 0 and "overwrite source index" in result.stderr
    assert source.read_bytes() == before
    for name in ("metadata.json", "search.sqlite3"):
        companion = genuine_index / name
        original = companion.read_bytes()
        result = cli(genuine_index, "group:22268", "--output", companion)
        assert result.returncode != 0 and "overwrite source index" in result.stderr
        assert companion.read_bytes() == original
    alias = tmp_path / "source-alias.json"
    alias.symlink_to(source)
    result = cli(genuine_index, "group:22268", "--output", alias)
    assert result.returncode != 0 and "overwrite source index" in result.stderr
    assert source.read_bytes() == before
    for bad_limit in ("0", "-2", "nonsense"):
        result = cli(genuine_index, "group:22268", "--limit", bad_limit, "--output", output)
        assert result.returncode != 0
        assert output.read_text() == "keep"
    result = cli(genuine_index, "group:22268", "--output", output)
    assert result.returncode == 0, result.stderr
    assert not result.stdout
    assert json.loads(output.read_text())["variant_count"] == 42


def test_a2_failed_output_write_keeps_existing_directory(tmp_path, genuine_index):
    destination = tmp_path / "existing-directory"
    destination.mkdir()
    sentinel = destination / "keep.txt"
    sentinel.write_text("keep")
    before = set(tmp_path.iterdir())
    result = cli(genuine_index, "group:22268", "--output", destination)
    assert result.returncode != 0 and "Product inspection failed" in result.stderr
    assert sentinel.read_text() == "keep"
    assert set(tmp_path.iterdir()) == before  # No temporary output remains.
