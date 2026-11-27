"""Real source rows and explicitly synthetic boundary controls for T-1379."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

from search.feed import parse_feed
from search.models import Product, Variant
from search.router_scope import router_evidence

ROOT = Path(__file__).resolve().parents[1]
WITNESS = ROOT / "docs/router-scope-source.json"
NINE_AVAILABLE = {
    "84937", "371481", "372541", "424281", "462209", "490422", "535738", "535739", "535745",
}


@pytest.fixture(scope="module")
def source_rows():
    raw = WITNESS.read_bytes()
    assert len(raw) == 283063
    assert hashlib.sha256(raw).hexdigest() == (
        "9cde5d0a13a7df84533724c5c130d1ced05bcd83db8407ee3412ce34dffe0f7c"
    )
    witness = json.loads(raw)
    assert witness["method"] == "direct source XML inventory; no rank/understand inference"
    assert witness["feed_sha256"] == (
        "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    )
    return witness["matching_title_rows"]


def from_source(row):
    """Derived Product wrapper, not parser output; absent vendor/units remain unknown."""
    kinds = [p["value"] for p in row["params"] if p["name"] == "Тип продукта"]
    return Product(
        product_key="url:" + row["url"], name=row["name"],
        product_type=kinds[0] if kinds else "",
        category_ids=[row["category_id"]], category_path=list(row["category_path"]),
        available=row["available"] == "true",
        variants=[Variant(
            sku=row["sku"], name=row["name"], url=row["url"],
            available=row["available"] == "true",
            params=[{**p, "unit": None} for p in row["params"]],
        )],
    )


def synthetic(name="Unlisted Vendor R900 Router", *, leaf="Маршрутизаторы", kind="электроника"):
    """Invented hardware boundary control, never a genuine catalogue product."""
    return Product(
        product_key="synthetic:router-boundary", name=name, vendor="Unlisted Vendor",
        product_type=kind, category_path=["Сетевое оборудование", leaf] if leaf else [],
        variants=[Variant(sku="synthetic-r900", name=name, url="https://example.invalid/r900")],
    )


def test_a1_original_nine_available_complete_witnesses(source_rows):
    rows = [r for r in source_rows if r["sku"] in NINE_AVAILABLE]
    assert {r["sku"] for r in rows} == NINE_AVAILABLE
    for row in rows:
        assert row["available"] == "true"
        result = router_evidence(from_source(row))
        assert result["complete"], (row["sku"], result)
        assert not result["exclusions"]
        assert any(e["value"] == row["name"] for e in result["evidence"])


@pytest.mark.parametrize("sku", ["85096", "233387", "129185", "540594"])
def test_a1_additional_genuine_wifi_wired_and_unavailable_controls(source_rows, sku):
    # Independently motivated: the nine available LTE rows are not all routers.
    row = next(r for r in source_rows if r["sku"] == sku)
    assert router_evidence(from_source(row))["complete"]


@pytest.mark.parametrize("sku", ["473263", "473262", "58811", "463791"])
def test_a1_original_module_and_software_witnesses_keep_reasons(source_rows, sku):
    row = next(r for r in source_rows if r["sku"] == sku)
    product = from_source(row)
    before = product.to_dict()
    result = router_evidence(product)
    assert not result["complete"]
    assert result["exclusions"]
    assert any(e["value"] == row["name"] and e["reason"] for e in result["evidence"])
    assert product.to_dict() == before


@pytest.mark.parametrize("identity", [
    "Router", "маршрутизатор", "роутер", "Wi-Fi роутер", "3G/LTE-роутер",
])
@pytest.mark.parametrize("vendor", ["", "NovelMaker", "Новый Вендор"])
def test_a1_synthetic_complete_titles_do_not_need_vendor_allowlist(identity, vendor):
    product = synthetic(f"{vendor} R900 {identity}")
    product.vendor = vendor
    assert router_evidence(product)["complete"]


@pytest.mark.parametrize("term", [
    "Expansion module", "Chassis", "Option", "Support", "Software", "Subscription",
    "Power supply", "Mounting bracket", "Replacement cover", "Antenna", "Transceiver",
    "Line card", "Maintenance", "Модуль расширения", "Шасси", "Поддержка",
    "Блок питания", "Лицензия", "Крепление", "Направляющие", "Сетевая карта",
])
@pytest.mark.parametrize("pattern", ["{term} R900 Router", "NovelMaker R900 Router {term}"])
def test_a1_synthetic_accessories_precede_positive_identity(term, pattern):
    result = router_evidence(synthetic(pattern.format(term=term)))
    assert not result["complete"]
    assert "accessory_or_service" in result["exclusions"]


@pytest.mark.parametrize("name", [
    "NovelMaker device for Router R900", "NovelMaker Router-compatible R900",
    "Совместимый с маршрутизатором R900", "Router R900 для оборудования",
    "RouterOS R900", "Сервер Router R900", "NovelMaker R900 Switch Router",
    "Точка доступа Router R900", "Printer R900", "Unidentified R900",
])
def test_a2_synthetic_other_or_incidental_identity_is_unconfirmed(name):
    result = router_evidence(synthetic(name))
    assert not result["complete"]
    assert result["exclusions"]


@pytest.mark.parametrize("kind", ["", "неизвестно", "софт", "услуга"])
def test_a2_synthetic_unknown_or_nonhardware_product_type(kind):
    assert "type_unconfirmed" in router_evidence(synthetic(kind=kind))["exclusions"]


@pytest.mark.parametrize("leaf", [
    "", "Сетевое оборудование", "Неизвестная категория", "Коммутаторы", "Rack-серверы",
    "Сетевые карты", "Опции маршрутизаторов", "Программное обеспечение",
])
def test_a2_synthetic_title_cannot_override_missing_or_conflicting_category(leaf):
    assert not router_evidence(synthetic(leaf=leaf))["complete"]


def test_a2_synthetic_category_or_incidental_description_alone_cannot_prove_identity():
    product = synthetic("NovelMaker X900")
    product.description = "Complete physical Router R900"
    product.variants[0].description = "Маршрутизатор"
    assert not router_evidence(product)["complete"]


@pytest.mark.parametrize("name,value,reason", [
    ("Тип продукта", "софт", "type_conflict"),
    ("Тип продукта", "", "type_conflict"),
    ("Тип поставки", "электронная", "delivery_unconfirmed"),
    ("Тип устройства", "Коммутатор", "device_type_unconfirmed"),
    ("Тип оборудования", "неизвестно", "device_type_unconfirmed"),
])
def test_a2_synthetic_repeated_conflicting_source_params(name, value, reason):
    product = synthetic()
    product.variants[0].params = [
        {"name": "Тип продукта", "value": "электроника", "unit": None},
        {"name": name, "value": value, "unit": None},
    ]
    assert reason in router_evidence(product)["exclusions"]


def test_a1_a2_synthetic_device_type_can_corroborate_but_not_override_category():
    product = synthetic(leaf="")
    product.variants[0].params = [{"name": "Тип устройства", "value": "Router", "unit": None}]
    assert router_evidence(product)["complete"]
    product.category_path = ["Коммутаторы"]
    assert not router_evidence(product)["complete"]


@pytest.mark.parametrize("model", ["", "unknown", "другое или отсутствует", "R901", "R90"])
def test_a2_synthetic_unknown_or_conflicting_explicit_model(model):
    product = synthetic()
    product.variants[0].params = [{"name": "Модель", "value": model, "unit": None}]
    assert "model_unconfirmed" in router_evidence(product)["exclusions"]


def test_a1_synthetic_consistent_explicit_model_is_supported():
    product = synthetic()
    product.variants[0].params = [{"name": "Модель", "value": "R900", "unit": None}]
    assert router_evidence(product)["complete"]


@pytest.mark.parametrize("original", ["", "NovelMaker R901 Router", "Router R900 module"])
@pytest.mark.parametrize("where", ["variant", "raw"])
def test_a2_synthetic_conflicting_original_model_or_empty_identity(original, where):
    product = synthetic()
    if where == "variant":
        product.variants[0].name = original
    else:
        product.variants[0].raw_fields = {"fields": {"name": [product.name, original]}}
    assert "source_identity_conflict" in router_evidence(product)["exclusions"]


def test_a2_all_source_rows_and_fixture_remain_unchanged_and_evidence_detached(source_rows):
    products = [from_source(r) for r in source_rows]
    fixture_products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    # Source parser entry point: exactly the genuine TL-MR3020 is a router.
    # All other fixture server/switch/software/accessory identities remain false.
    assert {v.sku for p in fixture_products if router_evidence(p)["complete"]
            for v in p.variants} == {"84937"}
    products += fixture_products
    before = deepcopy([p.to_dict() for p in products])
    for product in products:
        result = router_evidence(product)
        assert set(result) == {"complete", "evidence", "exclusions"}
        assert json.loads(json.dumps(result, ensure_ascii=False)) == result
        assert router_evidence(product) == result
        result["evidence"][0]["value"] = "caller mutation"
        result["exclusions"].append("caller mutation")
        assert router_evidence(product) != result
    assert [p.to_dict() for p in products] == before


def test_a2_all_166_historical_classifications_are_preserved(source_rows):
    # Explicit source identities, independent of the predicate's implementation.
    negatives = {
        "58811", "58812", "58813", "58814", "174128", "174129", "174133", "174134",
        "463791", "463792", "463793", "463794", "463795", "463898", "463899", "463900",
        "463901", "463902", "85003", "473262", "473263",
    }
    assert len(source_rows) == len({r["sku"] for r in source_rows}) == 166
    assert len(negatives) == 21
    assert negatives <= {r["sku"] for r in source_rows}
    for row in source_rows:
        result = router_evidence(from_source(row))
        assert result["complete"] == (row["sku"] not in negatives), (row["sku"], result)


# Invented products throughout: these are language boundaries, not catalogue evidence.
DESCRIPTIVE_ROUTERS = [
    "Wi-Fi роутер НовыйВендор AX910 с поддержкой Wi-Fi6",
    "Маршрутизатор НовыйВендор R920 с поддержкой Wi-Fi 6E для дома",
    "Роутер НовыйВендор R930 для дома (антенны 4 шт)",
    "Wi-Fi роутер НовыйВендор R940 (комплект 3 шт)",
    "Маршрутизатор НовыйВендор R950 (3 внешние антенны)",
    "NovelMaker R960 Router with Wi-Fi 7 support for home use",
    "NovelMaker R970 Router with support for Wi-Fi6 (4 external antennas)",
    "NovelMaker R980 Router for home (bundle of 2)",
    "NovelMaker R990 Router (2-pack)",
]


@pytest.mark.parametrize("title", DESCRIPTIVE_ROUTERS)
def test_a1_synthetic_router_feature_use_and_count_clauses(title):
    product = synthetic(title)
    product.variants[0].raw_fields = {"fields": {"name": [title]}}
    result = router_evidence(product)
    assert result["complete"], result
    assert result["exclusions"] == []
    # Evidence keeps the complete original string, including meaningful clauses.
    assert [e["value"] for e in result["evidence"] if e["field"].endswith("name")] == [
        title, title, title,
    ]


@pytest.mark.parametrize("term", [
    "activation key", "ключ активации", "SmartNet 1Y", "care pack", "memory upgrade 8GB",
    "апгрейд памяти 16 ГБ", "PoE injector", "PoE-инжектор", "case", "чехол",
    "SFP", "DRAM", "NIM-2GE", "HWIC-4ESW", "EHWIC-1GE", "PVDM3-16",
])
@pytest.mark.parametrize("pattern", ["{term} NovelMaker Router R810", "Роутер R820 {term}"])
def test_a1_synthetic_accessory_service_and_module_identities(term, pattern):
    result = router_evidence(synthetic(pattern.format(term=term)))
    assert not result["complete"]
    assert "accessory_or_service" in result["exclusions"]


@pytest.mark.parametrize("device", [
    "printer", "laptop", "notebook", "storage", "repeater", "ретранслятор", "повторитель",
])
def test_a1_synthetic_other_devices_with_router_words_and_router_leaf(device):
    result = router_evidence(synthetic(f"NovelMaker R830 Router {device}"))
    assert not result["complete"]
    assert "other_device_identity" in result["exclusions"]


@pytest.mark.parametrize("title", [
    "Антенны для дома (4 шт) для роутера R900",
    "Router R900 (4 antennas) activation key",
    "Router R900 (bundle of 2) care pack",
    "Маршрутизатор R900 для дома поддержка 1 год",
    "Router R900 with support for Wi-Fi6 maintenance",
    "Роутер R900 с поддержкой Wi-Fi6 (комплект крепления 3 шт)",
    "Чехол для роутера R900 с поддержкой Wi-Fi6",
    "Support for home Router R900",
    "Replacement Router R900 (2-pack)",
    "NovelMaker R900 for Router with Wi-Fi 7 support",
    "Для дома маршрутизатор R900 совместимый с другим устройством",
    "Router R900 for home network equipment",
    "Router R900 (antennas 4 replacement)",
    "Router R900 (bundle of 2 modules)",
    "Router R900 (комплект 3 шт лицензии)",
])
def test_a1_synthetic_descriptive_clauses_never_hide_negative_identity(title):
    result = router_evidence(synthetic(title))
    assert not result["complete"], result
    assert result["exclusions"]


@pytest.mark.parametrize("value", [
    "беспроводной маршрутизатор", "Маршрутизатор Wi-Fi", "Wireless router", "Router Wi-Fi",
])
@pytest.mark.parametrize("leaf", ["", "Сетевое оборудование"])
def test_a2_synthetic_explicit_router_device_types(value, leaf):
    product = synthetic("NovelMaker R860 Router for home", leaf=leaf)
    product.variants[0].params = [{"name": "Тип устройства", "value": value, "unit": None}]
    assert router_evidence(product)["complete"]


@pytest.mark.parametrize("value", [
    "Wi-Fi", "беспроводное устройство", "router compatible", "router module", "Wi-Fi printer",
    "беспроводной маршрутизатор или коммутатор", "Маршрутизатор Wi-Fi неизвестный",
])
def test_a2_synthetic_unknown_device_types_cannot_be_rescued_by_router_leaf(value):
    product = synthetic()
    product.variants[0].params = [{"name": "Device type", "value": value, "unit": None}]
    assert "device_type_unconfirmed" in router_evidence(product)["exclusions"]


@pytest.mark.parametrize("title", [DESCRIPTIVE_ROUTERS[0], DESCRIPTIVE_ROUTERS[5]])
@pytest.mark.parametrize("missing", ["type", "corroboration", "identity"])
def test_a2_synthetic_description_never_replaces_required_source_gates(title, missing):
    product = synthetic(title)
    if missing == "type":
        product.product_type = ""
    elif missing == "corroboration":
        product.category_path = []
    else:
        product.name = product.variants[0].name = title.replace("роутер", "устройство").replace(
            "Router", "Device",
        )
    assert not router_evidence(product)["complete"]


@pytest.mark.parametrize("conflict", ["title", "leaf", "type", "device_type"])
def test_a2_synthetic_positive_device_type_does_not_override_conflicts(conflict):
    product = synthetic(leaf="")
    product.variants[0].params = [
        {"name": "Тип оборудования", "value": "Маршрутизатор Wi-Fi", "unit": None},
    ]
    if conflict == "title":
        product.name = product.variants[0].name = "NovelMaker R900"
    elif conflict == "leaf":
        product.category_path = ["Принтеры"]
    elif conflict == "type":
        product.product_type = "софт"
    else:
        product.variants[0].params.append({
            "name": "Тип устройства", "value": "Коммутатор", "unit": None,
        })
    assert not router_evidence(product)["complete"]


def test_a1_a2_synthetic_parsed_feed_preserves_titles_params_and_decisions(tmp_path):
    titles = [*DESCRIPTIVE_ROUTERS, "Router R850 activation key", "Роутер R850 PoE-инжектор"]
    offers = "".join(
        f'<offer id="synthetic-{index}" available="true"><name>{escape(title)}</name>'
        f'<url>https://example.invalid/synthetic-{index}</url><categoryId>1</categoryId>'
        '<param name="Тип продукта">электроника</param>'
        '<param name="Тип устройства">беспроводной маршрутизатор</param></offer>'
        for index, title in enumerate(titles)
    )
    feed = tmp_path / "synthetic-routers.xml"
    feed.write_text(
        '<yml_catalog><shop><categories><category id="1">Сетевое оборудование</category>'
        f'</categories><offers>{offers}</offers></shop></yml_catalog>', encoding="utf-8",
    )
    products = parse_feed(feed)
    assert len(products) == len(titles)
    before = deepcopy([p.to_dict() for p in products])
    for product in products:
        result = router_evidence(product)
        assert result["complete"] == (product.name in DESCRIPTIVE_ROUTERS), result
        assert set(result) == {"complete", "evidence", "exclusions"}
        assert all(set(entry) == {"field", "value", "reason"} for entry in result["evidence"])
        assert json.loads(json.dumps(result, ensure_ascii=False)) == result
    assert [p.to_dict() for p in products] == before
