"""Layout-corrected inner-word regression checks; fixture-only timing evidence."""

import gzip
import hashlib
import json
from pathlib import Path
from statistics import median

import pytest
from fastapi.testclient import TestClient

import search.suggest as module
from search.api import create_app
from search.bench import SUGGEST_QUERIES, measure
from search.build import build_index, load_products
from search.normalize import correct_layout

ROOT = Path(__file__).resolve().parents[1]
PAIRS = (("утвзщште", "endpoint"), ("утвзщ", "endpo"),
         ("зкщеус", "protec"), ("ыусгк", "secur"))


@pytest.fixture(scope="module")
def built_catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("layout-inner") / "index"
    build_index(ROOT / "tests/fixtures/feed_sample.xml", index)
    return index, load_products(index)


@pytest.fixture(scope="module")
def client(built_catalogue, tmp_path_factory):
    index, _ = built_catalogue
    with TestClient(create_app(
        index_dir=index, baseline_dir=tmp_path_factory.mktemp("layout-baseline")
    )) as client:
        yield client


def without_correction(result):
    return {
        group: [{k: v for k, v in item.items() if k not in {"mechanism", "explanation"}}
                for item in items]
        for group, items in result.items()
    }


@pytest.mark.parametrize(("wrong", "corrected"), PAIRS)
def test_a1_a2_built_http_layout_preserves_sourced_products(
    client, built_catalogue, wrong, corrected
):
    assert correct_layout(wrong, "ru_to_en") == corrected
    response = client.get("/suggest", params={"q": wrong})
    assert response.status_code == 200
    actual = response.json()
    expected = client.get("/suggest", params={"q": corrected}).json()
    assert actual["products"]
    assert without_correction(actual) == without_correction(expected)
    if corrected.startswith("endpo"):
        assert len(actual["products"]) == 5
        assert any("Kaspersky Endpoint" in p["name"] for p in actual["products"])
    by_key = {p.product_key: p for p in built_catalogue[1]}
    for group in ("queries", "products"):
        for item in actual[group]:
            assert item["mechanism"] == "layout"
            assert item["explanation"] == "Исправлена раскладка"
    for card in actual["products"]:
        source = by_key[card["product_key"]]
        assert card["name"] == source.name
        assert any((v.url, v.price) == (card["url"], card["price"]) for v in source.variants)


@pytest.mark.parametrize("limit", [1, 3, 8])
def test_a1_a2_same_limit_and_order(built_catalogue, limit):
    for wrong, corrected in PAIRS:
        actual = module.suggest(wrong, built_catalogue[1], limit=limit)
        expected = module.suggest(corrected, built_catalogue[1], limit=limit)
        assert without_correction(actual) == without_correction(expected)
        assert all(len(items) <= limit for items in actual.values())


def test_a2_http_guards_and_real_layout(client):
    backup = client.get("/suggest", params={"q": "бэк"}).json()
    assert len(backup["products"]) == 4
    assert all("Кибер Бэкап" in p["name"] for p in backup["products"])
    assert all(item["mechanism"] != "layout"
               for group in ("queries", "products") for item in backup[group])
    assert client.get("/suggest", params={"q": "Бэкэ"}).json() == {
        "queries": [], "products": [], "categories": []
    }
    antivirus = client.get("/suggest", params={"q": "fynbdbhec"}).json()
    assert any(q["query"] == "антивирус" and q["mechanism"] == "layout"
               for q in antivirus["queries"])
    endpoint = client.get("/suggest", params={"q": "endpoint"}).json()
    assert len(endpoint["products"]) == 5
    assert all(p["mechanism"] == "exact" for p in endpoint["products"])


@pytest.mark.parametrize("query", ["endpoint", "бэк", "бека"])
def test_a2_original_script_precedes_layout(built_catalogue, monkeypatch, query):
    def forbidden(*args):
        pytest.fail("Original script match must precede layout conversion")

    monkeypatch.setattr(module, "_layout_word", forbidden)
    # Category completion independently checks layout. Isolate the product path here.
    monkeypatch.setattr(module, "_leaf_categories", lambda *args, **kwargs: [])
    assert module.suggest(query, built_catalogue[1])["products"]


def test_a3_retained_2395_input_comparison(built_catalogue):
    # Full-payload digest captured from unmodified e837558, including categories.
    with gzip.open(ROOT / "tests/fixtures/suggest_pre_leaf.json.gz", "rt") as stream:
        queries = json.load(stream)["outputs"]
    assert len(queries) == 2395
    outputs = {q: module.suggest(q, built_catalogue[1]) for q in queries}
    encoded = json.dumps(outputs, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode()
    assert hashlib.sha256(encoded).hexdigest() == (
        "4a1239035d5b73351e8aff21fdadc4510af869b70b148fdac02be98ec3226c0c"
    )
    print("Retained comparison: 2395 inputs; 0 changed full payloads")


def test_a3_fixture_benchmark_p95(built_catalogue):
    queries = (*SUGGEST_QUERIES, *(q for pair in PAIRS for q in pair), "бэк", "Бэкэ",
               "fynbdbhec")
    results = [measure(lambda q: module.suggest(q, built_catalogue[1]), queries,
                       iterations=10, warmup=2) for _ in range(3)]
    overall = median(r["p95_ms"] for r in results)
    assert overall < 50, results
    for query in queries:
        assert median(r["per_query"][query]["p95_ms"] for r in results) < 50, query
    print(f"Fixture warmed median p95: {overall:.3f} ms; 3 repeats, 10 iterations")
