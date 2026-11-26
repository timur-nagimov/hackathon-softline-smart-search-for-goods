"""Synthetic commercial observations test runtime gates, never live price claims."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from search.badges import badges_for_variant, load_badges
from search.models import Product, Variant

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


@pytest.fixture
def commercial():
    configuration = {
        "duration_months": 12,
        "devices": 10,
        "users": 10,
        "tax": "VAT included",
        "availability": "in_stock",
        "conditions": {
            "license_type": "new",
            "customer": "business",
            "tax": "VAT included",
            "delivery": "digital",
            "region": "RU",
            "membership": "public",
            "quantity": "one",
            "combinability": "standalone",
        },
    }
    variant = Variant(
        "test-sku",
        "Synthetic license",
        "https://example.org/own",
        price=100,
        vendor_code="TEST-ARTICLE",
        available=True,
        raw_fields={"commercial_configuration": configuration},
    )
    product = Product("group:synthetic", "Synthetic", variants=[variant], available=True)
    offer = {**deepcopy(configuration), "article": "TEST-ARTICLE", "currency": "RUR", "price": 100}
    price = {
        "product_key": product.product_key,
        "sku": variant.sku,
        "store": "Test store",
        "source_url": "https://example.org/competitor",
        "checked_at": NOW.isoformat(),
        "own_offer": offer,
        "competitor_offer": {**deepcopy(offer), "price": 150},
    }
    promo = {
        "product_key": product.product_key,
        "sku": variant.sku,
        "source_url": "https://example.org/specials",
        "checked_at": NOW.isoformat(),
        "starts_at": (NOW - timedelta(days=1)).isoformat(),
        "ends_at": (NOW + timedelta(days=1)).isoformat(),
        "title": "Synthetic promotion",
    }
    return product, variant, price, promo


def test_valid_truthful_dated_badges(commercial):
    product, variant, price, promo = commercial
    badges = badges_for_variant(product, variant, prices=[price], promos=[promo], now=NOW)
    assert len(badges) == 2
    assert badges[0]["source"] == promo["source_url"]
    assert badges[1]["label"] == "На 26.11.2026 дешевле предложения Test store на 50 ₽"
    assert badges[1]["conditions"]["own_offer"]["article"] == variant.vendor_code
    assert all(b["date"] for b in badges)


@pytest.fixture(params=["raw", "bindings"])
def comparison_path(commercial, request):
    product, variant, price, _ = commercial
    if request.param == "bindings":
        configuration = {
            "duration_months": "12",
            "devices": "10",
            "users": "10",
            "edition": "Business",
            "version": "2026",
            "license_type": "new",
            "os": "Linux",
        }
        price["catalog_bindings"] = {field: field for field in configuration}
        variant.params = [{"name": k, "value": v, "unit": None} for k, v in configuration.items()]
        for offer, url in (
            (price["own_offer"], variant.url),
            (price["competitor_offer"], price["source_url"]),
        ):
            offer.update(configuration=deepcopy(configuration), name=variant.name)
            offer["source"] = {
                "source_url": url,
                "checked_at": NOW.isoformat(),
                "authorized": True,
                "status": "ok",
            }
    assert len(badges_for_variant(product, variant, prices=[price], now=NOW)) == 1
    return product, variant, price


@pytest.mark.parametrize(
    "field", ["tax", "delivery", "region", "customer", "membership", "quantity", "combinability"]
)
@pytest.mark.parametrize("mutation", ["missing", "null", "unknown", "mapping"])
def test_purchase_conditions_complete_even_when_catalog_and_offers_agree(
    comparison_path, field, mutation
):
    product, variant, price = comparison_path
    conditions = deepcopy(price["own_offer"]["conditions"])
    if mutation == "missing":
        conditions.pop(field)
    else:
        conditions[field] = {
            "null": None,
            "unknown": "unknown",
            "mapping": {"unverified": "value"},
        }[mutation]
    variant.raw_fields["commercial_configuration"]["conditions"] = deepcopy(conditions)
    for offer in (price["own_offer"], price["competitor_offer"]):
        offer["conditions"] = deepcopy(conditions)
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []


def test_contradictory_nested_tax_is_suppressed_in_both_paths(comparison_path):
    product, variant, price = comparison_path
    variant.raw_fields["commercial_configuration"]["conditions"]["tax"] = "VAT excluded"
    for offer in (price["own_offer"], price["competitor_offer"]):
        offer["conditions"]["tax"] = "VAT excluded"
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []


def test_review_partial_customer_only_reproduction(commercial):
    product, variant, price, _ = commercial
    conditions = {"customer": "business"}
    variant.raw_fields["commercial_configuration"]["conditions"] = conditions
    for offer in (price["own_offer"], price["competitor_offer"]):
        offer["conditions"] = conditions
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("sku", "another"),
        ("product_key", "another"),
        ("source_url", ""),
        ("checked_at", "2026-11-27T00:00:00Z"),
        ("checked_at", "2026-11-26"),
        ("starts_at", "2026-11-27T00:00:00Z"),
        ("ends_at", "2026-11-25T00:00:00Z"),
        ("ends_at", None),
        ("title", ""),
    ],
)
def test_bad_promotions_suppressed(commercial, field, value):
    product, variant, _, promo = commercial
    promo[field] = value
    assert badges_for_variant(product, variant, promos=[promo], now=NOW) == []


@pytest.mark.parametrize(
    "field",
    [
        "article",
        "currency",
        "duration_months",
        "devices",
        "users",
        "tax",
        "availability",
        "conditions",
    ],
)
@pytest.mark.parametrize("mutation", ["missing", "null", "mismatch"])
def test_comparison_requires_complete_equal_conditions(commercial, field, mutation):
    product, variant, price, _ = commercial
    if mutation == "missing":
        price["competitor_offer"].pop(field)
    else:
        price["competitor_offer"][field] = None if mutation == "null" else "different"
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []


@pytest.mark.parametrize("hours,valid", [(24, True), (24.001, False), (-0.01, False)])
def test_observation_clock_boundary(commercial, hours, valid):
    product, variant, price, _ = commercial
    price["checked_at"] = (NOW - timedelta(hours=hours)).isoformat()
    assert bool(badges_for_variant(product, variant, prices=[price], now=NOW)) == valid


@pytest.mark.parametrize("bad_price", [0, -1, float("nan"), float("inf"), None, True])
def test_nonpositive_or_unknown_prices_never_support_comparison(commercial, bad_price):
    product, variant, price, _ = commercial
    price["competitor_offer"]["price"] = bad_price
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []
    variant.price, variant.oldprice = bad_price, 200
    assert badges_for_variant(product, variant, now=NOW) == []


def test_feed_discount_and_selected_sku_only(commercial):
    product, variant, _, _ = commercial
    variant.oldprice = 200
    assert badges_for_variant(product, variant, now=NOW)[0]["label"] == "Акция"
    variant.oldprice = 100
    assert badges_for_variant(product, variant, now=NOW) == []
    other = Variant("other", "Other", "https://example.org/other", price=1, oldprice=2)
    assert badges_for_variant(product, other, now=NOW) == []


def test_snapshot_agreement_does_not_override_catalog(commercial):
    product, variant, price, _ = commercial
    for field in ("article", "duration_months", "devices", "conditions"):
        changed = deepcopy(price)
        changed["own_offer"][field] = changed["competitor_offer"][field] = "wrong"
        assert badges_for_variant(product, variant, prices=[changed], now=NOW) == []
    variant.raw_fields.clear()
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []


def test_record_limits_unknown_fields_and_competitor_cheaper(commercial):
    product, variant, price, _ = commercial
    assert badges_for_variant(product, variant, prices=[price] * 7, now=NOW) == []
    assert len(badges_for_variant(product, variant, prices=[price] * 6, now=NOW)) == 6
    price["competitor_offer"]["price"] = 50
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []
    price["competitor_offer"]["price"] = 150
    for offer in (price["own_offer"], price["competitor_offer"]):
        offer["tax"] = "unknown"
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []


def test_file_adapter_fails_closed_and_clock_requires_timezone(commercial, tmp_path):
    product, variant, _, _ = commercial
    assert load_badges(product, variant, tmp_path, now=NOW) == []
    (tmp_path / "prices.json").write_text("{broken")
    (tmp_path / "promos.json").write_text("{}")
    assert load_badges(product, variant, tmp_path, now=NOW) == []
    with pytest.raises(ValueError, match="timezone"):
        badges_for_variant(product, variant, now=datetime(2026, 11, 26))


def test_importer_catalog_bindings_and_own_capture_are_revalidated(commercial):
    product, variant, price, _ = commercial
    variant.raw_fields.clear()
    configuration = {
        "duration_months": "12",
        "devices": "10",
        "users": "10",
        "edition": "Business",
        "version": "2026",
        "license_type": "new",
        "os": "Linux",
    }
    price["catalog_bindings"] = {field: field for field in configuration}
    variant.params = [{"name": k, "value": v, "unit": None} for k, v in configuration.items()]
    for offer in (price["own_offer"], price["competitor_offer"]):
        offer["configuration"] = deepcopy(configuration)
        offer["availability"] = True
        offer["name"] = variant.name
        offer["conditions"]["tax"] = offer["tax"]
        offer["conditions"].update(
            delivery="digital",
            region="RU",
            membership="public",
            quantity="one",
            combinability="standalone",
        )
        offer["source"] = {
            "source_url": variant.url,
            "checked_at": NOW.isoformat(),
            "authorized": True,
            "status": "ok",
        }
    price["competitor_offer"]["source"]["source_url"] = price["source_url"]
    assert len(badges_for_variant(product, variant, prices=[price], now=NOW)) == 1
    stale = deepcopy(price)
    stale["own_offer"]["source"]["checked_at"] = (NOW - timedelta(days=2)).isoformat()
    assert badges_for_variant(product, variant, prices=[stale], now=NOW) == []
    future = deepcopy(price)
    future["competitor_offer"]["source"]["checked_at"] = (NOW + timedelta(hours=1)).isoformat()
    assert badges_for_variant(product, variant, prices=[future], now=NOW) == []
    changed = deepcopy(price)
    changed["competitor_offer"]["configuration"]["license_type"] = "renewal"
    assert badges_for_variant(product, variant, prices=[changed], now=NOW) == []
    variant.params[0]["value"] = "24"
    assert badges_for_variant(product, variant, prices=[price], now=NOW) == []
