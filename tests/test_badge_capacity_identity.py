"""Canonical SKU capacity gates with explicitly synthetic commercial observations."""

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest

from search.badges import badges_for_variant
from search.feed import parse_feed
from search.models import Product, Variant

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)
CAPACITY = {"users": 2, "devices": 5, "duration_months": 12}
OVERRIDES = {"users": 3, "devices": 10, "duration_months": 24}
IDENTITY = {"version": "5.0", "license_type": "new", "edition": "Pro", "os": "Linux"}
PARAMETERS = {
    "users": "К-во пользователей до",
    "devices": "К-во узлов",
    "duration_months": "Срок действия (мес.)",
    "version": "Версия",
    "license_type": "Тип лицензии",
    "edition": "Редакция",
    "os": "Операционная система",
}


def synthetic_comparison(path="raw"):
    configuration = {k: str(v) for k, v in {**CAPACITY, **IDENTITY}.items()}
    terms = {
        **CAPACITY,
        "tax": "VAT included",
        "availability": "in_stock",
        "conditions": {
            "tax": "VAT included",
            "delivery": "digital",
            "region": "RU",
            "customer": "business",
            "membership": "public",
            "quantity": "one",
            "combinability": "standalone",
        },
    }
    variant = Variant(
        "synthetic-capacity",
        "Synthetic Pro license",
        "https://example.org/synthetic-own",
        price=100,
        available=True,
        vendor_code="SYNTHETIC-CAPACITY",
        params=[
            {"name": PARAMETERS[k], "value": v, "unit": None} for k, v in configuration.items()
        ],
        raw_fields={"commercial_configuration": {**deepcopy(terms), **IDENTITY}},
    )
    product = Product("group:synthetic-capacity", "Synthetic", variants=[variant])
    own = {
        **deepcopy(terms),
        "article": variant.vendor_code,
        "currency": variant.currency,
        "price": variant.price,
        # Raw evidence permits capacity at the top level, without repeating it here.
        "configuration": deepcopy(IDENTITY),
    }
    row = {
        "product_key": product.product_key,
        "sku": variant.sku,
        "store": "Synthetic capacity store",
        "source_url": "https://example.org/synthetic-competitor",
        "checked_at": NOW.isoformat(),
        "own_offer": own,
        "competitor_offer": {**deepcopy(own), "price": 150},
    }
    if path == "bindings":
        row["catalog_bindings"] = dict(PARAMETERS)
        for offer, url in (
            (own, variant.url),
            (row["competitor_offer"], row["source_url"]),
        ):
            offer.update(configuration=deepcopy(configuration), name=variant.name)
            offer["source"] = {
                "source_url": url,
                "checked_at": NOW.isoformat(),
                "authorized": True,
                "status": "ok",
            }
    return product, variant, row


def badges(product, variant, row):
    return badges_for_variant(product, variant, prices=[row], now=NOW)


@pytest.fixture(params=["raw", "bindings"])
def comparison(request):
    return synthetic_comparison(request.param)


def test_complete_consistent_capacity_retains_named_dated_saving(comparison):
    product, variant, row = comparison
    result = badges(product, variant, row)
    assert len(result) == 1
    assert result[0]["label"] == (
        "На 26.11.2026 дешевле предложения Synthetic capacity store на 50 ₽"
    )
    assert result[0]["delta"] == 50
    assert result[0]["date"] == NOW.isoformat()
    assert result[0]["store"] == row["store"]
    assert result[0]["source"] == row["source_url"]


@pytest.mark.parametrize(
    "fields", [("users",), ("devices",), ("duration_months",), tuple(CAPACITY)]
)
@pytest.mark.parametrize("direction", ["canonical", "raw_and_offers"])
def test_capacity_contradictions_in_either_direction(comparison, fields, direction):
    product, variant, row = comparison
    for field in fields:
        value = OVERRIDES[field]
        if direction == "canonical":
            next(p for p in variant.params if p["name"] == PARAMETERS[field])["value"] = str(value)
        else:
            variant.raw_fields["commercial_configuration"][field] = value
            for offer in (row["own_offer"], row["competitor_offer"]):
                offer[field] = value
                if field in offer["configuration"]:
                    offer["configuration"][field] = str(value)
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", CAPACITY)
@pytest.mark.parametrize("unknown", [None, "unknown", ""])
@pytest.mark.parametrize("source", ["params", "raw"])
def test_unknown_capacity_is_not_overridden(comparison, field, unknown, source):
    product, variant, row = comparison
    if source == "params":
        next(p for p in variant.params if p["name"] == PARAMETERS[field])["value"] = unknown
    else:
        variant.raw_fields["commercial_configuration"][field] = unknown
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", CAPACITY)
def test_missing_capacity_evidence_is_not_certified(comparison, field):
    product, variant, row = comparison
    variant.params = [p for p in variant.params if p["name"] != PARAMETERS[field]]
    del variant.raw_fields["commercial_configuration"][field]
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", CAPACITY)
@pytest.mark.parametrize("parameter_name", ["canonical", "alias"])
def test_each_repeated_or_alias_capacity_parameter_must_agree(comparison, field, parameter_name):
    product, variant, row = comparison
    variant.params.append(
        {
            "name": PARAMETERS[field] if parameter_name == "canonical" else field,
            "value": str(OVERRIDES[field]),
            "unit": None,
        }
    )
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", CAPACITY)
@pytest.mark.parametrize("source", ["params", "raw"])
def test_raw_path_accepts_either_consistent_capacity_source(field, source):
    product, variant, row = synthetic_comparison()
    if source == "params":
        del variant.raw_fields["commercial_configuration"][field]
    else:
        variant.params = [p for p in variant.params if p["name"] != PARAMETERS[field]]
    assert len(badges(product, variant, row)) == 1


