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
from search.normalize import compact, normalize, transliterate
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


# T-1683: inputs whose output legitimately changes. The first three groups are
# disjoint from B2B_ADDITIONS and their old output is the frozen snapshot.
# Each group is checked by a predicate in test_a2_..., not merely excused.
# Word-prefix matches: every product now matches the typed prefix at the start of a
# later word of its name («Бэкап» in «Кибер Бэкап»), replacing a typo/layout guess.
INNER_WORD_MATCHES = (
    "(Проф", "(сере", "(серы", "(темн", "(темно", "(темно-", "(темно-с", "-LINK", "-Secure",
    "Acce", "Acro", "Basi", "Conn", "Conne", "Contr", "Corp", "Corp.", "Desk", "Desktop", "Digi",
    "Flas", "GO-Gl", "Home", "INFE", "INFER", "InCo", "Inco", "Mana", "OfficeJ", "Pack", "Pent",
    "Race", "RackS", "Secu", "Secur", "Secure", "Slim", "Softw", "SuperS", "Syst", "Tech",
    "Techn", "WinF", "WinFo", "WinFor", "WinG", "cart", "contr", "cust", "labe", "pack", "redu",
    "Атл", "Атла", "Атлас", "Бю", "Бюр", "Инте", "Интер", "Лин", "Нако", "Напр", "Облачны",
    "Обра", "Операционны", "Опти", "Плас", "Прод", "Продл", "Проф", "Реда", "Сертифиц", "Сред",
    "Стан", "Стар", "Старт", "Техни", "доку", "дост", "инте", "интер", "корпо", "мани", "напр",
    "облачны", "обра", "пила", "плат", "подд", "подп", "прод", "разб", "разбо", "реда", "руко",
    "серверо", "сертифиц", "скла", "сред", "стан", "стри", "техни", "угро", "штри",
)

# Invented layout fixes removed: the old output was only «Исправлена раскладка» for text
# whose letters land on punctuation keys («Бэк» → «,'r»); the new one has none.
INVENTED_LAYOUT_REMOVED = (
    "Ба", "Би", "Бэ", "Бэк", "ИБ", "КБ", "ПВ-Б", "Х", "Хр", "Хра", "ЭЦ", "Эл", "ба", "бе", "без",
    "би", "биб", "х", "хр", "хра", "эл", "ю", "юр",
)

# Transliteration meets a later word of a name («Серви» → Service, «дел» → Dell),
# adding products or categories; the old products stay.
TRANSLIT_INNER_MATCHES = (
    "Серви", "дел", "Касперс", "Касперск",
)


ALLOWED_CHANGES = {
    **dict.fromkeys(INNER_WORD_MATCHES, "inner"),
    **dict.fromkeys(INVENTED_LAYOUT_REMOVED, "layout"),
    **dict.fromkeys(TRANSLIT_INNER_MATCHES, "translit"),
}

# T-1558: exact differential over all 2395 protected inputs against main without
# our six rows. Prefixes add sourced vendor queries; deletion typos gain evidence.
# Only Др / Касперс / Касперск replace transliterated product guesses with aliases.
ANTIVIRUS_ADDITIONS = {
    **dict.fromkeys(("(Д", "(д", "Д", "д"), (
        ("drweb-cyrillic", "translit"), ("drweb-russian-name", "alias"))),
    **dict.fromkeys(("(До", "До", "Док", "Докт", "Докто", "Доктор", "до", "док"), (
        ("drweb-russian-name", "alias"),)),
    **dict.fromkeys(("Дктор", "Докор", "Доктр", "Дотор", "октор"), (
        ("drweb-russian-name", "typo"),)),
    "Др": (("drweb-cyrillic", "translit"),),
    **dict.fromkeys(("Ка", "Кас", "Касп", "Каспе", "Каспер", "Касперс", "Касперск", "ка"), (
        ("kaspersky-russian-name", "translit"), ("kaspersky-genitive", "alias"))),
}
ANTIVIRUS_REPLACEMENTS = {
    "Др": (("group:4062", "5314"), ("group:4069", "5317"),
           ("group:4115", "228712"), ("group:4143", "228760"),
           ("group:193420", "231538"), ("group:196438", "332465"),
           ("group:4092", "356798"), ("group:286521", "356893")),
    **dict.fromkeys(("Касперс", "Касперск"), (
        ("group:3655", "3574"), ("group:3667", "3622"),
        ("group:3707", "3798"), ("group:3723", "3878"),
        ("group:3804", "4072"), ("group:420525", "4327"),
        ("group:3935", "4844"), ("group:3953", "4925"))),
}


