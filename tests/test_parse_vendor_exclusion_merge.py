"""Explicit vendor refusals survive partial LLM answers and clarification."""

from copy import deepcopy

import pytest

from search import project_path
from search.agent.clarify import apply_answers
from search.agent.contracts import Constraints
from search.agent.llm import FakeProvider
from search.agent.parse import parse_task
from search.agent.tools import CatalogTools, vendor_matches
from search.agent.verify import verify
from search.feed import parse_feed


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def provider(excluded, included=()):
    answer = {
        "intent": "task",
        "kind": "software",
        "category": "антивирус",
        "vendors_include": list(included),
        "vendors_exclude": excluded,
        "family": None,
        "edition": None,
        "version": None,
        "constraints": Constraints().to_dict(),
        "segment": None,
        "search_queries": ["антивирус"],
    }
    return FakeProvider(lambda **kwargs: deepcopy(answer))


@pytest.mark.parametrize(
    "query",
    [
        "Антивирус для 10 ПК без Kaspersky и без «Доктор Веб»",
        "Нужно защитить 10 ПК кроме Kaspersky и без Dr.Web",
    ],
)
def test_partial_exclusions_survive_clarification_and_verify(products, query):
    record, meta = parse_task(query, products, provider=provider(["Доктор Веб"]))
    assert record.source == "llm" and meta["error"] is None
    assert all(
        any(vendor_matches(name, vendor) for name in record.vendors_exclude)
        for vendor in ("Kaspersky", "Доктор Веб")
    )
    assert any("vendors_exclude" in note and "правил" in note for note in meta["notes"])
    clarified = apply_answers(record, {"os": "Astra Linux"})
    assert clarified.vendors_exclude == record.vendors_exclude
    assert clarified.constraints.devices == 10
    assert clarified.constraints.os == "Astra Linux"
    candidate = CatalogTools(products).get_product("group:3761")
    assert candidate is not None
    cards, rejected = verify(clarified, [candidate])
    assert cards == []
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("group:3761", "excluded_vendor")
    ]


@pytest.mark.parametrize("with_kaspersky", [True, False])
def test_alias_union_preserves_catalogue_expansion_order(products, with_kaspersky):
    catalogue = products if with_kaspersky else [
        p for p in products if not vendor_matches(p.vendor, "Kaspersky")
    ]
    record, _ = parse_task(
        "Антивирус для 10 ПК без Kaspersky и без Доктор Веб",
        catalogue,
        provider=provider(["Kaspersky", "касперский", "KASPERSKY", "Dr.Web", "Доктор Веб"]),
    )
    assert record.source == "llm"
    expected = ["Kaspersky", "Лаборатория Касперского"] if with_kaspersky else ["Kaspersky"]
    assert record.vendors_exclude == [*expected, "Dr.Web", "Доктор Веб"]


@pytest.mark.parametrize("included", ["касперский", "Лаборатория Касперского"])
def test_exclusion_removes_include_alias_but_keeps_unrelated_vendor(products, included):
    record, _ = parse_task(
        "Антивирус для 10 ПК без Kaspersky",
        products,
        provider=provider(["Доктор Веб"], [included, "KasperskyLabs", "ESET"]),
    )
    assert record.source == "llm"
    assert record.vendors_include == ["KasperskyLabs", "ESET"]
    assert any(vendor_matches(vendor, "Kaspersky") for vendor in record.vendors_exclude)
