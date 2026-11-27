"""Explicit platform listings of the required OS are recognised (T-1646)."""

import re
from pathlib import Path

import pytest

from search.agent.contracts import Constraints, TaskRecord
from search.agent.parse import parse_task
from search.agent.tools import CatalogTools
from search.agent.verify import _platform, verify
from search.feed import parse_feed

ASTRA = re.compile("astra|астра", re.IGNORECASE)


@pytest.fixture(scope="module")
def tools():
    return CatalogTools(parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml"))


def record(os="Astra Linux"):
    return TaskRecord("антивирус для astra linux", "category", category="антивирус",
                      constraints=Constraints(os=os))


def test_a1_fixture_astra_listings_are_matched():
    """Before: 8 of 1019 SKUs naming Astra got 'match'; after: 964 (476 of 476 listing it
    in 'Платформа:'). Generic-Linux and Windows-only SKUs stay unproven."""
    products = parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")
    listed, named, matched = 0, 0, 0
    for product in products:
        for v in product.variants:
            blob = " ".join([v.name, v.description, *(p["value"] for p in v.params)])
            if not ASTRA.search(blob):
                continue
            item = {"product_key": product.product_key, "title": v.name, "sku": v.sku,
                    "params": v.params, "description": v.description}
            status = _platform("Astra Linux", item)
            named += 1
            matched += status == "match"
            platform = re.search(r"Платформа:([^•]*)", v.description)
            if platform and ASTRA.search(platform[1]):
                listed += 1
                assert status == "match", platform[1]
            elif platform and not ASTRA.search(platform[1]):
                assert status != "match" or ASTRA.search(v.name), v.name
    assert named >= 1000 and listed >= 470
    assert matched >= 900


def test_a1_generic_linux_and_windows_do_not_match():
    for text in ("Linux", "Windows", "Ubuntu/Debian/Linux", "Windows 10/Windows 11"):
        item = {"product_key": "k", "title": "Антивирус",
                "description": f"Платформа: {text} • Тип лицензии: базовая"}
        assert _platform("Astra Linux", item) != "match", text


@pytest.mark.parametrize("value", [
    "Astra Linux Special Edition 1.7", "Astra Linux SE", "AstraLinux", "Астра Линукс",
    "Windows 10/Astra Linux Special Edition6 / 1.7 / 1.8",
])
def test_a1_spellings_of_astra(value):
    item = {"product_key": "k", "title": "Антивирус",
            "params": [{"name": "Платформа", "value": value, "unit": None}]}
    assert _platform("Astra Linux", item) == "match"


@pytest.mark.parametrize("value", ["Mac OSX", "OS X 13", "macOS", "Windows/Mac"])
def test_a1_spellings_of_macos(value):
    item = {"product_key": "k", "title": "Редактор",
            "params": [{"name": "Платформа", "value": value, "unit": None}]}
    assert _platform("macOS", item) == "match"


@pytest.mark.parametrize("title", [
    "Антивирус для Astra Linux SE", "Сертификат на ОС «Astra Linux Special Edition»",
    "Astra Linux Special Edition на базе п/а Эльбрус",
])
def test_a1_title_listing(title):
    assert _platform("Astra Linux", {"product_key": "k", "title": title}) == "match"


@pytest.mark.parametrize("title", [
    "Миграция с Windows на Astra Linux", "Антивирус для Windows",
    "Антивирус не для Astra Linux",
])
def test_a1_title_mentions_do_not_match(title):
    assert _platform("Astra Linux", {"product_key": "k", "title": title}) != "match"


def test_a1_end_to_end_no_caveat_on_listed_cards(tools):
    task, _ = parse_task("антивирус для astra linux", tools.products)
    items = tools.search_catalog("антивирус для astra linux", limit=20)
    cards, _ = verify(task, items, max_cards=4)
    assert len(cards) == 4
    by_key = {i["product_key"]: i for i in items}
    for card in cards:
        selected = next(v for v in by_key[card.product_key]["variants"]
                        if v["sku"] == card.selected_sku)
        if ASTRA.search(selected["description"]):
            assert "не подтверждена" not in " ".join(card.reasons)
            assert card.checks["os"] == "match"


def test_a2_upsell_stays_upsell_without_os_proof():
    item = {"product_key": "u", "title": "Антивирус", "role_hint": "upsell",
            "checks": {"os": "unknown"}}
    cards, _ = verify(record(), [item])
    assert cards[0].role == "upsell"
    assert "не подтверждена" in " ".join(cards[0].reasons)
    cards, _ = verify(record(None), [item])
    assert cards[0].role == "upsell"


def _verify_one(candidate):
    astra = TaskRecord("антивирус для astra linux", "category", category="антивирус",
                       constraints=Constraints(os="Astra Linux"))
    cards, _ = verify(astra, [candidate])
    return cards[0]


def test_r1_category_does_not_certify_windows_selected_sku():
    card = _verify_one({
        "product_key": "selected-win", "title": "Антивирус для Astra Linux SE",
        "category": "Антивирус для Astra Linux SE", "selected_sku": "win",
        "variants": [{"sku": "win", "name": "Антивирус для Windows", "description": ""}],
    })
    assert card.checks["os"] != "match"


@pytest.mark.parametrize("candidate", [
    {"product_key": "q", "title": "Антивирус для Astra Linux SE?"},
    {"product_key": "p", "title": "Антивирус для Astra Linux SE (планируется)"},
    {"product_key": "u", "title": "Антивирус",
     "params": [{"name": "Платформа", "value": "Astra Linux SE unsupported"}]},
])
def test_r2_unresolved_or_negative_wording_is_not_certified(candidate):
    assert _verify_one(candidate).checks["os"] == "unknown"
