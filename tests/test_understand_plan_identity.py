"""Plan/edition identity checks on genuine feed rows; synthetic controls are labelled."""

import os
from copy import deepcopy
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed
from search.models import Product
from search.normalize import correct_layout, normalize
from search.rank import search
from search.suggest import suggest
from search.understand import understand


@pytest.fixture(scope="module")
def catalog():
    if path := os.environ.get("SEARCH_PLAN_PRODUCTS"):
        return load_products(path)
    return parse_feed(Path(__file__).parent / "fixtures" / "feed_sample.xml")


def keys(result):
    return {entity["product_key"] for entity in result.entities if "product_key" in entity}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Microsoft 365 Business Standard", "group:169704"),
        ("Microsoft 365 бизнес стандарт", "group:169704"),
        ("Microsoft 365 Personal", "group:283494"),
        ("Microsoft 365 Personal (Персональный)", "group:283494"),
        ("Microsoft 365 Family", "group:165034"),
        ("Microsoft 365 Business Basic", "group:65743"),
        ("Облачная платформа Microsoft 365 Business Basic", "group:65743"),
        ("Microsoft 365 F3", "group:255172"),
    ],
)
@pytest.mark.parametrize("qualifier", ["", " на 9 пользователей на 2 года продление"])
def test_a1_specific_plan_and_purchase_constraints(catalog, query, expected, qualifier):
    result = understand(query + qualifier, catalog)
    assert keys(result) == {expected}
    assert result.intent == "product"
    if qualifier:
        assert result.constraints == {"users": 9, "duration_months": 24, "license_type": "renewal"}


@pytest.mark.parametrize(
    "query",
    ["Microsoft 365 Business Premium", "Microsoft 365 F5", "Microsoft 365 Personal Plus"],
)
def test_a1_missing_plan_is_not_another_plan(catalog, query):
    result = understand(query + " для 7 устройств на Linux", catalog)
    assert result.entities == []
    assert result.constraints == {
        "devices": 7, "os": ["Linux"], "unavailable_identity": normalize(query),
    }
    assert "typo" not in result.mechanisms


@pytest.mark.parametrize(
    ("query", "year", "expected"),
    [
        ("Microsoft Office 2021 для дома и бизнеса", 2021, set()),
        ("Microsoft Office 2024 для дома и бизнеса", 2024, {"group:391338"}),
        ("Microsoft Office для дома и бизнеса 2024", 2024, {"group:391338"}),
        ("Microsoft Office 2021 для дома и учебы", 2021, set()),
        ("Microsoft Office 2024 для дома и учебы", 2024, {"group:391335"}),
        ("Microsoft Office Standard 2021", 2021, {"group:284105"}),
        ("Microsoft Office Standard 2024", 2024, set()),
    ],
)
def test_a2_suite_edition_and_year_remain_one_identity(catalog, query, year, expected):
    result = understand(query + " для 3 устройств новая лицензия", catalog)
    assert keys(result) == expected
    constraints = {"year": year, "devices": 3, "license_type": "new"}
    if not expected:
        constraints["unavailable_identity"] = normalize(query)
    assert result.constraints == constraints
    if not expected:
        assert result.entities == []
        assert "typo" not in result.mechanisms


def test_a2_generic_controls(catalog):
    assert keys(understand("365", catalog)) == {"group:165034"}
    assert "group:165034" in keys(understand("Microsoft 365", catalog))
    assert len(keys(understand("Microsoft 365", catalog))) >= 6
    assert "group:391338" in keys(understand("Microsoft Office", catalog))
    assert keys(understand("Microsoft Office для дома и бизнеса", catalog)) == {"group:391338"}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("microsoft 365 personal", {"group:283494"}),
        ("microsoft 365 business premium", set()),
        ("microsoft office 2021 для дома и бизнеса", set()),
    ],
)
def test_corrected_layout_preserves_qualified_identity(catalog, query, expected):
    result = understand(correct_layout(query, "en_to_ru"), catalog)
    assert keys(result) == expected
    assert "layout" in result.mechanisms


def test_a1_public_search_keeps_plan_identity(catalog):
    response = search("Microsoft 365 Business Standard на 9 пользователей", catalog)
    assert response["results"][0]["product_key"] == "group:169704"
    assert response["understanding"]["constraints"]["users"] == 9
    assert {e["product_key"] for e in response["understanding"]["entities"]} == {"group:169704"}


def test_a2_public_search_does_not_claim_an_unavailable_suite(catalog):
    response = search("Microsoft Office 2021 для дома и бизнеса", catalog)
    assert response["understanding"]["entities"] == []
    assert response["understanding"]["constraints"]["year"] == 2021
    assert len(response["results"]) >= 4
    assert all(card["section"] != "Точное совпадение" for card in response["results"])


