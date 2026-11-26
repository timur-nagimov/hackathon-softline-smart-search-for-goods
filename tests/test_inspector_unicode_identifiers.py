"""Literal Unicode identity checks through the public inspector CLI, using synthetic data."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from lxml import html

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/qa/inspector_unicode_identifiers"
CASES = json.loads((EVIDENCE / "cases.json").read_bytes())
ROWS = json.loads((EVIDENCE / "products.json").read_bytes())


def cli(index, key, *args):
    return subprocess.run(
        [sys.executable, "-m", "search.inspect_product", "--index", str(index),
         "--product-key", key, *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", check=False, timeout=15,
    )


@pytest.fixture
def index(tmp_path):
    source = tmp_path / "products.json"
    source.write_bytes((EVIDENCE / "products.json").read_bytes())
    return source


@pytest.mark.parametrize("case", CASES["lookups"], ids=lambda case: case["id"])
@pytest.mark.parametrize("format_", ["json", "html"])
def test_a1_distinct_unicode_identifiers_select_only_literal_source(index, case, format_):
    before = index.read_bytes()
    expected = ROWS[case["row"]]
    assert case["key"].encode("utf-8") in before  # Literal source bytes, not JSON escapes.
    assert expected["product_key"] == case["key"]
    assert sum(row["product_key"] == case["key"] for row in ROWS) == 1
    # Exercise both documented index path forms, including a caller outside the source directory.
    result = cli(index if format_ == "json" else index.parent,
                 case["key"], "--format", format_)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert index.read_bytes() == before
    if format_ == "json":
        report = json.loads(result.stdout)
        assert report["product"] == expected
        assert report["source"]["products_sha256"] == hashlib.sha256(before).hexdigest()
        assert report["source"]["product_count"] == len(ROWS)
        assert report["variant_count"] == len(expected["variants"])
        assert report["variant_dimensions"] == [{
            "name": "Synthetic source position",
            "occurrences": [
                {"variant_index": i, "sku": variant["sku"], "parameter_index": 0,
                 "value": str(i), "unit": None}
                for i, variant in enumerate(expected["variants"])
            ],
        }]
    else:
        page = html.fromstring(result.stdout)
        assert page.xpath("//h1/text()") == [expected["name"]]
        assert f'Product key: {case["key"]}; Type:' in page.text_content()
        # Parsed original model fields retain every literal SKU and its source URL/order.
        originals = [json.loads(text) for text in page.xpath("//article/details/pre/text()")]
        assert originals == expected["variants"]
        assert page.xpath("//article/h3/text()") == [
            f'SKU {variant["sku"]}: {variant["name"]}' for variant in expected["variants"]
        ]


@pytest.mark.parametrize("case", CASES["missing"], ids=lambda case: case["id"])
@pytest.mark.parametrize("format_", ["json", "html"])
def test_a2_missing_confusable_never_falls_back_and_keeps_output(index, case, format_):
    assert case["key"] not in {row["product_key"] for row in ROWS}
    before = index.read_bytes()
    destination = index.parent / "existing-output"
    sentinel = b"SYNTHETIC previous output\x00\xff"
    destination.write_bytes(sentinel)
    result = cli(index, case["key"], "--format", format_, "--output", destination)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == f'Product inspection failed: Unknown product key: {case["key"]}\n'
    assert destination.read_bytes() == sentinel
    assert index.read_bytes() == before


@pytest.mark.parametrize("key_row", [0, 1], ids=["duplicate-nfc", "duplicate-nfd"])
def test_a1_a2_unicode_duplicate_rejects_even_an_unrelated_valid_lookup(index, key_row):
    rows = json.loads(index.read_bytes())
    duplicate = {**rows[key_row], "name": "SYNTHETIC ambiguous second record"}
    rows.append(duplicate)
    index.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    before = index.read_bytes()
    destination = index.parent / "existing-output"
    destination.write_bytes(b"keep")
    # A duplicate elsewhere must invalidate the index, not silently accept another product.
    for key in (rows[key_row]["product_key"], rows[-2]["product_key"]):
        result = cli(index.parent, key, "--output", destination)
        assert result.returncode == 1
        assert result.stdout == ""
        assert result.stderr == (
            "Product inspection failed: Index contains empty or duplicate product keys\n"
        )
        assert destination.read_bytes() == b"keep"
        assert index.read_bytes() == before
