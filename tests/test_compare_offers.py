"""Actual CLI checks: genuine fixture source evidence and explicitly synthetic hostile controls."""

import copy
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
from lxml import etree, html

from search.feed import parse_feed
from search.models import Product, Variant

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def cli(index, *args, left=("group:left", "L"), right=("group:right", "R")):
    return subprocess.run(
        [sys.executable, "-m", "search.compare_offers", "--index", str(index),
         "--left-product", left[0], "--left-sku", left[1],
         "--right-product", right[0], "--right-sku", right[1], *map(str, args)],
        capture_output=True, text=True, check=False,
    )


def write_index(path, rows):
    path.write_text(json.dumps(rows, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    return path


def synthetic(tmp_path):
    """Synthetic evidence only: repeated/conflicting values, unknown price and mixed currency."""
    rows = []
    for key, sku in (("left", "L"), ("right", "R")):
        params = [{"name": "Window", "value": value, "unit": "months"}
                  for value in ("18", "24", "18")]
        params.append({"name": "Seats", "value": "8", "unit": None})
        variant = Variant(sku=sku, name=f"Synthetic {key}", url="https://example.test/offer?a=1&b=2",
                          price=None if key == "left" else 91,
                          currency="RUR" if key == "left" else "USD",
                          params=params, available=key == "right",
                          raw_fields={"fields": {"sales_notes": ["minimum 8", "multiple of 4"]}})
        rows.append(Product(product_key=f"group:{key}", name=f"Synthetic {key}",
                            variants=[variant]).to_dict())
    rows[1]["variants"][0]["params"][1]["value"] = "36"
    rows[1]["variants"][0]["params"].pop()
    return write_index(tmp_path / "products.json", rows), rows


def table_rows(page):
    return {tr.xpath("./th")[0].text_content(): tr for tr in page.xpath("//tbody/tr")}


def test_a1_genuine_exact_source_offers(tmp_path):
    index = tmp_path / "index"
    index.mkdir()
    rows = [p.to_dict() for p in parse_feed(FIXTURE)]
    source = write_index(index / "products.json", rows)
    before = source.read_bytes()
    pairs = (("group:22268", "197958"), ("group:3667", "3622"))
    result = cli(index, "--json", left=pairs[0], right=pairs[1])
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["source"] == {"products_sha256": hashlib.sha256(before).hexdigest(),
                                "product_count": len(rows)}
    xml = etree.parse(str(FIXTURE))
    page_result = cli(index, left=pairs[0], right=pairs[1])
    assert page_result.returncode == 0, page_result.stderr
    page = html.fromstring(page_result.stdout)
    compared = table_rows(page)
    for side, (key, sku) in zip(("left", "right"), pairs, strict=True):
        original = xml.find(f".//offer[@id='{sku}']")
        product = next(p for p in rows if p["product_key"] == key)
        variant = next(v for v in product["variants"] if v["sku"] == sku)
        assert report[side]["offer"] == variant
        assert report[side]["product"] == {k: v for k, v in product.items() if k != "variants"}
        offer = report[side]["offer"]
        assert offer["sku"] == original.get("id")
        assert offer["name"] == original.findtext("name")
        assert offer["url"] == original.findtext("url")
        assert offer["currency"] == original.findtext("currencyId")
        assert offer["price"] == (float(original.findtext("price") or 0) or None)
        assert offer["available"] == (original.get("available") == "true")
        params = [{"name": p.get("name"), "value": p.text or "", "unit": p.get("unit")}
                  for p in original.findall("param")]
        assert offer["params"] == params
        cell_index = 0 if side == "left" else 1
        for i, param in enumerate(params):
            text = compared[f"offer.params[{i}]"].xpath("./td")[cell_index].text_content()
            assert json.loads(text) == param
        notes = original.findall("sales_notes")
        assert offer["raw_fields"]["fields"].get("sales_notes") == (
            [e.text or "" for e in notes] if notes else None
        )
    left_params = report["left"]["offer"]["params"]
    assert any(n > 1 for n in Counter(p["name"] for p in left_params).values())
    assert any(p["unit"] for p in left_params)
    assert "Кол-во от 100 до 149 шт." in compared["offer.sales_notes"].text_content()
    assert compared["offer.sales_notes"].get("class") == "missing"
    assert compared["offer.sku"].get("class") == "different"
    assert compared["offer.currency"].get("class") == "equal"
    assert page.xpath("//a/@href") == [report[s]["offer"]["url"] for s in ("left", "right")]
    assert report["source"]["products_sha256"] in page.text_content()
    assert source.read_bytes() == before


def test_a1_a2_unknown_price_mixed_currency_repeats_and_order(tmp_path):
    path, rows = synthetic(tmp_path)
    before = path.read_bytes()
    result = cli(path)
    assert result.returncode == 0, result.stderr
    page = html.fromstring(result.stdout)
    compared = table_rows(page)
    assert "unknown — цена по запросу" in compared["offer.price"].text_content()
    assert compared["offer.price"].get("class") == "missing"
    assert compared["offer.currency"].get("class") == "different"
    assert compared["offer.params[0]"].get("class") == "equal"
    assert compared["offer.params[1]"].get("class") == "different"
    assert compared["offer.params[2]"].get("class") == "equal"
    assert compared["offer.params[3]"].get("class") == "missing"
    assert compared["offer.available"].xpath("./td/text()") == ["false", "true", "different"]
    report = json.loads(cli(path, "--json").stdout)
    assert report["left"]["offer"] == rows[0]["variants"][0]
    assert report["right"]["offer"] == rows[1]["variants"][0]
    assert "No currency conversion or savings calculation" in page.text_content()
    assert path.read_bytes() == before


@pytest.mark.parametrize("kind", ["absent-product", "absent-sku", "cross-product", "case",
                                 "duplicate-product", "duplicate-sku", "cross-duplicate-sku"])
def test_a2_exact_identity_errors_preserve_existing_output(tmp_path, kind):
    path, rows = synthetic(tmp_path)
    left = ("group:left", "L")
    if kind == "absent-product":
        left = ("group:absent", "L")
    elif kind == "absent-sku":
        left = ("group:left", "missing")
    elif kind == "cross-product":
        left = ("group:left", "R")
    elif kind == "case":
        left = ("group:left", "l")
    elif kind == "duplicate-product":
        rows.append(copy.deepcopy(rows[0]))
    elif kind == "duplicate-sku":
        rows[0]["variants"].append(copy.deepcopy(rows[0]["variants"][0]))
    else:
        rows[1]["variants"][0]["sku"] = "L"
    write_index(path, rows)
    before = path.read_bytes()
    output = tmp_path / "keep.html"
    output.write_text("previous")
    result = cli(path, "--output", output, left=left)
    assert result.returncode != 0 and "Offer comparison failed:" in result.stderr
    assert "Traceback" not in result.stderr and not result.stdout
    assert output.read_text() == "previous"
    assert path.read_bytes() == before


@pytest.mark.parametrize("target", ["products.json", "metadata.json", "search.sqlite3", ".current"])
@pytest.mark.parametrize("alias", ["direct", "symlink", "hardlink"])
def test_a2_source_and_companion_aliases_fail_before_writing(tmp_path, target, alias):
    index = tmp_path / "index"
    index.mkdir()
    source, _ = synthetic(index)
    protected = index / target
    if protected != source:
        protected.write_text("source companion bytes")
    output = protected
    if alias != "direct":
        output = tmp_path / "alias.html"
        if alias == "symlink":
            output.symlink_to(protected)
        else:
            os.link(protected, output)
    before = {p: p.read_bytes() for p in index.iterdir()}
    result = cli(index, "--output", output)
    assert result.returncode != 0 and "overwrite source index" in result.stderr
    assert not result.stdout
    assert {p: p.read_bytes() for p in index.iterdir()} == before
    assert output.read_bytes() == before[protected]


def test_a2_generation_symlink_parent_and_actual_source_protected(tmp_path):
    generation = tmp_path / "generation"
    generation.mkdir()
    source, _ = synthetic(generation)
    (generation / "metadata.json").write_text("provenance")
    index = tmp_path / "index"
    index.mkdir()
    (index / ".current").symlink_to(generation, target_is_directory=True)
    (index / "products.json").symlink_to(".current/products.json")
    alias = tmp_path / "metadata-hardlink"
    os.link(generation / "metadata.json", alias)
    for output in (source, alias, index / ".current"):
        result = cli(index, "--output", output)
        assert result.returncode != 0 and "overwrite source index" in result.stderr
    assert (generation / "metadata.json").read_text() == "provenance"


@pytest.mark.parametrize("url,safe", [
    ("https://example.test/x?a=1&b=2", True), ("http://example.test:8080/a", True),
    ("https://user:secret@example.test/a", False), ("https://user@example.test/a", False),
    ("https://@example.test/a", False), ("https://example.test:bad/", False),
    ("https://example.test:99999/", False), ("https://example.test\\evil/", False),
    ("https://example.test/\nonclick=x", False), ("https://[invalid", False),
    ("javascript:alert(1)", False), ("//example.test/a", False),
    ("data:text/html,<svg onload=alert(1)>", False),
])
def test_a2_hostile_source_text_and_credential_free_links(tmp_path, url, safe):
    path, rows = synthetic(tmp_path)
    hostile = '</td><script>alert(9)</script><img src=x onerror="x">'
    for row in rows:
        row["name"] = hostile
        offer = row["variants"][0]
        offer.update(name=hostile, url=url)
        offer["params"][0] = {"name": hostile, "value": hostile, "unit": hostile}
        offer["raw_fields"]["fields"]["sales_notes"] = [hostile]
    write_index(path, rows)
    before = path.read_bytes()
    result = cli(path)
    assert result.returncode == 0, result.stderr
    page = html.fromstring(result.stdout)
    assert not page.xpath("//script|//img|//svg|//*[@onerror or @onclick or @onload]")
    assert page.xpath("//a/@href") == ([url, url] if safe else [])
    assert hostile in page.text_content()
    assert "default-src 'none'" in page.xpath("//meta[@http-equiv]/@content")[0]
    assert json.loads(cli(path, "--json").stdout)["left"]["offer"]["url"] == url
    assert path.read_bytes() == before


def test_a2_bounded_html_complete_json_and_atomic_output(tmp_path):
    path, rows = synthetic(tmp_path)
    rows[0]["variants"][0]["params"] *= 100
    rows[0]["variants"][0]["description"] = "very long source text " * 1000
    write_index(path, rows)
    output = tmp_path / "comparison.html"
    result = cli(path, "--output", output)
    assert result.returncode == 0 and not result.stdout, result.stderr
    page = html.fromstring(output.read_text())
    assert len(page.xpath("//tbody/tr")) == 200
    assert "truncated; complete value in --json" in page.text_content()
    assert "Omitted: 0." not in page.text_content()
    assert len(output.read_bytes()) < 150_000
    report = json.loads(cli(path, "--json").stdout)
    assert report["left"]["offer"] == rows[0]["variants"][0]
    assert len(report["left"]["offer"]["params"]) == 400
    output.unlink()
    output.mkdir()
    sentinel = output / "keep"
    sentinel.write_text("keep")
    before = set(tmp_path.iterdir())
    result = cli(path, "--output", output)
    assert result.returncode != 0 and "Offer comparison failed" in result.stderr
    assert sentinel.read_text() == "keep" and set(tmp_path.iterdir()) == before


@pytest.mark.parametrize("payload", [
    "{}", "[{}]", "null", "{", '[{"product_key":"x","name":"a","name":"b"}]',
    '[{"product_key":"x","name":"x","variants":[],"min_price":NaN}]',
    '[{"product_key":"x","name":"x","variants":{}}]',
])
def test_a2_malformed_source_does_not_replace_output(tmp_path, payload):
    source = tmp_path / "bad.json"
    source.write_text(payload)
    output = tmp_path / "keep"
    output.write_text("previous")
    result = cli(source, "--output", output)
    assert result.returncode != 0 and "Traceback" not in result.stderr
    assert source.read_text() == payload and output.read_text() == "previous"
