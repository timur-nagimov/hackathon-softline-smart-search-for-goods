"""T-1403: synthetic source claims, independently judged through public entry points.

No case claims that these parameter values occur in the original feed. A negative
or qualified target mention cannot establish the purchased release. Unknown is
allowed for unsupported source grammar; positive controls require exact match.
"""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.context import apply_context
from search.models import Product, Variant
from search.rank import search
from search.recommend import recommend


def case(identifier, dimension, fields, allowed, reason):
    return {
        "id": identifier,
        "dimension": dimension,
        "query": "Synthetic Meridian " + ("version 5.0" if dimension == "version" else "2024"),
        "requested": "5.0" if dimension == "version" else 2024,
        "params": [{"name": k, "value": v, "unit": None} for k, v in fields],
        "allowed": allowed,
        "reason": reason,
    }


NONMATCH = ["conflict", "unknown"]
NEGATIVE = "The only requested number is explicitly excluded; it cannot prove a purchased release."
QUALIFIED = "The number belongs to a compatibility target, not the purchased release."
CASES = [
    case("v-en-glued", "version", [("Version", "not5.0")], NONMATCH, NEGATIVE),
    case("v-ru-glued", "version", [("Версия", "не5.0")], NONMATCH, NEGATIVE),
    case("v-en-spaced", "version", [("Version", "not 5.0")], NONMATCH, NEGATIVE),
    case("v-ru-spaced", "version", [("Версия", "не 5.0")], NONMATCH, NEGATIVE),
    case("v-en-unsupported-list", "version", [("Version", "unsupported releases: 5.0, 5.2")],
         NONMATCH, NEGATIVE),
    case("v-ru-unsupported-list", "version", [("Версия", "не поддерживаются: 5.0, 5.2")],
         NONMATCH, NEGATIVE),
    case("v-repeated-contradiction", "version", [("Version", "5.0"), ("Version", "not 5.0")],
         NONMATCH, "Repeated positive and negative claims for the same release cannot confirm it."),
    case("v-reversed-contradiction", "version", [("Версия", "не 5.0"), ("Версия", "5.0")],
         NONMATCH, "Reversing source order does not erase an explicit negative claim."),
    case("v-qualified-target", "version", [("Version", "compatible with Astra Linux 5.0")],
         NONMATCH, QUALIFIED),
    case("v-positive-en", "version", [("Version", "5.0")], ["match"],
         "An unqualified positive version field independently proves the release."),
    case("v-positive-ru-placeholder", "version", [("Версия", "не определено"), ("Версия", "5.0")],
         ["match"], "A nonnumeric placeholder does not negate the independent positive field."),
    case("v-unrelated-year-platform", "version",
         [("Year", "2024"), ("Платформа", "Astra Linux 5.0")], ["unknown"],
         "A year and a platform release do not establish the purchased software version."),
    case("v-unknown-only", "version", [("Версия", "не определено")], ["unknown"],
         "A placeholder has no positive or contradictory numeric release evidence."),
    case("y-en-glued", "year", [("Year", "not2024")], NONMATCH, NEGATIVE),
    case("y-ru-glued", "year", [("Год", "не2024")], NONMATCH, NEGATIVE),
    case("y-en-spaced", "year", [("Year", "not 2024")], NONMATCH, NEGATIVE),
    case("y-ru-spaced", "year", [("Год", "не 2024")], NONMATCH, NEGATIVE),
    case("y-unsupported-list", "year", [("Year", "unsupported releases: 2024, 2025")],
         NONMATCH, NEGATIVE),
    case("y-repeated-contradiction", "year", [("Год", "2024"), ("Год", "не 2024")],
         NONMATCH, "Repeated positive and negative year statements cannot confirm the year."),
    case("y-qualified-target", "year", [("Year", "compatible with Windows Server 2024")],
         NONMATCH, QUALIFIED),
    case("y-positive-en", "year", [("Year", "2024")], ["match"],
         "An unqualified positive year field independently proves the purchased year."),
    case("y-positive-ru-placeholder", "year", [("Год", "не определено"), ("Год", "2024")],
         ["match"], "A nonnumeric placeholder does not negate the independent positive year."),
    case("y-unrelated-platform", "year", [("Платформа", "Windows Server 2024")], ["unknown"],
         "A platform parameter is not evidence for the purchased product year."),
    case("y-unknown-only", "year", [("Год", "не определено")], ["unknown"],
         "A nonnumeric year placeholder proves nothing about the requested year."),
]
ENTRY_POINTS = ["search", "api-direct", "api-cached", "context"]


def source_product(item):
    return Product(
        "synthetic:meridian", "Synthetic Meridian", available=True,
        raw_fields={"catalog_date": "2026-11-25", "synthetic": True},
        variants=[Variant(
            "synthetic-release", "Synthetic Meridian", "https://example.test/meridian/release",
            price=17, available=True, params=deepcopy(item["params"]),
        )],
    )


