"""Independent public retrieval audit on the genuine, versioned feed fixture.

No frozen evaluation corpus, synthetic FTS table, or mocked understanding is used.
Broad BM25 scores/order may differ from memory; identity boundaries may not.
"""

import hashlib
import math
import re
import shutil
from pathlib import Path

import pytest

from search.build import build_index, load_products
from search.rank import search


@pytest.fixture(scope="module")
def built_catalog(tmp_path_factory):
    index = tmp_path_factory.mktemp("fts-boundaries") / "index"
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return index, load_products(index)


def _hashes(index):
    return {
        name: hashlib.sha256((index / name).read_bytes()).hexdigest()
        for name in ("products.json", "search.sqlite3")
    }


def _genuine_cards(response, products):
    catalog = {product.product_key: product for product in products}
    cards = response["results"]
    keys = [card["product_key"] for card in cards]
    assert len(keys) >= 4 and len(keys) == len(set(keys))
    assert set(keys) <= catalog.keys()
    # relevant_count covers the whole candidate pool, before the requested limit.
    assert response["relevant_count"] >= sum(card["relevant"] for card in cards)
    for card in cards:
        product = catalog[card["product_key"]]
        assert card["name"] == product.name
        assert card["explanation"].strip() and card["section"].strip()
        assert math.isfinite(card["score"])
        assert all(math.isfinite(value) for value in card["score_components"].values())
        variants = {variant.sku: variant.to_dict() for variant in product.variants}
        assert card["variants"]
        for variant in card["variants"]:
            assert variant == variants[variant["sku"]]
        selected = variants[card["selected_sku"]]
        assert card["selected_sku"] in {v["sku"] for v in card["variants"]}
        assert card["url"] == selected["url"] and card["price"] == selected["price"]


# Explicit expectations are independent of either retrieval implementation.
# None means a broad/absent identity: there is intentionally no top-key equality.
CASES = [
    ("«AnyDesk»:", "group:306539", {}, "product"),
    ("name:AnyDesk", "group:306539", {}, "product"),
    ('"AnyDesk" AND', "group:306539", {}, "product"),
    ("AnyDesk -", "group:306539", {}, "product"),
    ("AnyDesk OR NOT NEAR(*)", "group:306539", {}, "product"),
    ("[Астра—Линукс]", "group:121231", {"os": ["Astra Linux"]}, "product"),
    ('"фыекф дштгч"', "group:121231", {"os": ["Astra Linux"]}, "product"),
    ("«анидеск»", "group:306539", {}, "product"),
    ('"крипто-про CSP 5.0":', "group:22268", {"version": "5.0"}, "product"),
    (
        "КриптоПро CSP 5.0 на 2 года для 10 устройств",
        "group:22268",
        {"version": "5.0", "duration_months": 24, "devices": 10},
        "product",
    ),
    ("КриптоПро CSP 4.0", "group:22268", {"version": "4.0"}, "product"),
    ("сервер:", None, {}, "hardware_category"),
    ('"купить сервер"', None, {}, "hardware_category"),
    ("Windows-Server", None, {"os": ["Windows"]}, "software_category"),
    (
        "«astra linux common edition»",
        None,
        {
            "edition": "common edition",
            "os": ["Astra Linux"],
            "unavailable_identity": "astra linux common edition",
        },
        "unknown",
    ),
    (
        '"фыекф дштгч common edition"',
        None,
        {
            "edition": "common edition",
            "os": ["Astra Linux"],
            "unavailable_identity": "astra linux common edition",
        },
        "unknown",
    ),
    (
        "астра линукс common edition",
        None,
        {
            "edition": "common edition",
            "os": ["Astra Linux"],
            "unavailable_identity": "астра линукс common edition",
        },
        "unknown",
    ),
    (
        "max-patrol:VM на Linux",
        None,
        {"os": ["Linux"], "unavailable_identity": "max patrol vm"},
        "unknown",
    ),
    ('"max patrol siem"', None, {"unavailable_identity": "max patrol siem"}, "unknown"),
]


@pytest.mark.parametrize(("query", "expected_key", "constraints", "intent"), CASES)
def test_built_fts_and_memory_mandatory_boundaries(
    built_catalog, query, expected_key, constraints, intent
):
    index, products = built_catalog
    before = _hashes(index)
    memory = search(query, products, limit=1)
    indexed = search(query, products, index_dir=index, limit=1)
    assert _hashes(index) == before
    for response in (memory, indexed):
        _genuine_cards(response, products)
        understanding = response["understanding"]
        assert understanding["constraints"] == constraints
        assert understanding["intent"] == intent
        if expected_key:
            card = response["results"][0]
            assert card["product_key"] == expected_key and card["relevant"]
            if "version" in constraints:
                assert card["constraint_status"]["version"] == "match"
        elif "common edition" in query:
            assert response["relevant_count"] == 0
            special = next(c for c in response["results"] if c["product_key"] == "group:121231")
            assert special["constraint_status"]["edition"] == "conflict"
            assert special["section"].startswith("Популярное")
        elif "max" in query:
            assert response["relevant_count"] == 0
        else:
            catalog = {p.product_key: p for p in products}
            for card in response["results"][:4]:
                product = catalog[card["product_key"]]
                assert card["relevant"]
                if intent == "hardware_category":
                    assert product.product_type == "электроника"
                    assert re.match(
                        r"^(?:(?:Rack|Tower)[- ])?(Сервер|Микросервер|Server)\b",
                        product.name,
                        re.I,
                    )
                    assert not re.search(r"шасси|chassis|опци|options", product.name, re.I)
                else:
                    assert product.product_type == "софт"
    # Demonstrate the built FTS path actually supplied evidence, not just fallback.
    if expected_key and "AnyDesk" in query:
        assert indexed["results"][0]["score_components"]["full_text"] > 0


@pytest.mark.parametrize("use_fts", [False, True], ids=["memory", "sqlite"])
def test_built_fixture_typo_in_unavailable_edition_marker(built_catalog, use_fts):
    index, products = built_catalog
    before = _hashes(index)
    response = search("astra linux common edtion", products, index_dir=index if use_fts else None)
    assert _hashes(index) == before
    _genuine_cards(response, products)
    assert response["relevant_count"] == 0, [
        (c["product_key"], c["section"], c["relevant"]) for c in response["results"]
    ]
    assert response["understanding"]["constraints"]["edition"] == "common edition"


def test_genuine_json_only_and_missing_index_do_not_create_database(built_catalog, tmp_path):
    index, products = built_catalog
    json_only = tmp_path / "json-only"
    json_only.mkdir()
    shutil.copyfile(index / "products.json", json_only / "products.json")
    before = (json_only / "products.json").read_bytes()
    loaded = load_products(json_only)
    missing = tmp_path / "does-not-exist"
    for query in ('"крипто-про CSP 5.0":', '"фыекф дштгч common edition"'):
        expected = search(query, products)
        for candidate in (json_only, missing):
            response = search(query, loaded, index_dir=candidate)
            _genuine_cards(response, loaded)
            assert response == expected
            assert not (candidate / "search.sqlite3").exists()
    assert (json_only / "products.json").read_bytes() == before
    assert not missing.exists()
