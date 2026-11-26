"""Source-backed reader audit; all race scheduling and faults are test-only."""

import hashlib
import json
import os
import re
import sqlite3
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Event

import pytest
from fastapi.testclient import TestClient

from search import api
from search.api import create_app
from search.build import build_index, load_products
from search.feed import parse_feed
from search.rank import search

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"
ARTIFACTS = ("products.json", "search.sqlite3", "metadata.json")
QUERIES = ("Adobe InCopy", "Триммер", "zzpublicationaudit0137zz")
TIMEOUT = 15


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_subset(path, *, last=False):
    """Keep unchanged real offers, all categories, and original document order."""
    tree = ET.parse(FIXTURE)
    offers = tree.find("./shop/offers")
    first = {}
    for offer in offers:
        first.setdefault(offer.get("group_id") or offer.findtext("url"), offer)
    selected = list(first.values())[-5:] if last else list(first.values())[:4]
    for offer in list(offers):
        if offer not in selected:
            offers.remove(offer)
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return {offer.get("id") for offer in offers}


@pytest.fixture
def sources(tmp_path):
    provenance = json.loads((FIXTURE.parent / "feed_provenance.json").read_text())
    assert sha256(FIXTURE) == provenance["fixture_sha256"]
    old, new = tmp_path / "old-source.xml", tmp_path / "new-source.xml"
    old_skus = source_subset(old)
    new_skus = source_subset(new, last=True)
    assert len(old_skus) == 4 and len(new_skus) == 5
    assert old_skus.isdisjoint(new_skus)
    return old, new


def reference(output, source):
    """Pin an independently source-checked completed generation for the oracle."""
    generation = (output / ".current").resolve(strict=True)
    products = load_products(generation)
    assert products == parse_feed(source)
    metadata = json.loads((generation / "metadata.json").read_text())
    assert metadata["source_sha256"] == sha256(source)
    assert metadata["source_bytes"] == source.stat().st_size
    return {
        "generation": generation,
        "products": products,
        "metadata": metadata,
        "hashes": {name: sha256(generation / name) for name in ARTIFACTS},
        "responses": {q: search(q, products, generation) for q in QUERIES},
    }


def coherent_reader(path, expected):
    """Use public load/search plus direct schema-contract checks on the same view."""
    products = load_products(path)
    metadata = json.loads((path / "metadata.json").read_text())
    assert products == expected["products"], "Product generation mismatch"
    assert metadata == expected["metadata"], "Metadata generation mismatch"
    assert metadata["products"] == len(products)
    assert metadata["variants"] == sum(len(p.variants) for p in products)
    with sqlite3.connect((path / "search.sqlite3").resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT product_key,name,vendor,category,description FROM products_fts"
        ).fetchall()
        assert set(rows) == {
            (p.product_key, p.name, p.vendor, " > ".join(p.category_path), p.description)
            for p in products
        }, "FTS/product generation mismatch"
        assert len(rows) == len(products)
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        for product in products:
            token = re.search(r"\w+", product.name)[0]
            hits = db.execute(
                "SELECT product_key FROM products_fts WHERE products_fts MATCH ?",
                (f'name : "{token}"',),
            ).fetchall()
            assert (product.product_key,) in hits
    for query in QUERIES:
        response = search(query, products, path)
        assert response == expected["responses"][query], "Search generation mismatch"
        cards = response["results"]
        assert len(cards) >= 4
        assert {c["selected_sku"] for c in cards} <= {v.sku for p in products for v in p.variants}
        by_key = {p.product_key: p for p in products}
        for card in cards:
            assert all(
                v in [x.to_dict() for x in by_key[card["product_key"]].variants]
                for v in card["variants"]
            )
    return metadata["source_sha256"]


def cohort(reader):
    """Release three real readers together; every future must complete and agree."""
    barrier = Barrier(4, timeout=TIMEOUT)

    def run():
        barrier.wait()
        return reader()

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(run) for _ in range(3)]
        barrier.wait()
        return [f.result(timeout=TIMEOUT) for f in futures]