def test_synthetic_edition_availability_and_exact_priority(catalog):
    # Explicitly synthetic availability; no claim that these plans exist in the feed.
    premium = Product("synthetic:premium", "Microsoft 365 Business Premium")
    suite = Product("synthetic:suite", "Microsoft Office 2021 для дома и бизнеса")
    products = [*catalog, premium, suite]
    assert keys(understand(premium.name, products)) == {premium.product_key}
    assert keys(understand(suite.name, products)) == {suite.product_key}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("microsfot 365 Personal", {"group:283494"}),
        ("microsfot 365 Business Premium", set()),
        ("microsfot Office 2021 для дома и бизнеса", set()),
        ("офис 365 Personal", {"group:283494"}),
        ("office 365 F5", set()),
        ("Microsoft 365 Персональный", {"group:283494"}),
        ("microsoft office 2024 dlya doma i biznesa", {"group:391338"}),
        ("microsoft office 2021 dlya doma i biznesa", set()),
        ("microsoft 365 family (dlya semi)", {"group:165034"}),
        ("ьшскщыщае 365 афьшдн (lkz ctvmb)", {"group:165034"}),
        ("ьшскщыщае щаашсу 2024 lkz ljvf b ,bpytcf", {"group:391338"}),
        ("ьшскщыщае щаашсу 2021 lkz ljvf b ,bpytcf", set()),
        ("«r7-ofis» dlya yuridicheskikh lits", {"group:222227"}),
        ("Microsoft 365 Personal B", set()),
    ],
)
def test_qualified_identity_after_family_correction(catalog, query, expected):
    assert keys(understand(query, catalog)) == expected


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Microsoft 365 Personal", {"group:283494"}),
        ("Microsoft 365 Business Premium", set()),
        ("Microsoft Office 2021 для дома и бизнеса", set()),
        ("Microsoft Office 2024 для дома и бизнеса", {"group:391338"}),
    ],
)
def test_public_suggestion_identity_controls(catalog, query, expected):
    assert {card["product_key"] for card in suggest(query, catalog)["products"]} == expected


def test_qualifier_rule_uses_supplied_family_vocabulary(tmp_path):
    # Entirely synthetic vocabulary demonstrates that the rule has no Microsoft
    # product keys or plan names baked into it. This is not verified knowledge.
    (tmp_path / "aliases.yaml").write_text(
        "schema_version: 1\nentries:\n"
        "  - id: synthetic-suite\n    type: alias\n    source: Example Suite\n"
        "    target: family:Example Suite\n    direction: source_to_target\n"
        "    source_url: catalog\n    verified_on: '2026-11-26'\n"
        "    verified_by: synthetic-test\n    evidence_status: proposed\n"
        "    scope: Synthetic family only\n    note: Synthetic regression vocabulary\n"
        "  - id: synthetic-abbreviation\n    type: alias\n    source: Example Suite AB\n"
        "    target: group:synthetic-ab\n    direction: source_to_target\n"
        "    source_url: catalog\n    verified_on: '2026-11-26'\n"
        "    verified_by: synthetic-test\n    evidence_status: proposed\n"
        "    scope: Synthetic abbreviation only\n    note: Synthetic regression vocabulary\n"
    )
    products = [
        Product("synthetic:basic", "Облачная платформа Example Suite Basic"),
        Product("synthetic:team", "Example Suite Team (для команды)"),
        Product("synthetic:home", "Example Suite 2024 для дома и бизнеса"),
        Product("synthetic:apps", "Example Suite Apps for business"),
        Product("group:synthetic-ab", "Example Suite Advanced Bundle 2024"),
    ]
    for query, expected in [
        ("Example Suite Basic", {"synthetic:basic"}),
        ("Example Suite Team", {"synthetic:team"}),
        ("Example Suite Enterprise", set()),
        ("Example Suite 2021 для школы", set()),
        ("Example Suite 2021 для дома и бизнеса", set()),
        ("Example Suite 2024 для дома и бизнеса", {"synthetic:home"}),
        ("Example Suite Apps for business", {"synthetic:apps"}),
        ("Example Suite Apps for enterprise", set()),
        ("Example Suite AB", {"group:synthetic-ab"}),
        ("Example Suite AB new license for 6 users", {"group:synthetic-ab"}),
        ("Example Suite AB новая лицензия для 6 пользователей", {"group:synthetic-ab"}),
        ("Example Suite AB Extra", set()),
        ("Example Suite AB 2021 new license", set()),
    ]:
        assert keys(understand(query, products, tmp_path)) == expected
    # No available home edition is needed to preserve an unavailable home request.
    assert understand(
        "Example Suite 2021 для дома и бизнеса", products[:2], tmp_path
    ).entities == []


