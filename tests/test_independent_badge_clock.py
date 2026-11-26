"""Independent clock audit: genuine copied identity, synthetic commercial terms only."""

import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta, timezone
from hashlib import sha256

import pytest

from search import project_path
from search.badges import badges_for_variant, load_badges
from search.feed import parse_feed

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)
MISSING = object()


@pytest.fixture(scope="module")
def genuine_product():
    path = project_path("tests/fixtures/feed_sample.xml")
    original_bytes = path.read_bytes()
    product = next(
        p for p in parse_feed(path)
        if p.product_key == "url:https://store.softline.ru/terramaster/t9-500-pro-542149/"
    )
    original_product = product.to_dict()
    yield product
    assert product.to_dict() == original_product
    assert path.read_bytes() == original_bytes


@pytest.fixture
def evidence(genuine_product):
    product = deepcopy(genuine_product)
    variant = next(v for v in product.variants if v.sku == "542149")
    # These are synthetic controls, not observations of the genuine NAS or store.
    terms = {
        "duration_months": "not_applicable", "devices": 1, "users": 1,
        "tax": "VAT included", "availability": "in_stock",
        "conditions": {
            "tax": "VAT included", "delivery": "physical", "region": "RU",
            "customer": "business", "membership": "public", "quantity": "one",
            "combinability": "standalone",
        },
    }
    variant.raw_fields["commercial_configuration"] = deepcopy(terms)
    own = {
        **deepcopy(terms), "article": variant.vendor_code, "price": variant.price,
        "currency": variant.currency,
        "source": {
            "checked_at": NOW.isoformat(), "source_url": variant.url,
            "authorized": True, "status": "ok",
        },
    }
    other = deepcopy(own)
    other["price"] += 100
    other["source"]["source_url"] = "https://example.org/synthetic-competitor"
    price = {
        "product_key": product.product_key, "sku": variant.sku,
        "store": "Synthetic clock control", "source_url": other["source"]["source_url"],
        "checked_at": NOW.isoformat(), "own_offer": own, "competitor_offer": other,
    }
    promo = {
        "product_key": product.product_key, "sku": variant.sku,
        "source_url": "https://example.org/synthetic-specials", "title": "Synthetic clock control",
        "checked_at": NOW.isoformat(), "starts_at": "2026-11-25T00:00:00Z",
        "ends_at": "2026-11-27T00:00:00Z",
    }
    return product, variant, price, promo


@pytest.fixture(params=["direct", "files"])
def invoke(request, tmp_path):
    def call(product, variant, *, prices=(), promos=(), now=NOW):
        before = deepcopy((product.to_dict(), prices, promos))
        paths = [tmp_path / "prices.json", tmp_path / "promos.json"]
        for path, rows in zip(paths, (prices, promos), strict=True):
            path.write_text(json.dumps(list(rows)), encoding="utf-8")
        digests = [sha256(path.read_bytes()).hexdigest() for path in paths]
        try:
            if request.param == "direct":
                return badges_for_variant(product, variant, prices=prices, promos=promos, now=now)
            return load_badges(product, variant, tmp_path, now=now)
        finally:
            assert (product.to_dict(), prices, promos) == before
            assert [sha256(path.read_bytes()).hexdigest() for path in paths] == digests

    return call


@pytest.mark.parametrize("clock", [NOW, NOW.astimezone(timezone(timedelta(hours=-7)))])
@pytest.mark.parametrize("stamp", [
    "2026-11-25T12:00:00Z", "2026-11-25T15:00:00+03:00",
    "2026-11-25T05:00:00-07:00", "2026-11-26T02:00:00+14:00",
])
def test_equivalent_instants_at_inclusive_24h(evidence, invoke, stamp, clock):
    product, variant, price, promo = evidence
    price["checked_at"] = promo["checked_at"] = stamp
    price["own_offer"]["source"]["checked_at"] = stamp
    price["competitor_offer"]["source"]["checked_at"] = stamp
    badges = invoke(product, variant, prices=[price], promos=[promo], now=clock)
    assert [b["evidence_status"] for b in badges] == ["dated_snapshot", "dated_comparison"]
    assert all(b["date"] == "2026-11-25T12:00:00+00:00" for b in badges)
    assert all(b["conditions"]["checked_at"] == stamp for b in badges)
    assert badges[1]["delta"] == 100
    assert badges[1]["conditions"]["own_offer"]["source"]["checked_at"] == stamp


