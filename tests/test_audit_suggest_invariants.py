"""T-1311 bounded public-entry audit; fabricated controls are explicitly synthetic."""

import gc
import json
import weakref
from copy import deepcopy
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

import search.suggest as module
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.suggest import clear_cache, suggest

FEED = Path(__file__).parent / "fixtures/feed_sample.xml"
EMPTY = {"queries": [], "categories": [], "products": []}
MODEL_CASES = [
    ("й", ["group:audit-yota"]),
    ("и\u0306ота е\u0308", ["group:audit-yota"]),
    ("и\u0306ота е\u0308ж 7,25", ["group:audit-yota"]),
    ("ЙОТА ЁЖ7.25", ["group:audit-yota"]),
    ("йота ёж 7.2", []),
    ("йота ёж 7.99", []),
    ("йота ёж 7.25 Extra", []),
    ("\u0306\u0308", []),
]


@pytest.fixture(autouse=True)
def isolated_cache():
    clear_cache()
    yield
    clear_cache()


def synthetic_model(snapshot="A", key="group:audit-yota"):
    """Synthetic multi-release model, not a supplied catalogue row."""
    return Product(
        key, "Йота Ёж 7.25",
        category_ids=["synthetic:model"], category_path=["Synthetic models"],
        picture=f"https://example.test/{snapshot}/fallback.png",
        variants=[
            Variant(
                f"synthetic:{snapshot}:{release}", f"Йота Ёж {release}",
                f"https://example.test/{snapshot}/{release}",
                price=price, available=True,
                params=[{"name": "Версия", "value": release, "unit": None}],
            )
            for release, price in [("7.25", 29), ("7.26", 3)]
        ],
    )


def synthetic_knowledge(path, target, scope):
    path.mkdir()
    row = {
        "type": "alias", "source": "аудит маяк", "target": target,
        "direction": "source_to_target", "source_url": "https://example.test/evidence",
        "verified_on": "2026-11-26", "verified_by": "synthetic-test",
        "evidence_status": "proposed", "scope": scope, "note": "Synthetic control only",
    }
    (path / "aliases.yaml").write_text(
        yaml.safe_dump({"schema_version": 1, "entries": [row]}, allow_unicode=True),
        encoding="utf-8",
    )


def assert_source(response, products, expected):
    """Independent source oracle; no ranking/normalization helpers are reused."""
    assert set(response) == set(EMPTY)
    cards = response["products"]
    assert [card["product_key"] for card in cards] == expected
    assert len(expected) == len(set(expected))
    by_key = {p.product_key: p for p in products}
    for card in cards:
        product = by_key[card["product_key"]]
        assert card["name"] == product.name
        assert card["explanation"]
        assert any(
            (card["price"], card["url"], card["picture"])
            == (v.price, v.url, v.picture or product.picture)
            for v in product.variants
        )
    if not expected:
        assert response == EMPTY


@pytest.mark.parametrize(("query", "expected"), MODEL_CASES)
def test_a1_combining_cyrillic_decimal_model_boundaries(tmp_path, query, expected):
    products = [synthetic_model()]
    original = deepcopy(products)
    response = suggest(query, products, tmp_path)
    assert_source(response, products, expected)
    if expected and "7" in query:
        # Exact 7.25 must select its own SKU despite the cheaper 7.26 variant.
        assert (response["products"][0]["price"], response["products"][0]["url"]) == (
            29, "https://example.test/A/7.25",
        )
    assert products == original


def test_a1_independently_parsed_fixture_snapshots_and_alternating_queries():
    a, b = parse_feed(FEED), parse_feed(FEED)
    assert a == b and a is not b and a[0].variants[0] is not b[0].variants[0]
    original = deepcopy((a, b))
    cases = [
        ("КРИПТО ПРО CSP5,0", ["group:22268"]),
        ("КриптоПро CSP 9,73", []),
        ("ани", ["group:306539"]),
    ]
    for query, expected in cases * 2:
        left, right = suggest(query, a), suggest(query, b)
        assert_source(left, a, expected)
        assert left == right
        left["products"].append({"product_key": "caller:poison"})
        assert suggest(query, a) == right
    assert (a, b) == original


def test_a1_a2_knowledge_path_replacement_and_nested_mutation(tmp_path):
    products = [synthetic_model("A"), synthetic_model("B", "group:audit-other")]
    paths = [tmp_path / "one", tmp_path / "two"]
    for path, product in zip(paths, products, strict=True):
        synthetic_knowledge(path, product.product_key, f"Synthetic {path.name}")
    original = deepcopy(products)
    files = [(path / "aliases.yaml").read_bytes() for path in paths]
    for index in (0, 1, 0, 1):
        path, product = paths[index], products[index]
        expected = suggest("аудит маяк", products, path)
        assert_source(expected, products, [product.product_key])
        # Mutate every group and a nested evidence dictionary returned to a caller.
        actual = suggest("аудит маяк", products, path)
        actual["products"][0]["sources"][0]["scope"] = "caller:poison"
        actual["products"][0]["price"] = 999
        actual["products"][0]["url"] = "caller:poison"
        actual["queries"][0]["sources"].append({"source": "caller:poison"})
        actual["categories"][0]["name"] = "caller:poison"
        assert suggest("аудит маяк", products, path) == expected
        assert expected["products"][0]["sources"][0]["scope"] == f"Synthetic {path.name}"
    assert products == original
    assert [(path / "aliases.yaml").read_bytes() for path in paths] == files


