"""Agent upsell cards keep the rules' sourced reason, caveat, source and evidence date (T-1716)."""

from pathlib import Path

import pytest

from search.agent import loop
from search.agent.contracts import TaskRecord
from search.agent.tools import CatalogTools
from search.agent.verify import verify
from search.build import build_index
from search.feed import parse_feed
from search.recommend import recommend

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "tests/fixtures/feed_sample.xml"
GENERIC = "Может понадобиться для задачи; совместимость требует проверки."


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    index = tmp_path_factory.mktemp("index")
    build_index(FEED, index)
    return parse_feed(FEED), index


@pytest.mark.parametrize(("query", "sku"), [
    ("крипто про csp 5.0", "434393"),
    ("сканер-вс", "531245"),
])
def test_a1_agent_upsell_matches_rules_recommendation(world, query, sku):
    products, index = world
    result = loop.agent_search(
        query, products, index_dir=index, knowledge_dir="knowledge", provider=None, answers={}
    ).to_dict()
    cards = [c for c in result["cards"] if c["selected_sku"] == sku]
    assert cards and cards[0]["role"] == "upsell"
    assert GENERIC not in cards[0]["reasons"]
    text = " ".join(cards[0]["reasons"])
    anchors = [
        c["product_key"] for c in CatalogTools(products, index_dir=index).search_catalog(
            query, limit=4)
    ]
    rec = next(
        c for c in recommend(query, products, anchors, "knowledge") if c["selected_sku"] == sku
    )
    assert rec["explanation"] in text
    assert rec["caveat"] in text
    assert "Источник: " + rec["source"] in text
    assert "Проверено: " + str(rec["date"]) in text


def _item(**fields):
    return {"product_key": "k", "title": "T", "vendor": "V", "role_hint": "upsell",
            "kind": "software", **fields}


def _record():
    return TaskRecord(query="q", intent="product")


def test_a2_sourced_record_replaces_only_the_generic_line():
    record = _item(relation="complements", explanation="Причина. Осторожно.",
                   source="https://x.test", date="2026-01-02")
    cards, _ = verify(_record(), [record])
    assert cards[0].reasons == [
        "Причина. Осторожно.", "Источник: https://x.test", "Проверено: 2026-01-02"
    ]


@pytest.mark.parametrize("fields", [
    {},  # no sourced record
    {"relation": "alternative", "explanation": "x"},
    {"relation": "complements", "explanation": "x", "section": "Готовый комплект"},
])
def test_a2_without_a_sourced_record_keeps_generic_caveat(fields):
    cards, _ = verify(_record(), [_item(**fields)])
    assert cards[0].reasons[0] == GENERIC
