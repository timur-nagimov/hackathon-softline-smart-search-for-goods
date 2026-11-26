"""Independent XML evidence audit; do not import the fixture generator/parser.

Counts below pin the reviewed 2026-11-25 extract, not manifest declarations.
This checks committed evidence, without claiming to reverify the absent full feed.
"""

import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
XML = FIXTURES / "feed_sample.xml"
PROVENANCE = FIXTURES / "feed_provenance.json"
ORGANISER_GROUPS = {
    "121231": 803,
    "391338": 1,
    "3761": 31,
    "22268": 42,
    "306539": 11,
    "173614": 48,
    "173615": 450,
    "442025": 6,
    "444870": 56,
    "46421": 472,
    "414326": 1,
    "447242": 1,
    "447243": 1,
    "437421": 6,
    "165034": 1,
}
HARDWARE_SCOPES = {
    "86563": ("Rack-серверы", 21),
    "87268": ("Микросерверы", 1),
    "70824": ("Ноутбуки", 49),
    "98189": ("Системы хранения данных", 51),
}


def audit_fixture(path, provenance):
    """Stream rows, validate structure/coverage, then cross-check manifest evidence.

    Structural checks precede hashes so corrupted copies explain the actual defect.
    Retain only category metadata and compact offer facts, releasing XML subtrees.
    """
    categories = {}
    offers = {}
    stack = []
    for event, node in ET.iterparse(path, events=("start", "end")):
        if event == "start":
            stack.append(node)
            continue
        if node.tag == "category":
            identifier = node.get("id")
            assert identifier and identifier not in categories, (
                f"duplicate category ID {identifier}"
            )
            categories[identifier] = (node.get("parentId"), node.text)
        elif node.tag == "offer":
            sku = node.get("id")
            assert sku and sku not in offers, f"duplicate offer ID {sku}"
            offers[sku] = {
                "category": node.findtext("categoryId"),
                "group": node.get("group_id"),
                "vendor": node.findtext("vendorUrl", "").rstrip("/"),
                "name": node.findtext("name", ""),
                "types": [p.text for p in node.findall("param[@name='Тип продукта']")],
            }
        if node.tag in {"category", "offer"}:
            stack[-2].remove(node)
            node.clear()
        stack.pop()

    def ancestry(identifier):
        chain = []
        while identifier is not None:
            assert identifier in categories, f"broken category ancestry: missing {identifier}"
            assert identifier not in chain, f"broken category ancestry: cycle at {identifier}"
            chain.append(identifier)
            identifier = categories[identifier][0]
        assert chain, "missing category reference"
        return chain

    for identifier in categories:
        ancestry(identifier)
    groups = Counter()
    scopes = defaultdict(set)
    members = defaultdict(set)
    roots = defaultdict(set)
    root_first = set()
    storage_leaves = Counter()
    for sku, row in offers.items():
        chain = ancestry(row["category"])
        if not roots[chain[-1]]:
            root_first.add(sku)
        roots[chain[-1]].add(sku)
        group = row["group"]
        if group:
            ancestry(group)
            groups[group] += 1
        if group in ORGANISER_GROUPS:
            assert row["types"] == ["софт"], f"organiser SKU {sku} is not software"
            members["organiser_group"].add(sku)
        if row["vendor"].endswith("/webinar"):
            members["organiser_mts_vendor"].add(sku)
        if row["vendor"].endswith("/cyberprotect") and "1033" in chain:
            members["organiser_cyber_category"].add(sku)
        for scope in HARDWARE_SCOPES.keys() & set(chain):
            assert row["types"] == ["электроника"], f"hardware SKU {sku} has wrong type"
            scopes[scope].add(sku)
            members["full_hardware_scope"].add(sku)
            if scope == "98189":
                storage_leaves[categories[row["category"]][1]] += 1
            elif scope in {"86563", "87268"}:
                # Category evidence plus actual product row, not a description keyword.
                assert row["name"].startswith(
                    ("Rack-сервер ", "Сервер ", "Микросервер ", "Рабочая станция ")
                ), f"server scope contains accessory SKU {sku}: {row['name']}"
    members["root_stratum"] = root_first

    for group, expected in ORGANISER_GROUPS.items():
        assert groups[group] == expected, (
            f"required organiser group {group}: {groups[group]} != {expected}"
        )
    for scope, (name, expected) in HARDWARE_SCOPES.items():
        assert categories[scope][1] == name, f"hardware scope {scope} category name changed"
        assert len(scopes[scope]) == expected, (
            f"required hardware scope {scope}: expected {expected}"
        )
    assert len(members["organiser_group"]) == 1930, "required organiser membership"
    assert len(members["full_hardware_scope"]) == 122, "required hardware membership"
    assert len(members["organiser_mts_vendor"]) == 3, "required MTS vendor membership"
    assert len(members["organiser_cyber_category"]) == 560, "required Cyber backup membership"
    # The full storage subtree includes eight options. Do not mislabel all 51 as appliances.
    assert storage_leaves == {
        "Сетевые хранилища (NAS)": 34,
        "Сетевые системы хранения данных": 9,
        "Опции к системам хранения": 8,
    }, "storage equipment/accessory category coverage"
    assert len(offers) == 2263, "unique XML offer count"
    assert len(categories) == 337, "valid XML category count"
    assert len(roots) == 47, "populated XML root count"
    assert set(roots) == {key for key, (parent, _) in categories.items() if parent is None}, (
        "category roots must all be populated"
    )

    declared_ids = [item["id"] for item in provenance["offers"]]
    assert len(set(declared_ids)) == len(declared_ids), "duplicate provenance offer ID"
    assert set(declared_ids) == set(offers), "XML/provenance offer IDs differ"
    assert dict(groups) == provenance["selected_group_counts"], "XML/provenance group counts differ"
    assert {key: len(value) for key, value in scopes.items()} == provenance[
        "hardware_scope_counts"
    ], "XML/provenance hardware counts differ"
    assert set(roots) == set(provenance["populated_roots"]), "XML/provenance roots differ"
    for reason, actual_ids in members.items():
        declared = {item["id"] for item in provenance["offers"] if reason in item["reasons"]}
        assert actual_ids == declared, f"XML/provenance {reason} membership differs"
        assert len(actual_ids) == provenance["selection_reason_counts"][reason], (
            f"XML/provenance {reason} count differs"
        )
    assert len(offers) == provenance["fixture_offers"], "XML/provenance offer count differs"
    assert len(categories) == provenance["fixture_categories"], (
        "XML/provenance category count differs"
    )
    size = 0
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    assert digest.hexdigest() == provenance["fixture_sha256"], "fixture SHA256 mismatch"
    assert size == provenance["fixture_bytes"] == 4_213_999, "fixture byte size mismatch"
    assert size <= 5_000_000, "fixture exceeds SPEC size limit"
    return members


