"""Recommendation entry-point checks using genuine catalog and labeled synthetic edges."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from search.feed import parse_feed
from search.models import Product, Variant
from search.recommend import recommend

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


def test_astra_real_categories_and_office_alternatives(products):
    cards = recommend("astra linux", products, ["group:121231"], now=NOW)
    assert len(cards) >= 3
    assert len({category for card in cards for category in card["category_ids"]}) >= 2
    for card in cards:
        assert card["source"].startswith("https://") and card["date"] == "2026-11-26"
        assert card["section"] == "Совместимо / может понадобиться"
        assert card["caveat"] in card["explanation"]
        assert card["evidence_status"] == "task_template"
        assert card["compatibility_badge_eligible"] is False
        assert not any("совместим" in badge["label"].lower() for badge in card["badges"])
    office = recommend("microsoft office", products, ["group:391338"], now=NOW)
    by_key = {card["product_key"]: card for card in office}
    assert {"group:344604", "group:222227"} <= by_key.keys()
    for key in ("group:344604", "group:222227"):
        assert by_key[key]["section"] == "Альтернатива"
        assert by_key[key]["reason"] and by_key[key]["caveat"]


@pytest.mark.parametrize(
    "source,template,targets",
    [
        ("group:286676", "workplace", {"group:391338", "group:3761", "group:173614"}),
        ("group:22268", "signing", {"group:37267"}),
        ("group:360667", "remote_access", {"group:3761"}),
        ("group:173614", "backup_storage", {"group:412674"}),
        ("group:46421", "vulnerability_protection", {"group:437421"}),
    ],
)
def test_all_five_task_templates_via_real_entry(products, source, template, targets):
    cards = recommend("task", products, [source], now=NOW)
    linked = {
        c["product_key"]: c for c in cards if template in {t["id"] for t in c["task_templates"]}
    }
    assert targets <= linked.keys()
    for card in linked.values():
        assert card["relation"] == "complements"
        assert all(t["reason"] and t["caveat"] for t in card["task_templates"])


@pytest.mark.parametrize(
    "query",
    [
        "ABBYY FineReader",
        "FineReader",
        "finereader",
        "ABBYY FineReader 16",
        "ABBYY FineReader PDF",
        "FineReader для распознавания PDF",
        "купить ABBYY FineReader PDF 16",
        "FineReader Corporate",
        "FineReader для сканирования документов",
    ],
)
def test_absent_family_has_real_target_and_no_fake_source(products, query):
    cards = recommend(query, products, [], now=NOW)
    assert len(cards) == 1
    card = cards[0]
    assert card["product_key"] == "group:433206"
    assert "отсутствует в каталоге" in card["explanation"]
    assert "source" not in card["provenance"]
    assert card["selected_sku"] in {v["sku"] for v in card["variants"]}


def test_incidental_or_unknown_request_cannot_trigger_absent_family(products):
    for query in (
        "plugin for FineReader",
        "recipe",
        "",
        "ABBYY",
        "совместимо с ABBYY FineReader 16",
        "поддержка ABBYY FineReader PDF",
        "ABBYY FineReader plugin",
        "FineReader совместим с ContentReader",
        "FineReader не нужен",
        "FineReaderX",
        "купить plugin for FineReader",
    ):
        assert recommend(query, products, [], now=NOW) == []


def test_every_curated_reference_resolves_and_returns_real_cards(products):
    data = yaml.safe_load((ROOT / "knowledge/relations.yaml").read_text())
    catalog = {p.product_key: p for p in products}
    for row in data["entries"]:
        assert row["source"] in catalog and row["target"] in catalog
        cards = recommend("explicit source", products, [row["source"]], now=NOW)
        assert row["target"] in {c["product_key"] for c in cards}
        assert len({c["product_key"] for c in cards}) == len(cards)
        for card in cards:
            actual = catalog[card["product_key"]]
            assert card["name"] == actual.name
            assert card["url"] in {v.url for v in actual.variants}
            assert "часто покупают" not in card["explanation"].lower()


@pytest.fixture
def synthetic(tmp_path):
    source = Product(
        "synthetic:source",
        "Synthetic source",
        available=True,
        variants=[Variant("src", "Source", "https://example.org/source")],
    )
    target = Product(
        "synthetic:target",
        "Synthetic target",
        available=True,
        variants=[Variant("dst", "Target", "https://example.org/target")],
    )
    row = {
        "id": "test",
        "source": source.product_key,
        "target": target.product_key,
        "direction": "source_to_target",
        "type": "complements",
        "reason": "Task reason",
        "caveat": "Check configuration",
        "source_url": "https://example.org/evidence",
        "verified_on": "2026-11-26",
        "verified_by": "synthetic test",
        "evidence_status": "task_template",
        "compatibility_badge_eligible": False,
    }
    return [source, target], row, tmp_path


def write_rows(path, rows):
    (path / "relations.yaml").write_text(yaml.safe_dump({"entries": rows}))


@pytest.mark.parametrize(
    "field,value",
    [
        ("source", "missing"),
        ("target", "missing"),
        ("direction", "target_to_source"),
        ("source_url", ""),
        ("verified_on", "2027-01-01"),
        ("verified_on", "invalid"),
        ("caveat", ""),
        ("reason", ""),
        ("evidence_status", "unverified"),
        ("type", "alias"),
    ],
)
def test_runtime_rejects_bad_or_unresolved_edges(synthetic, field, value):
    products, row, path = synthetic
    row[field] = value
    write_rows(path, [row])
    assert recommend("source", products, [products[0].product_key], path, now=NOW) == []


def test_compatibility_requires_eligible_matrix_and_exact_scoped_skus(synthetic):
    products, row, path = synthetic
    row.update(
        type="compatible_with",
        evidence_status="verified_matrix",
        matrix_url="https://example.org/matrix",
        source_sku="src",
        target_sku="dst",
        source_version="1",
        target_version="2",
        source_platform="Linux",
        target_platform="Linux",
    )
    for product, version in zip(products, ("1", "2"), strict=True):
        product.variants[0].params = [
            {"name": "Версия", "value": version, "unit": None},
            {"name": "ОС", "value": "Linux", "unit": None},
        ]
    write_rows(path, [row])
    assert recommend(
        "source", products, [products[0].product_key], path, now=NOW,
        selected_sources={products[0].product_key: "src"},
    ) == []
    row["compatibility_badge_eligible"] = True
    row.update(
        valid_until="2026-11-30",
        source_edition="Business",
        target_edition="Business",
        source_architecture="x86_64",
        target_architecture="x86_64",
    )
    for product in products:
        product.variants[0].params.extend(
            [
                {"name": "Редакция", "value": "Business", "unit": None},
                {"name": "Архитектура", "value": "x86_64", "unit": None},
            ]
        )
    write_rows(path, [row])
    cards = recommend(
        "source", products, [products[0].product_key], path, now=NOW,
        selected_sources={products[0].product_key: "src"},
    )
    assert cards[0]["badges"][0]["source"] == row["matrix_url"]
    row["valid_until"] = "2026-11-25"
    write_rows(path, [row])
    assert recommend(
        "source", products, [products[0].product_key], path, now=NOW,
        selected_sources={products[0].product_key: "src"},
    ) == []
    row["valid_until"] = "2026-11-30"
    write_rows(path, [row])
    products[1].variants[0].params[0]["value"] = "3"
    assert recommend(
        "source", products, [products[0].product_key], path, now=NOW,
        selected_sources={products[0].product_key: "src"},
    ) == []


def test_real_unavailable_product_has_honest_same_category_alternative(synthetic):
    products, _, path = synthetic
    products[0].available = False
    for product in products:
        product.category_ids = ["test-business-category"]
    cards = recommend("Synthetic source", products, [products[0].product_key], path, now=NOW)
    assert len(cards) == 1
    assert cards[0]["evidence_status"] == "catalog_category"
    assert "недоступен" in cards[0]["explanation"]
    products[1].category_ids = ["different"]
    assert recommend("source", products, [products[0].product_key], path, now=NOW) == []


def test_missing_files_and_cwd_independence(products, tmp_path, monkeypatch):
    assert recommend("unknown", products, [], tmp_path, now=NOW) == []
    monkeypatch.chdir(tmp_path)
    assert len(recommend("astra linux", products, ["group:121231"], now=NOW)) >= 3
