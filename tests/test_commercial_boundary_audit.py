"""Independent audit. All offers/conditions are SYNTHETIC, never observations.

Only test_real_sku_configuration_is_not_overridden reads a genuine catalog SKU;
its added commercial configuration and competitor observation remain synthetic.
"""

from copy import deepcopy
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from search.badges import badges_for_variant
from search.feed import parse_feed
from search.models import Product, Variant

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


def synthetic_comparison():
    """Complete raw-path control with explicit, invented purchase conditions."""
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
            "quantity": "one license",
            "combinability": "standalone",
        },
    }
    variant = Variant(
        "synthetic-audit-sku",
        "Synthetic audit license",
        "https://example.invalid/own",
        price=100,
        available=True,
        vendor_code="SYNTHETIC-AUDIT",
        raw_fields={"commercial_configuration": deepcopy(terms)},
    )
    product = Product("group:synthetic-audit", "Synthetic audit", variants=[variant])
    own = dict(deepcopy(terms), article=variant.vendor_code, currency="RUR", price=100)
    row = {
        "product_key": product.product_key,
        "sku": variant.sku,
        "store": "Synthetic audit store",
        "checked_at": NOW.isoformat(),
        "source_url": "https://example.invalid/competitor",
        "own_offer": own,
        "competitor_offer": dict(deepcopy(own), price=150),
    }
    return product, variant, row


@pytest.fixture(params=["raw", "bindings"])
def comparison(request):
    product, variant, row = synthetic_comparison()
    if request.param == "bindings":
        configuration = dict(
            duration_months="12",
            devices="5",
            users="2",
            edition="Pro",
            version="5.0",
            license_type="new",
            os="Linux",
        )
        row["catalog_bindings"] = {k: k for k in configuration}
        variant.params = [{"name": k, "value": v, "unit": None} for k, v in configuration.items()]
        for key, url in (("own_offer", variant.url), ("competitor_offer", row["source_url"])):
            row[key].update(name=variant.name, configuration=deepcopy(configuration))
            row[key]["source"] = {
                "source_url": url,
                "checked_at": NOW.isoformat(),
                "authorized": True,
                "status": "ok",
            }
    return product, variant, row


def test_complete_control_supports_only_named_dated_saving(comparison):
    product, variant, row = comparison
    badges = badges_for_variant(product, variant, prices=[row], now=NOW)
    assert len(badges) == 1
    assert badges[0]["label"] == ("На 26.11.2026 дешевле предложения Synthetic audit store на 50 ₽")
    assert badges[0]["source"] == row["source_url"]
    assert badges[0]["date"] == NOW.isoformat()
    assert badges[0]["evidence_status"] == "dated_comparison"


@pytest.mark.parametrize("field,value", [("currency", "USD"), ("users", 3)])
def test_agreeing_captures_cannot_override_selected_currency_or_seats(comparison, field, value):
    product, variant, row = comparison
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer[field] = value
    assert badges_for_variant(product, variant, prices=[row], now=NOW) == []


def test_sibling_article_cannot_be_relabelled_as_selected_sku(comparison):
    product, variant, row = comparison
    sibling = deepcopy(variant)
    sibling.sku, sibling.vendor_code = "synthetic-sibling", "SYNTHETIC-SIBLING"
    sibling.url = "https://example.invalid/sibling"
    product.variants.append(sibling)
    # All terms/prices still match and the article exists in this product, but
    # it belongs to another selected SKU. This is stronger than an absent SKU.
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["article"] = sibling.vendor_code
    assert badges_for_variant(product, variant, prices=[row], now=NOW) == []


@pytest.mark.parametrize("key", ["own_offer", "competitor_offer"])
@pytest.mark.parametrize("offset,valid", [(0, True), (1, False), (-1, True)])
def test_each_capture_24h_boundary_in_another_timezone(key, offset, valid):
    product, variant, row = synthetic_comparison()
    # A fresh row cannot refresh an older underlying observation. +03:00 is
    # deliberate: validation must compare instants rather than calendar dates.
    stamp = NOW - timedelta(hours=24, microseconds=offset)
    row[key]["source"] = {
        "source_url": variant.url if key == "own_offer" else row["source_url"],
        "checked_at": stamp.astimezone(timezone(timedelta(hours=3))).isoformat(),
        "authorized": True,
        "status": "ok",
    }
    badges = badges_for_variant(product, variant, prices=[row], now=NOW)
    assert bool(badges) is valid


@pytest.mark.parametrize("field,value", [("version", "5.0"), ("license_type", "Новая лицензия")])
def test_real_sku_configuration_is_not_overridden(field, value):
    products = parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")
    product = next(p for p in products if p.product_key == "group:121231")
    variant = next(v for v in product.variants if v.sku == "482091")
    # These are genuine fields, unchanged from the committed feed fixture.
    actual = {p["name"]: p["value"] for p in variant.params}
    assert actual["Версия"] == "Орел"
    assert actual["Тип лицензии"] == "Техподдержка"
    assert variant.price == 12600 and variant.available
    _, _, row = synthetic_comparison()
    terms = deepcopy(row["own_offer"])
    for key in ("article", "currency", "price"):
        terms.pop(key)
    # Unknown commercial conditions are invented ONLY for this adversarial
    # control. They do not establish a genuine tax, stock or competitor claim.
    variant.raw_fields["commercial_configuration"] = terms
    configuration = {"version": "Орел", "license_type": "Техподдержка"}
    variant.raw_fields["commercial_configuration"].update(configuration)
    row.update(product_key=product.product_key, sku=variant.sku)
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer.update(article=variant.vendor_code, currency=variant.currency)
        offer["configuration"] = deepcopy(configuration)
    row["own_offer"]["price"] = variant.price
    row["competitor_offer"]["price"] = variant.price + 50
    assert len(badges_for_variant(product, variant, prices=[row], now=NOW)) == 1
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["configuration"][field] = value
    assert badges_for_variant(product, variant, prices=[row], now=NOW) == []