def test_a1_committed_xml_coverage():
    audit_fixture(XML, json.loads(PROVENANCE.read_text()))


@pytest.mark.parametrize(
    "corruption", ["removed_sku", "duplicate_id", "invalid_parent", "wrong_hash"]
)
def test_a2_corrupted_copies_fail_with_specific_error(tmp_path, corruption):
    """Mutations are synthetic corruptions of local copies, never source edits."""
    provenance = deepcopy(json.loads(PROVENANCE.read_text()))
    tree = ET.parse(XML)
    offers = tree.find("shop/offers")
    required = next(node for node in offers if node.get("group_id") == "22268")
    if corruption == "removed_sku":
        offers.remove(required)
        error = "required organiser group 22268"
    elif corruption == "duplicate_id":
        offers.append(deepcopy(required))
        error = f"duplicate offer ID {required.get('id')}"
    elif corruption == "invalid_parent":
        tree.find("shop/categories/category[@id='86563']").set("parentId", "absent-parent")
        error = "broken category ancestry: missing absent-parent"
    else:
        provenance["fixture_sha256"] = "0" * 64
        error = "fixture SHA256 mismatch"
    corrupted = tmp_path / "synthetically_corrupted.xml"
    if corruption == "wrong_hash":
        corrupted.write_bytes(XML.read_bytes())
    else:
        tree.write(corrupted, encoding="utf-8", xml_declaration=True)
    with pytest.raises(AssertionError, match=error):
        audit_fixture(corrupted, provenance)


@pytest.mark.parametrize(
    "corruption",
    ["removed_hardware", "category_cycle", "accessory", "wrong_type", "counter", "membership"],
)
def test_audit_rejects_novel_structural_and_provenance_corruptions(tmp_path, corruption):
    provenance = json.loads(PROVENANCE.read_text())
    tree = ET.parse(XML)
    offers = tree.find("shop/offers")
    rack = next(node for node in offers if node.findtext("categoryId") == "86563")
    if corruption == "removed_hardware":
        offers.remove(rack)
        error = "required hardware scope 86563"
    elif corruption == "category_cycle":
        tree.find("shop/categories/category[@id='86562']").set("parentId", "86563")
        error = "broken category ancestry: cycle"
    elif corruption == "accessory":
        rack.find("name").text = "Шасси для сервера, без процессора"
        error = f"server scope contains accessory SKU {rack.get('id')}"
    elif corruption == "wrong_type":
        rack.find("param[@name='Тип продукта']").text = "софт"
        error = f"hardware SKU {rack.get('id')} has wrong type"
    elif corruption == "counter":
        provenance["selected_group_counts"]["121231"] -= 1
        error = "XML/provenance group counts differ"
    else:
        # Preserve the claimed count while falsely assigning an organiser reason.
        source = next(item for item in provenance["offers"] if "organiser_group" in item["reasons"])
        target = next(
            item for item in provenance["offers"] if "organiser_group" not in item["reasons"]
        )
        source["reasons"].remove("organiser_group")
        target["reasons"].append("organiser_group")
        error = "XML/provenance organiser_group membership differs"
    corrupted = tmp_path / "synthetically_corrupted.xml"
    if corruption in {"counter", "membership"}:
        corrupted.write_bytes(XML.read_bytes())
    else:
        tree.write(corrupted, encoding="utf-8", xml_declaration=True)
    with pytest.raises(AssertionError, match=error):
        audit_fixture(corrupted, provenance)