def test_a2_snapshot_eviction_releases_old_products_and_rebuilds(tmp_path):
    refs = []
    retained = []
    for index in range(7):
        products = [synthetic_model(str(index))]
        refs.append(weakref.ref(products[0]))
        response = suggest("йота ёж 7.25", products, tmp_path)
        assert_source(response, products, [products[0].product_key])
        retained.append(deepcopy(response))
        assert len(module._CACHE) <= 4
    gc.collect()
    assert all(ref() is None for ref in refs[:3])
    replacement = [synthetic_model("0")]
    assert suggest("йота ёж 7.25", replacement, tmp_path) == retained[0]
    assert len(module._CACHE) == 4
    assert retained[-1]["products"][0]["url"] == "https://example.test/6/7.25"


def test_a2_resolution_cache_eviction_keeps_exact_short_and_unknown_separate(tmp_path):
    products = [synthetic_model()]
    before = deepcopy(products)
    first = suggest("unknown audit 0.0", products, tmp_path)
    assert first == EMPTY
    for index in range(1, 260):
        assert suggest(f"unknown audit {index}.0", products, tmp_path) == EMPTY
        if index % 60 == 0:
            assert_source(suggest("й", products, tmp_path), products, [products[0].product_key])
            exact = suggest("йота ёж 7.25", products, tmp_path)
            assert exact["products"][0]["price"] == 29
    vocabulary = next(iter(module._CACHE.values()))
    assert len(vocabulary.resolutions) == 256
    assert "unknown audit 0.0" not in vocabulary.resolutions
    assert suggest("unknown audit 0.0", products, tmp_path) == first
    assert len(vocabulary.resolutions) == 256
    assert products == before


@pytest.mark.parametrize("field", ["product_key", "price", "url", "picture"])
def test_a2_source_oracle_rejects_altered_payload_controls(tmp_path, field):
    products = [synthetic_model()]
    response = suggest("йота ёж 7.25", products, tmp_path)
    response["products"][0][field] = 999 if field == "price" else "caller:poison"
    with pytest.raises(AssertionError):
        assert_source(response, products, [products[0].product_key])


def test_a1_http_valid_rejected_and_absent_evidence(tmp_path):
    products = [synthetic_model()]
    with TestClient(create_app(products=products, knowledge_dir=tmp_path)) as client:
        response = client.get("/suggest", params={"q": "и\u0306ота е\u0308ж 7,25"})
        assert response.status_code == 200
        assert_source(response.json(), products, [products[0].product_key])
        assert client.get("/suggest", params={"q": "йота ёж 7.99"}).json() == EMPTY
        for query in ("йота\x00ёж", "й" * 1001):
            response = client.get("/suggest", params={"q": query})
            assert response.status_code == 422
            assert response.json()["detail"][0]["loc"] == ["query", "q"]
    # A missing evidence directory is an error, not an observed empty result.
    with pytest.raises(FileNotFoundError):
        suggest("йота", products, tmp_path / "absent")


if __name__ == "__main__":
    # One-shot complete payloads for the report, never a server or benchmark.
    import platform
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        products = [synthetic_model()]
        observations = []
        for query, keys in MODEL_CASES:
            response = suggest(query, products, directory)
            assert_source(response, products, keys)
            observations.append({"query": query, "expected_keys": keys, "actual": response})
        fixture = parse_feed(FEED)
        genuine = []
        for query, keys in [
            ("КРИПТО ПРО CSP5,0", ["group:22268"]),
            ("КриптоПро CSP 9,73", []), ("ани", ["group:306539"]),
        ]:
            response = suggest(query, fixture)
            assert_source(response, fixture, keys)
            genuine.append({
                "query": query, "expected_keys": keys, "actual": response,
                "selected_source_variants": [
                    v.to_dict() for p in fixture for v in p.variants
                    if any(card["url"] == v.url for card in response["products"])
                ],
            })
        pairs = [synthetic_model("A"), synthetic_model("B", "group:audit-other")]
        knowledge = []
        for name, product in zip(("one", "two"), pairs, strict=True):
            path = Path(directory) / name
            synthetic_knowledge(path, product.product_key, f"Synthetic {name}")
            response = suggest("аудит маяк", pairs, path)
            assert_source(response, pairs, [product.product_key])
            knowledge.append({
                "directory_control": name, "query": "аудит маяк",
                "expected_keys": [product.product_key], "actual": response,
                "source_yaml": (path / "aliases.yaml").read_text(encoding="utf-8"),
            })
        http = []
        with TestClient(create_app(products=products, knowledge_dir=directory)) as client:
            for query, expected_status in [
                ("и\u0306ота е\u0308ж 7,25", 200), ("йота ёж 7.99", 200),
                ("йота\x00ёж", 422), ("й" * 1001, 422),
            ]:
                response = client.get("/suggest", params={"q": query})
                assert response.status_code == expected_status
                http.append({"query": query, "expected_status": expected_status,
                             "status": response.status_code, "actual": response.json()})
        try:
            suggest("йота", products, Path(directory) / "absent")
        except FileNotFoundError as error:
            unavailable = {"query": "йота", "expected": "FileNotFoundError",
                           "actual_type": type(error).__name__, "detail": str(error)}
        else:
            raise AssertionError("Missing knowledge must not become observed-empty evidence")
        print(json.dumps({
            "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "python": platform.python_version(), "platform": platform.platform(),
            "synthetic_sources": [p.to_dict() for p in pairs],
            "model_observations": observations, "genuine_fixture_observations": genuine,
            "knowledge_path_observations": knowledge, "http_observations": http,
            "unavailable_evidence": unavailable,
        }, ensure_ascii=False, indent=2))
