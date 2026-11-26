"""Genuine fixture API regressions; edited dates below are synthetic controls."""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
import yaml
from fastapi.testclient import TestClient

from search import api as api_module
from search import project_path
from search.feed import parse_feed
from search.models import Product, Variant
from search.recommend import recommend

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.mark.parametrize(
    "query,source_key",
    [
        ("Adobe Acrobat Standard", "group:437"),
        ("Stimulsoft PDF Forms", "group:378725"),
        ("Microsoft Office Outlook for Mac 2021", "group:162269"),
    ],
)
def test_real_search_preserves_catalogue_observations(products, monkeypatch, query, source_key):
    catalog = {p.product_key: p for p in products}
    source = catalog[source_key]
    before = deepcopy(products)
    responses = []
    for clock in (
        datetime(2026, 11, 25, 23, tzinfo=UTC),
        NOW,
        datetime(2032, 2, 29, 18, tzinfo=UTC),
    ):

        def dated_recommend(*args, _clock=clock, **kwargs):
            return recommend(*args, **kwargs, now=_clock)

        monkeypatch.setattr(api_module, "recommend", dated_recommend)
        with TestClient(api_module.create_app(products=products)) as client:
            response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        cards = response.json()["recommendations"]
        assert cards
        for card in cards:
            target = catalog[card["product_key"]]
            assert card["evidence_status"] == "catalog_category"
            assert card["date"] == card["provenance"]["verified_on"] == "2026-11-25"
            observations = card["provenance"]["catalog_observations"]
            for role, product in (("source", source), ("target", target)):
                observed = observations[role]
                assert observed["product_key"] == product.product_key
                assert observed["catalog_date"] == product.raw_fields["catalog_date"]
                assert observed["date"] == "2026-11-25"
                variant = next(v for v in product.variants if v.sku == observed["sku"])
                assert observed["url"] == variant.url
            assert card["source"] == observations["source"]["url"]
            selected = next(v for v in target.variants if v.sku == card["selected_sku"])
            assert (card["price"], card["url"]) == (selected.price, selected.url)
            assert observations["target"]["sku"] == selected.sku
            assert card["compatibility_badge_eligible"] is False
            assert card["section"] == "Альтернатива"
            assert "эквивалентность не подтверждена" in card["caveat"]
        responses.append(cards)
    assert responses[0] == responses[1] == responses[2]
    assert products == before


@pytest.fixture
def synthetic_catalog():
    """Synthetic observations and SKU data, never asserted as real evidence."""

    def product(key, available):
        return Product(
            key,
            key,
            category_ids=["synthetic:forms"],
            available=available,
            raw_fields={"catalog_date": "2024-02-29 13:37"},
            variants=[
                Variant(
                    key + ":sku",
                    key,
                    "https://example.org/" + key,
                    available=available,
                    price=1234.5 if available else None,
                    params=[{"name": "ОС", "value": "Linux", "unit": None}],
                )
            ],
        )

    return [product("synthetic:unavailable", False), product("synthetic:target", True)]


@pytest.mark.parametrize("role", [0, 1])
@pytest.mark.parametrize(
    "value,observed",
    [
        (None, None),
        ("", None),
        ("not a date", None),
        ("2026-02-29", None),
        ("20261125", None),
        (20261125, None),
        ({"date": "2026-11-25"}, None),
        ("2031-12-31", None),
        ("2026-11-26T12:00:01Z", None),
        ("2024-03-01 00:00", "2024-03-01"),
    ],
)
def test_unknown_or_differing_dates_are_explicit(
    synthetic_catalog,
    tmp_path,
    role,
    value,
    observed,
):
    synthetic_catalog[role].raw_fields["catalog_date"] = value
    before = deepcopy(synthetic_catalog)
    (card,) = recommend(
        "synthetic", synthetic_catalog, [synthetic_catalog[0].product_key], tmp_path, now=NOW
    )
    assert card["date"] is None
    assert card["provenance"]["verified_on"] is None
    assert "Дата общего наблюдения каталога неизвестна" in card["explanation"]
    observations = card["provenance"]["catalog_observations"]
    changed = observations[("source", "target")[role]]
    assert changed["catalog_date"] == value
    assert changed["date"] == observed
    assert observations[("target", "source")[role]]["date"] == "2024-02-29"
    assert card["price"] == 1234.5
    assert card["url"] == synthetic_catalog[1].variants[0].url
    assert synthetic_catalog == before


def test_absent_dates_never_become_clock_dates(synthetic_catalog, tmp_path):
    for product in synthetic_catalog:
        product.raw_fields.pop("catalog_date")
    for clock in (NOW, datetime(2040, 1, 1, tzinfo=UTC)):
        (card,) = recommend(
            "synthetic", synthetic_catalog, [synthetic_catalog[0].product_key], tmp_path, now=clock
        )
        assert card["date"] is None
        assert all(
            o["catalog_date"] is None and o["date"] is None
            for o in card["provenance"]["catalog_observations"].values()
        )


def test_clock_before_observations_marks_date_unknown_without_rewriting_raw(
    synthetic_catalog,
    tmp_path,
):
    (card,) = recommend(
        "synthetic",
        synthetic_catalog,
        [synthetic_catalog[0].product_key],
        tmp_path,
        now=datetime(2024, 2, 28, tzinfo=UTC),
    )
    assert card["date"] is None
    assert all(
        o["catalog_date"] == "2024-02-29 13:37" and o["date"] is None
        for o in card["provenance"]["catalog_observations"].values()
    )


