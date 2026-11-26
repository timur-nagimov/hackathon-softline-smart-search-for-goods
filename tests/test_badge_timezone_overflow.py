"""Synthetic temporal controls on copied genuine SKU identity; no live claims."""

import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta, timezone

import pytest

from search import project_path
from search.badges import badges_for_variant, load_badges, selected_feed_badges
from search.feed import parse_feed

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)
OVERFLOWS = (
    "0001-01-01T00:00:00+14:00",
    "9999-12-31T23:59:59-14:00",
    "0001-01-01T00:00:00.000001+00:01",
    "9999-12-31T23:59:59.999999-00:01",
)


@pytest.fixture(scope="module")
def catalogue():
    path = project_path("tests/fixtures/feed_sample.xml")
    original = path.read_bytes()
    products = parse_feed(path)
    yield products
    assert path.read_bytes() == original


@pytest.fixture
def evidence(catalogue):
    product = deepcopy(next(p for p in catalogue if p.variants[0].sku == "205812"))
    variant = product.variants[0]
    conditions = dict(
        tax="VAT included", delivery="physical", region="RU", customer="business",
        membership="public", quantity="one", combinability="standalone",
    )
    configuration = dict(
        duration_months="not_applicable", devices=1, users=1,
        tax=conditions["tax"], availability="in_stock", conditions=conditions,
    )
    # Only copied in-memory data receives these explicitly synthetic purchase terms.
    variant.raw_fields["commercial_configuration"] = deepcopy(configuration)
    own = dict(configuration, article=variant.vendor_code, currency=variant.currency,
               price=variant.price)
    price = dict(
        product_key=product.product_key, sku=variant.sku, store="Synthetic store",
        source_url="https://example.org/synthetic-price", checked_at=NOW.isoformat(),
        own_offer=own, competitor_offer=dict(deepcopy(own), price=variant.price + 100),
    )
    for offer, url in ((own, variant.url), (price["competitor_offer"], price["source_url"])):
        offer["source"] = dict(
            source_url=url, checked_at=NOW.isoformat(), status="ok", authorized=True,
        )
    promo = dict(
        product_key=product.product_key, sku=variant.sku,
        source_url="https://example.org/synthetic-promo", title="Synthetic control",
        checked_at=NOW.isoformat(), starts_at=(NOW - timedelta(days=1)).isoformat(),
        ends_at=(NOW + timedelta(days=1)).isoformat(),
    )
    return product, variant, price, promo


@pytest.fixture(params=["direct", "files"])
def invoke(request, tmp_path):
    def run(product, variant, price=None, promo=None, now=NOW):
        prices, promos = ([price] if price else []), ([promo] if promo else [])
        original = deepcopy((product.to_dict(), prices, promos))
        if request.param == "direct":
            result = badges_for_variant(product, variant, prices=prices, promos=promos, now=now)
        else:
            paths = {tmp_path / "prices.json": prices, tmp_path / "promos.json": promos}
            for path, rows in paths.items():
                path.write_text(json.dumps(rows), encoding="utf-8")
            before = {p: p.read_bytes() for p in paths}
            result = load_badges(product, variant, tmp_path, now=now)
            assert {p: p.read_bytes() for p in paths} == before
        assert (product.to_dict(), prices, promos) == original
        return result
    return run


@pytest.mark.parametrize("stamp", OVERFLOWS)
@pytest.mark.parametrize("field", [
    "promo.checked_at", "promo.starts_at", "promo.ends_at", "price.checked_at",
    "price.own_offer.source.checked_at", "price.competitor_offer.source.checked_at",
])
def test_unrepresentable_observations_hide_only_unsupported_badge(evidence, invoke, stamp, field):
    product, variant, price, promo = evidence
    baseline = invoke(product, variant, price, promo)
    assert len(baseline) == 2
    kind, *keys = field.split(".")
    target = promo if kind == "promo" else price
    for key in keys[:-1]:
        target = target[key]
    target[keys[-1]] = stamp
    expected = [b for b in baseline if b["evidence_status"] == (
        "dated_comparison" if kind == "promo" else "dated_snapshot"
    )]
    assert invoke(product, variant, price, promo) == expected


