"""OS requirements must be grounded in catalogue source assertions."""

from copy import deepcopy
from pathlib import Path

import pytest

from search.agent.contracts import Constraints, TaskRecord
from search.agent.parse import parse_task
from search.agent.tools import CatalogTools
from search.agent.verify import verify
from search.feed import parse_feed


def record(os="Astra Linux"):
    return TaskRecord("антивирус для astra linux", "category", category="антивирус",
                      constraints=Constraints(os=os))


def item(key, **extra):
    return {"product_key": key, "title": "Антивирус " + key, "vendor": key, **extra}


@pytest.fixture(scope="module")
def tools():
    return CatalogTools(parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml"))


def test_a1_fixture_search_requires_platform_evidence(tools):
    # group:3723 has only an academic SKU in the fixture, so it ranks after the licences a
    # commercial buyer may use (32nd); the limit keeps it as a Windows-only witness.
    items = tools.search_catalog("антивирус для astra linux", limit=32)
    before = deepcopy(items)
    cards, rejected = verify(record(), items, max_cards=20)
    assert items == before
    assert cards
    windows_only = {"group:124091", "group:196438", "group:271197", "group:286521",
                    "group:367165", "group:3723", "group:3761"}
    assert windows_only <= {i["product_key"] for i in items}
    assert windows_only <= {r.product_key for r in rejected if r.reason_code == "wrong_platform"}
    assert not windows_only & {c.product_key for c in cards}
    for card in cards:
        if card.checks["os"] == "unknown":
            assert card.role == "analog"
            assert "Совместимость с Astra Linux не подтверждена" in " ".join(card.reasons)
        else:
            assert card.checks["os"] == "match"
    assert [c.checks["os"] for c in cards] == sorted(
        [c.checks["os"] for c in cards], key=lambda status: status != "match"
    )
    assert all("Astra Linux" in r.reason for r in rejected if r.reason_code == "wrong_platform")


@pytest.mark.parametrize("source", ["params", "title", "description", "category"])
@pytest.mark.parametrize("platform", ["Windows", "macOS", "Windows / macOS"])
def test_a1_other_platform_sources_rejected(source, platform):
    extra = {source: "Антивирус для " + platform if source in {"title", "category"}
             else "Supports " + platform}
    if source == "params":
        extra[source] = [{"name": "Операционная система", "value": platform, "unit": None}]
    cards, rejected = verify(record(), [item("other", **extra)])
    assert not cards
    assert [(r.product_key, r.reason_code) for r in rejected] == [("other", "wrong_platform")]
    assert "платформ" in rejected[0].reason and "Astra Linux" in rejected[0].reason


@pytest.mark.parametrize("hint", [None, "exact", "analog", "upsell"])
def test_a1_unproven_platform_demoted_even_with_role_hint(hint):
    unknown = item("unknown", role_hint=hint, checks={"os": "unknown"})
    confirmed = item("confirmed", description="Совместимо с Astra Linux")
    before = deepcopy([unknown, confirmed])
    cards, rejected = verify(record(), [unknown, confirmed])
    assert not rejected
    assert [c.product_key for c in cards] == ["confirmed", "unknown"]
    assert [c.role for c in cards] == ["exact", "upsell" if hint == "upsell" else "analog"]
    assert cards[1].checks["os"] == "unknown"
    assert "Совместимость с Astra Linux не подтверждена" in " ".join(cards[1].reasons)
    assert [unknown, confirmed] == before
    assert verify(record(), [unknown, confirmed], max_cards=1)[0][0].product_key == "confirmed"


def test_a2_upstream_selected_source_match_is_evidence_unless_contradicted():
    cards, rejected = verify(record(), [
        item("checked", checks={"os": "match"}),
        item("contradicted", checks={"os": "match"}, description="Supports Windows"),
    ])
    assert [(c.product_key, c.role, c.checks["os"]) for c in cards] == [
        ("checked", "exact", "match")
    ]
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("contradicted", "wrong_platform")
    ]


def test_a1_only_selected_variant_can_confirm_or_exclude():
    candidate = item("suite", selected_sku="win", variants=[
        {"sku": "win", "name": "Антивирус для Windows", "description": ""},
        {"sku": "astra", "name": "Антивирус для Astra Linux", "description": ""},
    ], description="Supports Astra Linux")
    assert verify(record(), [candidate])[1][0].reason_code == "wrong_platform"
    candidate["selected_sku"] = "astra"
    cards, rejected = verify(record(), [candidate])
    assert not rejected and cards[0].checks["os"] == "match"
    candidate["selected_sku"] = "absent"
    cards, rejected = verify(record(), [candidate])
    assert not rejected and cards[0].role == "analog"


