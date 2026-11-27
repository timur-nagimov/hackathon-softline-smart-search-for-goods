from pathlib import Path

import pytest

from search.feed import parse_feed
from search.suggest import suggest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


def names(result):
    return [p["name"] for p in result["products"]]


@pytest.mark.parametrize(
    ("query", "needle"),
    [
        ("бэкап", "Кибер Бэкап"),
        ("бекап", "Кибер Бэкап"),
        ("endpoint", "Kaspersky Endpoint Security"),
        ("линукс", "Astra Linux"),
    ],
)
def test_prefix_of_inner_word_suggests_product(catalogue, query, needle):
    assert any(needle in name for name in names(suggest(query, catalogue)))


def test_short_cyrillic_prefix_gets_no_invented_layout_fix(catalogue):
    result = suggest("бэк", catalogue)
    assert all(
        item["mechanism"] != "layout" for group in ("queries", "products") for item in result[group]
    )


def test_real_layout_fix_still_works(catalogue):
    result = suggest("fynbdbhec", catalogue)
    assert "антивирус" in [q["query"] for q in result["queries"]]
    assert any(q["mechanism"] == "layout" for q in result["queries"])
