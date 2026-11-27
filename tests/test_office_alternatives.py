"""Office regressions on the feed fixture with explicitly synthetic category neighbours."""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
import yaml
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.recommend import recommend

NOW = datetime(2026, 11, 27, tzinfo=UTC)
OFFICE_TARGETS = {"group:344604", "group:222227"}


@pytest.fixture(scope="module")
def office_catalog():
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    office = next(p for p in products if p.product_key == "group:391338")
    for name in (
        "Microsoft Project Professional 2024",
        "Microsoft Visio Standard 2024",
        "Microsoft Office Project 2019",
        "Microsoft Office Visio 2019",
        "Microsoft Office 365 Advanced Security Management",
        "Microsoft Office Word 2024",
    ):
        key = "synthetic:" + name
        products.append(Product(
            key, name, vendor=office.vendor, category_ids=list(office.category_ids),
            available=True,
            variants=[Variant(key, name, "https://example.org/synthetic", available=True)],
        ))
    return products


def assert_caveats(cards):
    assert cards
    for card in cards:
        assert "проверьте" in card["caveat"].casefold()
        assert card["caveat"] in card["explanation"]


@pytest.mark.parametrize("query", [
    "офис", "Microsoft Office 2019", "офис 2019", "Microsoft Office Standard 2019",
    "microsoft office", "office 365", "microsoft 365", "microsoft office 2021",
    "microsoft 365 корпоративный", "Microsoft 365 Business Basic", "word 2021", "excel",
])
def test_search_office_excludes_specialist_apps(office_catalog, query):
    before = deepcopy(office_catalog)
    with TestClient(create_app(products=office_catalog)) as client:
        response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    alternatives = [c for c in response.json()["recommendations"] if c["relation"] == "alternative"]
    assert_caveats(alternatives)
    assert not any(c["product_key"].startswith("synthetic:") for c in alternatives)
    assert all(
        any(suite in c["name"].casefold() for suite in ("office", "офис", "microsoft 365"))
        for c in alternatives
    )
    if query == "офис":
        # Home suites rank after business licences (SPEC §0), so a sourced alternative
        # can already be a relevant result; recommend never repeats a shown product.
        shown = {c["product_key"] for c in response.json()["results"] if c["relevant"]}
        functional = [c for c in alternatives if c["evidence_status"] == "functional_alternative"]
        assert OFFICE_TARGETS <= shown | {c["product_key"] for c in functional}
        assert not shown & {c["product_key"] for c in alternatives}
        # Sourced functional alternatives precede catalogue-category neighbours.
        assert functional and alternatives[:len(functional)] == functional
    assert office_catalog == before


@pytest.mark.parametrize("name", [
    "Microsoft Office 2024 для дома и бизнеса", "WPS Office",
    "Microsoft 365 корпоративный (Enterprise)",
    "Облачная платформа Microsoft 365 Business Basic",
    "Microsoft Office LTSC Professional Plus 2024",
])
def test_unsourced_office_fallback_keeps_suites(office_catalog, tmp_path, name):
    products = deepcopy(office_catalog)
    source = next(p for p in products if p.product_key == "group:161788")
    target = Product(
        "synthetic:suite", name, vendor="Synthetic vendor", category_ids=source.category_ids,
        available=True,
        variants=[Variant("suite", name, "https://example.org/suite", available=True)],
    )
    products.insert(0, target)
    cards = recommend("Microsoft Office 2019", products, [source.product_key], tmp_path, now=NOW)
    assert "synthetic:suite" in {c["product_key"] for c in cards}
    assert not any(c["product_key"].startswith("synthetic:Microsoft") for c in cards)
    assert_caveats(cards)


@pytest.mark.parametrize("source_key", [
    "group:65743", "group:65824", "group:107777", "group:162037", "group:162090",
])
def test_each_office_category_source_cannot_bypass_function_guard(
    office_catalog, tmp_path, source_key,
):
    source = next(p for p in office_catalog if p.product_key == source_key)
    cards = recommend(source.name, office_catalog, [source_key], tmp_path, now=NOW)
    assert_caveats(cards)
    assert not any(c["product_key"].startswith("synthetic:") for c in cards)
    assert all(c["evidence_status"] == "catalog_category" for c in cards)


def test_office_category_guard_does_not_require_a_known_source_name(office_catalog, tmp_path):
    products = deepcopy(office_catalog)
    source = next(p for p in products if p.product_key == "group:161788")
    source.name = "Synthetic unfamiliar product name"
    cards = recommend(source.name, products, [source.product_key], tmp_path, now=NOW)
    assert_caveats(cards)
    assert not any(c["product_key"].startswith("synthetic:") for c in cards)


@pytest.mark.parametrize(
    "query,source,targets",
    [
        ("Windows", "group:286676", {"group:121231", "group:165644", "group:407730"}),
        ("AnyDesk", "group:306539", {"group:360667", "group:33846"}),
    ],
)
def test_other_sourced_alternative_flows_are_preserved(office_catalog, query, source, targets):
    cards = recommend(query, office_catalog, [source], now=NOW)
    alternatives = [c for c in cards if c["relation"] == "alternative"]
    assert {c["product_key"] for c in alternatives} == targets
    assert all(c["evidence_status"] == "functional_alternative" for c in alternatives)
    assert_caveats(alternatives)
    with TestClient(create_app(products=office_catalog)) as client:
        response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    assert_caveats([
        c for c in response.json()["recommendations"] if c["relation"] == "alternative"
    ])


def test_alternative_adds_suitability_check_without_rewriting_evidence(office_catalog, tmp_path):
    row = {
        "source": "group:391338", "target": "group:344604", "type": "alternative",
        "direction": "source_to_target", "reason": "Synthetic functional alternative.",
        "caveat": "Synthetic limitation: macros may differ.",
        "source_url": "https://example.org/synthetic-evidence", "verified_on": "2026-11-26",
        "verified_by": "synthetic test", "evidence_status": "functional_alternative",
    }
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({"entries": [row]}))
    (card,) = recommend("Office", office_catalog, [row["source"]], tmp_path, now=NOW)
    assert_caveats([card])
    assert row["caveat"] in card["caveat"]
    assert card["provenance"] == row
