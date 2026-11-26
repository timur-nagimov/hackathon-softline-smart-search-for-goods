"""Strict synthetic source-polarity witnesses, never original-feed evidence.

Every query is positive. Unknown is acceptable for unsupported source syntax;
an explicitly negated requested count must never become a certified match.
"""

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.context import apply_context
from search.models import Product, Variant
from search.rank import search


def parameter(name, value, unit=None):
    return {"name": name, "value": value, "unit": unit}


def case(identifier, key, count, *, title="", description="", params=None,
         allowed=("conflict", "unknown"), reason="", positive_peer=False):
    return {
        "id": identifier,
        "key": key,
        "count": count,
        "title": title,
        "description": description,
        "params": params or [],
        "allowed": list(allowed),
        "reason": reason,
        "positive_peer": positive_peer,
    }


CASES = [
    case("ru-seat-negation", "users", 10, title="не 10 пользователей",
         reason="Russian explicit negation excludes the requested seat count."),
    case("en-seat-negation", "users", 17, title="not 17 users",
         reason="English explicit negation excludes an independently chosen seat count."),
    case("en-device-negation", "devices", 5, title="not 5 devices",
         reason="Device capacity must respect source negation independently of seats."),
    case("ru-device-negation", "devices", 23, title="не 23 устройства",
         reason="Russian device inflection does not remove explicit negation."),
    case("negated-description-seats", "users", 13,
         description="Не поддерживает пользователей: от 7 до 17",
         reason="A range inside an unsupported-capacity clause cannot prove seats."),
    case("negated-description-devices", "devices", 11,
         description="Не поддерживает устройств: от 7 до 17",
         reason="A negated description range cannot prove device capacity."),
    case("title-versus-upper-param", "users", 13, title="не 13 пользователей",
         params=[parameter("К-во пользователей до", "31", "users")],
         reason="A positive upper bound cannot erase the title's explicit exclusion."),
    case("title-versus-repeated-params", "devices", 11, title="not 11 devices",
         params=[parameter("Devices", "11", "devices"),
                 parameter("Devices", "11", "devices")],
         reason="Repeated agreeing parameters do not erase independent negative title evidence."),
    case("placeholder-and-negative-title", "users", 19, title="not 19 users",
         params=[parameter("Пользователь", "Юрлицо"), parameter("Users", "не определено")],
         reason="Customer type and an unknown repeated field do not supply capacity proof."),
    case("joined-ru-negative", "users", 10, title="не10пользователей",
         reason="Unsupported joined Russian syntax may stay unknown, never match."),
    case("joined-en-negative", "users", 10, title="not10users",
         reason="Unsupported joined English syntax may stay unknown, never match."),
    case("joined-en-device-negative", "devices", 5, title="not5devices",
         reason="Unsupported joined device syntax must not certify a suffix number."),
    case("unknown-repeated-fields", "users", 13,
         params=[parameter("Users", "allocation pending"),
                 parameter("Users", "department Delta")], allowed=("unknown",),
         reason="Unfamiliar raw clauses provide neither capability nor absence proof."),
    case("unsupported-description-negative", "users", 13,
         description="Количество пользователей: не от 7 до 17", allowed=("unknown", "conflict"),
         reason="An unfamiliar negated-range syntax may remain conservative."),
    case("absent-capacity", "devices", 11, allowed=("unknown",),
         reason="No evidence is unknown rather than proof of absence or capability."),
    case("positive-seat-exact", "users", 13, title="13 пользователей", allowed=("match",),
         reason="Ordinary exact title count remains positive evidence."),
    case("positive-device-unit-range", "devices", 11,
         params=[parameter("Devices", "7–17", "devices")], allowed=("match",),
         reason="A genuine complete range with a separate device unit covers eleven."),
    case("positive-seat-upper-bound", "users", 13,
         params=[parameter("К-во пользователей до", "31", "users")], allowed=("match",),
         reason="An independent explicit upper bound preserves its documented meaning."),
    case("positive-seat-from-to", "users", 13, title="от 7 до 17 пользователей",
         allowed=("match",), reason="A positive from/to title range covers thirteen."),
    case("positive-description-range", "devices", 11,
         description="Количество устройств: от 7 до 17", allowed=("match",),
         reason="A positive description range remains usable evidence."),
    case("known-other-count", "devices", 11, title="7 devices", allowed=("conflict",),
         reason="A known different exact capacity conflicts, unlike missing evidence."),
    case("selection-positive-peer", "users", 17, title="not 17 users", positive_peer=True,
         reason="A cheap excluded SKU must not displace an independently matching SKU."),
]


