"""Static curation checks against genuine feed fixture; no feature imports."""

import json
import os
import re
import runpy
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

import yaml

ROOT = Path(__file__).resolve().parents[1]
FEED_FIXTURE = Path(
    os.environ.get("RELATION_DATA_FEED", ROOT / "tests/fixtures/feed_sample.xml")
)


def relation_data():
    return yaml.safe_load((ROOT / "knowledge/relations.yaml").read_text())


def fixture_groups():
    tree = ElementTree.parse(FEED_FIXTURE)
    return {
        f"group:{offer.attrib['group_id']}"
        for offer in tree.findall(".//offer")
        if offer.get("group_id")
    }


def test_directed_evidence_schema_and_real_endpoints():
    data = relation_data()
    assert data["schema_version"] == 1
    groups = fixture_groups()
    seen = set()
    ids = set()
    for row in data["entries"]:
        assert row["id"] not in ids
        ids.add(row["id"])
        assert row["direction"] == "source_to_target"
        assert row["source"] != row["target"]
        for key in ("source", "target"):
            assert re.fullmatch(r"group:\d+", row[key])
            assert row[key] in groups, row
        assert row["type"] in {"alternative", "complements", "compatible_with"}
        identity = (row["source"], row["target"], row["type"])
        assert identity not in seen
        seen.add(identity)
        for key in ("reason", "caveat", "category", "verified_by"):
            assert isinstance(row[key], str) and row[key].strip()
        assert date.fromisoformat(row["verified_on"]) <= date.today()
        url = urlparse(row["source_url"])
        assert url.scheme == "https" and url.hostname
        assert "часто покупают" not in row["reason"].lower()
        if row["type"] == "compatible_with":
            assert row["evidence_status"] == "verified_matrix"
            assert row["source_version"] and row["target_version"]
            assert row["matrix_url"].startswith("https://")
        else:
            assert row["compatibility_badge_eligible"] is False
            assert row["evidence_status"] == {
                "alternative": "functional_alternative",
                "complements": "task_template",
            }[row["type"]]


def test_astra_and_office_acceptance_coverage():
    rows = relation_data()["entries"]
    astra = [r for r in rows if r["source"] == "group:121231"]
    assert len({r["target"] for r in astra}) >= 3
    assert len({r["category"] for r in astra}) >= 2
    tree = ElementTree.parse(FEED_FIXTURE)
    target_keys = {r["target"] for r in astra}
    actual_categories = {
        offer.findtext("categoryId")
        for offer in tree.findall(".//offer")
        if f"group:{offer.get('group_id')}" in target_keys
    }
    assert None not in actual_categories
    assert len(actual_categories) >= 2
    assert all(r["type"] == "complements" for r in astra)
    office = [r for r in rows if r["source"] == "group:391338"]
    assert {"group:344604", "group:222227"} <= {r["target"] for r in office}
    assert all(r["type"] == "alternative" and r["caveat"] for r in office)


def test_office_targets_are_office_products_in_genuine_category_tree():
    tree = ElementTree.parse(FEED_FIXTURE)
    names = {node.get("id"): node.text for node in tree.findall(".//category")}
    assert "МойОфис" in names["344604"]
    assert "Р7-Офис" in names["222227"]


def test_alternatives_and_five_task_templates():
    data = relation_data()
    edges = {(r["source"], r["target"], r["type"]) for r in data["entries"]}
    for target in ("121231", "165644", "407730"):
        assert ("group:286676", f"group:{target}", "alternative") in edges
    for source in ("61968", "306539"):
        for target in ("360667", "33846"):
            assert (f"group:{source}", f"group:{target}", "alternative") in edges
    templates = data["task_templates"]
    assert {t["id"] for t in templates} == {
        "workplace", "signing", "remote_access", "backup_storage", "vulnerability_protection"
    }
    by_id = {r["id"]: r for r in data["entries"]}
    for template in templates:
        assert template["reason"] and template["caveat"]
        assert template["entry_ids"]
        for entry_id in template["entry_ids"]:
            assert by_id[entry_id]["type"] == "complements"


def test_unavailable_finereader_has_real_alternative_without_fake_source_key():
    rows = relation_data()["unavailable_source_alternatives"]
    assert len(rows) == 1
    row = rows[0]
    assert row["source_name"] == "ABBYY FineReader"
    assert row["source_status"] == "not_in_feed"
    assert "source" not in row
    assert row["target"] == "group:433206"
    assert row["target"] in fixture_groups()
    assert row["type"] == "alternative"
    assert row["direction"] == "source_to_target"
    assert row["evidence_status"] == "functional_alternative"
    assert row["compatibility_badge_eligible"] is False
    assert row["reason"] and row["caveat"] and row["verified_by"]
    assert date.fromisoformat(row["verified_on"]) <= date.today()
    assert row["source_url"].startswith("https://contentai.ru/")


def test_commercial_data_requires_complete_current_catalog_evidence():
    # Empty arrays are valid; future curation must pass the same strict importer.
    validate = runpy.run_path(str(ROOT / "scripts/refresh_commercial_evidence.py"))["validate"]
    products = {}
    for offer in ElementTree.parse(FEED_FIXTURE).findall(".//offer"):
        url = offer.findtext("url")
        key = f"group:{offer.get('group_id')}" if offer.get("group_id") else f"url:{url}"
        raw_price = offer.findtext("price")
        variant = {
            "sku": offer.get("id"),
            "name": offer.findtext("name"),
            "url": url,
            "vendor_code": offer.findtext("vendorCode"),
            "currency": offer.findtext("currencyId"),
            "price": float(raw_price) if raw_price and float(raw_price) > 0 else None,
            "available": offer.get("available") == "true",
            "params": [
                {"name": p.get("name"), "value": p.text, "unit": p.get("unit")}
                for p in offer.findall("param")
            ],
        }
        products.setdefault(key, {"product_key": key, "variants": []})["variants"].append(variant)
    count = 0
    for name in ("promos", "prices"):
        value = json.loads((ROOT / f"knowledge/{name}.json").read_text())
        assert isinstance(value, list)
        count += len(value)
        seen = set()
        for row in value:
            assert row["kind"] == name
            identity = (row["product_key"], row["sku"])
            assert identity not in seen
            seen.add(identity)
            validate(row, list(products.values()), ROOT, datetime.now(UTC))
    assert count <= 6
    text = (ROOT / "docs/recommendation-evidence.md").read_text()
    for rule in (
        "2026-01-31",
        "unusable",
        "24 hours",
        "compatibility_badge_eligible: false",
        "oldprice > price > 0",
        "Missing dates",
        "Any absent comparison field",
    ):
        assert rule in text
