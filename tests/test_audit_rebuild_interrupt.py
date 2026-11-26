"""Independent T-1303 audit; mutations/faults are explicitly synthetic controls.

Only temporary copies change. Genuine SKU rows and all categories come from the
committed, hash-verified fixture. No full-catalogue or crash-durability claim.
"""

import hashlib
import json
import os
import sqlite3
from pathlib import Path

import pytest
from lxml import etree

from search.build import build_index, load_products

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"
ARTIFACTS = ("products.json", "search.sqlite3", "metadata.json")
SKUS = {"504", "2467", "57805"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def subset(path):
    provenance = json.loads((FIXTURE.parent / "feed_provenance.json").read_text())
    assert digest(FIXTURE) == provenance["fixture_sha256"]
    tree = etree.parse(str(FIXTURE))
    offers = tree.find("./shop/offers")
    for offer in list(offers):
        if offer.get("id") not in SKUS:
            offers.remove(offer)
    tree.write(str(path), encoding="utf-8", xml_declaration=True)


def build(source, output):
    # Explicit absent aliases isolate source/storage failures from knowledge.
    return build_index(source, output, aliases_path=source.parent / "absent-aliases.yaml")


def snapshot(output):
    generation = os.readlink(output / ".current")
    links = {name: os.readlink(output / name) for name in ARTIFACTS}
    hashes = {name: digest(output / name) for name in ARTIFACTS}
    products = [p.to_dict() for p in load_products(output)]
    metadata = json.loads((output / "metadata.json").read_text())
    with sqlite3.connect(f"file:{output / 'search.sqlite3'}?mode=ro", uri=True) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        rows = db.execute(
            "SELECT product_key,name FROM products_fts ORDER BY product_key"
        ).fetchall()
    assert rows == sorted((p["product_key"], p["name"]) for p in products)
    return generation, links, hashes, products, metadata


def unchanged(output, before):
    assert os.readlink(output / ".current") == before[0], "generation changed"
    assert {name: digest(output / name) for name in ARTIFACTS} == before[2], "artifacts changed"
    assert snapshot(output) == before


@pytest.fixture
def published(tmp_path):
    source = tmp_path / "genuine-subset.xml"
    subset(source)
    output = tmp_path / "index"
    stats = build(source, output)
    assert stats["products"] == stats["variants"] == 3
    assert stats["source_sha256"] == digest(source)
    return source, output, snapshot(output)


def recover(source, output, before):
    result = build(source, output)
    assert os.readlink(output / ".current") != before[0]
    assert result["source_sha256"] == digest(source)
    assert [p.to_dict() for p in load_products(output)] == before[3]
    retained = (output / before[0]).resolve(strict=True)
    assert {name: digest(retained / name) for name in ARTIFACTS} == before[2]
    snapshot(output)


def observation(case, error, before):
    print(json.dumps({
        "case": case, "status": "rejected", "exception": type(error).__name__,
        "message": str(error), "prior_artifact_sha256": before[2],
        "prior_source_sha256": before[4]["source_sha256"],
        "preserved": True, "cleanup": True, "recovery": True,
    }, ensure_ascii=False, sort_keys=True))


@pytest.mark.parametrize("case,field,value", [
    ("negative-fraction", "price", "-0.01"),
    ("overflow-oldprice", "oldprice", "1e9999"),
    ("comma-amount", "price", "12,34"),
    ("nested-price", "price", None),
    ("nested-currency", "currencyId", None),
    ("nested-param", "param", None),
])
def test_a1_invalid_source_preserves_completed_generation(published, case, field, value):
    source, output, before = published
    altered = source.with_name(f"synthetic-{case}.xml")
    tree = etree.parse(str(source))
    offer = tree.find(".//offer[@id='57805']")
    node = offer.find(field) if field != "param" else offer.find("param[@name='Разрядность']")
    if node is None:
        node = etree.SubElement(offer, field)
    node.text = value
    if value is None:
        etree.SubElement(node, "synthetic-value").text = "EUR" if field == "currencyId" else "64"
    tree.write(str(altered), encoding="utf-8", xml_declaration=True)
    inputs = {p: digest(p) for p in (source, altered, FIXTURE)}
    siblings = set(source.parent.iterdir())
    with pytest.raises(ValueError) as error:
        build(altered, output)
    assert str(error.value)
    if value is not None:
        assert value in str(error.value)
    unchanged(output, before)
    assert set(source.parent.iterdir()) == siblings
    assert {p: digest(p) for p in inputs} == inputs
    recover(source, output, before)
    observation(case, error.value, before)


def test_a1_late_illegal_xml_character_keeps_completed_generation(published):
    source, output, before = published
    altered = source.with_name("synthetic-late-control.xml")
    # Unlike existing truncation/entity tests: all three genuine offers finish,
    # then >64 KiB of comment precedes an illegal XML 1.0 control character.
    original = source.read_bytes()
    altered.write_bytes(original.replace(
        b"</offers>", b"<!--" + b"padding " * 10000 + b"-->\x01</offers>"
    ))
    inputs = {p: digest(p) for p in (source, altered, FIXTURE)}
    siblings = set(source.parent.iterdir())
    with pytest.raises(etree.XMLSyntaxError, match="invalid Char value 1") as error:
        build(altered, output)
    unchanged(output, before)
    assert set(source.parent.iterdir()) == siblings
    assert {p: digest(p) for p in inputs} == inputs
    recover(source, output, before)
    observation("late-control-character", error.value, before)


@pytest.mark.parametrize("stage", ["json", "metadata", "sqlite-commit", "sqlite-close"])
def test_a1_staged_faults_cleanup_and_recover(published, monkeypatch, stage):
    source, output, before = published
    siblings = set(source.parent.iterdir())
    inputs = {p: digest(p) for p in (source, FIXTURE)}
    reached = []
    real_dump, real_write, real_connect = json.dump, Path.write_text, sqlite3.connect

    def fail_json(obj, stream, **kwargs):
        # First product has reached the real serializer before partial next row.
        if reached:
            stream.write('{"synthetic_partial":')
            stream.flush()
            raise OSError("synthetic JSON partial write failure")
        reached.append("first serialized product")
        return real_dump(obj, stream, **kwargs)

    def fail_metadata(path, text, **kwargs):
        if path.name == "metadata.json" and path.parent != output:
            real_write(path, text[:23], **kwargs)
            assert (path.parent / "products.json").stat().st_size > 0
            assert (path.parent / "search.sqlite3").stat().st_size > 0
            reached.append("partial metadata after JSON and SQLite")
            raise OSError("synthetic metadata partial write failure")
        return real_write(path, text, **kwargs)

    class FaultConnection(sqlite3.Connection):
        def __exit__(self, *args):
            assert self.execute("SELECT count(*) FROM products_fts").fetchone() == (3,)
            reached.append("all FTS rows inserted")
            if stage == "sqlite-commit":
                self.rollback()
                self.close()
                raise sqlite3.OperationalError("synthetic SQLite transaction exit failure")
            super().__exit__(*args)
            self.close()
            reached.append("committed and closed")
            raise sqlite3.OperationalError("synthetic SQLite close boundary failure") from None

    def fault_connect(database, *args, **kwargs):
        if isinstance(database, Path) and database.parent != output:
            kwargs["factory"] = FaultConnection
        return real_connect(database, *args, **kwargs)

    with monkeypatch.context() as patch:
        if stage == "json":
            patch.setattr(json, "dump", fail_json)
        elif stage == "metadata":
            patch.setattr(Path, "write_text", fail_metadata)
        else:
            patch.setattr(sqlite3, "connect", fault_connect)
        with pytest.raises((OSError, sqlite3.OperationalError), match="synthetic") as error:
            build(source, output)
        assert reached
        unchanged(output, before)
        assert set(source.parent.iterdir()) == siblings
    assert {p: digest(p) for p in inputs} == inputs
    recover(source, output, before)
    observation(stage, error.value, before)


def test_a2_genuine_rows_and_parameters_survive_successful_rebuild(published):
    source, output, before = published
    offers = etree.parse(str(source)).findall(".//offer")
    by_sku = {v.sku: v for p in load_products(output) for v in p.variants}
    assert set(by_sku) == SKUS
    for offer in offers:
        variant = by_sku[offer.get("id")]
        assert variant.name == offer.findtext("name")
        assert variant.url == offer.findtext("url")
        assert variant.price is None
        assert variant.currency == offer.findtext("currencyId") == "RUR"
        assert variant.params == [
            {"name": p.get("name"), "value": p.text, "unit": p.get("unit")}
            for p in offer.findall("param")
        ]
    assert [p["value"] for p in by_sku["2467"].params if p["name"] == "Тип лицензии"] == [
        "Продление", "Подписка CSP",
    ]
    recover(source, output, before)


@pytest.mark.parametrize("artifact", ARTIFACTS)
def test_a2_preservation_oracle_detects_changed_artifacts(published, artifact):
    """Test-only corruption proves each companion file participates in the oracle."""
    _, output, before = published
    with (output / artifact).open("ab") as stream:
        stream.write(b"synthetic-corruption")
    with pytest.raises(AssertionError, match="artifacts changed"):
        unchanged(output, before)
