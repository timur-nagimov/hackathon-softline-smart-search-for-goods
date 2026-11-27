"""Unavailable identities through public memory/FTS retrieval; novel data is synthetic."""

import sqlite3
from pathlib import Path

import pytest

from search.build import build_index, load_products
from search.models import Product
from search.normalize import correct_layout, normalize, transliterate
from search.rank import search
from search.suggest import suggest
from search.understand import understand


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("unavailable-fixture")
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(params=[False, True], ids=["memory", "sqlite"])
def entry(request, genuine):
    products, index = genuine
    return products, index if request.param else None


def assert_unavailable(response, identity):
    constraints = response["understanding"]["constraints"]
    assert constraints["unavailable_identity"] == normalize(identity)
    assert response["understanding"]["entities"] == []
    assert response["relevant_count"] == 0
    assert len({card["product_key"] for card in response["results"]}) >= 4
    for card in response["results"]:
        assert not card["relevant"]
        assert card["section"] == "Популярное в категории"
        assert card["explanation"]
        assert "unavailable_identity" not in card["explanation"]
        assert "unavailable_identity" not in card["constraint_status"]
        assert card["score_components"]["identity"] == 0
        assert card["score_components"]["full_text"] == 0


@pytest.mark.parametrize("query", [
    "Microsoft 365 Business Premium",
    "Microsoft Office 2021 для дома и бизнеса",
    "microsfot 365 Business Premium",
    "microsoft office 2021 dlya doma i biznesa",
])
@pytest.mark.parametrize("purchase", ["", " new license for 7 users on 2 years"])
def test_a1_genuine_absent_identity_survives_retrieval(entry, query, purchase):
    products, index = entry
    response = search(query + purchase, products, index)
    if query == "microsfot 365 Business Premium":
        # The raw spelling stays visible; interpreted identity uses the sourced brand.
        assert response["query"] == query + purchase
        assert response["understanding"]["normalized"] == normalize(query + purchase)
        assert_unavailable(response, "Microsoft 365 Business Premium")
        assert response["understanding"]["constraints"] == {
            "unavailable_identity": "microsoft 365 business premium",
            **({"license_type": "new", "users": 7, "duration_months": 24} if purchase else {}),
        }
    else:
        assert_unavailable(response, query)
    if purchase:
        assert response["understanding"]["constraints"].items() >= {
            "license_type": "new", "users": 7, "duration_months": 24,
        }.items()
    if "2021" in query:
        assert response["understanding"]["constraints"]["year"] == 2021
    assert suggest(query, products)["products"] == []


def test_a1_layout_keeps_corrected_unavailable_identity(entry):
    products, index = entry
    identity = "Microsoft 365 Business Premium"
    query = correct_layout(identity, "en_to_ru") + " на 7 пользователей"
    response = search(query, products, index)
    assert_unavailable(response, identity)
    assert response["understanding"]["constraints"]["users"] == 7
    assert "layout" in response["understanding"]["mechanisms"]


@pytest.mark.parametrize(("query", "expected"), [
    ("Microsoft 365 Business Standard", "group:169704"),
    ("Microsoft 365 Personal", "group:283494"),
    ("Microsoft Office 2024 для дома и бизнеса", "group:391338"),
    ("365", "group:165034"),
    ("astra linux special edtion", "group:121231"),
])
def test_a2_valid_controls(entry, query, expected):
    products, index = entry
    response = search(query, products, index)
    assert "unavailable_identity" not in response["understanding"]["constraints"]
    assert response["results"][0]["product_key"] == expected
    assert response["results"][0]["relevant"]
    if "edtion" in query:
        assert response["understanding"]["entities"][0]["mechanism"] == "typo"
        assert "опечат" in response["results"][0]["explanation"]
    if index:
        assert response["results"][0]["score_components"]["full_text"] > 0


@pytest.mark.parametrize("query", ["рецепт торта", "nebulous edtion", "сервер", "антивирус"])
def test_a2_unknown_and_category_are_not_unavailable(genuine, query):
    products, _ = genuine
    assert "unavailable_identity" not in understand(query, products).constraints


