"""Leaf-category suggestions through HTTP and the in-process entry point."""

from pathlib import Path
from statistics import median
from time import sleep

import pytest
from fastapi.testclient import TestClient

import search.suggest as module
from search.api import create_app
from search.bench import SUGGEST_QUERIES, measure
from search.feed import parse_feed
from search.models import Product, Variant
from search.suggest import suggest


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def client(catalogue, tmp_path_factory):
    with TestClient(
        create_app(products=catalogue, baseline_dir=tmp_path_factory.mktemp("category-baseline"))
    ) as client:
        yield client


@pytest.mark.parametrize("query", ["Принтеры и МФ", "Принтеры и МФУ", "Ghbynths", "Принтреы", "П"])
def test_a1_printers_http_prefix_layout_typo_and_first_letter(client, catalogue, query):
    response = client.get("/suggest", params={"q": query})
    assert response.status_code == 200
    expected = {
        p.product_key for p in catalogue
        if "93995" in p.category_ids and any(v.price is not None for v in p.variants)
    }
    assert len(expected) >= 1
    assert {"category_id": "93995", "name": "Принтеры и МФУ", "count": len(expected)} in (
        response.json()["categories"]
    )


@pytest.mark.parametrize("query", ["Принтеры и МФ", "Принтеры и МФУ", "Ghbynths", "Принтреы"])
def test_a1_category_only_match_also_supplies_products(client, catalogue, query):
    expected = {p.product_key for p in catalogue if "93995" in p.category_ids}
    result = client.get("/suggest", params={"q": query}).json()
    assert any(p["product_key"] in expected for p in result["products"])


@pytest.mark.parametrize(
    ("query", "category_id", "name"),
    [("Ноут", "70824", "Ноутбуки"), ("Сканеры шт", "91872", "Сканеры штрихкодов"),
     ("Антив", "650", "Антивирусы для организаций")],
)
def test_a2_other_fixture_leaves(client, catalogue, query, category_id, name):
    categories = client.get("/suggest", params={"q": query}).json()["categories"]
    count = len({
        p.product_key for p in catalogue
        if category_id in p.category_ids and any(v.price is not None for v in p.variants)
    })
    assert {"category_id": category_id, "name": name, "count": count} in categories
    assert not client.get("/suggest", params={"q": "qzxv"}).json()["categories"]


def test_a2_counts_distinct_priced_members_not_skus_or_ancestry(tmp_path):
    # Synthetic: two priced families, one unpriced family, one with no SKUs.
    def product(key, prices, ids=None, path=None):
        return Product(
            key, "Unrelated " + key, category_ids=ids or ["leaf"],
            category_path=path or ["Ancestor", "Widgets"],
            variants=[Variant(f"{key}-{i}", key, "https://example.test/", price=price)
                      for i, price in enumerate(prices)],
        )

    products = [product("one", [2, 3]), product("two", [4]), product("unknown", [None]),
                product("empty", []), product("elsewhere", [5], ["other"], ["Other leaf"])]
    assert suggest("Widge", products, tmp_path)["categories"] == [
        {"category_id": "leaf", "name": "Widgets", "count": 2}
    ]
    assert not suggest("Ancestor", products, tmp_path)["categories"]
    assert not suggest("Widgets", products[4:], tmp_path)["categories"]
    assert suggest("Widge", products[2:4], tmp_path)["categories"][0]["count"] == 0
    result = suggest("Widge", products, tmp_path)
    result["categories"][0]["count"] = 100
    assert suggest("Widge", products, tmp_path)["categories"][0]["count"] == 2
    assert not any(suggest("Widge", products, tmp_path, limit=0).values())


def test_a2_multiple_category_ids_use_first_offers_path(tmp_path):
    # Grouped feeds retain the first offer's path and all offer category IDs.
    products = [
        Product("one", "One", category_ids=["a", "b"], category_path=["Alpha"],
                variants=[Variant("one", "One", "https://example.test/one", price=1)]),
        Product("two", "Two", category_ids=["b"], category_path=["Beta"],
                variants=[Variant("two", "Two", "https://example.test/two", price=2)]),
    ]
    assert suggest("Alph", products, tmp_path)["categories"] == [
        {"category_id": "a", "name": "Alpha", "count": 1}
    ]
    assert suggest("Beta", products, tmp_path)["categories"] == [
        {"category_id": "b", "name": "Beta", "count": 2}
    ]


@pytest.mark.parametrize("query", SUGGEST_QUERIES)
def test_a2_leaf_vocabulary_preserves_other_groups(catalogue, monkeypatch, query):
    with_categories = suggest(query, catalogue)
    vocab = module._vocabulary(catalogue, "knowledge")
    monkeypatch.setattr(vocab, "leaf_terms", [])
    without_categories = suggest(query, catalogue)
    for group in ("queries", "products"):
        assert with_categories[group] == without_categories[group]


FIXTURE_BENCHMARK_QUERIES = (
    *SUGGEST_QUERIES, "Принтеры и МФ", "Ghbynths", "Принтреы", "Ноут", "Антив",
    "Сканеры шт", "qzxv"
)