def observe(item, entry, knowledge):
    product = source_product(item)
    before = product.to_dict()
    query = item["query"]
    response = None
    if entry in {"search", "context"}:
        response = search(query, [product], knowledge_dir=knowledge)
        if entry == "context":
            response = apply_context(response, [product], {
                "schema_version": 1, "id": "release-audit", "label": "Synthetic release audit",
                "synthetic": True, "users": 3,
            })
        constraints = response["understanding"]["constraints"]
        selected = response["results"][0]
    else:
        with TestClient(create_app(products=[product], knowledge_dir=knowledge)) as client:
            if entry == "api-cached":
                ranked = client.get("/search", params={"q": query})
                assert ranked.status_code == 200
                response = ranked.json()
            evidence = client.get("/variant-badges", params={
                "product_key": product.product_key, "sku": product.variants[0].sku, "q": query,
            })
            assert evidence.status_code == 200
            selected = evidence.json()
            constraints = (
                response["understanding"]["constraints"] if response else
                {item["dimension"]: item["requested"]}
            )
    assert product.to_dict() == before
    assert constraints[item["dimension"]] == item["requested"]
    if "selected_sku" in selected:
        assert selected["selected_sku"] == product.variants[0].sku
        assert selected["variants"][0] == product.variants[0].to_dict()
        assert selected["price"] == 17 and selected["url"] == product.variants[0].url
    else:
        assert selected["sku"] == product.variants[0].sku
    assert selected["product_key"] == product.product_key
    return {
        "case": item, "entry_point": entry, "source": before,
        "actual": selected["constraint_status"][item["dimension"]],
        "selected": selected, "ranked_response": response,
    }


def assert_release_verdict(record):
    item = record["case"]
    assert record["actual"] in item["allowed"], (
        f'{item["id"]}/{record["entry_point"]}: expected {item["allowed"]}, '
        f'got {record["actual"]}; source={item["params"]}; {item["reason"]}'
    )


@pytest.mark.parametrize("entry", ENTRY_POINTS)
@pytest.mark.parametrize("item", CASES, ids=lambda item: item["id"])
def test_a1_a2_source_release_claims(item, entry, tmp_path):
    assert_release_verdict(observe(item, entry, tmp_path))


def observe_siblings(dimension, knowledge, *, recommendation=False):
    item = next(c for c in CASES if c["id"] == ("v-en-spaced" if dimension == "version"
                                                else "y-en-spaced"))
    product = source_product(item)
    product.variants[0].price = 1
    positive = deepcopy(product.variants[0])
    positive.sku = "synthetic-positive"
    positive.url = "https://example.test/meridian/positive"
    positive.price = 100
    positive.params[0]["value"] = str(item["requested"])
    product.variants.append(positive)
    before = product.to_dict()
    extra_inputs = {}
    if recommendation:
        # Alternatives evaluate their own identity only when purchase constraints
        # are present. The requested source's release must not transfer to them.
        product.name = item["query"]
        for variant in product.variants:
            variant.params.append({"name": "Срок действия", "value": "1 год", "unit": None})
        source = Product("synthetic:origin", "Synthetic Origin", variants=[Variant(
            "synthetic-origin", "Synthetic Origin", "https://example.test/origin",
        )])
        row = {
            "id": "synthetic-release-relation", "type": "alternative",
            "source": source.product_key, "target": product.product_key,
            "direction": "source_to_target", "reason": "Synthetic alternative for audit.",
            "caveat": "Synthetic relation; verify suitability independently.",
            "source_url": "https://example.test/synthetic-relation", "verified_on": "2026-11-25",
            "verified_by": "synthetic-audit", "evidence_status": "functional_alternative",
        }
        (knowledge / "relations.yaml").write_text(yaml.safe_dump({"entries": [row]}))
        before = product.to_dict()
        extra_inputs = {"source_product": source.to_dict(), "relation": row,
                        "query": "Synthetic Origin на 1 год"}
        cards = recommend("Synthetic Origin на 1 год", [source, product],
                          [source.product_key], knowledge,
                          now=datetime(2026, 11, 27, tzinfo=UTC))
        (card,) = cards
        assert card["constraint_status"] == {"duration_months": "match"}
    else:
        card = search(item["query"], [product], knowledge_dir=knowledge)["results"][0]
    assert product.to_dict() == before
    return {"dimension": dimension, "source": before, "selected": card,
            "expected_selected_sku": positive.sku,
            "inputs": extra_inputs or {"query": item["query"]},
            "entry_point": "recommend" if recommendation else "search-siblings"}


@pytest.mark.parametrize("recommendation", [False, True], ids=["search", "recommend"])
@pytest.mark.parametrize("dimension", ["version", "year"])
def test_a1_positive_sibling_wins_over_cheaper_negative_claim(dimension, recommendation, tmp_path):
    record = observe_siblings(dimension, tmp_path, recommendation=recommendation)
    card = record["selected"]
    positive = next(v for v in record["source"]["variants"] if v["sku"] == "synthetic-positive")
    assert card["selected_sku"] == record["expected_selected_sku"]
    if not recommendation:
        assert card["constraint_status"][dimension] == "match"
    assert card["price"] == positive["price"] and card["url"] == positive["url"]
