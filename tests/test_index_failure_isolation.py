"""CLI failure boundaries using genuine subsets and explicitly corrupted copies."""

import json
import re
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from search.build import load_products

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def genuine_subset(path, *, reverse=False):
    """Keep four distinct products' first offers, without inventing catalogue rows."""
    tree = ET.parse(FIXTURE)
    offers = tree.find("./shop/offers")
    selected = {}
    for offer in reversed(list(offers)) if reverse else offers:
        key = offer.get("group_id") or offer.findtext("url")
        selected.setdefault(key, offer)
        if len(selected) == 4:
            break
    for offer in list(offers):
        if offer not in selected.values():
            offers.remove(offer)
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return {offer.get("id") for offer in offers}


def cli(source, output, *extra):
    return subprocess.run(
        [sys.executable, "-m", "search.build", str(source), "--output", str(output), *extra],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def coherent_snapshot(output):
    products = load_products(output)
    assert products == load_products(output / "products.json")
    with sqlite3.connect(f"{(output / 'search.sqlite3').as_uri()}?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT product_key,name,vendor,aliases,category,description "
            "FROM products_fts ORDER BY product_key"
        ).fetchall()
        assert len(rows) == len(products)
        assert {(r[0], r[1], r[2], r[4], r[5]) for r in rows} == {
            (p.product_key, p.name, p.vendor, " > ".join(p.category_path), p.description)
            for p in products
        }
        # Exercise the inverted index too, rather than only reading its content table.
        token = re.search(r"\w+", products[0].name)[0]
        matches = db.execute(
            "SELECT product_key FROM products_fts WHERE products_fts MATCH ? ORDER BY 1",
            ('name : "' + token + '"',),
        ).fetchall()
        assert (products[0].product_key,) in matches
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    return [p.to_dict() for p in products], rows, matches


@pytest.mark.parametrize(
    ("damage", "diagnostic"),
    [
        ("negative_oldprice", "Invalid catalogue price: '-1'"),
        ("category_cycle", "Category cycle at"),
        ("trailing_document", "Extra content at the end of the document"),
        ("invalid_utf8", "Invalid bytes in character encoding"),
        ("malformed_aliases", "ParserError"),
    ],
)
def test_a1_a2_cli_rejects_novel_corruption_and_recovers(tmp_path, damage, diagnostic):
    original = tmp_path / "original.xml"
    original_skus = genuine_subset(original)
    replacement = tmp_path / "replacement.xml"
    replacement_skus = genuine_subset(replacement, reverse=True)
    assert original_skus.isdisjoint(replacement_skus)
    output = tmp_path / "index"
    initial = cli(original, output)
    assert initial.returncode == 0, initial.stderr
    assert json.loads(initial.stdout)["variants"] == len(original_skus)
    before = coherent_snapshot(output)
    published = {
        name: (output / name).read_bytes()
        for name in ("products.json", "search.sqlite3", "metadata.json")
    }
    generation = (output / ".current").resolve()

    # Corrupt only a disposable candidate; genuine source subsets remain untouched.
    corrupt = tmp_path / "corrupt.xml"
    corrupt.write_bytes(replacement.read_bytes())
    extra = []
    if damage in {"negative_oldprice", "category_cycle"}:
        tree = ET.parse(corrupt)
        last = tree.findall("./shop/offers/offer")[-1]
        if damage == "negative_oldprice":
            oldprice = last.find("oldprice")
            if oldprice is None:
                oldprice = ET.SubElement(last, "oldprice")
            oldprice.text = "-1"
        else:
            category_id = last.findtext("categoryId")
            category = tree.find(f"./shop/categories/category[@id='{category_id}']")
            category.set("parentId", category_id)
        tree.write(corrupt, encoding="utf-8", xml_declaration=True)
    elif damage == "trailing_document":
        corrupt.write_bytes(corrupt.read_bytes() + b"<unexpected/>")
    elif damage == "invalid_utf8":
        # All offers precede this invalid byte; a recovering parser could publish them.
        corrupt.write_bytes(corrupt.read_bytes().replace(b"</offers>", b"\xff</offers>"))
    else:
        aliases = tmp_path / "corrupt-aliases.yaml"
        aliases.write_text("entries: [\n", encoding="utf-8")
        extra = ["--aliases", str(aliases)]

    failed = cli(corrupt, output, *extra)
    assert failed.returncode != 0
    assert diagnostic in failed.stderr
    assert not failed.stdout.strip(), "A failed build must not report successful statistics"
    assert (output / ".current").resolve() == generation
    assert coherent_snapshot(output) == before
    assert {name: (output / name).read_bytes() for name in published} == published
    assert {v.sku for p in load_products(output) for v in p.variants} == original_skus

    # Recover through the same public entry point with genuinely different contents.
    retry = cli(replacement, output)
    assert retry.returncode == 0, retry.stderr
    assert json.loads(retry.stdout)["variants"] == len(replacement_skus)
    assert (output / ".current").resolve() != generation
    after = coherent_snapshot(output)
    assert after != before
    assert {v.sku for p in load_products(output) for v in p.variants} == replacement_skus
    assert {name: (generation / name).read_bytes() for name in published} == published
