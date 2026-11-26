"""Observation dates belong to the evidence, including when the catalogue is replayed."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.badges import badges_for_variant
from search.feed import parse_feed
from search.models import Product, Variant

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


def test_genuine_search_badge_keeps_feed_date_when_replayed(monkeypatch):
    class QueryDay(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW.astimezone(tz) if tz else NOW.replace(tzinfo=None)

    monkeypatch.setattr("search.badges.datetime", QueryDay)
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    product = next(p for p in products if p.product_key == "group:165034")
    variant = next(v for v in product.variants if v.sku == "195981")
    assert product.raw_fields["catalog_date"] == "2026-11-25 14:12"
    with TestClient(create_app(products=products)) as client:
        response = client.get("/search", params={"q": "Microsoft 365 Family (для семьи)"})
    assert response.status_code == 200
    card = next(c for c in response.json()["results"] if c["product_key"] == product.product_key)
    assert card["selected_sku"] == variant.sku
    feed_badge = next(b for b in card["badges"] if b["evidence_status"] == "feed")
    assert feed_badge["date"] == "2026-11-25"
    assert feed_badge["source"] == variant.url
    assert feed_badge["conditions"] == {"sku": "195981", "price": 11250, "oldprice": 12362}
    for query_time in (NOW, datetime(2027, 12, 1, tzinfo=UTC)):
        badges = badges_for_variant(product, variant, now=query_time)
        assert next(b for b in badges if b["evidence_status"] == "feed") == feed_badge


@pytest.fixture
def discounted_product():
    variant = Variant("offer-1", "Test licence", "https://example.org/offer", price=6, oldprice=9)
    return Product("group:test", "Test product", variants=[variant])


@pytest.mark.parametrize(
    ("raw_fields", "expected_date"),
    [
        ({}, None),
        ({"catalog_date": None}, None),
        ({"catalog_date": 20261125}, None),
        ({"catalog_date": "2026-02-30 14:12"}, None),
        ({"catalog_date": "2026-11-25oops"}, None),
        ({"catalog_date": "2026-11-27"}, None),
        ({"catalog_date": "2026-11-25"}, "2026-11-25"),
        ({"catalog_date": "2026-11-26 11:59"}, "2026-11-26"),
        ({"catalog_date": "2026-11-25T23:30:00-03:00"}, "2026-11-25"),
        ({"catalog_date": "2026-11-26T00:30:00+03:00"}, "2026-11-26"),
        ({"catalog_date": "2026-11-26T15:00:01+03:00"}, None),
    ],
)
def test_discount_keeps_price_evidence_even_without_a_usable_date(
    discounted_product, raw_fields, expected_date
):
    product = discounted_product
    product.raw_fields.update(raw_fields)
    variant = product.variants[0]
    badge, = badges_for_variant(product, variant, now=NOW)
    assert badge["evidence_status"] == "feed"
    assert badge["source"] == variant.url
    assert badge["conditions"] == {"sku": variant.sku, "price": 6, "oldprice": 9}
    assert badge["date"] == expected_date


@pytest.mark.parametrize(
    ("checked", "ends", "eligible"),
    [
        ("2026-11-25T15:00:00+03:00", "2026-11-27T00:00:00Z", True),
        ("2026-11-25T14:59:59+03:00", "2026-11-27T00:00:00Z", False),
        ("2026-11-26T12:00:01Z", "2026-11-27T00:00:00Z", False),
        ("2026-11-26T11:00:00Z", "2026-11-26T11:59:59Z", False),
    ],
    ids=["exactly-24h-offset", "24h-plus-one-second", "future-observation", "expired-promotion"],
)
def test_promotion_needs_both_a_fresh_observation_and_an_active_interval(
    discounted_product, checked, ends, eligible
):
    product = discounted_product
    product.raw_fields["catalog_date"] = "2026-06-01"
    variant = product.variants[0]
    promo = {
        "product_key": product.product_key, "sku": variant.sku,
        "source_url": "https://example.org/specials", "title": "Synthetic promotion",
        "checked_at": checked, "starts_at": "2026-11-01T00:00:00Z", "ends_at": ends,
    }
    badges = badges_for_variant(product, variant, promos=[promo], now=NOW)
    by_kind = {b["evidence_status"]: b for b in badges}
    assert by_kind["feed"]["date"] == "2026-06-01"
    assert ("dated_snapshot" in by_kind) is eligible
    if eligible:
        assert by_kind["dated_snapshot"]["date"] == "2026-11-25T12:00:00+00:00"
        assert by_kind["dated_snapshot"]["source"] == promo["source_url"]
