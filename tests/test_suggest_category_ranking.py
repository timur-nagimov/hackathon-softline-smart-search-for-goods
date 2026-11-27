"""Category precedence and compatibility with pre-leaf autocomplete."""

import gzip
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import search.suggest as module
from search.api import create_app
from search.feed import parse_feed
from search.knowledge import evidence, load_knowledge
from search.models import Product, Variant
from search.price_labels import decimal_price_text
from search.suggest import suggest

ROOT = Path(__file__).resolve().parents[1]
PRE_LEAVES = "5a4b03d552fb5b565181c7ac2188e6b1c0241e2a"
# T-1436's sourced intents add only these exact records for these exact inputs
# (lead 6303/6306, complete differential and records from T-1436 in 6308/6310).
INTENDED_ADDITIONS = {
    "«Ма": {"queries": ("маршрутизатор", "маршрутизаторов"),
            "products": ("url:https://store.softline.ru/tp-link/tl-mr3020-84937/",)},
    "Ма": {"queries": ("маршрутизатор", "маршрутизаторов"),
           "products": ("url:https://store.softline.ru/tp-link/tl-mr3020-84937/",)},
    "ма": {"queries": ("маршрутизатор", "маршрутизаторов"),
           "products": ("url:https://store.softline.ru/tp-link/tl-mr3020-84937/",)},
}


# T-1581: complete differential on all 2395 protected inputs. Only these exact
# sourced query insertions and four product insertions are permitted. The 8-card
# cap displaces the last query only for (П / П / п; every other old field stays exact.
B2B_ADDITIONS = {'(П': ('b2b-vulnerability-search', 7, 'alias'),
 'V': ('b2b-vulnerability-scanner-en', 3, 'alias'),
 '«СК': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 '«СКА': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 '«СКАН': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 '«СКАНЕ': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 '«СКАНЕР': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 '«СКАНЕР-': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 'Ан': ('b2b-antispam', 2, 'alias'),
 'П': ('b2b-vulnerability-search', 7, 'alias'),
 'ПО': ('b2b-vulnerability-search', 2, 'alias'),
 'По': ('b2b-vulnerability-search', 2, 'alias'),
 'РЕ': ('b2b-backup', 1, 'alias'),
 'Ре': ('b2b-backup', 1, 'alias'),
 'Санер': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'Ск': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 'Ска': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 'Скаер': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'Скан': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 'Скане': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 'Сканер': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 'Сканеры': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'Сканеы': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'Сканр': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'Скнер': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'Стан': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'Экан': ('b2b-vulnerability-scanner-ru', 4, 'typo'),
 'канер': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'п': ('b2b-vulnerability-search', 7, 'alias'),
 'по': ('b2b-vulnerability-search', 2, 'alias'),
 'ре': ('b2b-backup', 1, 'alias'),
 'ск': ('b2b-vulnerability-scanner-ru', 2, 'alias'),
 'скла': ('b2b-vulnerability-scanner-ru', 2, 'typo'),
 'стан': ('b2b-vulnerability-scanner-ru', 2, 'typo')}

B2B_PRODUCT_ADDITIONS = {
    "V": (3, "group:46421", "519523"),
    "РЕ": (1, "group:158326", "246022"),
    "Ре": (1, "group:158326", "246022"),
    "ре": (1, "group:158326", "246022"),
}

# The broader backup alias is visited before the old vendor-scoped alias.
# These twelve cards change only their evidence; identity, SKU and price stay exact.
B2B_PROVENANCE_UPDATES = {
    "РЕ": ("group:173614", "group:173615", "group:442025", "group:444870"),
    "Ре": ("group:173614", "group:173615", "group:442025", "group:444870"),
    "ре": ("group:173614", "group:173615", "group:442025", "group:444870"),
}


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


def test_literal_categories_precede_expanded_scope_leaves(client):
    categories = client.get("/suggest", params={"q": "антив"}).json()["categories"]
    names = [category["name"] for category in categories]
    assert names.index("Антивирусы для дома") < names.index("Межсетевые экраны")
    assert names.index("Антивирусы для организаций") < names.index("Межсетевые экраны")


@pytest.mark.parametrize("query", ["Рабоч", "Принтеры и МФ"])
def test_prefix_matches_do_not_run_leaf_typo_matching(catalogue, monkeypatch, query):
    vocab = module._vocabulary(catalogue, "knowledge")
    fuzzy = vocab.fuzzy

    def checked_fuzzy(text, terms=None):
        assert terms is not vocab.leaf_terms
        return fuzzy(text, terms)

    monkeypatch.setattr(vocab, "fuzzy", checked_fuzzy)
    assert suggest(query, catalogue)["categories"]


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


@pytest.fixture(scope="module")
def pre_leaf_outputs():
    # Generated once with git show <PRE_LEAVES>:src/search/suggest.py, loaded
    # into a separate module, then suggest(q, catalogue) for fixture_inputs.
    # Keep only queries/products for inputs with either group populated. JSON
    # uses ensure_ascii=False, sort_keys=True; gzip.compress uses mtime=0.
    with gzip.open(ROOT / "tests/fixtures/suggest_pre_leaf.json.gz", "rt") as stream:
        snapshot = json.load(stream)
    assert snapshot["commit"] == PRE_LEAVES
    return snapshot["outputs"]


