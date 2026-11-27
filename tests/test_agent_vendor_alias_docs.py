"""Keep the documented agent alias values and offline verification reproducible."""

import hashlib
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from search.agent.tools import vendor_matches
from search.feed import normalize_vendor

ROOT = Path(__file__).resolve().parents[1]
SECTION = "## Agent catalogue vendor aliases (separate sidecar)"
TABLE_FIELDS = ("id", "source", "target", "source_url", "product_key", "sku")


def _verify_documented_aliases(root):
    register = root / "knowledge/sources.md"
    section = register.read_text(encoding="utf-8").split(SECTION, 1)[1].split("\n## ", 1)[0]
    # Parse only the Markdown table, so a value elsewhere in the snippet cannot
    # conceal a stale table cell or an alias accidentally attached to another row.
    documented = []
    for line in section.splitlines():
        if not line.startswith("| `") or line.startswith("| `id`"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        source, target = cells[1].split("` → `")
        documented.append(dict(zip(TABLE_FIELDS, [cells[0], source, target, *cells[2:]],
                                   strict=True)))
    assert documented, "No documented agent alias rows found"

    for link in re.findall(r"\]\(([^)]+)\)", section):
        assert (register.parent / link).is_file(), link
    data = yaml.safe_load((root / "knowledge/agent_vendor_aliases.yaml").read_text())
    assert data["schema_version"] == 1
    rows = data["entries"]
    assert len(rows) == len(documented) == 2
    assert len({row["id"] for row in rows}) == len(rows)
    by_id = {row["id"]: row for row in documented}
    for row in rows:
        assert row["id"] in by_id, f"Undocumented alias id: {row['id']!r}"
        for field in TABLE_FIELDS:
            expected = by_id[row["id"]][field]
            assert row[field] == expected, (
                f"{row['id']} {field}: sidecar {row[field]!r} != documented {expected!r}"
            )
        for field in ("catalog_reference", "catalog_date", "verified_on", "verified_by"):
            assert row[field] in section, f"Undocumented {field}: {row[field]!r}"

    fixture = root / "tests/fixtures/feed_sample.xml"
    provenance = json.loads((root / "tests/fixtures/feed_provenance.json").read_text())
    assert hashlib.sha256(fixture.read_bytes()).hexdigest() == provenance["fixture_sha256"]
    catalog = ET.parse(fixture).getroot()
    for row in rows:
        offer = catalog.find(f".//offer[@id='{row['sku']}']")
        assert offer is not None, row["sku"]
        assert row["target"] == "vendor:" + normalize_vendor(offer.findtext("vendor"))
        assert row["source_url"] == offer.findtext("vendorUrl")
        assert row["product_key"] == "group:" + offer.get("group_id")
        assert row["catalog_reference"] == "tests/fixtures/feed_sample.xml"
        assert row["catalog_date"] == catalog.get("date") == provenance["source_date"]
        assert row["type"] == "alias"
        assert row["direction"] == "source_to_target"
        assert row["evidence_status"] == "catalog_documented"
        assert vendor_matches(offer.findtext("vendor"), row["source"],
                              knowledge_dir=root / "knowledge"), row["source"]
    assert not vendor_matches("Независимый Касперский Консалтинг", "Kaspersky",
                              knowledge_dir=root / "knowledge")
    assert not vendor_matches("Unknown Vendor", "Dr.Web", knowledge_dir=root / "knowledge",
                              vendor_url="https://store.softline.ru/drweb/")


def test_documented_alias_values_match_sidecar_fixture_and_vendor_helper():
    _verify_documented_aliases(ROOT)


@pytest.mark.parametrize("row_index", [0, 1])
@pytest.mark.parametrize("field", TABLE_FIELDS)
def test_sidecar_value_drift_names_changed_value(tmp_path, row_index, field):
    for relative in ("knowledge/sources.md", "knowledge/agent_vendor_aliases.yaml",
                     "tests/fixtures/feed_sample.xml", "tests/fixtures/feed_provenance.json"):
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, destination)
    sidecar = tmp_path / "knowledge/agent_vendor_aliases.yaml"
    data = yaml.safe_load(sidecar.read_text())
    changed = data["entries"][row_index][field] + "-changed"
    data["entries"][row_index][field] = changed
    sidecar.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(AssertionError, match=re.escape(changed)):
        _verify_documented_aliases(tmp_path)
