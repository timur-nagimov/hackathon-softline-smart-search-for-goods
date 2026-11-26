"""Tiny synthetic F7/F8 audit; no genuine website or catalogue quality evidence."""

import json
import socket
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.baseline import WebsiteBaseline, sha256
from search.metrics import evaluate
from search.models import Product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.capture_baseline import Capture, source_url  # noqa: E402
from scripts.import_baseline import import_saved  # noqa: E402

INPUTS = json.loads(
    (ROOT / "docs/qa/baseline_title_ambiguity/inputs.json").read_text(encoding="utf-8")
)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Synthetic cached-title audit attempted network transport")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


def products():
    return [Product.from_dict(row) for row in INPUTS["products"]]


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def imported(tmp_path, rows, catalog):
    original = tmp_path / "explicitly-synthetic.json"
    original.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    root = tmp_path / "cache"
    record = import_saved(
        original,
        query=INPUTS["query"],
        source_url=source_url(INPUTS["query"]),
        fetched_at=INPUTS["fetched_at"],
        saved_by="explicitly synthetic T1391 audit; not a website observation",
        root=root,
        products=[p.to_dict() for p in catalog],
    )
    return root, original, record


def assert_unknown(card):
    key = card["product_key"]
    assert key is None or key.startswith("unmapped-site:"), card


@pytest.mark.parametrize("reverse", [False, True], ids=["forward", "reverse"])
def test_a1_replay_recomputes_new_title_collision_without_rewriting_cache(tmp_path, reverse):
    catalog = products()
    first = next(p for p in catalog if p.product_key == "group:synthetic-duplicate-a")
    root, _, record = imported(tmp_path, INPUTS["collision_rows"], [first])
    assert record["results"][0]["product_key"] == first.product_key
    before = snapshot(root)
    current = list(reversed(catalog)) if reverse else catalog
    observed, evidence = WebsiteBaseline([root], current).observation(INPUTS["query"])
    assert_unknown(observed["results"][0])
    assert evidence["status"] == "ok"
    assert evidence["mapped"] == 0
    assert evidence["results"] == 1
    assert snapshot(root) == before


def test_a1_http_replay_does_not_confirm_identity_after_new_title_collision(tmp_path):
    catalog = products()
    first = next(p for p in catalog if p.product_key == "group:synthetic-duplicate-a")
    root, _, record = imported(tmp_path, INPUTS["collision_rows"], [first])
    assert record["results"][0]["product_key"] == first.product_key
    before = snapshot(root)
    with TestClient(create_app(products=catalog, baseline_dir=root)) as client:
        response = client.get("/search", params={"q": INPUTS["query"], "mode": "site"})
    assert response.status_code == 200
    data = response.json()
    assert data["baseline"]["status"] == "available"
    assert snapshot(root) == before
    assert len(data["results"]) == 1
    assert_unknown(data["results"][0])


def test_a1_year_edition_and_sku_url_do_not_override_observed_title(tmp_path):
    catalog = products()
    root, _, record = imported(tmp_path, INPUTS["ordered_rows"], catalog)
    assert [c["product_key"] for c in record["results"]] == INPUTS["expected_ordered_keys"]
    observed, evidence = WebsiteBaseline([root], catalog).observation(INPUTS["query"])
    for row in observed["results"][:4]:
        assert_unknown(row)
    assert observed["results"][4]["product_key"] == INPUTS["expected_ordered_keys"][4]
    assert evidence["mapped"] == 1
    assert evidence["results"] == 5


def test_a2_replay_preserves_originals_and_unknown_rank_without_sku_enrichment(tmp_path):
    catalog = products()
    root, original, record = imported(tmp_path, INPUTS["ordered_rows"], catalog)
    before = snapshot(root)

    def forbidden(url):
        pytest.fail(f"Offline Capture replay attempted acquisition: {url}")

    capture = Capture(root, now=lambda: INPUTS["fetched_at"], transport=forbidden)
    replay = capture.get(INPUTS["query"])
    assert replay == record
    raw = root / INPUTS["fetched_at"][:10] / record["raw_path"]
    assert raw.read_bytes() == original.read_bytes()
    assert sha256(raw) == record["sha256"] == sha256(original)
    baseline = WebsiteBaseline([root], catalog)
    rows = [{
        "query_id": "synthetic-only-1391",
        "query": INPUTS["query"],
        "answerable": True,
        "expected_product_keys": "group:synthetic-pro-2024",
    }]
    rankings, provenance = baseline.evaluate_queries(rows)
    observed = rankings["synthetic-only-1391"]["results"]
    assert [(c["name"], c["url"]) for c in observed] == [
        (c["name"], c["url"]) for c in INPUTS["ordered_rows"]
    ]
    assert all(set(c) == {
        "name", "url", "product_key", "category_ids", "category_path"
    } for c in observed)
    assert all(c["category_ids"] == c["category_path"] == [] for c in observed)
    evidence = provenance["per_query"]["synthetic-only-1391"]
    assert evidence["fetched_at"] == INPUTS["fetched_at"]
    assert evidence["source_url"] == source_url(INPUTS["query"])
    assert evidence["raw_sha256"] == sha256(original)
    assert evidence["cache_sha256"] == sha256(evidence["path"])
    assert evidence["provenance"] == "manual_import"
    assert provenance["raw_results"] == 5
    assert provenance["mapped_results"] == 1
    metrics = evaluate(rows, rankings)["aggregate"]
    assert metrics["hit_at_1"] == metrics["recall_at_4"] == 0
    assert metrics["mrr"] == pytest.approx(1 / 5)

    with TestClient(create_app(products=catalog, baseline_dir=root)) as client:
        response = client.get("/search", params={"q": INPUTS["query"], "mode": "site"})
    assert response.status_code == 200
    data = response.json()
    assert data["baseline"]["status"] == "available"
    assert data["baseline"]["date"] == INPUTS["fetched_at"]
    assert data["baseline"]["source"] == source_url(INPUTS["query"])
    assert [c["product_key"] for c in data["results"]] == INPUTS["expected_ordered_keys"]
    assert [(c["name"], c["url"]) for c in data["results"]] == [
        (c["name"], c["url"]) for c in INPUTS["ordered_rows"]
    ]
    assert all(set(c) == {
        "name", "url", "product_key", "section", "explanation"
    } for c in data["results"])
    assert data["recommendations"] == []
    assert snapshot(root) == before