def catalogue(witness):
    params = deepcopy(witness["params"])
    # Preserve ordered repeated source data, including fields irrelevant to capacity.
    params += [parameter("Audit marker", "first"), parameter("Audit marker", "second")]
    variants = [Variant(
        "synthetic:negative-sku", "Synthetic Ledger " + witness["title"],
        "https://example.test/negative-sku", price=1, available=True,
        params=params, description=witness["description"],
        raw_fields={"synthetic": True, "ordered_params": deepcopy(params)},
    )]
    if witness["positive_peer"]:
        variants.append(Variant(
            "synthetic:positive-sku", "Synthetic Ledger 17 users",
            "https://example.test/positive-sku", price=100, available=True,
        ))
    return [Product(
        "synthetic:negative-capacity", "Synthetic Ledger", variants=variants,
        raw_fields={"synthetic": True, "catalog_date": "2026-11-25"},
    )]


def observe(witness, entry):
    """Retain full raw callers and actual public responses for the audit recorder."""
    products = catalogue(witness)
    original = deepcopy(products)
    noun = "пользователей" if witness["key"] == "users" else "устройств"
    query = f"Synthetic Ledger на {witness['count']} {noun}"
    profile = None
    if entry == "search":
        response = search(query, products)
        card = response["results"][0]
        status = card["constraint_status"][witness["key"]]
        assert response["understanding"]["constraints"] == {witness["key"]: witness["count"]}
    elif entry == "selection":
        with TestClient(create_app(products=products)) as client:
            ranked = client.get("/search", params={"q": query})
            assert ranked.status_code == 200
            selected = client.get("/variant-badges", params={
                "product_key": products[0].product_key,
                "sku": "synthetic:negative-sku", "q": query,
            })
            assert selected.status_code == 200
            response = {"search": ranked.json(), "selection": selected.json()}
            assert selected.json()["query"] == query
            status = selected.json()["constraint_status"][witness["key"]]
            card = ranked.json()["results"][0]
            assert client.app.state.products == original
    else:
        query = "Synthetic Ledger"
        response_before = search(query, products)
        snapshot = deepcopy(response_before)
        profile = {
            "schema_version": 1, "id": "synthetic-capacity-negative",
            "label": "Synthetic capacity polarity audit", "synthetic": True,
            witness["key"]: witness["count"],
        }
        profile_before = deepcopy(profile)
        response = apply_context(response_before, products, profile)
        assert response_before == snapshot
        assert profile == profile_before
        card = response["results"][0]
        status = card["context_status"][witness["key"]]
    assert products == original
    assert {v["sku"]: v["params"] for v in card["variants"]} == {
        v.sku: v.params for v in products[0].variants
    }
    return {
        "case": deepcopy(witness), "entry": entry, "query": query, "profile": profile,
        "raw_products": [p.to_dict() for p in original], "actual_response": response,
        "actual_status": status, "selected_sku": card["selected_sku"],
        "source_unchanged": products == original,
        "expected_output": (
            {"selected_sku": "synthetic:positive-sku", "allowed_status": ["match"]}
            if witness["positive_peer"] and entry == "search"
            else {"allowed_status": witness["allowed"]}
        ),
    }


def assert_expected(observation):
    witness = observation["case"]
    if witness["positive_peer"] and observation["entry"] == "search":
        assert observation["selected_sku"] == "synthetic:positive-sku"
        assert observation["actual_status"] == "match"
    else:
        assert observation["actual_status"] in witness["allowed"]


@pytest.mark.parametrize("witness", CASES, ids=lambda row: row["id"])
@pytest.mark.parametrize("entry", ["search", "selection", "context"])
def test_a1_a2_source_capacity_polarity_and_raw_input_preservation(witness, entry):
    assert_expected(observe(witness, entry))