def test_target_without_variants_is_still_omitted(synthetic_catalog, tmp_path):
    synthetic_catalog[1].variants = []
    assert (
        recommend(
            "synthetic", synthetic_catalog, [synthetic_catalog[0].product_key], tmp_path, now=NOW
        )
        == []
    )


@pytest.mark.parametrize("value", ["2024-02-29", "2024-02-29T13:37:42+03:00"])
def test_valid_same_day_observations_keep_raw_timestamps(synthetic_catalog, tmp_path, value):
    synthetic_catalog[1].raw_fields["catalog_date"] = value
    (card,) = recommend(
        "synthetic", synthetic_catalog, [synthetic_catalog[0].product_key], tmp_path, now=NOW
    )
    assert card["date"] == "2024-02-29"
    assert card["provenance"]["catalog_observations"]["target"]["catalog_date"] == value


def test_nested_observations_and_cards_are_owned_snapshots(synthetic_catalog, tmp_path):
    synthetic_catalog[0].raw_fields["catalog_date"] = {"unexpected": ["synthetic"]}
    before = deepcopy(synthetic_catalog)
    first = recommend(
        "synthetic", synthetic_catalog, [synthetic_catalog[0].product_key], tmp_path, now=NOW
    )
    baseline = deepcopy(first)
    first[0]["provenance"]["catalog_observations"]["source"]["catalog_date"]["unexpected"].append(
        "caller edit"
    )
    first[0]["category"].append("caller edit")
    first[0]["provenance"]["category"].append("caller edit")
    first[0]["variants"][0]["params"][0]["value"] = "caller edit"
    assert synthetic_catalog == before
    assert (
        recommend(
            "synthetic", synthetic_catalog, [synthetic_catalog[0].product_key], tmp_path, now=NOW
        )
        == baseline
    )


def test_curated_dates_remain_independent_and_snapshot_isolated(synthetic_catalog, tmp_path):
    source, target = synthetic_catalog
    source.available = True
    source.raw_fields["catalog_date"] = "malformed"
    target.raw_fields["catalog_date"] = "2099-01-01"
    row = {
        "id": "synthetic:curated",
        "source": source.product_key,
        "target": target.product_key,
        "type": "alternative",
        "direction": "source_to_target",
        "reason": "Synthetic functional alternative",
        "caveat": "Check suitability",
        "source_url": "https://example.org/dated-evidence",
        "verified_on": "2025-06-17",
        "verified_by": "synthetic test",
        "evidence_status": "functional_alternative",
        "category": ["synthetic:category"],
        "details": {"notes": ["supplied"]},
    }
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({"entries": [row]}))
    before = deepcopy(synthetic_catalog)
    for clock in (NOW, datetime(2032, 2, 29, tzinfo=UTC)):
        (card,) = recommend(
            "synthetic", synthetic_catalog, [source.product_key], tmp_path, now=clock
        )
        assert card["date"] == row["verified_on"]
        assert card["source"] == row["source_url"]
        assert card["provenance"] == row
        assert (card["selected_sku"], card["price"], card["url"]) == (
            target.variants[0].sku,
            target.variants[0].price,
            target.variants[0].url,
        )
        card["provenance"]["details"]["notes"].append("caller edit")
        card["category"].append("caller edit")
        card["variants"][0]["params"][0]["value"] = "caller edit"
    assert synthetic_catalog == before
    assert yaml.safe_load((tmp_path / "relations.yaml").read_text())["entries"] == [row]
    assert (
        recommend(
            "synthetic",
            synthetic_catalog,
            [source.product_key],
            tmp_path,
            now=datetime(2025, 6, 16, tzinfo=UTC),
        )
        == []
    )


def test_curated_compatibility_keeps_its_independent_active_interval(synthetic_catalog, tmp_path):
    source, target = synthetic_catalog
    source.available = True
    row = {
        "source": source.product_key,
        "target": target.product_key,
        "type": "compatible_with",
        "direction": "source_to_target",
        "reason": "Synthetic certificate",
        "caveat": "Only this configuration",
        "source_url": "https://example.org/evidence",
        "verified_on": "2026-11-26",
        "verified_by": "synthetic test",
        "evidence_status": "verified_matrix",
        "compatibility_badge_eligible": True,
        "matrix_url": "https://example.org/matrix",
        "valid_until": "2026-11-27",
    }
    for role, product in (("source", source), ("target", target)):
        product.raw_fields["catalog_date"] = None
        row[role + "_sku"] = product.variants[0].sku
        for field, parameter, value in (
            ("version", "Версия", "7.2"),
            ("platform", "ОС", "Linux"),
            ("edition", "Редакция", "Business"),
            ("architecture", "Архитектура", "x86_64"),
        ):
            row[role + "_" + field] = value
            product.variants[0].params.append({"name": parameter, "value": value, "unit": None})
        # Avoid a duplicate OS parameter in the explicitly scoped synthetic SKU.
        product.variants[0].params.pop(0)
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({"entries": [row]}))
    (card,) = recommend(
        "synthetic", synthetic_catalog, [source.product_key], tmp_path, now=NOW,
        selected_sources={source.product_key: source.variants[0].sku},
    )
    assert card["date"] == "2026-11-26"
    assert card["provenance"] == row
    assert card["badges"][0]["date"] == row["verified_on"]
    for clock in (datetime(2026, 11, 25, tzinfo=UTC), datetime(2026, 11, 28, tzinfo=UTC)):
        assert (
            recommend(
                "synthetic", synthetic_catalog, [source.product_key], tmp_path, now=clock,
                selected_sources={source.product_key: source.variants[0].sku},
            )
            == []
        )