def test_a1_generic_linux_does_not_certify_astra_and_negatives_win():
    cards, rejected = verify(record(), [
        item("generic", description="Supports Linux"),
        item("negative", description="Does not support Astra Linux"),
    ])
    assert [c.product_key for c in cards] == ["generic"]
    assert cards[0].role == "analog" and cards[0].checks["os"] == "unknown"
    assert rejected[0].reason_code == "wrong_platform"


def test_a1_confirmed_configuration_wins_before_family_deduplication():
    cards, rejected = verify(record(), [
        item("unknown", family_key="suite"),
        item("confirmed", vendor="unknown", family_key="suite",
             description="Supports Astra Linux"),
    ])
    assert [(c.product_key, c.role) for c in cards] == [("confirmed", "exact")]
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("unknown", "duplicate_family")
    ]


@pytest.mark.parametrize("value", ["Astra Linux?", "x64; support unknown"])
def test_a1_category_cannot_certify_unresolved_selected_platform(value):
    candidate = item("uncertain", category="Антивирус для Astra Linux", params=[
        {"name": "ОС", "value": value, "unit": None},
    ])
    cards, rejected = verify(record(), [candidate])
    assert not rejected and cards[0].role == "analog"
    assert cards[0].checks["os"] == "unknown"


@pytest.mark.parametrize("os", [None, "Windows", "macOS", "UnknownOS"])
def test_a2_optional_and_other_os_requirements(os):
    candidates = [item("unknown"), item("windows", description="Supports Windows")]
    cards, rejected = verify(record(os), candidates)
    if os is None:
        assert not rejected
        assert [c.product_key for c in cards] == ["unknown", "windows"]
        assert [c.role for c in cards] == ["exact", "exact"]
        assert all("os" not in c.checks for c in cards)
    elif os == "Windows":
        assert not rejected
        assert [c.product_key for c in cards] == ["windows", "unknown"]
        assert cards[0].checks["os"] == "match"
    elif os == "macOS":
        assert rejected[0].reason_code == "wrong_platform" and "macOS" in rejected[0].reason
    else:
        assert not rejected and all(c.role == "analog" for c in cards)
        assert all("UnknownOS не подтверждена" in " ".join(c.reasons) for c in cards)


@pytest.mark.parametrize("key", ["group:402", "group:556", "group:494", "group:533",
                                 "group:17623"])
def test_review_mac_osx_core_matches_survive_real_parse_search_verify(tools, key):
    product = tools.catalog[key]
    query = product.name + " для mac os"
    task, _ = parse_task(query, tools.products)
    assert task.constraints.os == "macOS" and task.family
    candidates = tools.search_catalog(query)
    candidate = next(c for c in candidates if c["product_key"] == key)
    assert candidate["checks"]["os"] == "match"
    selected = next(v for v in candidate["variants"]
                    if v["sku"] == candidate["selected_sku"])
    assert "Mac OSX" in selected["description"]
    cards, rejected = verify(task, candidates)
    card = next(c for c in cards if c.product_key == key)
    assert card.role == "exact" and card.checks["os"] == "match"
    assert not any(r.product_key == key for r in rejected)


@pytest.mark.parametrize("os,extra", [
    ("Astra Linux", {"description": "Не поддерживает Windows"}),
    ("Linux", {"description": "Платформа: Ubuntu/Debian/Windows"}),
    ("Linux", {"description": "Альт Рабочая станция 10/Windows 10"}),
    ("macOS", {"title": "Photoshop для Windows и Mac"}),
    ("macOS", {"title": "Windows/OS X"}),
    ("Astra Linux", {"description": "Защита детей на Android-смартфонах и ПК"}),
    ("РЕД ОС", {"description": "Supports Linux"}),
])
def test_review_partial_mentions_cannot_prove_other_platforms_only(os, extra):
    cards, rejected = verify(record(os), [item("uncertain", **extra)])
    assert not rejected
    assert len(cards) == 1 and cards[0].role == "analog"
    assert cards[0].checks["os"] == "unknown"


def test_review_explicit_negative_still_overrides_upstream_match():
    cards, rejected = verify(record("macOS"), [item(
        "excluded", checks={"os": "match"}, description="Does not support macOS",
    )])
    assert not cards
    assert [(r.product_key, r.reason_code) for r in rejected] == [("excluded", "wrong_platform")]