class PublicationBoundary:
    """Wrap only the real pointer replacement, without editing production code."""

    def __init__(self, monkeypatch, output, *, fail=False, fault=None):
        self.ready, self.proceed, self.published, self.finish = (Event() for _ in range(4))
        self.staged = None
        replace = os.replace

        def controlled(source, destination):
            if Path(destination) != output / ".current":
                return replace(source, destination)
            # The prepared symlink is relative to its final .current location,
            # so it is intentionally dangling at the temporary sibling path.
            self.staged = (Path(destination).parent / os.readlink(source)).resolve(strict=True)
            assert all((self.staged / name).is_file() for name in ARTIFACTS)
            if fault == "gap":
                Path(destination).unlink()
            elif fault == "mixed":
                (output / "search.sqlite3").unlink()
                (output / "search.sqlite3").symlink_to(self.staged / "search.sqlite3")
            self.ready.set()
            assert self.proceed.wait(TIMEOUT), "Publication was not released"
            if fail:
                raise OSError("injected completed staging failure")
            replace(source, destination)
            self.published.set()
            assert self.finish.wait(TIMEOUT), "Builder return was not released"

        monkeypatch.setattr(os, "replace", controlled)

    def release(self):
        self.proceed.set()
        self.finish.set()


def test_a1_concurrent_readers_at_successful_switch(tmp_path, sources, monkeypatch):
    old, new = sources
    output = tmp_path / "index"
    build_index(old, output)
    before = reference(output, old)
    # A separate public build supplies the new expected responses before the race.
    oracle = tmp_path / "new oracle"
    build_index(new, oracle)
    after = reference(oracle, new)
    gate = PublicationBoundary(monkeypatch, output)
    with ThreadPoolExecutor(max_workers=1) as writer:
        future = writer.submit(build_index, new, output)
        try:
            assert gate.ready.wait(TIMEOUT), "Writer did not reach completed staging"
            assert cohort(lambda: coherent_reader(output, before)) == [sha256(old)] * 3
            # A reader's products are already loaded before replacement. Its pinned
            # completed generation must remain readable through and after the swap.
            retained = before["generation"]
            gate.proceed.set()
            assert gate.published.wait(TIMEOUT), "Writer did not publish"
            # Only resource observations can differ from the separate oracle.
            metadata = json.loads((output / "metadata.json").read_text())
            observations = {"elapsed_seconds", "peak_rss_bytes"}
            assert {k: v for k, v in metadata.items() if k not in observations} == {
                k: v for k, v in after["metadata"].items() if k not in observations
            }
            after["metadata"] = metadata
            assert cohort(lambda: coherent_reader(output, after)) == [sha256(new)] * 3
            assert cohort(lambda: coherent_reader(retained, before)) == [sha256(old)] * 3
            gate.finish.set()
            assert future.result(timeout=TIMEOUT)["source_sha256"] == sha256(new)
            assert cohort(lambda: coherent_reader(output, after)) == [sha256(new)] * 3
        finally:
            gate.release()
    assert {name: sha256(retained / name) for name in ARTIFACTS} == before["hashes"]


