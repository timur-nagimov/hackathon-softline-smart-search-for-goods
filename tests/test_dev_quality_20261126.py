"""Independent diagnostic integrity controls; invented rows are explicitly synthetic."""

import hashlib
import importlib.util
from pathlib import Path

import pytest

from search.metrics import evaluate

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
