"""Category precedence and compatibility with pre-leaf autocomplete."""

import subprocess
from pathlib import Path
from types import ModuleType

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.suggest import suggest

ROOT = Path(__file__).resolve().parents[1]
PRE_LEAVES = "5a4b03d552fb5b565181c7ac2188e6b1c0241e2a"


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def client(catalogue, tmp_path_factory):
    with TestClient(create_app(
        products=catalogue, baseline_dir=tmp_path_factory.mktemp("ranking-baseline")
    )) as client:
        yield client


@pytest.mark.parametrize("query", ["Сетевые", "Сеть"])
def test_a1_nas_products_survive_category_completion(client, catalogue, query):
    result = client.get("/suggest", params={"q": query}).json()
    nas = {p.product_key for p in catalogue if "98190" in p.category_ids}
    assert any(p["product_key"] in nas for p in result["products"])
    assert any(c["name"] == "Сетевые хранилища (NAS)" for c in result["categories"])
    assert all(c["count"] > 0 for c in result["categories"])


def test_a1_antivirus_typo_completion_survives(client):
    result = client.get("/suggest", params={"q": "антивирс"}).json()
    assert "антивирус" in [q["query"] for q in result["queries"]]


@pytest.mark.parametrize("query", ["Рабоч", "серв"])
def test_a1_servers_own_category_precedes_incidental_leaves(client, query):
    categories = client.get("/suggest", params={"q": query}).json()["categories"]
    assert categories[0]["name"] == "Rack-серверы"
    assert all(c["count"] > 0 for c in categories)


@pytest.mark.parametrize(
    ("query", "category_id", "name"),
    [("Принтеры и МФ", "93995", "Принтеры и МФУ"),
     ("Граф", "241", "Графические редакторы")],
)
def test_a1_literal_category_beats_typo_product_scope(client, query, category_id, name):
    response = client.get("/suggest", params={"q": query})
    assert response.status_code == 200
    category = response.json()["categories"][0]
    assert category["category_id"] == category_id
    assert category["name"] == name


def fixture_inputs(products):
    """Lead #6128: all word prefixes (1–8 chars), first-word single deletions."""
    labels = {
        label for p in products
        for label in (p.name, p.vendor, *p.category_path[-1:]) if label
    }
    queries = {
        word[:length] for label in labels for word in label.split()
        for length in range(1, min(8, len(word)) + 1)
    }
    queries.update(
        word[:i] + word[i + 1:] for label in labels
        if len(word := label.split()[0]) > 1 for i in range(len(word))
    )
    return sorted(queries)


def test_a2_fixture_query_and_product_groups_match_pre_leaf_main(catalogue):
    # Pinned original code, independent of the implementation under test. Keep
    # this reference frozen: categories may change; complete other payloads may not.
    source = subprocess.run(
        ["git", "show", f"{PRE_LEAVES}:src/search/suggest.py"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    reference = ModuleType("pre_leaf_suggest")
    exec(compile(source, f"{PRE_LEAVES}/suggest.py", "exec"), reference.__dict__)
    queries = fixture_inputs(catalogue)
    assert len(queries) == 5464
    protected = 0
    for query in queries:
        before = reference.suggest(query, catalogue)
        if not (before["queries"] or before["products"]):
            continue
        protected += 1
        after = suggest(query, catalogue)
        for group in ("queries", "products"):
            assert after[group] == before[group], (query, group, before[group], after[group])
    assert protected > 1552


def test_priced_categories_and_exact_scope_order_with_own_inputs(tmp_path):
    def product(key, leaf, price):
        return Product(
            key, "Unrelated " + key, category_ids=[key], category_path=[leaf],
            variants=[Variant(key, key, "https://example.test/" + key, price=price)],
        )

    products = [
        product("unknown", "Widgets Alpha", None),
        product("priced", "Widgets Beta", 10),
        product("other", "Widgets Gamma", 20),
    ]
    assert [c["category_id"] for c in suggest("Wid", products, tmp_path)["categories"]] == [
        "priced", "other",
    ]
    assert suggest("Widgets A", products, tmp_path)["categories"] == [
        {"category_id": "unknown", "name": "Widgets Alpha", "count": 0}
    ]
