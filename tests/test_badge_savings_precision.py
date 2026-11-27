"""Independent synthetic observations; these are never real competitor claims."""

import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from search.badges import badges_for_variant, load_badges
from search.models import Product, Variant

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


def synthetic_comparison(own, competitor, currency="RUR"):
    terms = {
        "tax": "VAT included",
        "delivery": "digital",
        "region": "RU",
        "customer": "business",
        "membership": "public",
        "quantity": "one",
        "combinability": "standalone",
    }
    configuration = {
        "duration_months": 12,
        "devices": 5,
        "users": 5,
        "tax": "VAT included",
        "availability": "in_stock",
        "conditions": terms,
    }
    variant = Variant(
        "precision-sku", "Synthetic decimal licence", "https://example.org/precision",
        price=own, currency=currency, available=True, vendor_code="SYNTHETIC-DECIMAL",
        raw_fields={"commercial_configuration": deepcopy(configuration)},
    )
    product = Product("group:synthetic-decimal", "Synthetic decimal", variants=[variant])
    offer = {
        **configuration, "article": variant.vendor_code, "currency": currency, "price": own,
    }
    row = {
        "product_key": product.product_key,
        "sku": variant.sku,
        "store": "Synthetic decimal store",
        "source_url": "https://example.org/synthetic-competitor",
        "checked_at": NOW.isoformat(),
        "own_offer": deepcopy(offer),
        "competitor_offer": {**deepcopy(offer), "price": competitor},
    }
    return product, variant, row


@pytest.mark.parametrize(
    "own,competitor,expected,text",
    [
        (100, 8325352.9, 8325252.9, "8325252.9"),
        (0.1, 17.17, 17.07, "17.07"),
        (17.17, 17.18, 0.01, "0.01"),
        (0.1, 0.3, 0.2, "0.2"),
        (1e-9, 3e-9, 2e-9, "0.000000002"),
        (100, 8325352900, 8325352800, "8325352800"),
        (100, 8325352900.0, 8325352800, "8325352800"),
        (1, 1234567890123456789012345678900,
         1234567890123456789012345678899, "1234567890123456789012345678899"),
    ],
)
@pytest.mark.parametrize("currency,unit", [("RUR", "₽"), ("RUB", "₽"), ("USD", "USD")])
def test_exact_savings_and_unchanged_evidence(own, competitor, expected, text, currency, unit):
    product, variant, row = synthetic_comparison(own, competitor, currency)
    before = deepcopy((product.to_dict(), row))
    badges = badges_for_variant(product, variant, prices=[row], now=NOW)
    assert len(badges) == 1
    badge = badges[0]
    assert badge["label"] == (
        f"На 26.11.2026 дешевле предложения Synthetic decimal store на {text} {unit}"
    )
    assert type(badge["delta"]) in (int, float)
    assert badge["delta"] == expected
    assert json.loads(json.dumps(badge, allow_nan=False))["delta"] == expected
    assert badge["source"] == row["source_url"]
    assert badge["date"] == row["checked_at"]
    assert badge["store"] == row["store"]
    assert badge["evidence_status"] == "dated_comparison"
    assert badge["conditions"] == row
    assert (product.to_dict(), row) == before


@pytest.mark.parametrize("competitor", [17.17, 0.1])
def test_competitor_must_be_dearer(competitor):
    product, variant, row = synthetic_comparison(17.17, competitor)
    before = deepcopy((product.to_dict(), row))
    assert badges_for_variant(product, variant, prices=[row], now=NOW) == []
    assert (product.to_dict(), row) == before


@pytest.mark.parametrize(
    "mutation", ["stale", "sku", "currency", "article", "conditions", "own-price"]
)
def test_decimal_prices_do_not_bypass_eligibility(mutation):
    product, variant, row = synthetic_comparison(0.1, 17.17)
    if mutation == "stale":
        row["checked_at"] = (NOW - timedelta(hours=25)).isoformat()
    elif mutation == "sku":
        row["sku"] = "another-sku"
    elif mutation == "currency":
        row["competitor_offer"]["currency"] = "USD"
    elif mutation == "article":
        row["competitor_offer"]["article"] = "another-article"
    elif mutation == "conditions":
        row["competitor_offer"]["conditions"].pop("delivery")
    else:
        row["own_offer"]["price"] = 0.2
    before = deepcopy((product.to_dict(), row))
    assert badges_for_variant(product, variant, prices=[row], now=NOW) == []
    assert (product.to_dict(), row) == before


def test_file_adapter_preserves_synthetic_source_bytes(tmp_path):
    product, variant, row = synthetic_comparison(100, 8325352.9)
    source = json.dumps([row], ensure_ascii=False, indent=3).encode()
    path = tmp_path / "prices.json"
    path.write_bytes(source)
    badge, = load_badges(product, variant, tmp_path, now=NOW)
    assert badge["delta"] == 8325252.9
    assert "8325252.9 ₽" in badge["label"]
    assert path.read_bytes() == source
