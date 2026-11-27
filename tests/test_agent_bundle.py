"""Bundle entry-point tests: real fixture kits and explicitly synthetic SKU evidence."""

import json
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from search.agent.bundle import build_bundle
from search.agent.contracts import Constraints, TaskRecord
from search.badges import load_badges
from search.feed import parse_feed
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)


@pytest.fixture(autouse=True)
def frozen_clock(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    monkeypatch.setattr("search.agent.bundle.datetime", Clock)


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


def task(query="рабочее место на Astra Linux на 10 пользователей", **kwargs):
    return TaskRecord(query=query, intent="task", **kwargs)


def test_a1_astra_workplace_real_selected_skus_and_sources(products):
    before = [p.to_dict() for p in products]
    record = task(constraints=Constraints(users=10, os="Astra Linux"))
    snapshot = record.to_dict()
    cards = build_bundle(record, [], products)
    catalog = {p.product_key: p for p in products}
    assert len(cards) >= 3
    assert len({c["role"] for c in cards}) >= 2
    assert len({c["product_key"] for c in cards}) == len(cards)
    assert {"основа", "СЗИ", "удалённый доступ"} <= {c["role"] for c in cards}
    for card in cards:
        product = catalog[card["product_key"]]
        selected = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert selected.available
        assert card["title"] == product.name
        assert card["price"] == selected.price and card["url"] == selected.url
        assert card["why_together"] and card["source"].startswith("https://")
        assert card["date"] and card["compatibility"] == "check_required"
        assert card["compatibility_badge_eligible"] is False
        assert "требует проверки" in card["caveat"]
        assert "conflict" not in card["checks"].values()
        if "unknown" in card["checks"].values():
            assert "Нет подтверждения условий" in card["caveat"]
        assert not any("совместим" in b["label"].lower() for b in card["badges"])
    assert record.to_dict() == snapshot
    assert [p.to_dict() for p in products] == before
    json.dumps(cards, ensure_ascii=False, allow_nan=False)


def test_direct_task_infers_missing_constraints_without_mutating_record(products):
    record = task()
    cards = build_bundle(record, [], products)
    assert len(cards) >= 3
    assert all("users" in c["checks"] and "os" in c["checks"] for c in cards)
    assert record.constraints == Constraints()


@pytest.mark.parametrize("excluded", ["Kaspersky", "Лаборатория Касперского"])
def test_a2_excluded_vendor_applies_to_every_role_and_anchor(products, excluded):
    record = task("удалённый доступ", category="remote_access")
    original = build_bundle(record, ["group:360667"], products)
    assert "group:3761" in {c["product_key"] for c in original}
    record.vendors_exclude = [excluded]
    cards = build_bundle(record, ["group:360667", "group:3761"], products)
    assert cards and all(c["product_key"] != "group:3761" for c in cards)


def test_a2_badges_exactly_follow_selected_variant_eligibility(products):
    catalog = {p.product_key: p for p in products}
    cards = build_bundle(task(), [], products)
    assert any(c["badges"] for c in cards)  # Genuine dated feed discount on Astra.
    for card in cards:
        product = catalog[card["product_key"]]
        variant = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert card["badges"] == load_badges(product, variant, now=NOW)


def test_a2_every_template_role_has_dated_source():
    data = yaml.safe_load((ROOT / "knowledge/bundle_templates.yaml").read_text())
    assert data["schema_version"] == 1 and len(data["templates"]) == 5
    for template in data["templates"]:
        assert template["roles"]
        for role in template["roles"]:
            assert role["source"].startswith("https://")
            assert datetime.fromisoformat(role["date"]).date() <= NOW.date()


@pytest.mark.parametrize("category,anchor,expected", [
    ("workplace", "group:121231", {"group:121231", "group:22268", "group:360667"}),
    ("electronic_signature", "group:22268", {"group:22268", "group:37267"}),
    ("remote_access", "group:360667", {"group:360667", "group:3761"}),
    ("backup", "group:173614", {"group:173614", "group:412674"}),
    ("vulnerability_scanner", "group:46421", {"group:46421", "group:437421"}),
])
@pytest.mark.parametrize("with_anchor", [True, False])
def test_all_five_kits_category_anchor_selection(products, category, anchor, expected, with_anchor):
    constraints = (
        Constraints(license_type="renewal") if category == "vulnerability_scanner" else None
    )
    record = task("Подберите комплект для отдела", category=category,
                  **({"constraints": constraints} if constraints else {}))
    cards = build_bundle(record, [anchor] if with_anchor else [], products)
    assert expected <= {c["product_key"] for c in cards}
    assert len({c["role"] for c in cards}) == len(cards)


@pytest.mark.parametrize("anchors", [[], ["group:286676"]])
def test_windows_f4_workplace_uses_directed_core_complements(products, anchors):
    cards = build_bundle(task("рабочее место на Windows", constraints=Constraints(os="Windows")),
                         anchors, products)
    assert {"group:286676", "group:391338", "group:3761", "group:173614"} <= {
        c["product_key"] for c in cards
    }
    assert all(c["template_title"] == "Рабочее место Windows" for c in cards)
    assert all("Astra" not in c["applicability_limits"] for c in cards)


def test_novel_astra_remote_task_does_not_become_whole_workplace(products):
    cards = build_bundle(task("удалённая поддержка офиса на Astra, без Kaspersky",
                              vendors_exclude=["Kaspersky"]), [], products)
    assert [c["product_key"] for c in cards] == ["group:360667"]
    assert cards[0]["template_id"] == "remote_access"


def test_new_protection_cannot_use_fixture_epp_renewals(products):
    cards = build_bundle(task("новая защита после сканирования", category="vulnerability_scanner",
                              constraints=Constraints(license_type="new")), [], products)
    assert [c["product_key"] for c in cards] == ["group:46421"]


def test_astra_workplace_does_not_substitute_windows_or_virtualization_backup(products):
    cards = build_bundle(task(), [], products)
    # Fixture has Windows workstation and virtualization/server backup SKUs,
    # which cannot be sold as an Astra workstation licence.
    assert "group:173614" not in {c["product_key"] for c in cards}
    assert len(cards) >= 3


def test_human_category_vocabulary_resolves_against_existing_scope(products):
    cards = build_bundle(task("оснастить отдел", category="офисные программы"), [], products)
    assert len(cards) >= 3 and all(c["template_id"] == "workplace" for c in cards)


@pytest.mark.parametrize("query", ["VPN для рабочего места на Astra", "СЗИ от НСД на Astra",
                                  "рабочее место на Astra без подписи"])
def test_signing_crypto_is_not_general_szi(products, query):
    cards = build_bundle(task(query, category="workplace"), [], products)
    assert cards and all(c["role"] != "СЗИ" for c in cards)


@pytest.mark.parametrize("record", [
    TaskRecord(query="рецепт торта", intent="nonsense"),
    task("купить сервер на Astra", category="server-software"),
    task("комплект для трёхмерной печати", category="unknown"),
    task("astral projection equipment"),
])
def test_no_unrelated_bundle_padding(products, record):
    assert build_bundle(record, [], products) == []


@pytest.fixture
def synthetic(tmp_path):
    """Synthetic identities, source URL and licences used only for SKU boundary tests."""
    product = Product("synthetic:base", "Synthetic remote tool", vendor="Synthetic Vendor",
                      variants=[Variant("base", "Synthetic full licence", "https://example.org/base",
                                        available=True, price=100)])
    role = {"role": "удалённый доступ", "product_keys": [product.product_key],
            "why_together": "Synthetic task reason", "source": "https://example.org/evidence",
            "date": "2026-11-26", "compatibility": "check_required", "caveat": "Check exact SKU"}
    data = {"schema_version": 1, "templates": [
        {"id": "remote_access", "title": "Synthetic kit", "trigger_categories": ["remote_access"],
         "applicability_limits": "Synthetic only", "roles": [role]}]}

    def write():
        (tmp_path / "bundle_templates.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")

    write()
    return product, data, tmp_path, write


@pytest.mark.parametrize("field,param,requested", [
    ("users", "К-во пользователей до", 10),
    ("devices", "К-во устройств до", 12),
    ("duration_months", "Срок действия", 24),
    ("os", "Операционная система", "Windows"),
    ("license_type", "Тип лицензии", "new"),
])
def test_selected_sku_satisfies_each_explicit_constraint(synthetic, field, param, requested):
    product, _, path, _ = synthetic
    good = {"users": "10", "devices": "12", "duration_months": "24 мес.",
            "os": "Windows", "license_type": "Полная версия"}[field]
    bad = {"users": "5", "devices": "3", "duration_months": "12 мес.",
           "os": "macOS", "license_type": "Продление"}[field]
    product.variants[0].params = [{"name": param, "value": bad, "unit": None}]
    record = task("Synthetic task", category="remote_access",
                  constraints=Constraints(**{field: requested}))
    assert build_bundle(record, [], [product], path) == []
    valid = deepcopy(product.variants[0])
    valid.sku, valid.price = "matching", 500
    valid.params[0]["value"] = good
    product.variants.append(valid)
    cards = build_bundle(record, [], [product], path)
    assert cards[0]["selected_sku"] == "matching"
    assert cards[0]["price"] == 500 and cards[0]["checks"][field] == "match"


def test_unknown_capacity_and_price_are_explicit_not_invented(synthetic):
    product, _, path, _ = synthetic
    product.variants[0].price = None
    cards = build_bundle(task("Synthetic task", category="remote_access",
                              constraints=Constraints(users=37, devices=19)), [], [product], path)
    assert cards[0]["price"] is None
    assert cards[0]["checks"]["users"] == cards[0]["checks"]["devices"] == "unknown"
    assert "users, devices" in cards[0]["caveat"]
    assert cards[0]["badges"] == []


@pytest.mark.parametrize("name", ["Сертификат техподдержки", "Дистрибутив", "Обновление",
                                  "Synthetic upgrade", "Synthetic Cross-grade"])
def test_addon_is_not_a_ready_made_base(synthetic, name):
    product, _, path, _ = synthetic
    product.variants[0].name = name
    assert build_bundle(task("Synthetic task", category="remote_access"), [], [product], path) == []


def test_absent_unavailable_excluded_roles_and_duplicate_keys(synthetic):
    product, data, path, write = synthetic
    role = data["templates"][0]["roles"][0]
    role["product_keys"] = ["absent", product.product_key, product.product_key]
    duplicate = deepcopy(role)
    duplicate["role"] = "защита"
    data["templates"][0]["roles"].append(duplicate)
    write()
    record = task("Synthetic task", category="remote_access")
    assert len(build_bundle(record, [product.product_key] * 2, [product], path)) == 1
    product.variants[0].available = False
    assert build_bundle(record, [], [product], path) == []
    product.variants[0].available = True
    record.vendors_exclude = ["Synthetic Vendor"]
    assert build_bundle(record, [], [product], path) == []


def test_component_identity_does_not_inherit_anchor_version(synthetic):
    product, data, path, write = synthetic
    product.name = "Synthetic remote версии 5.0"
    product.variants[0].name = "Synthetic remote версии 5.0"
    second = deepcopy(product)
    second.product_key = "synthetic:second"
    second.name = second.variants[0].name = "Synthetic protection версии 3.0"
    second.variants[0].sku = "second"
    role = deepcopy(data["templates"][0]["roles"][0])
    role.update(role="защита", product_keys=[second.product_key])
    data["templates"][0]["roles"].append(role)
    write()
    record = task("Synthetic task", category="remote_access", version="5.0")
    cards = build_bundle(record, [product.product_key], [product, second], path)
    assert {c["product_key"] for c in cards} == {product.product_key, second.product_key}
    assert all(c["checks"]["version"] == "match" for c in cards)
    # The orchestration layer can pass several selected keys, including upsell.
    many = build_bundle(record, [product.product_key, second.product_key], [product, second], path)
    assert {c["product_key"] for c in many} == {product.product_key, second.product_key}
    product.variants[0].name = "Synthetic remote версии 4.0"
    cards = build_bundle(record, [product.product_key], [product, second], path)
    assert [c["product_key"] for c in cards] == [second.product_key]


def test_first_eligible_alternative_and_one_product_per_role(synthetic):
    product, data, path, write = synthetic
    second = deepcopy(product)
    second.product_key, second.vendor = "synthetic:second", "Other Vendor"
    second.variants[0].sku = "second"
    role = data["templates"][0]["roles"][0]
    role["product_keys"].append(second.product_key)
    repeated = deepcopy(role)
    repeated["product_keys"] = [second.product_key]
    data["templates"][0]["roles"].append(repeated)
    write()
    record = task("Synthetic task", category="remote_access")
    cards = build_bundle(record, [], [product, second], path)
    assert [c["product_key"] for c in cards] == [product.product_key]
    record.vendors_exclude = [product.vendor]
    cards = build_bundle(record, [], [product, second], path)
    assert [c["product_key"] for c in cards] == [second.product_key]


def test_generic_linux_is_unverified_for_astra_but_windows_title_conflicts(synthetic):
    product, _, path, _ = synthetic
    product.variants[0].description = "Платформа: Linux/Windows"
    record = task("Synthetic task", category="remote_access",
                  constraints=Constraints(os="Astra Linux"))
    cards = build_bundle(record, [], [product], path)
    assert cards[0]["checks"]["os"] == "unknown"
    assert cards[0]["compatibility"] == "check_required"
    product.variants[0].name = "Synthetic tool for Windows"
    assert build_bundle(record, [], [product], path) == []


@pytest.mark.parametrize("field,value", [("source", ""), ("date", "2099-01-01"),
                                         ("date", "invalid"), ("why_together", ""),
                                         ("compatibility", "unverified")])
def test_bad_template_evidence_is_not_displayed(synthetic, field, value):
    product, data, path, write = synthetic
    data["templates"][0]["roles"][0][field] = value
    write()
    assert build_bundle(task("Synthetic task", category="remote_access"), [], [product], path) == []


def test_limits_empty_catalogue_missing_templates_and_cwd(products, tmp_path, monkeypatch):
    assert build_bundle(task(), [], []) == []
    assert build_bundle(task(), [], products, tmp_path) == []
    assert build_bundle(task(), [], products, limit=0) == []
    assert len(build_bundle(task(), [], products, limit=2)) == 2
    monkeypatch.chdir(tmp_path)
    assert len(build_bundle(task(), [], products)) >= 3


@pytest.mark.parametrize("query,category", [
    ("импортозамещение рабочих мест", None),
    ("рабочее место для 10 сотрудников", None),
    ("Подберите комплект для отдела", "workplace"),
])
@pytest.mark.parametrize("anchors", [[], ["group:121231"]])
def test_review_astra_plan_inherits_its_platform(products, query, category, anchors):
    record = task(query, category=category)
    cards = build_bundle(record, anchors, products)
    assert len(cards) >= 3
    assert all(c["template_id"] == "workplace" and "os" in c["checks"] for c in cards)
    assert "group:173614" not in {c["product_key"] for c in cards}
    csp = next(c for c in cards if c["role"] == "СЗИ")
    selected = next(v for p in products for v in p.variants if v.sku == csp["selected_sku"])
    assert "Astra Linux" in selected.name
    assert record.constraints.os is None


@pytest.mark.parametrize("category", [None, "Операционные системы",
    "Российские операционные системы (Импортозамещение)", "Операционные системы Linux & Unix",
    "Российское офисное ПО (Импортозамещение)",
    "Программное обеспечение для резервного копирования"])
def test_review_explicit_task_wins_over_real_rank_top4(products, category):
    from search.rank import search

    record = task(category=category, constraints=Constraints(os="Astra Linux", users=10))
    ranked = search(record.query, products, limit=4)
    anchors = [c["product_key"] for c in ranked["results"][:4]]
    cards = build_bundle(record, anchors, products)
    assert len(cards) >= 3 and len({c["role"] for c in cards}) >= 2
    assert all(c["template_id"] == "workplace" for c in cards)
    assert "group:46421" not in {c["product_key"] for c in cards}


@pytest.mark.parametrize("incidental", ["group:436986", "group:332806"])
def test_review_windows_os_base_is_not_an_application(products, incidental):
    record = task("рабочее место на Windows", constraints=Constraints(os="Windows"))
    for anchors in ([incidental, "group:286676"], [incidental]):
        cards = build_bundle(record, anchors, products)
        base = next(c for c in cards if c["role"] == "основа")
        assert base["product_key"] == "group:286676"
        assert incidental not in {c["product_key"] for c in cards}


@pytest.mark.parametrize("category", ["Операционные системы",
    "Российские операционные системы (Импортозамещение)", "Операционные системы Linux & Unix",
    "Российское офисное ПО (Импортозамещение)"])
def test_catalogue_workplace_category_wins_over_incidental_anchor(products, category):
    cards = build_bundle(task("подберите комплект для отдела", category=category),
                         ["group:46421"], products)
    assert len(cards) >= 3 and all(c["template_id"] == "workplace" for c in cards)


@pytest.mark.parametrize("os", [None, "Linux", "Альт Линукс"])
def test_explicit_alt_request_is_not_replaced_with_astra(products, os):
    record = task("рабочее место на Альт Линукс", constraints=Constraints(os=os))
    assert build_bundle(record, [], products) == []


def test_workstation_workload_filters_backup_template_too(products):
    cards = build_bundle(task("резервное копирование рабочих станций на Astra"), [], products)
    assert "group:173614" not in {c["product_key"] for c in cards}


def test_short_russian_vendor_exclusion_and_inclusion_preference(products):
    record = task("рабочее место на Windows", constraints=Constraints(os="Windows"),
                  vendors_include=["Kaspersky"])
    cards = build_bundle(record, [], products)
    assert {"group:286676", "group:3761"} <= {c["product_key"] for c in cards}
    record.vendors_include, record.vendors_exclude = [], ["Касперский"]
    cards = build_bundle(record, [], products)
    assert "group:286676" in {c["product_key"] for c in cards}
    assert "group:3761" not in {c["product_key"] for c in cards}


def test_budget_bounds_whole_kit_and_unknown_price_is_not_affordability(synthetic):
    product, data, path, write = synthetic
    second = deepcopy(product)
    second.product_key, second.variants[0].sku = "synthetic:second", "second"
    role = deepcopy(data["templates"][0]["roles"][0])
    role.update(role="защита", product_keys=[second.product_key])
    data["templates"][0]["roles"].append(role)
    write()
    record = task("Synthetic task", category="remote_access",
                  constraints=Constraints(budget_rub=150))
    cards = build_bundle(record, [], [product, second], path)
    assert cards and sum(c["price"] or 0 for c in cards) <= 150
    product.variants[0].price = None
    cards = build_bundle(record, [], [product, second], path)
    assert any(c["price"] is None and "бюджет" in c["caveat"].lower() for c in cards)
