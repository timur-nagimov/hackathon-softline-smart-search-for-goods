"""Fixture regressions use explicitly synthetic XML; committed fixture is genuine."""

import hashlib
import importlib.util
import json
import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("make_fixture", ROOT / "scripts/make_fixture.py")
fixture_tools = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fixture_tools)


def synthetic_feed(tmp_path):
    """A target, three hardware scopes, family and two root strata."""
    catalog = ET.Element("yml_catalog", date="2026-11-25 14:12")
    shop = ET.SubElement(catalog, "shop")
    categories = ET.SubElement(shop, "categories")
    for identifier, parent, name in [
        ("1", None, "Software"),
        ("2", None, "Hardware"),
        ("121231", "1", "Astra Linux"),
        ("win", "1", "Windows 11"),
        ("86563", "2", "Rack-серверы"),
        ("87268", "2", "Микросерверы"),
        ("70824", "2", "Ноутбуки"),
        ("98189", "2", "Системы хранения данных"),
        ("nas", "98189", "NAS"),
    ]:
        attrs = {"id": identifier}
        if parent:
            attrs["parentId"] = parent
        ET.SubElement(categories, "category", attrs).text = name
    offers = ET.SubElement(shop, "offers")
    for index, category in enumerate(
        ["121231", "121231", "86563", "87268", "70824", "nas", "win", "win"]
    ):
        attrs = {"id": str(index), "available": "true"}
        if category in {"121231", "win"}:
            attrs["group_id"] = category
        offer = ET.SubElement(offers, "offer", attrs)
        ET.SubElement(offer, "name").text = f"Synthetic offer {index}"
        ET.SubElement(offer, "url").text = f"https://store.softline.ru/synthetic/sku-{index}/"
        ET.SubElement(offer, "categoryId").text = category
        for value in ["RU", "EN"]:
            ET.SubElement(offer, "param", name="Language").text = value
    source = tmp_path / "synthetic.xml"
    ET.indent(catalog)
    ET.ElementTree(catalog).write(source, encoding="utf-8", xml_declaration=True)
    return source


def test_a1_repeat_coverage_and_provenance(tmp_path):
    source = synthetic_feed(tmp_path)
    output = tmp_path / "fixture.xml"
    provenance = tmp_path / "fixture.json"
    first = fixture_tools.generate(source, output, provenance)
    original = output.read_bytes(), provenance.read_bytes()
    fixture_tools.generate(source, output, provenance)
    assert original == (output.read_bytes(), provenance.read_bytes())
    assert len(original[0]) <= 5_000_000
    offers = ET.parse(output).findall(".//offer")
    assert [offer.get("id") for offer in offers] == [str(i) for i in range(7)]
    assert all([p.text for p in offer.findall("param")] == ["RU", "EN"] for offer in offers)
    assert first["selected_group_counts"]["121231"] == 2
    assert first["hardware_scope_counts"] == {
        "70824": 1,
        "86563": 1,
        "87268": 1,
        "98189": 1,
    }
    assert first["populated_roots"] == ["1", "2"]
    assert first["fixture_sha256"] == hashlib.sha256(original[0]).hexdigest()


def test_a1_size_failure_keeps_existing_output(tmp_path, monkeypatch):
    source = synthetic_feed(tmp_path)
    output = tmp_path / "fixture.xml"
    output.write_bytes(b"previous valid fixture")
    monkeypatch.setattr(fixture_tools, "MAX_BYTES", 10)
    with pytest.raises(ValueError, match=r"Required coverage is \d+ bytes.*no SKUs dropped"):
        fixture_tools.generate(source, output, tmp_path / "fixture.json")
    assert output.read_bytes() == b"previous valid fixture"


def test_a1_vendor_and_category_scopes_are_not_limited_to_known_groups(tmp_path):
    source = synthetic_feed(tmp_path)
    tree = ET.parse(source)
    categories = tree.find(".//categories")
    ET.SubElement(categories, "category", id="1033", parentId="1").text = "Backup"
    ET.SubElement(categories, "category", id="future", parentId="1033").text = "New product"
    offers = tree.find(".//offers")
    for identifier, category, vendor in [
        ("new-cyber", "future", "cyberprotect"),
        ("new-mts", "1", "webinar"),
    ]:
        offer = ET.SubElement(offers, "offer", id=identifier)
        ET.SubElement(offer, "name").text = "Synthetic scope offer"
        ET.SubElement(offer, "categoryId").text = category
        ET.SubElement(offer, "vendorUrl").text = f"https://store.softline.ru/{vendor}/"
    tree.write(source, encoding="utf-8")
    report = fixture_tools.generate(source, tmp_path / "output.xml", tmp_path / "report.json")
    selected = {offer["id"]: offer["reasons"] for offer in report["offers"]}
    assert selected["new-cyber"] == ["organiser_cyber_category"]
    assert selected["new-mts"] == ["organiser_mts_vendor"]


