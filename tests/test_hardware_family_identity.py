"""Tiny original-source and synthetic controls for the independent family helper."""

import hashlib
import json
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

import pytest

from search.families import hardware_family_identity
from search.feed import parse_feed
from search.models import Product

ROOT = Path(__file__).resolve().parents[1]
SKUS = ("467607", "467608", "467609")
TITLE = "Rack-сервер DEPO Storm 3470E2A"


@pytest.fixture(scope="module")
def source_products(tmp_path_factory):
    """Parse only the four reviewed original rows through the production parser."""
    fixture = ROOT / "tests/fixtures/feed_sample.xml"
    assert hashlib.sha256(fixture.read_bytes()).hexdigest() == (
        "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678"
    )
    root = ET.parse(fixture).getroot()
    categories = {e.get("id"): e for e in root.findall("shop/categories/category")}
    offers = {e.get("id"): e for e in root.findall("shop/offers/offer")}
    saved = json.loads((ROOT / "docs/audits/family-diversity/responses.json").read_text())
    witness = next(r for r in saved["responses"] if r["query"] == "сервер")

    tiny = ET.Element("yml_catalog", root.attrib)
    shop = ET.SubElement(tiny, "shop")
    cats = ET.SubElement(shop, "categories")
    needed = set()
    for key in ("86563", "87268"):
        while key:
            needed.add(key)
            key = categories[key].get("parentId")
    for key in sorted(needed):
        cats.append(deepcopy(categories[key]))
    target = ET.SubElement(shop, "offers")
    for entry in witness["top4"]:
        original = entry["original"]
        sku = original["attributes"]["id"]
        offer = offers[sku]
        fields, params = {}, []
        for child in offer:
            if child.tag == "param":
                params.append({"name": child.get("name"), "value": child.text,
                               "unit": child.get("unit")})
            else:
                fields.setdefault(child.tag, []).append(child.text)
        category = categories[fields["categoryId"][0]]
        row = {"attributes": dict(offer.attrib), "fields": fields, "params": params,
               "group_leaf_category": None,
               "category": {"name": category.text, "parent_id": category.get("parentId")}}
        row["extracted_row_sha256"] = hashlib.sha256(json.dumps(
            row, ensure_ascii=False, sort_keys=True
        ).encode()).hexdigest()
        assert row == original  # Exact independent XML/witness join, not title-only.
        target.append(deepcopy(offer))
    path = tmp_path_factory.mktemp("hardware-family") / "reviewed.xml"
    ET.ElementTree(tiny).write(path, encoding="utf-8")
    return {p.variants[0].sku: p for p in parse_feed(path)}


def _config(source, sku="synthetic-new-config"):
    product = deepcopy(source)
    variant = product.variants[0]
    variant.sku = sku
    variant.url = f"https://example.test/config/{sku}"
    variant.raw_fields["attributes"]["id"] = sku
    variant.raw_fields["fields"]["url"] = [variant.url]
    product.product_key = f"url:{variant.url}"
    return product


def _title(product, title):
    product.name = title
    product.variants[0].name = title
    product.variants[0].raw_fields["fields"]["name"] = [title]


def _param(product, name, *values):
    params = product.variants[0].params
    params[:] = [p for p in params if p["name"] != name]
    params.extend({"name": name, "value": value, "unit": None} for value in values)


def test_a1_genuine_reviewed_configurations_share_family_without_source_changes(source_products):
    products = [source_products[sku] for sku in SKUS]
    snapshots = [p.to_dict() for p in products]
    identities = [hardware_family_identity(p) for p in products]
    assert len({p.product_key for p in products}) == 3
    assert len({p.variants[0].url for p in products}) == 3
    assert len({p.variants[0].vendor_code for p in products}) == 3
    assert {p["value"] for product in products for p in product.variants[0].params
            if p["name"] == "Серия процессора"} == {"Xeon Silver", "Xeon Gold"}
    assert len({i["key"] for i in identities}) == 1
    for product, identity in zip(products, identities, strict=True):
        assert identity["proven"] is True
        assert identity["key"] != product.product_key
        evidence, = identity["evidence"]
        assert evidence["sku"] == product.variants[0].sku
        assert evidence["vendor"] == {"field": "vendor", "value": "DEPO"}
        assert evidence["model"] == {"field": "name", "value": TITLE, "identity": "3470e2a"}
        assert evidence["series"] == {"field": "param:Серия сервера", "value": "Storm"}
        assert evidence["source"] == "каталог"
        assert "family-diversity" in evidence["review"]
        assert evidence["url"] == product.variants[0].url
        json.dumps(identity, allow_nan=False)
    assert [p.to_dict() for p in products] == snapshots