@pytest.fixture(scope="module")
def warmed_catalogue(catalogue):
    # Catalogue parsing, vocabulary loading and first calls are outside the timing gate.
    for query in FIXTURE_BENCHMARK_QUERIES:
        module.suggest(query, catalogue)
    return catalogue


def test_a2_fixture_benchmark_p95(warmed_catalogue):
    # Three bounded repeats tolerate an isolated scheduler stall on loaded xdist runners.
    # Keep wall time: process CPU time would hide blocking regressions such as sleep/I/O.
    results = [
        measure(lambda q: module.suggest(q, warmed_catalogue), FIXTURE_BENCHMARK_QUERIES,
                iterations=10, warmup=2)
        for _ in range(3)
    ]
    overall_p95 = median(result["p95_ms"] for result in results)
    for query in FIXTURE_BENCHMARK_QUERIES:
        p95 = median(result["per_query"][query]["p95_ms"] for result in results)
        assert p95 < 50, {"query": query, "median_p95_ms": p95, "repeats": results}
    assert overall_p95 < 50, results
    print(f"Fixture suggest median p95: {overall_p95:.3f} ms (3 warmed repeats)")


def test_a2_fixture_benchmark_rejects_one_slow_query(warmed_catalogue, monkeypatch):
    original = module.suggest

    def slow_suggest(query, *args, **kwargs):
        # The per-query gate must identify this regression in every measurement batch.
        if query == "qzxv":
            sleep(0.060)
        return original(query, *args, **kwargs)

    monkeypatch.setattr(module, "suggest", slow_suggest)
    with pytest.raises(AssertionError, match="'query': 'qzxv'"):
        test_a2_fixture_benchmark_p95(warmed_catalogue)


@pytest.mark.parametrize('query', [
    *SUGGEST_QUERIES, 'Принтеры и МФ', 'Ноут', 'Антив',
    'принтер hp', 'защита касперского', 'veloxx', 'qzxv no such edition',
    'maxpatrol v', 'max patrol siem', 'Microsoft 365 business premium',
    'Office 2019', 'Астра линукс special edition', 'виндовс сервер',
    'ghbynth hp', 'rfr cgbcfyysq', 'Kaspersjy Endpoint Security',
    'Ideco NGFW', 'RedCheck сканер уязвимостей', 'Smoothwall firewall', 'континент vpn',
])
def test_a2_indexed_resolution_preserves_full_catalogue_payload(catalogue, monkeypatch, query):
    vocab = module._vocabulary(catalogue, 'knowledge')
    vocab.resolutions.clear()
    indexed = suggest(query, catalogue)
    # Reference path runs the unchanged shared parser over every fixture product,
    # preserving the original suggest behavior without a cached query result.
    monkeypatch.setattr(vocab.resolution_catalogue, 'select', lambda query: catalogue)
    vocab.resolutions.clear()
    assert suggest(query, catalogue) == indexed


def test_a2_global_fuzzy_target_survives_candidate_index(tmp_path, monkeypatch):
    products = [
        Product(str(i), f'Unrelated appliance {i}', vendor='Unrelated') for i in range(100)
    ] + [Product('target', 'Velox Enterprise Suite', vendor='Velox',
                 variants=[Variant('sku', 'Velox Enterprise Suite', 'https://example.test/')])]
    vocab = module._vocabulary(products, tmp_path)
    assert not vocab.resolutions  # Vocabulary prewarm must not prefill query answers.
    candidates = vocab.resolution_catalogue.select('Veloxx')
    assert products[-1] in candidates
    assert len(candidates) < len(products)
    original = module.understand
    calls = []

    def observed(query, selected, directory):
        calls.append((query, len(selected)))
        return original(query, selected, directory)

    monkeypatch.setattr(module, 'understand', observed)
    payload = suggest('Veloxx', products, tmp_path)
    assert calls == [('Veloxx', len(candidates))]
    assert payload['products'][0]['product_key'] == 'target'
    assert payload['products'][0]['mechanism'] == 'typo'


@pytest.mark.parametrize('text', ['nebv', 'nebula', 'nbula', 'nebulaenterprize',
                                  'ab', 'nebula2', 'x' * 80])
def test_a2_batched_fuzzy_preserves_original_distances_order_and_limit(tmp_path, text):
    vocab = module._vocabulary([], tmp_path)
    terms = sorted(['nebula', 'nebulous', 'nebbula', 'nebuxa', 'nebulaenterprise',
                    *('nebula' + chr(97 + i) for i in range(26))])
    expected = []
    if len(text) >= 4 and text.isalpha():
        threshold = 1 if len(text) < 9 else 2
        for term in terms:
            if len(term) < len(text):
                continue
            distance = min(module.OSA.distance(text, term[:length], score_cutoff=threshold)
                           for length in range(len(text) - threshold, len(text) + threshold + 1))
            if distance <= threshold:
                expected.append((distance, term))
    assert vocab.fuzzy(text, terms) == [term for _, term in sorted(expected)[:24]]
    assert vocab.fuzzy(text, terms) == [term for _, term in sorted(expected)[:24]]
    assert not vocab.resolutions