def test_qualified_public_responses_do_not_mutate_catalog(catalog):
    personal = next(product for product in catalog if product.product_key == "group:283494")
    before = deepcopy(personal)
    first = search("Microsoft 365 Personal", catalog)
    first["understanding"]["entities"][0]["name"] = "changed"
    first["results"][0]["variants"][0]["params"].clear()
    second = search("Microsoft 365 Personal", catalog)
    assert second["understanding"]["entities"][0]["name"] != "changed"
    assert second["results"][0]["variants"][0]["params"]
    assert personal == before


@pytest.mark.parametrize(
    "qualifier",
    ["", " на 5 пользователей", " for 5 users on 2 years renewal license"],
)
@pytest.mark.parametrize("name", ["MaxPatrol EPP", "max patrol epp"])
def test_a3_sourced_abbreviation_beats_literal_family_suffix(catalog, name, qualifier):
    result = understand(name + qualifier, catalog)
    assert keys(result) == {"group:437421"}
    assert result.sources[0]["from"] == "maxpatrol epp"
    if qualifier:
        assert result.constraints["users"] == 5
    response = search(name + qualifier, catalog)
    assert response["results"][0]["product_key"] == "group:437421"
    assert response["results"][0]["relevant"]


def test_a3_public_suggestion_keeps_sourced_abbreviation(catalog):
    assert {card["product_key"] for card in suggest("MaxPatrol EPP", catalog)["products"]} == {
        "group:437421"
    }


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Microsoft Office 2024 для дома и бизнеса", "group:391338"),
        ("Microsoft 365 бизнес стандарт", "group:169704"),
        ("Microsoft 365 Business Standard", "group:169704"),
    ],
)
@pytest.mark.parametrize(
    ("qualifier", "license_type"),
    [
        (" new license", "new"),
        (" новая лицензия", "new"),
        (" renewal license for 6 users on 2 years", "renewal"),
        (" license renewal for 6 users on 2 years", "renewal"),
        (" продление лицензии на 2 года для 6 пользователей", "renewal"),
    ],
)
def test_a3_purchase_clause_is_not_an_edition(catalog, name, expected, qualifier, license_type):
    result = understand(name + qualifier, catalog)
    assert keys(result) == {expected}
    assert result.constraints["license_type"] == license_type
    if license_type == "renewal":
        assert result.constraints["users"] == 6
        assert result.constraints["duration_months"] == 24
    response = search(name + qualifier, catalog)
    assert response["results"][0]["product_key"] == expected
    assert response["results"][0]["relevant"]


@pytest.mark.parametrize(
    "name",
    [
        "Microsoft 365 Business Premium",
        "Microsoft Office 2021 для дома и бизнеса",
        "Microsoft Office для дома и бизнеса 2021",
    ],
)
@pytest.mark.parametrize("qualifier", [" new license", " новая лицензия", " renewal license"])
def test_a3_purchase_clause_does_not_hide_unavailable_identity(catalog, name, qualifier):
    result = understand(name + qualifier, catalog)
    assert result.entities == []
    assert result.constraints["license_type"] == ("renewal" if "renewal" in qualifier else "new")


@pytest.mark.parametrize("name", ["MaxPatrol EPP Extra", "Microsoft 365 Personal license"])
def test_a3_unrecognized_suffix_is_not_a_purchase_clause(catalog, name):
    assert understand(name, catalog).entities == []


@pytest.mark.parametrize(
    ("query", "expected", "constraints"),
    [
        ("new license Microsoft 365 Business Standard", {"group:169704"}, {"license_type": "new"}),
        ("Microsoft 365 new license Business Standard", {"group:169704"}, {"license_type": "new"}),
        (
            "for 6 users Microsoft 365 Business Standard new license",
            {"group:169704"},
            {"users": 6, "license_type": "new"},
        ),
        (
            "on 2 years Microsoft 365 Personal new license",
            {"group:283494"},
            {"duration_months": 24, "license_type": "new"},
        ),
        (
            "новая лицензия Microsoft Office 2024 для дома и бизнеса",
            {"group:391338"},
            {"year": 2024, "license_type": "new"},
        ),
        (
            "Microsoft Office 2024 new license для дома и бизнеса",
            {"group:391338"},
            {"year": 2024, "license_type": "new"},
        ),
        (
            "new license Microsoft 365 Business Premium", set(),
            {"license_type": "new", "unavailable_identity": "microsoft 365 business premium"},
        ),
    ],
)
def test_a3_purchase_spans_can_precede_or_interrupt_identity(catalog, query, expected, constraints):
    result = understand(query, catalog)
    assert keys(result) == expected
    assert result.constraints == constraints
