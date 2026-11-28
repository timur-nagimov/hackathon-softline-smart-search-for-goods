"""Original-source family controls, independent of production keys/grouping.

The detector must expose known failures; its passing tests do not certify that
the current product meets the four-family requirement. No xfail or label edits.
"""

import hashlib
import json
import runpy
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs/audits/family-diversity"
TOOL = runpy.run_path(str(AUDIT / "audit.py"))


@pytest.fixture(scope="module")
def observations():
    return TOOL["run_audit"]()


def test_a1_sixteen_actual_top4_responses_join_original_xml(observations):
    rows = TOOL["original_rows"]()
    assert len(observations["responses"]) == 16
    assert observations["source_hashes"]["tests/fixtures/feed_sample.xml"] == (
        "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678"
    )
    assert "not full-catalogue" in observations["population"]
    for response in observations["responses"]:
        assert len(response["top4"]) == 4
        assert len(response["pairs"]) == 6
        assert response["hard_positive_review"]["verdict"]
        for entry in response["top4"]:
            card, source = entry["card"], entry["original"]
            assert source == rows[card["selected_sku"]]
            assert card["url"] == source["fields"]["url"][0]
            assert card["section"] and card["explanation"]
            assert source["fields"]["name"] and source["fields"]["vendor"]
            assert source["params"]


def test_a1_software_family_identity_uses_original_groups_not_licence_urls():
    rows = TOOL["original_rows"]()
    anydesk = [r for r in rows.values() if r["attributes"].get("group_id") == "306539"]
    assert len(anydesk) == 11
    assert len({r["fields"]["url"][0] for r in anydesk}) == 11
    pair = TOOL["family_pair"]
    for row in anydesk[1:]:
        assert pair(anydesk[0], row)[0] == "source-proven-duplicate"
    with TestClient(create_app(products=parse_feed(TOOL["FIXTURE"]))) as client:
        cards = client.get("/search", params={"q": "anydesk"}).json()["results"][:4]
    exact = cards[0]
    assert exact["selected_sku"] in {r["attributes"]["id"] for r in anydesk}
    assert len(exact["variants"]) == 11
    assert all(rows[v["sku"]]["attributes"]["group_id"] == "306539"
               for v in exact["variants"])
    assert [rows[c["selected_sku"]]["attributes"].get("group_id") for c in cards].count(
        "306539"
    ) == 1


def test_a1_laptop_distinctness_has_explicit_source_series(observations):
    response = next(r for r in observations["responses"] if r["query"] == "ноутбук")
    series = [TOOL["values"](e["original"], "Серия ноутбука") for e in response["top4"]]
    assert series == [["Extensa 15 EX215-55"], ["Aspire Go 15 AG15-21PT"],
                      ["Aspire 3 A315-24P"], ["VivoBook 16 X1605VA"]]
    assert response["family_verdict"] == "supported-distinct"
    assert all("Серия ноутбука" in p["reason"] for p in response["pairs"])


def test_a2_source_proven_server_configuration_witness_is_detected():
    rows = TOOL["original_rows"]()
    configs = [rows[sku] for sku in ("467607", "467608", "467609")]
    assert {r["fields"]["name"][0] for r in configs} == {"Rack-сервер DEPO Storm 3470E2A"}
    assert len({r["fields"]["url"][0] for r in configs}) == 3
    assert {tuple(TOOL["values"](r, "Серия процессора")) for r in configs} == {
        ("Xeon Silver",), ("Xeon Gold",)
    }
    assert TOOL["family_pair"](configs[0], configs[1])[0] == "source-proven-duplicate"
    assert TOOL["family_pair"](configs[1], configs[2])[0] == "source-proven-duplicate"
    assert TOOL["family_pair"](rows["531625"], configs[0])[0] == "supported-distinct"
    # Saved actual API response remains a minimal reproducible issue witness.
    saved = json.loads((AUDIT / "responses.json").read_text())
    witness = next(r for r in saved["responses"] if r["query"] == "сервер")
    rebuilt = TOOL["classify_response"](
        "сервер", {"results": [e["card"] | {"variants": []} for e in witness["top4"]],
                   "understanding": witness["understanding"]}, rows
    )
    assert rebuilt["family_verdict"] == "source-proven-duplicate"
    assert [p["positions"] for p in rebuilt["pairs"]
            if p["verdict"] == "source-proven-duplicate"] == [[2, 3], [2, 4], [3, 4]]