def test_a1_novel_cpu_ram_configuration_needs_no_sku_or_url_allowlist(source_products):
    source = source_products[SKUS[0]]
    novel = _config(source)
    _param(novel, "Серия процессора", "Synthetic CPU 999")
    _param(novel, "Объем памяти", "1536")
    _param(novel, "Модель", "3470E2A")
    novel.variants[0].vendor_code = "synthetic-configuration-identifier"
    snapshot = novel.to_dict()
    identity = hardware_family_identity(novel)
    assert identity["proven"] is True
    assert identity["key"] == hardware_family_identity(source)["key"]
    assert identity["evidence"][0]["explicit_models"] == [
        {"field": "param:Модель", "value": "3470E2A"}
    ]
    assert novel.to_dict() == snapshot


def test_a1_second_synthetic_vendor_model_pair_uses_the_same_rule(source_products):
    products = [_config(source_products[SKUS[0]], f"synthetic-{i}") for i in (1, 2)]
    for product in products:
        product.vendor = product.raw_fields["vendor"] = "Synthetic Vendor"
        product.variants[0].raw_fields["fields"]["vendor"] = ["Synthetic Vendor"]
        _title(product, "Rack-сервер Synthetic Vendor Helix ZX9000A")
        _param(product, "Серия сервера", "Helix")
        _param(product, "Модель", "ZX9000A")
    _param(products[0], "Серия процессора", "Synthetic CPU A")
    _param(products[1], "Серия процессора", "Synthetic CPU B")
    snapshots = [p.to_dict() for p in products]
    left, right = [hardware_family_identity(p) for p in products]
    assert left["proven"] is right["proven"] is True
    assert left["key"] == right["key"]
    assert left["key"] != hardware_family_identity(source_products[SKUS[0]])["key"]
    assert left["evidence"][0]["vendor"]["value"] == "Synthetic Vendor"
    assert left["evidence"][0]["model"]["identity"] == "zx9000a"
    assert [p.to_dict() for p in products] == snapshots