@pytest.mark.parametrize("marker", ["edition", "edtion", "editoin", "editiom"])
def test_a3_genuine_missing_edition_marker(entry, marker):
    products, index = entry
    response = search(f"astra linux common {marker} на 5 устройств на 2 года", products, index)
    assert_unavailable(response, "astra linux common edition")
    assert response["understanding"]["constraints"].items() >= {
        "edition": "common edition", "devices": 5, "duration_months": 24, "os": ["Astra Linux"],
    }.items()
    assert suggest(f"astra linux common {marker}", products)["products"] == []


@pytest.fixture(params=["Nebula Workshop", "Cobalt Ledger"])
def neutral(request, tmp_path):
    family = request.param
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "aliases.yaml").write_text(
        "schema_version: 1\nentries:\n  - id: synthetic-nebula\n    type: alias\n"
        f"    source: {family}\n    target: family:{family}\n"
        "    direction: source_to_target\n    source_url: catalog\n"
        "    verified_on: '2026-11-26'\n    verified_by: synthetic-test\n"
        "    evidence_status: proposed\n    scope: Synthetic family only\n"
        "    note: Synthetic regression vocabulary\n"
    )
    products = [Product(f"synthetic:{i}", name) for i, name in enumerate([
        f"{family} Basic Edition", f"{family} 2024 Home",
        f"{family} Team", f"{family} Legacy 2019", "Unrelated Utility",
    ])]
    index = tmp_path / "index"
    index.mkdir()
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description,"
                   "tokenize='unicode61')")
        for product in products:
            # Even a full FTS match in incidental description cannot prove identity.
            db.execute("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", (
                product.product_key, product.name, "", "", "",
                f"{family} Pro Edition {family} 2021 Home",
            ))
        assert db.execute(
            "SELECT count(*) FROM products_fts WHERE products_fts MATCH ?",
            (f'"{family}" "Pro" "Edition"',),
        ).fetchone() == (len(products),)
    return products, index, knowledge


@pytest.mark.parametrize("fts", [False, True], ids=["memory", "sqlite"])
@pytest.mark.parametrize("suffix", ["Pro Edition", "Pro Edtion", "2021 Home", "2021"])
@pytest.mark.parametrize("form", ["literal", "typo", "layout", "translit"])
def test_a1_a3_novel_sourced_family(neutral, fts, suffix, form):
    products, index, knowledge = neutral
    family = products[0].name.removesuffix(" Basic Edition")
    sourced_family = family
    if form == "typo":
        family = family[1] + family[0] + family[2:]
    elif form == "translit":
        family = transliterate(family, "en_to_ru")
    identity = f"{family} {suffix}"
    query = correct_layout(identity, "en_to_ru") if form == "layout" else identity
    response = search(query, products, index if fts else None, knowledge)
    if form == "typo":
        expected_identity = normalize(f"{sourced_family} {suffix.replace('Edtion', 'edition')}")
        assert response["query"] == query
        assert response["understanding"]["normalized"] == normalize(query)
        assert_unavailable(response, expected_identity)
        assert response["understanding"]["constraints"] == {
            "unavailable_identity": expected_identity,
            **({"year": 2021} if suffix.startswith("2021") else {"edition": "pro edition"}),
        }
    else:
        assert_unavailable(response, identity.replace("Edtion", "edition"))


@pytest.mark.parametrize("suffix", ["Basic Edition", "Legacy 2019", "", "2024"])
def test_a2_neutral_available_historical_broad(neutral, suffix):
    products, index, knowledge = neutral
    query = products[0].name.removesuffix(" Basic Edition") + " " + suffix
    result = search(query, products, index, knowledge)
    assert "unavailable_identity" not in result["understanding"]["constraints"]
    assert result["relevant_count"] > 0


@pytest.mark.parametrize("query", [
    "Nebula Workshop edit", "Nebula Workshop editor", "Nebula Workshop common editing",
    "unrelated common edtion", "common edtion", "edition",
])
def test_a3_unrelated_words_are_not_edition_markers(neutral, query):
    products, _, knowledge = neutral
    query = query.replace("Nebula Workshop", products[0].name.removesuffix(" Basic Edition"))
    result = understand(query, products, knowledge)
    assert "edition" not in result.constraints
    assert result.normalized == normalize(query)


