"""Offline real entry-point and publication regression checks.

Full-source measurement, 2026-11-26, Darwin / Python 3.15.0:
  uv run --offline --no-sync python -m search.build data/feed.xml
  28.9944 seconds wall time (perf_counter), 1,609,187,328 bytes peak process
  RSS (resource.getrusage, Darwin bytes), including parse, JSON, FTS and SHA256.
  12,538 unique products: 4,413 software + 8,125 electronics; 136,040 SKUs.
  Genuine 291,988,701-byte feed dated 2026-11-25 14:12, SHA256:
  27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148.
  Generated metadata.json retains these counts, provenance and measurement.
Synthetic stress test below is separately scoped and never a full-feed claim.
"""

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from lxml import etree

from search.build import build_index, load_products

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def test_a2_a3_cli_roundtrip_and_weighted_fts(tmp_path):
    output = tmp_path / "index"
    result = subprocess.run(
        [sys.executable, "-m", "search.build", str(FIXTURE), "--output", str(output)],
        capture_output=True,
        text=True,
        check=True,
    )
    stats = json.loads(result.stdout)
    assert stats["variants"] == 2263
    assert sum(stats["products_by_type"].values()) == stats["products"]
    assert stats["source_bytes"] == FIXTURE.stat().st_size
    assert stats["catalog_date"] == "2026-11-25 14:12"
    products = load_products(output)
    assert products == load_products(output / "products.json")
    csp = next(p for p in products if p.product_key == "group:22268")
    assert any("4.0" in v.name for v in csp.variants)
    assert any("5.0" in v.name for v in csp.variants)
    with sqlite3.connect(output / "search.sqlite3") as db:
        assert db.execute("SELECT count(*) FROM products_fts").fetchone()[0] == len(products)
        rows = db.execute(
            "SELECT name,bm25(products_fts,0,10,5,3,2,1) FROM products_fts "
            "WHERE products_fts MATCH 'AnyDesk' ORDER BY 2"
        ).fetchall()
        assert rows and any("AnyDesk" in row[0] for row in rows)
        assert db.execute(
            "SELECT name,score FROM weighted_products WHERE name MATCH 'AnyDesk' ORDER BY score"
        ).fetchall()
    assert json.loads((output / "metadata.json").read_text())["source_sha256"]


def test_a3_failed_rebuild_preserves_generation_and_success_swaps(tmp_path):
    output = tmp_path / "index"
    build_index(FIXTURE, output)
    generation = (output / ".current").resolve()
    before = (output / "products.json").read_bytes()
    broken = tmp_path / "broken.xml"
    broken.write_bytes(FIXTURE.read_bytes()[:-30])
    with pytest.raises(etree.XMLSyntaxError):
        build_index(broken, output)
    assert (output / ".current").resolve() == generation
    assert (output / "products.json").read_bytes() == before
    build_index(FIXTURE, output)
    assert (output / ".current").resolve() != generation
    assert (generation / "products.json").read_bytes() == before
    assert (output / "products.json").read_bytes() == before


def test_a3_storage_failure_preserves_both_published_files(tmp_path, monkeypatch):
    output = tmp_path / "index"
    build_index(FIXTURE, output)
    generation = (output / ".current").resolve()
    before = {p.name for p in tmp_path.iterdir()}

    def fail_connect(*args, **kwargs):
        raise sqlite3.OperationalError("synthetic storage failure")

    monkeypatch.setattr(sqlite3, "connect", fail_connect)
    with pytest.raises(sqlite3.OperationalError, match="synthetic storage"):
        build_index(FIXTURE, output)
    assert (output / ".current").resolve() == generation
    assert {p.name for p in tmp_path.iterdir()} == before
    assert load_products(output)


def test_a3_accept_empty_directory_and_preserve_unmanaged_files(tmp_path):
    output = tmp_path / "empty"
    output.mkdir()
    build_index(FIXTURE, output)
    assert output.is_dir() and not output.is_symlink() and load_products(output)
    unmanaged = tmp_path / "existing"
    unmanaged.mkdir()
    (unmanaged / "products.json").write_text("valuable existing data")
    with pytest.raises(ValueError, match="nonempty"):
        build_index(FIXTURE, unmanaged)
    assert (unmanaged / "products.json").read_text() == "valuable existing data"


def test_a3_failed_first_publication_can_be_retried(tmp_path, monkeypatch):
    output = tmp_path / "index"
    real_replace = os.replace

    def fail_replace(*args):
        raise OSError("synthetic publish failure")

    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(OSError, match="synthetic publish"):
        build_index(FIXTURE, output)
    assert output.is_dir() and list(output.iterdir()) == []
    monkeypatch.setattr(os, "replace", real_replace)
    build_index(FIXTURE, output)
    assert load_products(output)
    generation = (output / ".current").resolve()
    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(OSError, match="synthetic publish"):
        build_index(FIXTURE, output)
    assert (output / ".current").resolve() == generation
    assert load_products(output)


def test_a3_optional_alias_data_without_query_dependency(tmp_path):
    aliases = tmp_path / "aliases.yaml"
    aliases.write_text("""entries:
  - type: alias
    direction: source_to_target
    source: RemoteBanana
    target: group:306539
    source_url: catalog
    verified_on: '2026-11-26'
    verified_by: synthetic-test
""")
    output = tmp_path / "index"
    build_index(FIXTURE, output, aliases_path=aliases)
    with sqlite3.connect(output / "search.sqlite3") as db:
        assert db.execute(
            "SELECT product_key FROM products_fts WHERE products_fts MATCH 'RemoteBanana'"
        ).fetchall() == [("group:306539",)]


def test_a1_streaming_regression_many_synthetic_skus(tmp_path):
    """Exercise many siblings; this is not a full-feed performance claim."""
    source = tmp_path / "synthetic.xml"
    with source.open("w") as stream:
        stream.write(
            '<yml_catalog><shop><categories><category id="1">Root</category>'
            '<category id="2" parentId="1">Family</category></categories><offers>'
        )
        for i in range(4000):
            stream.write(
                f'<offer id="{i}" group_id="2"><name>SKU {i}</name>'
                "<url>https://example.test/sku</url><categoryId>1</categoryId>"
                '<price>0</price><param name="Тип продукта">софт</param></offer>'
            )
        stream.write("</offers></shop></yml_catalog>")
    output = tmp_path / "index"
    stats = build_index(source, output)
    assert stats["products"] == 1 and stats["variants"] == 4000
    (product,) = load_products(output)
    assert product.name == "Family" and product.min_price is None