@pytest.mark.parametrize("case", [
    "other_model", "generic_title", "title_suffix", "other_vendor", "missing_vendor",
    "missing_raw_vendor", "conflicting_raw_vendor", "missing_title_source",
    "conflicting_source_title", "missing_series", "conflicting_series", "repeated_series",
    "generic_model", "conflicting_model", "repeated_conflicting_model", "blank_model",
    "conflicting_model_alias", "laptop_series", "missing_type", "conflicting_type",
    "missing_category", "conflicting_category", "software_group", "software", "service",
    "no_variants", "missing_source", "source_sku_conflict", "product_vendor_conflict",
    "product_title_conflict", "product_category_conflict", "incomplete_server",
    "malformed_source_fields", "malformed_source_attributes", "source_url_conflict",
])
def test_a2_missing_generic_or_conflicting_evidence_keeps_exact_key(source_products, case):
    product = _config(source_products[SKUS[0]])
    variant = product.variants[0]
    fields = variant.raw_fields["fields"]
    if case == "other_model":
        _title(product, TITLE.replace("3470E2A", "3480E2A"))
        _param(product, "Модель", "3470E2A")
    elif case == "generic_title":
        _title(product, "Rack-сервер DEPO Storm")
    elif case == "title_suffix":
        _title(product, TITLE + " / 3480E2A")
    elif case == "other_vendor":
        product.vendor = product.raw_fields["vendor"] = "Other vendor"
        fields["vendor"] = ["Other vendor"]
    elif case == "missing_vendor":
        product.vendor = ""
    elif case == "missing_raw_vendor":
        fields.pop("vendor")
    elif case == "conflicting_raw_vendor":
        fields["vendor"].append("Other vendor")
    elif case == "missing_title_source":
        fields.pop("name")
    elif case == "conflicting_source_title":
        fields["name"] = [TITLE.replace("3470E2A", "3480E2A")]
    elif case == "missing_series":
        _param(product, "Серия сервера")
    elif case == "conflicting_series":
        _param(product, "Серия сервера", "Stream")
    elif case == "repeated_series":
        _param(product, "Серия сервера", "Storm", "Stream")
    elif case in {"generic_model", "conflicting_model", "blank_model"}:
        _param(product, "Модель", {"generic_model": "Storm", "conflicting_model": "3480E2A",
                                  "blank_model": ""}[case])
    elif case == "repeated_conflicting_model":
        _param(product, "Модель", "3470E2A", "3480E2A")
    elif case == "conflicting_model_alias":
        _param(product, "Модель сервера", "3480E2A")
    elif case == "laptop_series":
        _param(product, "Серия ноутбука", "3470E2A")
    elif case == "missing_type":
        _param(product, "Тип продукта")
    elif case == "conflicting_type":
        _param(product, "Тип продукта", "электроника", "софт")
    elif case == "missing_category":
        fields.pop("categoryId")
    elif case == "conflicting_category":
        fields["categoryId"] = ["86563", "87268"]
    elif case == "software_group":
        variant.raw_fields["attributes"]["group_id"] = "123"
    elif case in {"software", "service"}:
        product.product_type = "софт" if case == "software" else "услуга"
    elif case == "no_variants":
        product.variants.clear()
    elif case == "missing_source":
        variant.raw_fields.clear()
    elif case == "source_sku_conflict":
        variant.raw_fields["attributes"]["id"] = "other"
    elif case == "product_vendor_conflict":
        product.raw_fields["vendor"] = None
    elif case == "product_title_conflict":
        product.name = "DEPO Storm 3480E2A"
    elif case == "product_category_conflict":
        product.category_ids.append("87268")
    elif case == "incomplete_server":
        product.raw_fields["complete_server"] = False
    elif case == "malformed_source_fields":
        variant.raw_fields["fields"] = None
    elif case == "malformed_source_attributes":
        variant.raw_fields["attributes"] = None
    elif case == "source_url_conflict":
        fields["url"] = ["https://example.test/another-source-row"]
    snapshot = product.to_dict()
    assert hardware_family_identity(product) == {
        "key": product.product_key, "proven": False, "evidence": []
    }
    assert product.to_dict() == snapshot


def test_a2_distinct_source_model_and_software_remain_unconfirmed(source_products):
    stream = source_products["531625"]
    software = [Product(f"group:{i}", TITLE, vendor="DEPO") for i in (1, 2)]
    products = [stream, *software, Product(" original key ", "Generic server",
                                         vendor="DEPO", product_type="электроника")]
    identities = [hardware_family_identity(p) for p in products]
    assert len({i["key"] for i in identities}) == len(products)
    assert all(i == {"key": p.product_key, "proven": False, "evidence": []}
               for p, i in zip(products, identities, strict=True))


def test_a2_independently_proven_distinct_models_and_vendors_never_merge(source_products):
    first = _config(source_products[SKUS[0]], "synthetic-distinct-model")
    _title(first, TITLE.replace("3470E2A", "3480E2B"))
    _param(first, "Модель", "3480E2B")
    second = _config(source_products[SKUS[0]], "synthetic-distinct-vendor")
    second.vendor = second.raw_fields["vendor"] = "Synthetic Vendor"
    second.variants[0].raw_fields["fields"]["vendor"] = ["Synthetic Vendor"]
    _title(second, TITLE.replace("DEPO", "Synthetic Vendor"))
    products = [source_products[SKUS[0]], first, second]
    identities = [hardware_family_identity(p) for p in products]
    assert all(i["proven"] for i in identities)
    assert len({i["key"] for i in identities}) == 3
    assert [hardware_family_identity(p) for p in reversed(products)] == identities[::-1]
    # Spelling/whitespace normalization does not discard significant model suffixes.
    normalized = deepcopy(first)
    normalized.vendor = " depo "
    normalized.name = normalized.name.upper()
    normalized.variants[0].name = normalized.name
    normalized.variants[0].raw_fields["fields"]["name"] = [normalized.name]
    assert hardware_family_identity(normalized)["key"] == identities[1]["key"]


