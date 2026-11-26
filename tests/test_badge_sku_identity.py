"""Selected-SKU evidence gates with explicitly synthetic price observations."""

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest

from search.badges import badges_for_variant
from search.feed import parse_feed
from search.models import Product, Variant

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)
IDENTITY = {"version": "Орел", "license_type": "Техподдержка", "edition": "Pro", "os": "Linux"}
PARAMETERS = {
    "version": "Версия",
    "license_type": "Тип лицензии",
    "edition": "Редакция",
    "os": "Операционная система",
}


def synthetic_comparison(product, variant, identity):
    terms = {
        "duration_months": 12,
        "devices": 5,
        "users": 2,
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
    variant.raw_fields["commercial_configuration"] = {**deepcopy(terms), **identity}
    own = {
        **deepcopy(terms),
        "article": variant.vendor_code,
        "currency": variant.currency,
        "price": variant.price,
        "configuration": deepcopy(identity),
    }
    return {
        "product_key": product.product_key,
        "sku": variant.sku,
        "store": "Synthetic store",
        "source_url": "https://example.org/synthetic-competitor",
        "checked_at": NOW.isoformat(),
        "own_offer": own,
        "competitor_offer": {**deepcopy(own), "price": variant.price + 50},
    }


def badges(product, variant, row):
    return badges_for_variant(product, variant, prices=[row], now=NOW)


@pytest.fixture
def real_sku():
    fixture = Path(__file__).parent / "fixtures/feed_sample.xml"
    product = next(p for p in parse_feed(fixture) if p.product_key == "group:121231")
    variant = next(v for v in product.variants if v.sku == "482091")
    identity = {"version": "Орел", "license_type": "Техподдержка"}
    assert all(
        {"name": PARAMETERS[k], "value": v, "unit": None} in variant.params
        for k, v in identity.items()
    )
    return product, variant, synthetic_comparison(product, variant, identity)


def test_real_sku_consistent_named_dated_saving(real_sku):
    product, variant, row = real_sku
    result = badges(product, variant, row)
    assert len(result) == 1
    assert result[0]["label"] == "На 26.11.2026 дешевле предложения Synthetic store на 50 ₽"
    assert result[0]["date"] == NOW.isoformat()
    assert result[0]["source"] == row["source_url"]
    assert result[0]["delta"] == 50


@pytest.mark.parametrize("field,value", [("version", "5.0"), ("license_type", "Новая лицензия")])
def test_real_sku_agreeing_offers_cannot_replace_identity(real_sku, field, value):
    product, variant, row = real_sku
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["configuration"][field] = value
    assert badges(product, variant, row) == []


@pytest.fixture(params=["raw", "bindings"])
def configured_sku(request):
    variant = Variant(
        "synthetic-support",
        "Synthetic Pro support",
        "https://example.org/own",
        price=210,
        available=True,
        vendor_code="SYNTHETIC-SUPPORT",
        params=[{"name": PARAMETERS[k], "value": v, "unit": None} for k, v in IDENTITY.items()],
    )
    product = Product("group:synthetic-support", "Synthetic", variants=[variant])
    row = synthetic_comparison(product, variant, IDENTITY)
    if request.param == "bindings":
        configuration = {**IDENTITY, "duration_months": "12", "devices": "5", "users": "2"}
        row["catalog_bindings"] = {k: PARAMETERS.get(k, k) for k in configuration}
        variant.params.extend(
            {"name": k, "value": configuration[k], "unit": None}
            for k in ("duration_months", "devices", "users")
        )
        for offer, url in (
            (row["own_offer"], variant.url),
            (row["competitor_offer"], row["source_url"]),
        ):
            offer.update(configuration=deepcopy(configuration), name=variant.name)
            offer["source"] = {
                "source_url": url,
                "checked_at": NOW.isoformat(),
                "authorized": True,
                "status": "ok",
            }
    assert len(badges(product, variant, row)) == 1
    return product, variant, row


@pytest.mark.parametrize("field", IDENTITY)
@pytest.mark.parametrize("evidence", ["params", "raw", "both"])
def test_explicit_catalog_contradictions_in_either_path(configured_sku, field, evidence):
    product, variant, row = configured_sku
    if evidence in {"params", "both"}:
        next(p for p in variant.params if p["name"] == PARAMETERS[field])["value"] = "different"
    if evidence in {"raw", "both"}:
        variant.raw_fields["commercial_configuration"][field] = "different"
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", IDENTITY)
@pytest.mark.parametrize("unknown", [None, "unknown", "not_applicable", ""])
def test_unknown_catalog_identity_cannot_support_offer_agreement(configured_sku, field, unknown):
    product, variant, row = configured_sku
    next(p for p in variant.params if p["name"] == PARAMETERS[field])["value"] = unknown
    variant.raw_fields["commercial_configuration"][field] = unknown
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", IDENTITY)
def test_missing_catalog_identity_stays_unsupported(configured_sku, field):
    product, variant, row = configured_sku
    variant.params = [p for p in variant.params if p["name"] != PARAMETERS[field]]
    del variant.raw_fields["commercial_configuration"][field]
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("field", IDENTITY)
def test_omitting_offer_identity_cannot_bypass_catalog_evidence(configured_sku, field):
    product, variant, row = configured_sku
    for offer in (row["own_offer"], row["competitor_offer"]):
        del offer["configuration"][field]
    assert badges(product, variant, row) == []


def test_additional_explicit_configuration_requires_catalog_evidence(configured_sku):
    product, variant, row = configured_sku
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["configuration"]["architecture"] = "arm64"
    assert badges(product, variant, row) == []
    variant.raw_fields["commercial_configuration"]["architecture"] = "arm64"
    assert len(badges(product, variant, row)) == 1
    variant.raw_fields["commercial_configuration"]["architecture"] = "x86-64"
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("evidence", ["params", "raw"])
def test_raw_path_can_use_either_independent_identity_source(evidence):
    variant = Variant(
        "synthetic",
        "Synthetic",
        "https://example.org/own",
        price=320,
        available=True,
        vendor_code="SYNTHETIC",
        params=[{"name": PARAMETERS[k], "value": v, "unit": None} for k, v in IDENTITY.items()],
    )
    product = Product("group:synthetic", "Synthetic", variants=[variant])
    row = synthetic_comparison(product, variant, IDENTITY)
    if evidence == "params":
        for field in IDENTITY:
            del variant.raw_fields["commercial_configuration"][field]
    else:
        variant.params.clear()
    assert len(badges(product, variant, row)) == 1


def test_binding_cannot_redirect_away_from_conflicting_canonical_parameter(configured_sku):
    product, variant, row = configured_sku
    if "catalog_bindings" in row:
        row["catalog_bindings"]["version"] = "Snapshot version"
    variant.params.append({"name": "Snapshot version", "value": "Орел", "unit": None})
    next(p for p in variant.params if p["name"] == "Версия")["value"] = "5.0"
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("configuration", [None, {}, "Орел"])
def test_missing_or_malformed_offer_configuration_cannot_bypass_identity(
    configured_sku, configuration
):
    product, variant, row = configured_sku
    for offer in (row["own_offer"], row["competitor_offer"]):
        if configuration is None:
            del offer["configuration"]
        else:
            offer["configuration"] = configuration
    assert badges(product, variant, row) == []


@pytest.mark.parametrize("oldprice,expected", [(None, []), (210, []), (211, ["Акция"])])
def test_rejected_identity_keeps_feed_promotion_rules(configured_sku, oldprice, expected):
    product, variant, row = configured_sku
    variant.oldprice = oldprice
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["configuration"]["license_type"] = "renewal"
    assert [b["label"] for b in badges(product, variant, row)] == expected