@pytest.mark.parametrize(
    "offset", [timedelta(hours=14), -timedelta(hours=12), timedelta(minutes=1)]
)
def test_equivalent_offsets_preserve_dates(evidence, invoke, offset):
    product, variant, price, promo = evidence
    baseline = invoke(product, variant, price, promo)
    tz = timezone(offset)
    for target in (price, price["own_offer"]["source"], price["competitor_offer"]["source"], promo):
        target["checked_at"] = NOW.astimezone(tz).isoformat()
    for key in ("starts_at", "ends_at"):
        promo[key] = datetime.fromisoformat(promo[key]).astimezone(tz).isoformat()
    result = invoke(product, variant, price, promo)
    assert [(b["label"], b["date"], b["source"]) for b in result] == [
        (b["label"], b["date"], b["source"]) for b in baseline
    ]


@pytest.mark.parametrize("age,eligible", [
    (timedelta(hours=24), True),
    (timedelta(hours=24, microseconds=1), False),
    (timedelta(microseconds=-1), False),
])
def test_freshness_boundaries(evidence, invoke, age, eligible):
    product, variant, price, promo = evidence
    price["checked_at"] = promo["checked_at"] = (NOW - age).isoformat()
    assert len(invoke(product, variant, price, promo)) == (2 if eligible else 0)


@pytest.mark.parametrize("field,delta,eligible", [
    ("starts_at", 0, True), ("starts_at", 1, False),
    ("ends_at", 0, True), ("ends_at", -1, False),
])
def test_promo_interval_boundaries(evidence, invoke, field, delta, eligible):
    product, variant, _, promo = evidence
    promo[field] = (NOW + timedelta(microseconds=delta)).isoformat()
    assert bool(invoke(product, variant, promo=promo)) is eligible


@pytest.mark.parametrize("stamp", OVERFLOWS)
def test_feed_overflow_is_unusable_provenance(catalogue, invoke, stamp):
    product = deepcopy(next(p for p in catalogue if p.product_key == "group:165034"))
    variant = next(v for v in product.variants if v.sku == "195981")
    product.raw_fields["catalog_date"] = stamp
    badge, = invoke(product, variant)
    # Legacy price-only proof remains; new selected-SKU claims require usable dates.
    assert badge["evidence_status"] == "feed"
    assert badge["date"] is None
    assert selected_feed_badges(product, variant, now=NOW) == []


@pytest.mark.parametrize("stamp,expected", [
    ("0001-01-01T14:00:00+14:00", "0001-01-01"),
    ("2026-11-25T23:30:00-03:00", "2026-11-25"),
    ("2026-11-26T15:00:00+03:00", "2026-11-26"),
    ("2026-11-26T15:00:00.000001+03:00", None),
])
def test_feed_keeps_original_calendar_day(catalogue, invoke, stamp, expected):
    product = deepcopy(next(p for p in catalogue if p.product_key == "group:165034"))
    variant = next(v for v in product.variants if v.sku == "195981")
    product.raw_fields["catalog_date"] = stamp
    badge, = invoke(product, variant)
    assert badge["date"] == expected


@pytest.mark.parametrize("stamp", OVERFLOWS)
def test_naive_feed_date_cannot_use_unrepresentable_clock(catalogue, invoke, stamp):
    product = deepcopy(next(p for p in catalogue if p.product_key == "group:165034"))
    variant = next(v for v in product.variants if v.sku == "195981")
    now = datetime.fromisoformat(stamp)
    badge, = invoke(product, variant, now=now)
    assert badge["date"] is None
    assert selected_feed_badges(product, variant, now=now) == []


@pytest.mark.parametrize("stamp", [
    "0001-01-01T14:00:00+14:00",
    "9999-12-31T09:59:59.999999-14:00",
])
def test_representable_extreme_instants_remain_eligible(evidence, invoke, stamp):
    product, variant, price, promo = evidence
    now = datetime.fromisoformat(stamp).astimezone(UTC)
    for target in (price, price["own_offer"]["source"], price["competitor_offer"]["source"], promo):
        target["checked_at"] = stamp
    promo["starts_at"] = promo["ends_at"] = stamp
    badges = invoke(product, variant, price, promo, now=now)
    assert len(badges) == 2
    assert all(b["date"] == now.isoformat() for b in badges)
