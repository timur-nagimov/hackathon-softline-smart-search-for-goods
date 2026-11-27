"""Clause polarity controls using explicitly synthetic catalogue/source bytes."""

import json

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.agent.parse import parse_task
from search.api import create_app
from search.build import build_index, load_products
from search.models import Product, Variant
from search.normalize import normalize
from search.rank import search
from search.understand import is_excluded, positive_query, understand


@pytest.fixture(params=[("Meridian Planner", "merdiian"), ("Saffron Archive", "safrron")])
def catalogue(request, tmp_path):
    family, typo = request.param
    aliases = tmp_path / "aliases.yaml"
    aliases.write_text(
        "schema_version: 1\nentries:\n"
        + "".join(
            "  - type: alias\n"
            f"    source: {name}\n    target: family:{name}\n"
            "    direction: source_to_target\n    source_url: catalog\n"
            "    verified_on: '2026-11-26'\n    verified_by: synthetic-test\n"
            "    evidence_status: proposed\n    scope: Synthetic fixture only\n"
            "    note: Explicit source name; no typo aliases\n"
            for name in (family, "Harbor Utility")
        ), encoding="utf-8",
    )
    names = [family + " Basic Edition", family + " 2024 Team", "Harbor Utility",
             "Harbor Utility Basic Edition", "Harbor Utility Enterprise Edition 2026"]
    products = [
        Product(
            f"synthetic:{number}", name, vendor=name.split()[0],
            variants=[Variant(
                f"sku:{number}", name + " version 5.1", f"https://example.test/{number}",
                params=[{"name": "Версия", "value": "5.1", "unit": None}],
                raw_fields={"name": name + " version 5.1"},
            )], raw_fields={"name": name},
        ) for number, name in enumerate(names)
    ]
    before = json.dumps([p.to_dict() for p in products], ensure_ascii=False, sort_keys=True)
    source = aliases.read_bytes()
    yield products, tmp_path, family, typo + " " + family.split()[1]
    assert json.dumps([p.to_dict() for p in products], ensure_ascii=False, sort_keys=True) == before
    assert aliases.read_bytes() == source


@pytest.mark.parametrize("marker", ["without", "not", "без", "не"])
def test_a1_unresolved_negative_does_not_supply_an_edition(catalogue, marker):
    products, knowledge, _, typo = catalogue
    query = f"Harbor Utility {marker} {typo} Basic Edition"
    result = understand(query, products, knowledge)
    assert result.intent == "product"
    assert result.entities[0]["product_key"] == "synthetic:2"
    assert result.constraints == {}
    assert "typo" not in result.mechanisms
    assert result.normalized == normalize(query)
    # The existing retrieval helper remains limited to source-resolved selectors.
    assert positive_query(query, []) == query


@pytest.mark.parametrize("marker", ["without", "без"])
@pytest.mark.parametrize("first", [False, True])
def test_a1_explicit_positive_basic_still_applies(catalogue, marker, first):
    products, knowledge, _, typo = catalogue
    positive = "Harbor Utility Basic Edition"
    negative = f"{marker} {typo} Enterprise Edition"
    query = f"{negative}; {positive}" if first else f"{positive} {negative}"
    result = understand(query, products, knowledge)
    assert result.entities[0]["product_key"] == "synthetic:3"
    assert result.constraints == {"edition": "basic edition"}


@pytest.mark.parametrize("order", ["{positive} {negative}", "{negative}, {positive}",
                                   "{negative}; {positive}", "{negative}\n{positive}",
                                   "{negative} but {positive}", "{negative} а {positive}",
                                   "{negative} но {positive}"])
@pytest.mark.parametrize("kind", ["typo", "unknown", "known"])
def test_a2_qualifiers_stay_in_their_own_clause(catalogue, order, kind):
    products, knowledge, family, typo = catalogue
    name = {"typo": typo, "unknown": "Unlisted Orbit", "known": family}[kind]
    positive = "Harbor Utility Enterprise Edition version 5.1 2026"
    negative = f"без {name} Basic Edition version 9.8 2099"
    query = order.format(positive=positive, negative=negative)
    result = understand(query, products, knowledge)
    assert result.intent == "product"
    assert result.entities[0]["product_key"] == "synthetic:4"
    assert result.normalized == normalize(query)
    assert result.constraints.items() >= {
        "edition": "enterprise edition", "version": "5.1", "year": 2026,
    }.items()
    assert "unavailable_identity" not in result.constraints
    if kind == "known":
        exclusions = result.constraints["excluded_entities"]
        assert exclusions == [{"kind": "product", "target": "synthetic:0",
                               "matched": f"без {family} Basic Edition"}]
        assert is_excluded(products[0], exclusions)
        assert not any(is_excluded(p, exclusions) for p in products[1:])
    else:
        assert "excluded_entities" not in result.constraints
        assert "typo" not in result.mechanisms


