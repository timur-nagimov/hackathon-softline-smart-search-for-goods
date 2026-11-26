"""Source-backed reader audit; all race scheduling and faults are test-only."""

import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"
ARTIFACTS = ("products.json", "search.sqlite3", "metadata.json")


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


def test_a1_loaded_http_snapshot_survives_successful_publication(tmp_path, sources):
    """An app retaining old products must retain their FTS evidence as well."""
    old, new = sources
    output = tmp_path / "index"
    build_index(old, output)
    generation = (output / ".current").resolve(strict=True)
    original = {name: sha256(generation / name) for name in ARTIFACTS}
    query = load_products(output)[0].name
    with TestClient(create_app(index_dir=output)) as client:
        before = client.get("/search", params={"q": query})
        assert before.status_code == 200
        before = before.json()["results"]
        assert before[0]["score_components"]["full_text"] > 0
        build_index(new, output)
        after = client.get("/search", params={"q": query})
        assert after.status_code == 200
        assert {name: sha256(generation / name) for name in ARTIFACTS} == original
        assert after.json()["results"] == before, "Loaded HTTP snapshot changed FTS generation"
