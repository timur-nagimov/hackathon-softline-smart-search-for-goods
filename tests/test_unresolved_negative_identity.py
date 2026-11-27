"""Clause polarity controls using explicitly synthetic catalogue/source bytes."""

import json

import pytest

from search.models import Product, Variant
from search.normalize import normalize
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