@pytest.mark.parametrize("location", ["price", "own", "competitor", "promo"])
@pytest.mark.parametrize("stamp,eligible", [
    ("2026-11-25T12:00:00Z", True),
    ("2026-11-25T11:59:59.999999Z", False),
    ("2026-11-26T12:00:00.000001Z", False),
    ("2026-11-26T12:00:00Z", True),
    ("2026-11-26T12:00:00", False), ("2026-11-26", False),
    ("2026-02-29T12:00:00Z", False), ("not-a-date", False),
    (None, False), (123, False), (MISSING, False),
])
def test_each_observation_clock_is_gated(evidence, invoke, location, stamp, eligible):
    product, variant, price, promo = evidence
    target = {"price": price, "own": price["own_offer"]["source"],
              "competitor": price["competitor_offer"]["source"], "promo": promo}[location]
    if stamp is MISSING:
        target.pop("checked_at")
    else:
        target["checked_at"] = stamp
    kwargs = {"promos": [promo]} if location == "promo" else {"prices": [price]}
    badges = invoke(product, variant, **kwargs)
    assert len(badges) == int(eligible)


@pytest.mark.parametrize("starts,ends,eligible", [
    ("2026-11-26T15:00:00+03:00", "2026-11-27T00:00:00Z", True),
    ("2026-11-26T12:00:00.000001Z", "2026-11-27T00:00:00Z", False),
    ("2026-11-25T00:00:00Z", "2026-11-26T05:00:00-07:00", True),
    ("2026-11-25T00:00:00Z", "2026-11-26T11:59:59.999999Z", False),
    ("2026-11-26T12:00:00Z", "2026-11-26T12:00:00Z", True),
    ("2026-11-27T00:00:00Z", "2026-11-25T00:00:00Z", False),
    (None, "2026-11-27T00:00:00Z", False),
    ("2026-11-25T00:00:00Z", "2026-11-26", False),
])
def test_promotion_endpoints(evidence, invoke, starts, ends, eligible):
    product, variant, _, promo = evidence
    promo.update(starts_at=starts, ends_at=ends)
    assert len(invoke(product, variant, promos=[promo])) == int(eligible)


@pytest.mark.parametrize("stamp,eligible", [
    ("2024-02-29T00:00:00Z", True),
    ("2024-02-29T05:30:00+05:30", True),
    ("2024-02-28T23:59:59.999999Z", False),
])
def test_leap_day_24h_rollover(evidence, invoke, stamp, eligible):
    product, variant, price, promo = evidence
    price["checked_at"] = promo["checked_at"] = stamp
    for offer in (price["own_offer"], price["competitor_offer"]):
        offer["source"]["checked_at"] = "2024-03-01T00:00:00Z"
    promo.update(starts_at="2024-02-29T00:00:00Z", ends_at="2024-03-01T00:00:00Z")
    badges = invoke(product, variant, prices=[price], promos=[promo],
                    now=datetime(2024, 3, 1, tzinfo=UTC))
    assert len(badges) == 2 * int(eligible)


@pytest.mark.parametrize("stamp", [
    "0001-01-01T00:00:00+14:00", "9999-12-31T23:59:59-14:00",
])
@pytest.mark.parametrize("location", ["price", "own", "competitor", "promo", "start", "end"])
def test_unrepresentable_utc_observation_is_hidden(evidence, invoke, stamp, location):
    """Strict regression: unusable dates must suppress evidence rather than crash."""
    product, variant, price, promo = evidence
    target, field = {
        "price": (price, "checked_at"), "own": (price["own_offer"]["source"], "checked_at"),
        "competitor": (price["competitor_offer"]["source"], "checked_at"),
        "promo": (promo, "checked_at"), "start": (promo, "starts_at"),
        "end": (promo, "ends_at"),
    }[location]
    target[field] = stamp
    kwargs = {"prices": [price]} if location in {"price", "own", "competitor"} else {
        "promos": [promo]
    }
    assert invoke(product, variant, **kwargs) == []