def test_a2_ambiguous_source_is_not_promoted_by_different_urls(observations):
    response = next(r for r in observations["responses"]
                    if r["query"] == "система хранения данных")
    assert response["family_verdict"] == "ambiguous"
    rows = TOOL["original_rows"]()
    # Genuine SA has no explicit model; other rows have different source models.
    assert TOOL["values"](rows["535896"], "Модель") == []
    assert TOOL["family_pair"](rows["450422"], rows["535896"])[0] == "ambiguous"
    assert TOOL["family_pair"](rows["450422"], rows["535893"])[0] == "supported-distinct"
    # Synthetic corruption removes reviewed series evidence but retains equal titles.
    missing = deepcopy(rows["467607"])
    missing["params"] = [p for p in missing["params"] if p["name"] != "Серия сервера"]
    assert TOOL["family_pair"](missing, rows["467608"])[0] == "ambiguous"


@pytest.mark.parametrize("query,expected", [
    ("astra linux", "121231"), ("anydesk", "306539"), ("крипто про csp 5.0", "22268"),
])
def test_a2_single_exact_family_keeps_identity_ahead_of_diversity(observations, query, expected):
    response = next(r for r in observations["responses"] if r["query"] == query)
    assert response["top4"][0]["original"]["attributes"]["group_id"] == expected
    assert response["hard_positive_review"]["verdict"] == "supported"
    assert response["hard_positive_review"]["exact_family_count"] == 1
    assert all(e["card"]["section"] != "Точное совпадение" for e in response["top4"][1:])
    if query.endswith("5.0"):
        title = response["top4"][0]["original"]["fields"]["name"][0]
        assert "CSP 5.0" in title or "версии 5.0" in title


@pytest.mark.parametrize("title,supported", [
    ("КриптоПро CSP 5.0: годовая лицензия", True),
    ("КриптоПро CSP версии 5.0, лицензия", True),
    ("КриптоПро CSP 4.0, лицензия", False),
    ("КриптоПро CSP 5.01, лицензия", False),
    ("КриптоПро CSP 5.0.1, лицензия", False),
    ("КриптоПро CSP, лицензия", False),
])
def test_csp_audit_uses_bounded_selected_source_title(observations, title, supported):
    response = next(r for r in observations["responses"] if r["query"] == "крипто про csp 5.0")
    rows = deepcopy(TOOL["original_rows"]())
    cards = [e["card"] for e in response["top4"]]
    selected = rows[cards[0]["selected_sku"]]
    selected["fields"]["name"] = [title]
    # Other fields must never supply the purchased version.
    selected["fields"]["description"] = ["КриптоПро CSP версии 5.0"]
    actual = TOOL["hard_positive_review"]("крипто про csp 5.0", cards, rows)
    assert actual["verdict"] == ("supported" if supported else "source-proven-failure")


def test_a2_vendor_and_task_uncertainty_are_separate_from_diversity(observations):
    by_query = {r["query"]: r for r in observations["responses"]}
    mts = by_query["мтс"]
    assert mts["hard_positive_review"]["verdict"] == "supported"
    assert mts["hard_positive_review"]["exact_family_count"] == 3
    assert mts["top4"][3]["card"]["section"] == "Популярное в категории"
    task = by_query["офис на 10 человек на линуксе"]
    assert task["understanding"]["constraints"] == {"users": 10, "os": ["Linux"]}
    assert task["hard_positive_review"]["verdict"] == "ambiguous"
    # A generic vendor mismatch control must fire even with four source families.
    rows = TOOL["original_rows"]()
    cards = [e["card"] for e in by_query["ноутбук"]["top4"]]
    assert TOOL["hard_positive_review"]("ноутбук Lenovo", cards, rows)["verdict"] == (
        "source-proven-failure"
    )


def test_a2_committed_evidence_has_reproducible_row_hashes():
    saved = json.loads((AUDIT / "responses.json").read_text())
    rows = TOOL["original_rows"]()
    for response in saved["responses"]:
        for entry in response["top4"]:
            assert entry["original"] == rows[entry["card"]["selected_sku"]]
            original = dict(entry["original"])
            digest = original.pop("extracted_row_sha256")
            assert hashlib.sha256(json.dumps(
                original, ensure_ascii=False, sort_keys=True
            ).encode()).hexdigest() == digest
        rebuilt = TOOL["classify_response"](
            response["query"],
            {"results": [e["card"] | {"variants": []} for e in response["top4"]],
             "understanding": response["understanding"]},
            rows,
        )
        assert rebuilt["pairs"] == response["pairs"]
        assert rebuilt["family_verdict"] == response["family_verdict"]
        assert rebuilt["hard_positive_review"] == response["hard_positive_review"]
