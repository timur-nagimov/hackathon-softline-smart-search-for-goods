"""Frozen B2B data contract; deliberately never invokes either search engine."""

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/eval/agent_b2b"
FIELDS = {
    "id", "query", "category", "intent", "acceptable_product_keys",
    "acceptable_analog_keys", "unsuitable_rules", "full_catalogue_only_keys", "label_note",
}
RULE_FIELDS = {
    "excluded_vendor_patterns", "exclude_product_keys", "required_product_type",
    "required_edition", "required_platform", "required_version", "base_licence_not_add_on",
    "license_type", "duration_months", "users", "devices", "budget_rub",
    "deduplicate_model", "require_complete_server", "absent_identity",
}


def read_set():
    with (DATA / "queries.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        assert set(reader.fieldnames) == FIELDS
        rows = list(reader)
    return rows, json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))


def split(query_id):
    return "dev" if int(hashlib.sha256(query_id.encode()).hexdigest(), 16) % 100 < 40 else "test"


def test_a1_schema_coverage_and_labels():
    rows, manifest = read_set()
    assert len(rows) >= 40
    assert len({row["id"] for row in rows}) == len(rows)
    assert len({row["query"] for row in rows}) == len(rows)
    assert set(Counter(row["category"] for row in rows)) == {
        "negation", "compound", "task", "absent", "comparison",
    }
    assert manifest["row_count"] == len(rows)
    for row in rows:
        assert re.fullmatch(r"b2b-\d{3}", row["id"])
        assert row["query"].strip() and row["label_note"].strip()
        assert row["intent"] in {"product", "task", "software_category", "hardware_category"}
        exact = json.loads(row["acceptable_product_keys"])
        analog = json.loads(row["acceptable_analog_keys"])
        assert isinstance(exact, list) and isinstance(analog, list)
        assert exact or analog
        assert len(set(exact + analog)) == len(exact + analog)
        assert all(key.startswith(("group:", "url:https://")) for key in exact + analog)
        rules = json.loads(row["unsuitable_rules"])
        assert set(rules) == RULE_FIELDS
        assert rules["base_licence_not_add_on"] is True
        assert isinstance(rules["require_complete_server"], bool)
        for field in ("required_edition", "required_platform", "required_version",
                      "excluded_vendor_patterns", "exclude_product_keys"):
            assert isinstance(rules[field], list)
            assert all(isinstance(value, str) and value for value in rules[field])
        for pattern in rules["excluded_vendor_patterns"]:
            re.compile(pattern, re.I)
        for field in ("duration_months", "users", "devices", "budget_rub"):
            value = rules[field]
            assert value is None or (type(value) is int and value > 0)
        assert rules["license_type"] in (None, "new", "renewal", "perpetual")
        assert rules["required_product_type"] in ("софт", "электроника")
        assert not set(exact + analog) & set(rules["exclude_product_keys"])
        if row["category"] == "absent":
            assert not exact and analog and rules["absent_identity"]


def test_a1_known_defects_have_specific_guards():
    rows, _ = read_set()
    by_query = {row["query"]: row for row in rows}
    cases = {
        "Office 2019": ("required_version", ["2019"]),
        "satra linux special edition": ("required_edition", ["Special Edition"]),
        "макс патрол epp": ("required_edition", ["EPP"]),
        "сервер depo": ("deduplicate_model", "DEPO Storm 3470E2A"),
        "AnyDesk лицензия не дополнение": ("base_licence_not_add_on", True),
        "антивирус кроме Kaspersky": ("excluded_vendor_patterns", ["kaspersky|каспер"]),
    }
    for query, (field, value) in cases.items():
        assert json.loads(by_query[query]["unsuitable_rules"])[field] == value
    assert json.loads(by_query["сервер depo"]["unsuitable_rules"])["require_complete_server"]


def test_a1_split_and_file_hashes():
    rows, manifest = read_set()
    assert manifest["split_algorithm"] == (
        "int(sha256(id UTF-8).hexdigest(), 16) % 100 < 40 => dev; else test"
    )
    expected = {name: sorted(row["id"] for row in rows if split(row["id"]) == name)
                for name in ("dev", "test")}
    assert manifest["splits"] == expected
    assert 0.35 <= len(expected["dev"]) / len(rows) <= 0.45
    assert manifest["frozen"] is True
    assert set(manifest["files"]) == {"queries.csv", "README.md", "catalogue_labels.json"}
    for filename, expected_hash in manifest["files"].items():
        assert hashlib.sha256((DATA / filename).read_bytes()).hexdigest() == expected_hash


def test_a1_label_keys_are_fixture_backed_or_explicitly_full_catalogue_only():
    rows, manifest = read_set()
    fixture_keys = {
        product.product_key for product in parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    }
    labels = json.loads((DATA / "catalogue_labels.json").read_text(encoding="utf-8"))
    used = set()
    for row in rows:
        keys = set(json.loads(row["acceptable_product_keys"]) +
                   json.loads(row["acceptable_analog_keys"]))
        used |= keys
        assert set(json.loads(row["full_catalogue_only_keys"])) == keys - fixture_keys
        for key in keys:
            label = labels[key]
            assert label["name"] and label["vendor"] and label["example_sku"]
            assert label["source_sha256"] == manifest["catalogue"]["sha256"]
            assert label["example_url"].startswith("https://store.softline.ru/")
            rules = json.loads(row["unsuitable_rules"])
            assert label["product_type"] == rules["required_product_type"]
            assert all(not re.search(pattern, label["vendor"], re.I)
                       for pattern in rules["excluded_vendor_patterns"])
            if rules["require_complete_server"]:
                assert label["complete_server"] is True
    assert set(labels) == used


@pytest.mark.parametrize("query_id", ["b2b-001", "b2b-027", "new-unseen-id", "Клиент-42"])
def test_a1_split_is_order_independent(query_id):
    # Independent byte-level oracle, including a non-ASCII id of our own.
    value = int.from_bytes(hashlib.sha256(query_id.encode("utf-8")).digest(), "big")
    assert split(query_id) == ("dev" if value % 100 < 40 else "test")


def test_a2_provenance_and_pre_output_labelling():
    _, manifest = read_set()
    readme = (DATA / "README.md").read_text(encoding="utf-8")
    assert manifest["catalogue"]["sha256"] == (
        "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    )
    assert manifest["catalogue"]["sha256"] in readme
    assert manifest["catalogue"]["catalogue_date"] in readme
    for text in ("before any agent output was inspected", "selected_sku", "every top-4 card",
                 "unknown", "test", "scripts/fetch_data.sh", "full_catalogue_only_keys"):
        assert text in readme
