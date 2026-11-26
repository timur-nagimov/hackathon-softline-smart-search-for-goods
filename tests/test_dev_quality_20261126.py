"""Independent diagnostic integrity controls; invented rows are explicitly synthetic."""

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed
from search.metrics import evaluate
from search.models import Product
from search.rank import search

HARNESS = (Path(__file__).resolve().parents[1] /
           "docs/audits/dev-quality-20261126/replay.py")
spec = importlib.util.spec_from_file_location("dev_quality_replay", HARNESS)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def synthetic_row(key="synthetic-one"):
    return {"query_id": key, "query": "Synthetic Editor", "intent": "product",
            "expected_product_keys": "synthetic:a", "expected_category": "",
            "phenomenon": "synthetic", "split": "dev", "answerable": "true"}


def synthetic_observation(row, *, empty=False):
    response = {"query": row["query"], "understanding": {"intent": "product"},
                "relevant_count": 0 if empty else 1,
                "results": [] if empty else [
                    {"product_key": "synthetic:a", "relevant": False},
                    {"product_key": "synthetic:b", "relevant": True},
                    {"product_key": "synthetic:c", "relevant": False},
                    {"product_key": "synthetic:d", "relevant": False}]}
    return {"query_id": row["query_id"], "response": response,
            "response_sha256": hashlib.sha256(audit.encoded(response)).hexdigest()}


def test_a1_reader_filters_other_splits_before_analysis(tmp_path):
    path = tmp_path / "synthetic.csv"
    path.write_text("query_id,query,intent,split\nsynthetic,hello,unknown,dev\n"
                    "sentinel,DO NOT INTERPRET,SECRET,test\n")
    rows = audit.read_dev(path)
    assert rows == [{"query_id": "synthetic", "query": "hello",
                     "intent": "unknown", "split": "dev"}]


def test_a1_official_semantics_and_perquery_digest():
    row = synthetic_row()
    observation = synthetic_observation(row)
    result = audit.summarize([row], [observation], {})
    assert result["metrics"] == evaluate([row], {row["query_id"]: observation["response"]},
                                         products={})
    aggregate = result["metrics"]["aggregate"]
    # A labelled display fallback cannot be counted as a retrieved match.
    assert aggregate["hit_at_1"] == aggregate["recall_at_4"] == 0
    assert aggregate["four_card_rate"] == aggregate["intent_accuracy"] == 1
    assert aggregate["denominators"]["hit_at_1"] == 1
    assert result["outcomes"][0]["response_sha256"] == observation["response_sha256"]


@pytest.mark.parametrize("mutation", ["missing", "digest", "query", "invalid"])
def test_a2_incomplete_or_corrupt_observations_cannot_succeed(mutation):
    row = synthetic_row()
    observed = synthetic_observation(row)
    if mutation == "digest":
        observed["response_sha256"] = "0" * 64
    elif mutation == "query":
        observed["response"]["query"] = "another synthetic input"
    elif mutation == "invalid":
        observed["response"]["relevant_count"] = None
    with pytest.raises(ValueError):
        audit.summarize([row], [] if mutation == "missing" else [observed], {})


def test_a2_empty_population_rejected_and_observed_empty_is_failure():
    with pytest.raises(ValueError, match="Incomplete"):
        audit.summarize([], [], {})
    row = synthetic_row()
    result = audit.summarize([row], [synthetic_observation(row, empty=True)], {})
    assert result["metrics"]["aggregate"]["hit_at_1"] == 0
    assert result["metrics"]["aggregate"]["four_card_rate"] == 0
    assert result["metrics"]["aggregate"]["empty_rate"] == 1


@pytest.mark.parametrize("rows", [[], [synthetic_row(), synthetic_row()],
                                 [{**synthetic_row(), "split": "test"}]])
def test_a2_only_complete_unique_dev_population_allowed(rows):
    with pytest.raises(ValueError):
        audit.validate_rows(rows, 1)


def test_a2_independent_source_hash_required(tmp_path):
    with pytest.raises(ValueError, match="Independent"):
        audit.verify_source(tmp_path, {})
    # Deliberately corrupt synthetic content cannot masquerade as original source.
    (tmp_path / "feed.xml").write_text("synthetic invalid feed")
    expected = dict.fromkeys(audit.CANONICAL, "0" * 64)
    expected["feed.xml"] = audit.SOURCE_SHA
    with pytest.raises(ValueError, match="SHA-256 mismatch: feed.xml"):
        audit.verify_source(tmp_path, expected)


@pytest.fixture(scope="module")
def genuine_products():
    return parse_feed(HARNESS.parents[3] / "tests/fixtures/feed_sample.xml")


@pytest.mark.parametrize(("query", "key", "name", "constraints"), [
    ("MDaemon Messgaing Server", "group:16940", "MDaemon Messaging Server", {}),
    ("купить Технософт ПВ-Безопасность для Windows 3.X на 3 года", "group:64086",
     "Технософт ПВ-Безопасность для Windows 3.X",
     {"duration_months": 36, "os": ["Windows"]}),
    ("анидеск на 3 года", "group:306539", "AnyDesk", {"duration_months": 36}),
])
def test_a2_novel_source_supported_positive_boundaries(
    genuine_products, query, key, name, constraints
):
    """New inputs test repaired boundaries; product/term recognition is not SKU proof."""
    source = next(p for p in genuine_products if p.product_key == key)
    assert source.name == name and source.product_type == "софт"
    assert source.variants and all(v.url.startswith("https://store.softline.ru/")
                                   for v in source.variants)
    result = search(query, genuine_products)
    assert result["understanding"]["intent"] == "product"
    assert result["understanding"]["constraints"] == constraints
    assert result["results"][0]["product_key"] == key
    assert result["results"][0]["relevant"] is True
    assert len({card["product_key"] for card in result["results"]}) >= 4


@pytest.fixture(scope="module")
def genuine_scad_products():
    source = json.loads((HARNESS.parent / "scad-source-products.json").read_text())
    assert source["source_products_sha256"] == (
        "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
    )
    return [Product.from_dict(p) for p in source["products"]]


@pytest.mark.parametrize(("query", "key"), [
    ("SCAD", "group:254115"), ("SCAD Кристалл", "group:33800"),
    ("SCAD Декор", "group:33818"),
])
def test_a2_scad_native_source_controls(genuine_scad_products, query, key):
    result = search(query, genuine_scad_products)
    assert result["results"][0]["product_key"] == key
    assert result["results"][0]["relevant"] is True


@pytest.mark.parametrize("entry", ["memory", "http"])
@pytest.mark.parametrize(("query", "key"), [
    ("scad kristall", "group:33800"), ("scad dekor", "group:33818"),
])
def test_a2_complete_transliterated_product_beats_short_exact_product(
    genuine_scad_products, query, key, entry
):
    """Active independent regressions; genuine failures require production-owner handoff."""
    source = next(p for p in genuine_scad_products if p.product_key == key)
    assert source.vendor == "SCAD Soft" and len(source.variants) == 1
    if entry == "http":
        with TestClient(create_app(products=genuine_scad_products)) as client:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            result = response.json()
    else:
        result = search(query, genuine_scad_products)
    assert result["understanding"]["intent"] == "product"
    assert result["results"][0]["product_key"] == key
    assert result["results"][0]["relevant"] is True