@pytest.mark.parametrize("field", IDENTITY)
def test_existing_identity_contradictions_stay_hidden(comparison, field):
    product, variant, row = comparison
    variant.raw_fields["commercial_configuration"][field] = "different"
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["configuration"][field] = "different"
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", CAPACITY)
def test_boolean_is_not_evidence_for_a_single_seat_or_month(field):
    product, variant, row = synthetic_comparison()
    next(p for p in variant.params if p["name"] == PARAMETERS[field])["value"] = True
    variant.raw_fields["commercial_configuration"][field] = 1
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer[field] = 1
    assert badges(product, variant, row) == []


def test_boolean_availability_remains_supported():
    product, variant, row = synthetic_comparison()
    variant.raw_fields["commercial_configuration"]["availability"] = True
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["availability"] = True
    assert len(badges(product, variant, row)) == 1


@pytest.mark.parametrize(
    "term,valid", [("not_applicable", True), ("12", False), ("unknown", False)]
)
def test_hardware_term_nonapplicability_cannot_erase_canonical_term(term, valid):
    product, variant, row = synthetic_comparison()
    product.product_type = "электроника"
    parameter = next(p for p in variant.params if p["name"] == PARAMETERS["duration_months"])
    parameter["value"] = term
    variant.raw_fields["commercial_configuration"]["duration_months"] = "not_applicable"
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["duration_months"] = "not_applicable"
    assert bool(badges(product, variant, row)) is valid


@pytest.fixture
def genuine_sku_with_synthetic_observation():
    fixture = Path(__file__).parent / "fixtures/feed_sample.xml"
    product = next(p for p in parse_feed(fixture) if p.product_key == "group:121231")
    variant = next(v for v in product.variants if v.sku == "482091")
    assert {"name": "Срок действия", "value": "12 мес.", "unit": None} in variant.params
    _, _, row = synthetic_comparison()
    identity = {"version": "Орел", "license_type": "Техподдержка"}
    variant.raw_fields["commercial_configuration"] = {
        **{
            k: deepcopy(row["own_offer"][k])
            for k in (*CAPACITY, "tax", "availability", "conditions")
        },
        **identity,
    }
    row.update(product_key=product.product_key, sku=variant.sku)
    for key, price in (("own_offer", variant.price), ("competitor_offer", variant.price + 50)):
        row[key].update(
            article=variant.vendor_code,
            currency=variant.currency,
            price=price,
            configuration=deepcopy(identity),
        )
    return product, variant, row


def test_genuine_feed_term_rejects_raw_and_offer_override(genuine_sku_with_synthetic_observation):
    product, variant, row = genuine_sku_with_synthetic_observation
    original_params = deepcopy(variant.params)
    control = badges(product, variant, row)
    assert len(control) == 1 and control[0]["delta"] == 50
    assert control[0]["date"] == NOW.isoformat()
    assert control[0]["store"] == "Synthetic capacity store"
    variant.raw_fields["commercial_configuration"]["duration_months"] = 24
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["duration_months"] = 24
    assert badges(product, variant, row) == []
    assert variant.params == original_params


@pytest.mark.parametrize("explicit_configuration", [False, True])
@pytest.mark.parametrize(
    "value,unit,valid",
    [
        ("12 мес.", None, True),
        ("12 месяцев", None, True),
        ("1 год", None, True),
        ("12", "мес.", True),
        ("1", "год", True),
        ("24 мес.", None, False),
        ("бессрочная", None, False),
        ("12-24 мес.", None, False),
        (None, None, False),
        ("unknown", None, False),
        ("12", None, False),
        ("12 мес.", "год", False),
    ],
)
def test_feed_duration_units_and_unknowns_in_both_paths(
    comparison, explicit_configuration, value, unit, valid
):
    product, variant, row = comparison
    parameter = next(p for p in variant.params if p["name"] == PARAMETERS["duration_months"])
    parameter.update(name="Срок действия", value=value, unit=unit)
    if "catalog_bindings" in row:
        row["catalog_bindings"]["duration_months"] = "Срок действия"
    if explicit_configuration:
        for offer in (row["own_offer"], row["competitor_offer"]):
            offer["configuration"]["duration_months"] = "12"
    assert bool(badges(product, variant, row)) is valid


@pytest.mark.parametrize("value", ["24 мес.", "unknown", "бессрочная"])
def test_additional_genuine_term_cannot_be_hidden_by_month_alias(comparison, value):
    product, variant, row = comparison
    variant.params.append({"name": "Срок действия", "value": value, "unit": None})
    assert badges(product, variant, row) == []