def test_a2_fixture_query_and_product_groups_match_pre_leaf_main(catalogue, pre_leaf_outputs):
    # Frozen baseline only: the current implementation and parser run for real.
    def without_labels(cards):
        return [{key: value for key, value in card.items() if key != "price_label"}
                for card in cards]

    products_by_key = {product.product_key: product for product in catalogue}
    router_aliases = {
        row["source"]: row for row in load_knowledge(ROOT / "knowledge")
        if row["type"] == "alias" and row["target"] == "category:routers"
    }
    b2b_aliases = {row["id"]: row for row in load_knowledge(ROOT / "knowledge")
                   if row["id"] in {value[0] for value in B2B_ADDITIONS.values()}}
    queries = fixture_inputs(catalogue)
    assert len(queries) == 5464
    assert len(pre_leaf_outputs) == 2395
    assert set(pre_leaf_outputs) <= set(queries)
    protected = 0
    b2b_inputs = 0
    for query in queries:
        if query not in pre_leaf_outputs:
            continue
        before = pre_leaf_outputs[query]
        protected += 1
        after = suggest(query, catalogue)
        expected_queries = list(before["queries"])
        expected_products = without_labels(before["products"])
        allowed = INTENDED_ADDITIONS.get(query)
        if allowed and any(item["query"] in allowed["queries"] for item in after["queries"]):
            # Permit all exact append-only records together, before or after
            # T-1436 lands. Partial additions, replacements and reordering fail.
            expected_queries.extend({
                "query": term, "explanation": "Алиас", "mechanism": "alias",
                "sources": [evidence(router_aliases[term])],
            } for term in allowed["queries"])
            for key in allowed["products"]:
                product = products_by_key[key]
                variant = next(v for v in product.variants if v.sku == "84937")
                expected_products.append({
                    "product_key": key, "name": product.name, "price": variant.price,
                    "url": variant.url, "picture": variant.picture or product.picture,
                    "explanation": "Алиас", "mechanism": "alias",
                    "sources": [evidence(router_aliases["маршрутизатор"])],
                })
        if query in B2B_ADDITIONS:
            row_id, position, mechanism = B2B_ADDITIONS[query]
            row = b2b_aliases[row_id]
            explanation = "Алиас" if mechanism == "alias" else "Исправлена опечатка"
            expected_queries.insert(position, {
                "query": row["source"], "explanation": explanation, "mechanism": mechanism,
                "sources": [evidence(row)],
            })
            expected_queries = expected_queries[:8]
            if query in B2B_PRODUCT_ADDITIONS:
                position, key, sku = B2B_PRODUCT_ADDITIONS[query]
                product = products_by_key[key]
                variant = next(v for v in product.variants if v.sku == sku)
                assert key in row.get("product_keys", []) or (
                    row.get("category_id") in product.category_ids
                )
                expected_products.insert(position, {
                    "product_key": key, "name": product.name, "price": variant.price,
                    "url": variant.url, "picture": variant.picture or product.picture,
                    "explanation": explanation, "mechanism": mechanism,
                    "sources": [evidence(row)],
                })
            for key in B2B_PROVENANCE_UPDATES.get(query, ()):
                card = next(c for c in expected_products if c["product_key"] == key)
                assert row_id == "b2b-backup"
                assert card["sources"][0]["to"] == "category:cyber-backup"
                card["sources"] = [evidence(row)]
            b2b_inputs += 1
        assert after["queries"] == expected_queries, (query, "queries", before, after)
        # The snapshot predates exact price labels. Preserve every other field,
        # including the numeric price and selected SKU URL, without rewriting it.
        assert without_labels(after["products"]) == expected_products, (
            query, "products", before["products"], after["products"]
        )
        for card in after["products"]:
            if card["price"] is None:
                expected_label = "Цена по запросу"
            else:
                product = products_by_key[card["product_key"]]
                currencies = {
                    variant.currency for variant in product.variants
                    if variant.url == card["url"] and variant.price == card["price"]
                }
                assert len(currencies) == 1, (query, card, currencies)
                currency = currencies.pop()
                suffix = "₽" if currency in {"RUR", "RUB"} else currency
                expected_label = f"{decimal_price_text(card['price'])} {suffix}"
            assert card["price_label"] == expected_label, (query, card, expected_label)
    assert protected == 2395
    assert b2b_inputs == len(B2B_ADDITIONS) == 34
    assert len(B2B_PRODUCT_ADDITIONS) == 4
    assert sum(map(len, B2B_PROVENANCE_UPDATES.values())) == 12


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
    assert suggest("Wid", products, tmp_path, limit=1)["categories"] == [
        {"category_id": "priced", "name": "Widgets Beta", "count": 1}
    ]
    assert {p["product_key"] for p in suggest("Wid", products, tmp_path)["products"]} == {
        "unknown", "priced", "other",
    }
    assert suggest("Widgets A", products, tmp_path)["categories"] == [
        {"category_id": "unknown", "name": "Widgets Alpha", "count": 0}
    ]