def antivirus_expectations(query, queries, products, by_key):
    rows = {row["id"]: row for row in load_knowledge(ROOT / "knowledge")}
    additions = []
    explanations = {"alias": "Алиас", "translit": "Транслитерация", "typo": "Исправлена опечатка"}
    for row_id, mechanism in ANTIVIRUS_ADDITIONS[query]:
        row = rows[row_id]
        additions.append({"query": row["source"], "explanation": explanations[mechanism],
                          "mechanism": mechanism, "sources": [evidence(row)]})
    if query in ANTIVIRUS_REPLACEMENTS:
        queries = []
        products = []
        for key, sku in ANTIVIRUS_REPLACEMENTS[query]:
            product = by_key[key]
            variant = next(v for v in product.variants if v.sku == sku)
            assert additions[0]["sources"][0]["to"] == "vendor:" + product.vendor
            products.append({
                "product_key": key, "name": product.name, "price": variant.price,
                "url": variant.url, "picture": variant.picture or product.picture,
            })
    if query.startswith(("К", "ка")) and query not in ANTIVIRUS_REPLACEMENTS:
        # Existing каспер slang remains first and owns the unchanged product cards.
        return queries + additions, products
    first = additions[0]
    products = [{**p, **{key: first[key] for key in ("explanation", "mechanism", "sources")}}
                for p in products]
    return additions + queries, products


def _later_word_starts(name, prefix):
    words = normalize(name).split()
    return any("".join(words[i:]).startswith(prefix) for i in range(1, len(words)))


def _mechanisms(output):
    return {item["mechanism"] for group in ("queries", "products") for item in output[group]}


def assert_justified_change(query, before, after, catalogue):
    kind = ALLOWED_CHANGES[query]
    if kind == "inner":
        assert after["products"], query
        assert all(_later_word_starts(p["name"], compact(query)) for p in after["products"]), query
        assert _mechanisms(before) <= {"typo", "layout", "translit", "exact"}, query
    elif kind == "layout":
        assert _mechanisms(before) == {"layout"}, query
        assert "layout" not in _mechanisms(after), query
        # The typed letters land on punctuation keys, so no word was meant.
        assert module._layout_word(query, "ru_to_en") is None, query
    else:
        prefix = compact(transliterate(query))
        assert any(_later_word_starts(p.name, prefix) for p in catalogue), query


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
    displaced_b2b = 0
    for query in queries:
        if query not in pre_leaf_outputs:
            if query not in ANTIVIRUS_ADDITIONS:
                continue
        before = pre_leaf_outputs[query]
        protected += 1
        after = suggest(query, catalogue)
        if query in ALLOWED_CHANGES:
            assert query not in INTENDED_ADDITIONS
            assert_justified_change(query, before, after, catalogue)
            if query in B2B_ADDITIONS:
                # Only a typo guess is displaced, by a real word-prefix match.
                assert B2B_ADDITIONS[query][2] == "typo", query
                assert "typo" not in _mechanisms(after), query
                displaced_b2b += 1
            continue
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
        if query in ANTIVIRUS_ADDITIONS:
            expected_queries, expected_products = antivirus_expectations(
                query, expected_queries, expected_products, products_by_key,
            )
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
    assert b2b_inputs + displaced_b2b == len(B2B_ADDITIONS) == 34
    assert displaced_b2b == len(set(B2B_ADDITIONS) & set(ALLOWED_CHANGES))
    assert len(B2B_PRODUCT_ADDITIONS) == 4
    assert sum(map(len, B2B_PROVENANCE_UPDATES.values())) == 12
    assert len(ANTIVIRUS_ADDITIONS) == 26
    assert set(ANTIVIRUS_ADDITIONS) <= set(pre_leaf_outputs)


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