def test_a1_unavailable_identity_gates_retrieval_and_sku_selection(genuine, monkeypatch):
    products, index = genuine

    def forbidden(*args, **kwargs):
        pytest.fail("Unavailable identity must be checked before retrieval/SKU selection")

    monkeypatch.setattr("search.rank._fts", forbidden)
    monkeypatch.setattr("search.rank._select_variants", forbidden)
    response = search("Microsoft 365 Business Premium", products, index)
    assert_unavailable(response, "microsoft 365 business premium")


def test_a2_exact_catalog_spelling_wins_over_marker_correction(neutral):
    products, index, knowledge = neutral
    family = products[0].name.removesuffix(" Basic Edition")
    historical = Product("synthetic:historical", f"{family} Common Edtion 2019")
    result = search(historical.name + " new license for 7 users", [*products, historical],
                    index, knowledge)
    assert result["results"][0]["product_key"] == historical.product_key
    assert result["results"][0]["relevant"]
    assert result["understanding"]["constraints"] == {
        "year": 2019, "license_type": "new", "users": 7,
    }
    assert "typo" not in result["understanding"]["mechanisms"]


def test_a2_empty_query_does_not_require_knowledge(tmp_path):
    assert understand("", [], tmp_path / "missing").entities == []


@pytest.mark.parametrize("preposition", ["on", "на"])
@pytest.mark.parametrize("marker", ["edtion", "editoin", "editiom"])
@pytest.mark.parametrize("layout", [False, True])
def test_a2_a3_platform_marker_typo_does_not_make_a_valid_product_unavailable(
    preposition, marker, layout,
):
    products = [Product("synthetic:vm", "MaxPatrol VM 2.0")]
    query = f"max patrol vm {preposition} astra linux common {marker}"
    if layout:
        query = correct_layout(query, "en_to_ru")
    result = search(query, products)
    assert result["understanding"]["constraints"] == {
        "os": ["Astra Linux"], "os_edition": "common edition",
    }
    assert {entity["product_key"] for entity in result["understanding"]["entities"]} == {
        "synthetic:vm",
    }
    assert result["results"][0]["relevant"]
    assert result["results"][0]["product_key"] == "synthetic:vm"


@pytest.mark.parametrize(("span", "numbers", "expected"), [
    ("1.7", "1.7", {"version": "1.7"}),
    ("version 1.7", "1.7", {"version": "1.7"}),
    ("версии 1.7", "1.7", {"version": "1.7"}),
    ("2024", "2024", {"year": 2024}),
    ("version 3", "3", {"version": "3"}),
    ("версии 3", "3", {"version": "3"}),
    ("version 1.7 2024", "1.7 2024", {"version": "1.7", "year": 2024}),
])
@pytest.mark.parametrize("marker", ["edition", "edtion", "editoin", "editiom"])
@pytest.mark.parametrize("layout", [False, True])
def test_a5_numbers_before_genuine_edition_label(entry, span, numbers, expected, marker, layout):
    products, index = entry
    query = f"astra linux {span} common {marker}"
    if layout:
        query = correct_layout(query, "en_to_ru")
    response = search(query, products, index)
    assert_unavailable(response, f"astra linux {numbers} common edition")
    assert response["understanding"]["constraints"] == {
        **expected, "os": ["Astra Linux"], "edition": "common edition",
        "unavailable_identity": f"astra linux {numbers} common edition",
    }
    assert suggest(query, products)["products"] == []


@pytest.mark.parametrize("marker", ["edition", "edtion", "editoin", "editiom"])
@pytest.mark.parametrize("preposition", ["на", "on", "под", "under"])
@pytest.mark.parametrize("layout", [False, True])
def test_a4_genuine_product_preposition_before_platform(entry, marker, preposition, layout):
    products, index = entry
    query = (
        "Microsoft Office 2024 для дома и бизнеса "
        f"{preposition} Astra Linux common {marker}"
    )
    if layout:
        query = correct_layout(query, "en_to_ru")
    response = search(query, products, index)
    assert response["understanding"]["constraints"] == {
        "year": 2024, "os": ["Astra Linux"], "os_edition": "common edition",
    }
    assert {e["product_key"] for e in response["understanding"]["entities"]} == {"group:391338"}
    assert response["results"][0]["product_key"] == "group:391338"
    assert response["results"][0]["relevant"]