def test_a2_failed_completed_staging_preserves_readers(tmp_path, sources, monkeypatch):
    old, new = sources
    output = tmp_path / "index"
    build_index(old, output)
    before = reference(output, old)
    loaded = [p.to_dict() for p in before["products"]]
    gate = PublicationBoundary(monkeypatch, output, fail=True)
    with (
        TestClient(create_app(index_dir=output)) as client,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        def http_reader():
            response = client.get("/search", params={"q": QUERIES[0]})
            assert response.status_code == 200
            payload = response.json()
            assert len(payload["results"]) == len(before["products"]) == 4
            return payload

        http_before = http_reader()
        future = pool.submit(build_index, new, output)
        try:
            assert gate.ready.wait(TIMEOUT)
            assert gate.staged != before["generation"]
            assert cohort(lambda: coherent_reader(output, before)) == [sha256(old)] * 3
            assert cohort(http_reader) == [http_before] * 3
            gate.proceed.set()
            with pytest.raises(OSError, match="injected completed staging failure"):
                future.result(timeout=TIMEOUT)
            assert not gate.published.is_set()
            assert not gate.staged.exists(), "Failed staged files were not cleaned up"
            assert (output / ".current").resolve(strict=True) == before["generation"]
            assert cohort(lambda: coherent_reader(output, before)) == [sha256(old)] * 3
            assert cohort(http_reader) == [http_before] * 3
        finally:
            gate.release()
    assert [p.to_dict() for p in before["products"]] == loaded
    assert {name: sha256(output / name) for name in ARTIFACTS} == before["hashes"]


@pytest.mark.parametrize("trial", range(3))
@pytest.mark.parametrize("fault", ["gap", "mixed"])
def test_a2_reader_oracle_detects_non_atomic_controls(tmp_path, sources, monkeypatch, fault, trial):
    """These test-only publishers violate atomicity; all three readers must detect it."""
    old, new = sources
    output = tmp_path / f"index {trial}"
    build_index(old, output)
    before = reference(output, old)
    gate = PublicationBoundary(monkeypatch, output, fault=fault)
    with ThreadPoolExecutor(max_workers=1) as writer:
        future = writer.submit(build_index, new, output)
        try:
            assert gate.ready.wait(TIMEOUT)

            def detect():
                error = FileNotFoundError if fault == "gap" else AssertionError
                message = None if fault == "gap" else "FTS/product generation mismatch"
                with pytest.raises(error, match=message):
                    coherent_reader(output, before)
                return "detected"

            assert cohort(detect) == ["detected"] * 3
            gate.release()
            future.result(timeout=TIMEOUT)
        finally:
            gate.release()


def test_a1_loaded_http_snapshot_survives_successful_publication(tmp_path, sources, monkeypatch):
    """An app retaining old products must retain their FTS evidence as well."""
    old, new = sources
    output = tmp_path / "index"
    build_index(old, output)
    generation = (output / ".current").resolve(strict=True)
    original = {name: sha256(generation / name) for name in ARTIFACTS}
    query = load_products(output)[0].name
    with (
        TestClient(create_app(index_dir=output)) as client,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        before = client.get("/search", params={"q": query})
        assert before.status_code == 200
        before = before.json()["results"]
        assert before[0]["score_components"]["full_text"] > 0
        retained = [p.to_dict() for p in client.app.state.products]

        def http_reader():
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            return response.json()["results"]

        gate = PublicationBoundary(monkeypatch, output)
        future = pool.submit(build_index, new, output)
        try:
            assert gate.ready.wait(TIMEOUT)
            assert cohort(http_reader) == [before] * 3
            gate.proceed.set()
            assert gate.published.wait(TIMEOUT)
            after = cohort(http_reader)
            gate.finish.set()
            future.result(timeout=TIMEOUT)
            assert [p.to_dict() for p in client.app.state.products] == retained
            assert {name: sha256(generation / name) for name in ARTIFACTS} == original
            assert after == [before] * 3, "Loaded HTTP snapshot changed FTS generation"
            assert cohort(http_reader) == [before] * 3
        finally:
            gate.release()


def test_a1_http_startup_straddles_publication(tmp_path, sources, monkeypatch):
    """Pause a fresh HTTP reader after JSON load, then publish before FTS use."""
    old, new = sources
    output = tmp_path / "index"
    build_index(old, output)
    before = reference(output, old)
    query = QUERIES[0]
    with TestClient(create_app(index_dir=before["generation"])) as client:
        expected = client.get("/search", params={"q": query}).json()["results"]
    loaded, resume = Event(), Event()
    real_load = api.load_products

    def pause_after_load(path):
        products = real_load(path)
        loaded.set()
        assert resume.wait(TIMEOUT), "Startup reader was not released"
        return products

    monkeypatch.setattr(api, "load_products", pause_after_load)

    def startup_reader():
        with TestClient(create_app(index_dir=output)) as client:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            return response.json()["results"]

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(startup_reader)
        try:
            assert loaded.wait(TIMEOUT)
            build_index(new, output)
            resume.set()
            straddled = future.result(timeout=TIMEOUT)
            # A reader starting after publication must use the new products. The
            # paused reader already loaded old products, and must keep old FTS.
            fresh = startup_reader()
            assert {c["selected_sku"] for c in fresh} <= {
                v.sku for p in load_products(output) for v in p.variants
            }
            assert {c["selected_sku"] for c in straddled}.isdisjoint(
                {c["selected_sku"] for c in fresh}
            )
            assert straddled == expected, "Startup paired old JSON with new FTS"
        finally:
            resume.set()