@pytest.mark.parametrize("marker", ["not only", "не только"])
def test_a2_nonexclusive_names_remain_positive(catalogue, marker):
    products, knowledge, family, _ = catalogue
    query = f"{marker} {family} Basic Edition"
    result = understand(query, products, knowledge)
    assert result.entities[0]["product_key"] == "synthetic:0"
    assert result.constraints == {"edition": "basic edition"}


def test_a2_multiple_scopes_preserve_raw_positive_purchase_syntax(catalogue):
    products, knowledge, family, typo = catalogue
    query = (f"without {typo} Basic Edition 2099; "
             "Harbor Utility version 5.1 на 2,5 года для 7 пользователей "
             f"без {family} 2024 Team")
    result = understand(query, products, knowledge)
    assert result.entities[0]["product_key"] == "synthetic:2"
    assert result.constraints.items() >= {
        "version": "5.1", "duration_months": 30, "users": 7,
    }.items()
    assert "edition" not in result.constraints
    assert "year" not in result.constraints
    assert result.constraints["excluded_entities"] == [{
        "kind": "product", "target": "synthetic:1", "matched": f"без {family} 2024 Team",
    }]


def test_a2_known_name_punctuation_precedes_clause_boundaries(catalogue):
    products, knowledge, _, _ = catalogue
    punctuated = Product("synthetic:punctuation", "Beacon, Basic Edition", vendor="Beacon")
    result = understand("без Beacon, Basic Edition; Harbor Utility", [*products, punctuated],
                        knowledge)
    assert result.entities[0]["product_key"] == "synthetic:2"
    assert result.constraints == {"excluded_entities": [{
        "kind": "product", "target": punctuated.product_key,
        "matched": "без Beacon, Basic Edition;",
    }]}


@pytest.fixture(scope="module")
def review_catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("negative-purchase-fts") / "index"
    build_index(project_path("tests/fixtures/feed_sample.xml"), index)
    return load_products(index), index


@pytest.fixture(params=["parser", "memory", "fts", "http", "disk-http"])
def review_entry(request, review_catalogue):
    products, index = review_catalogue
    if request.param == "parser":
        yield lambda query: {"understanding": understand(query, products).to_dict()}
    elif request.param in {"memory", "fts"}:
        yield lambda query: search(query, products, index if request.param == "fts" else None)
    else:
        with TestClient(create_app(**(
            {"index_dir": index} if request.param == "disk-http" else {"products": products}
        ))) as client:
            def get(query):
                response = client.get("/search", params={"q": query})
                assert response.status_code == 200
                return response.json()
            yield get


@pytest.mark.parametrize(("query", "expected", "excluded"), [
    ("антивирус без Kaspersky для 10 компьютеров на Astra Linux на 1 год",
     {"devices": 10, "os": ["Astra Linux"], "duration_months": 12}, True),
    ("антивирус не Kaspersky на 10 пользователей", {"users": 10}, True),
    ("Microsoft Office Word 2019 кроме Microsoft Office Excel 2021 на 2 года",
     {"year": 2019, "duration_months": 24}, True),
    ("Kaspersky Endpoint Security без продления на 50 пользователей", {"users": 50}, False),
    ("антивирус для 10 ПК на Astra кроме Kaspersky на 2 года",
     {"devices": 10, "os": ["Astra Linux"], "duration_months": 24}, True),
    ("Kaspersky Endpoint Security, кроме того нужен Microsoft Office Word 2019 на 2 года",
     {"year": 2019, "duration_months": 24}, False),
    ("Kaspersky Endpoint Security, кроме этого нужен Microsoft Office Word 2019 на 2 года",
     {"year": 2019, "duration_months": 24}, False),
])
def test_review_purchase_after_negation_survives_public_entries(
    review_entry, query, expected, excluded,
):
    response = review_entry(query)
    parsed = response["understanding"]
    assert parsed["normalized"] == normalize(query)
    constraints = parsed["constraints"]
    assert {key: constraints.get(key) for key in expected} == expected
    assert bool(constraints.get("excluded_entities")) is excluded
    assert "license_type" not in constraints
    if excluded:
        assert {e["target"] for e in constraints["excluded_entities"]} == (
            {"group:162090"} if query.startswith("Microsoft Office Word")
            else {"Лаборатория Касперского"}
        )
    if query.startswith("Microsoft Office Word"):
        assert "unavailable_identity" not in constraints
        assert {e.get("product_key") for e in parsed["entities"]} == {"group:162037"}
        if "results" in response:
            assert response["results"][0]["product_key"] == "group:162037"
            assert response["results"][0]["constraint_status"]["year"] == "match"
    if "results" in response and "не Kaspersky на 10" in query:
        assert all(card["constraint_status"]["users"] == "match"
                   for card in response["results"][:3])
        assert {card["product_key"] for card in response["results"][:3]} == {
            "group:4069", "group:4092", "group:4115",
        }