def test_projection_retains_meaningful_repeated_params_units_and_order(tmp_path):
    source = synthetic_feed(tmp_path)
    tree = ET.parse(source)
    offer = tree.find(".//offer")
    ET.SubElement(offer, "vendorCode")
    ET.SubElement(offer, "param", name="Unknown").text = " ДРУГОЕ ИЛИ ОТСУТСТВУЕТ "
    ET.SubElement(offer, "param", name="Unknown").text = "Не указано"
    ET.SubElement(offer, "param", name="Unknown")
    ET.SubElement(offer, "param", name="Capacity", unit="ГБ").text = "16"
    ET.SubElement(offer, "param", name="Capacity", unit="ГБ").text = "32"
    ET.SubElement(offer, "param", name="Remark").text = "другое или отсутствует?"
    ET.SubElement(offer, "description").text = " Не указано "
    tree.write(source, encoding="utf-8")
    output = tmp_path / "output.xml"
    report = fixture_tools.generate(source, output, tmp_path / "report.json")
    parsed = ET.parse(output).find(".//offer")
    assert parsed.findtext("vendorCode") is None
    assert parsed.findtext("description") == " Не указано "
    assert [(p.get("name"), p.text, p.get("unit")) for p in parsed.findall("param")] == [
        ("Language", "RU", None),
        ("Language", "EN", None),
        ("Capacity", "16", "ГБ"),
        ("Capacity", "32", "ГБ"),
        ("Remark", "другое или отсутствует?", None),
    ]
    assert report["projection_counts"] == {
        "dropped_empty_leaves": 2,
        "dropped_empty_by_tag": {"param": 1, "vendorCode": 1},
        "dropped_placeholder_params": 2,
        "dropped_placeholder_by_value": {"другое или отсутствует": 1, "не указано": 1},
    }


@pytest.mark.parametrize(
    "payload",
    [b"<html>download error</html>", b"<yml_catalog><shop>", b"<yml_catalog/>"],
)
def test_a2_invalid_download_preserves_feed(tmp_path, payload):
    existing = synthetic_feed(tmp_path)
    before = existing.read_bytes()
    invalid = tmp_path / "invalid.xml"
    invalid.write_bytes(payload)
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/fetch_data.sh"), str(existing)],
        env={**os.environ, "FEED_URL": invalid.as_uri()},
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert existing.read_bytes() == before
    assert not list(tmp_path.glob("*.download.*"))


def test_a2_valid_download_and_untracked_feed(tmp_path):
    source = synthetic_feed(tmp_path)
    tree = ET.parse(source)
    for offer in tree.findall(".//offer"):
        ET.SubElement(offer, "param", name="Тип продукта").text = (
            "софт" if offer.get("group_id") else "электроника"
        )
    tree.write(source, encoding="utf-8", xml_declaration=True)
    target = tmp_path / "published.xml"
    subprocess.run(
        ["bash", str(ROOT / "scripts/fetch_data.sh"), str(target)],
        env={**os.environ, "FEED_URL": source.as_uri()},
        check=True,
        capture_output=True,
    )
    assert target.read_bytes() == source.read_bytes()
    tracked = subprocess.check_output(["git", "ls-files", "data/feed.xml"], cwd=ROOT)
    assert tracked == b""


def test_a1_real_fixture_manifest():
    path = ROOT / "tests/fixtures/feed_sample.xml"
    report = json.loads((path.parent / "feed_provenance.json").read_text())
    assert report["fixture_sha256"] == fixture_tools.digest(path)
    assert path.stat().st_size == report["fixture_bytes"] <= 5_000_000
    offers = ET.parse(path).findall(".//offer")
    assert len(offers) == report["fixture_offers"]
    assert fixture_tools.TARGET_GROUPS <= report["selected_group_counts"].keys()
    assert {key: report["selected_group_counts"][key] for key in fixture_tools.TARGET_GROUPS} == {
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
    assert {"16940", "222227", "344604", "286676"} <= report["selected_group_counts"].keys()
    assert report["selection_reason_counts"]["organiser_group"] == 1930
    assert report["selection_reason_counts"]["root_stratum"] == 47
    assert report["source_offers"] == 136_040
    assert report["hardware_scope_counts"] == {
        "70824": 49,
        "86563": 21,
        "87268": 1,
        "98189": 51,
    }