def test_a2_all_variants_must_agree_and_calls_are_independent(source_products):
    first = _config(source_products[SKUS[0]], "first")
    second = _config(source_products[SKUS[1]], "second")
    expected = hardware_family_identity(first)
    polluted = hardware_family_identity(first)
    polluted["evidence"][0]["vendor"]["value"] = "caller mutation"
    polluted["evidence"].clear()
    assert hardware_family_identity(first) == expected
    products = [first, second, source_products["531625"]]
    forward = {p.product_key: hardware_family_identity(p) for p in products}
    reverse = {p.product_key: hardware_family_identity(p) for p in reversed(products)}
    assert forward == reverse
    combined = deepcopy(first)
    combined.variants.append(deepcopy(second.variants[0]))
    assert hardware_family_identity(combined)["key"] == expected["key"]
    _param(second, "Модель", "3480E2A")
    combined.variants[1] = second.variants[0]
    assert hardware_family_identity(combined) == {
        "key": combined.product_key, "proven": False, "evidence": []
    }
    assert hardware_family_identity(first) == expected
    unknown = hardware_family_identity(source_products["531625"])
    unknown["evidence"].append({"contamination": True})
    assert hardware_family_identity(source_products["531625"])["evidence"] == []


@pytest.mark.parametrize("series", ["Storm", "DEPO Storm"])
@pytest.mark.parametrize("suffix", [".", "-", "..--."])
def test_t1529_a1_trailing_model_punctuation_preserves_identity(source_products, series, suffix):
    plain = _config(source_products[SKUS[0]])
    _param(plain, "Серия сервера", series)
    punctuated = deepcopy(plain)
    _title(punctuated, TITLE + suffix)
    distinct = deepcopy(plain)
    _title(distinct, TITLE.replace("3470E2A", "3450G4"))
    products = [plain, punctuated, distinct]
    snapshots = [p.to_dict() for p in products]
    identities = [hardware_family_identity(p) for p in products]
    assert all(i["proven"] for i in identities)
    assert identities[0]["key"] == identities[1]["key"]
    assert identities[0]["key"] != identities[2]["key"]
    assert identities[0]["key"] == hardware_family_identity(source_products[SKUS[0]])["key"]
    assert identities[1]["evidence"][0]["model"] == {
        "field": "name", "value": TITLE + suffix, "identity": "3470e2a"
    }
    assert identities[1]["evidence"][0]["series"]["value"] == series
    assert [p.to_dict() for p in products] == snapshots


@pytest.mark.parametrize("model", ["AB123-CD", "AB123.CD"])
def test_t1529_a1_internal_model_punctuation_remains_significant(source_products, model):
    product = _config(source_products[SKUS[0]])
    _title(product, TITLE.replace("3470E2A", model))
    identity = hardware_family_identity(product)
    assert identity["proven"] is True
    assert identity["evidence"][0]["model"]["identity"] == model.casefold()
    _title(product, TITLE.replace("3470E2A", model.replace("-", "").replace(".", "")))
    assert hardware_family_identity(product)["key"] != identity["key"]


@pytest.mark.parametrize("malformed", [{"value": "электроника"}, {}, {"name": "Модель"}])
def test_t1529_a2_malformed_parameter_returns_unconfirmed_without_mutation(
    source_products, malformed
):
    # Hand-built from a valid Product snapshot; no parser repair can mask the defect.
    product = Product.from_dict(source_products[SKUS[0]].to_dict())
    product.variants[0].params.append(deepcopy(malformed))
    snapshot = product.to_dict()
    assert hardware_family_identity(product) == {
        "key": product.product_key, "proven": False, "evidence": []
    }
    assert product.to_dict() == snapshot


@pytest.mark.parametrize(("vendor", "title", "series"), [
    ("Инферит", "Rack-сервер INFERIT RS200", None),
    ("Supermicro", "SuperServer 621P-TRT", "SuperServer"),
])
def test_t1529_a3_documented_unsupported_shapes_remain_unproven(
    source_products, vendor, title, series
):
    product = _config(source_products[SKUS[0]])
    product.vendor = product.raw_fields["vendor"] = vendor
    product.variants[0].raw_fields["fields"]["vendor"] = [vendor]
    _title(product, title)
    _param(product, "Серия сервера", *([] if series is None else [series]))
    snapshot = product.to_dict()
    assert hardware_family_identity(product) == {
        "key": product.product_key, "proven": False, "evidence": []
    }
    assert product.to_dict() == snapshot


def test_t1529_a3_documentation_states_current_limits():
    text = (ROOT / "docs/hardware-family-identity.md").read_text()
    assert "held pending" not in text.casefold()
    assert "INFERIT" in text and "Инферит" in text
    assert "SuperServer 621P-TRT" in text