def test_review_offline_agent_retains_constraints_after_negative_vendor(review_catalogue):
    products, _ = review_catalogue
    record, meta = parse_task(
        "антивирус без Kaspersky для 10 компьютеров на Astra Linux на 1 год", products,
        provider=None,
    )
    assert meta["llm"] is None and record.source == "rules_fallback"
    assert record.intent == "task"
    assert record.constraints.devices == 10
    assert record.constraints.duration_months == 12
    assert record.constraints.os == "Astra Linux"
    assert record.vendors_exclude == ["Лаборатория Касперского"]


@pytest.mark.parametrize("marker", ["без", "не", "кроме", "without", "not"])
@pytest.mark.parametrize("kind", ["known", "typo", "unknown"])
def test_review_purchase_boundary_does_not_promote_negative_identity_qualifiers(
    catalogue, marker, kind,
):
    products, knowledge, family, typo = catalogue
    negative = {"known": family, "typo": typo, "unknown": "Unlisted Orbit"}[kind]
    query = (f"Harbor Utility {marker} {negative} Basic Edition version 9.8 2099 "
             "for 7 users on 3 devices on Windows new license on 2,5 years")
    parsed = understand(query, products, knowledge)
    constraints = dict(parsed.constraints)
    exclusions = constraints.pop("excluded_entities", [])
    assert constraints == {
        "users": 7, "devices": 3, "os": ["Windows"],
        "license_type": "new", "duration_months": 30,
    }
    assert {e.get("product_key") for e in parsed.entities} == {"synthetic:2"}
    assert bool(exclusions) is (kind == "known")


@pytest.mark.parametrize(("tail", "expected"), [
    ("on Windows 11 Pro for 4 devices", {"os": ["Windows"], "devices": 4}),
    ("renewal for 4 devices", {"license_type": "renewal", "devices": 4}),
    ("new license for 4 users", {"license_type": "new", "users": 4}),
    ("on 0,5 years", {"duration_months": 6}),
    ("для 17 компьютеров", {"devices": 17}),
    ("13 users", {"users": 13}),
    ("на -2 года", {}),
    ("on 2/5 years", {}),
    ("on 2e3 years", {}),
])
def test_review_each_purchase_clause_can_end_unknown_negative_identity(catalogue, tail, expected):
    products, knowledge, _, _ = catalogue
    query = f"Harbor Utility without Unlisted Orbit Basic Edition version 9.8 2099 {tail}"
    parsed = understand(query, products, knowledge)
    assert parsed.normalized == normalize(query)
    assert parsed.constraints == expected
    assert {e.get("product_key") for e in parsed.entities} == {"synthetic:2"}


@pytest.mark.parametrize("name", [
    "Beacon for 7 users", "Beacon on Windows", "Beacon new license", "Beacon на 2 года",
])
def test_review_complete_sourced_negative_name_precedes_purchase_boundary(catalogue, name):
    products, knowledge, _, _ = catalogue
    literal = Product("synthetic:literal-purchase", name)
    parsed = understand(f"Harbor Utility без {name} для 13 пользователей",
                        [*products, literal], knowledge)
    assert {e.get("product_key") for e in parsed.entities} == {"synthetic:2"}
    assert parsed.constraints == {"users": 13, "excluded_entities": [{
        "kind": "product", "target": literal.product_key, "matched": "без " + name,
    }]}