@pytest.mark.parametrize("fts", [False, True], ids=["memory", "sqlite"])
@pytest.mark.parametrize(("span", "numbers", "expected"), [
    ("7.2", "7.2", {"version": "7.2"}),
    ("version 7.2", "7.2", {"version": "7.2"}),
    ("версии 9", "9", {"version": "9"}),
    ("2028", "2028", {"year": 2028}),
])
@pytest.mark.parametrize("edition", ["common", "basic"])
@pytest.mark.parametrize("layout", [False, True])
def test_a5_neutral_numbers_before_edition(neutral, fts, span, numbers, expected, edition, layout):
    products, index, knowledge = neutral
    family = products[0].name.removesuffix(" Basic Edition")
    query = f"{family} {span} {edition} edtion"
    if layout:
        query = correct_layout(query, "en_to_ru")
    response = search(query, products, index if fts else None, knowledge)
    constraints = response["understanding"]["constraints"]
    assert constraints.items() >= expected.items()
    assert constraints["edition"] == f"{edition} edition"
    if edition == "common" or "year" in expected:
        assert_unavailable(response, f"{family} {numbers} {edition} edition")
    else:
        assert "unavailable_identity" not in constraints
        assert response["results"][0]["product_key"] == products[0].product_key
        assert response["results"][0]["relevant"]


def add_synthetic_os_source(knowledge):
    path = knowledge / "aliases.yaml"
    path.write_text(path.read_text() + (
        "  - id: synthetic-platform\n    type: alias\n"
        "    source: astra linux\n    target: family:Astra Linux\n"
        "    direction: source_to_target\n    source_url: catalog\n"
        "    verified_on: '2026-11-26'\n    verified_by: synthetic-test\n"
        "    evidence_status: proposed\n    scope: Synthetic context test only\n"
        "    note: Synthetic regression vocabulary\n"
    ))


@pytest.mark.parametrize("fts", [False, True], ids=["memory", "sqlite"])
@pytest.mark.parametrize("label", ["for Home and for Business", "для дома и для бизнеса"])
@pytest.mark.parametrize("preposition", ["на", "on"])
@pytest.mark.parametrize("layout", [False, True])
def test_a4_neutral_multiple_clauses_preserve_product(neutral, fts, label, preposition, layout):
    products, index, knowledge = neutral
    add_synthetic_os_source(knowledge)
    family = products[0].name.removesuffix(" Basic Edition")
    product = products[1]
    product.name = f"{family} 2024 {label}"
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("UPDATE products_fts SET name=? WHERE product_key=?",
                   (product.name, product.product_key))
    query = (f"{product.name} new license for 7 users on 2 years "
             f"{preposition} Astra Linux common edtion")
    if layout:
        query = correct_layout(query, "en_to_ru")
    response = search(query, products, index if fts else None, knowledge)
    assert response["understanding"]["constraints"] == {
        "year": 2024, "license_type": "new", "users": 7, "duration_months": 24,
        "os": ["Astra Linux"], "os_edition": "common edition",
    }
    assert {e["product_key"] for e in response["understanding"]["entities"]} == {
        product.product_key,
    }
    assert response["results"][0]["product_key"] == product.product_key
    assert response["results"][0]["relevant"]


@pytest.mark.parametrize("tail", ["7", "7.2 unrelated", "2028 unknown", "version 9 noisy"])
def test_a5_unrecognized_context_is_not_a_marker_correction(neutral, tail):
    products, _, knowledge = neutral
    family = products[0].name.removesuffix(" Basic Edition")
    result = understand(f"{family} {tail} common edtion", products, knowledge)
    assert "edition" not in result.constraints
    assert "os_edition" not in result.constraints
