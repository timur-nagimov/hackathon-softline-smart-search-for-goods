"""Buyer-owned/declined companions through the offline parse and bundle entry points."""

from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from search.agent.bundle import build_bundle
from search.agent.parse import parse_task
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


def bundle(query, products, knowledge_dir="knowledge", **kwargs):
    record, meta = parse_task(query, products, provider=None)
    assert meta["llm"] is None
    return build_bundle(record, [], products, knowledge_dir, **kwargs)


@pytest.mark.parametrize("query", [
    "Нужно резервное копирование. Подходящее хранилище уже есть, покупать ещё одно не нужно.",
    "Нужно резервное копирование без хранилища",
    "Нужно резервное копирование, хранилище не нужно",
    "Нужно резервное копирование, не нужно хранилище",
    "Нужно резервное копирование. I already have storage.",
    "Нужно резервное копирование. I don't need storage.",
    "Нужно резервное копирование. I don’t want storage.",
    "Нужно резервное копирование without storage",
    "Нужно резервное копирование. Storage is not required.",
])
def test_a1_owned_or_declined_storage_is_explained(products, query):
    cards = bundle(query, products)
    assert [c["product_key"] for c in cards] == ["group:173614"]
    assert "Не добавлены роли: хранилище" in cards[0]["applicability_limits"]
    assert "уже есть или не нужны" in cards[0]["applicability_limits"]


@pytest.mark.parametrize("query", [
    "Нужно резервное копирование и хранилище",
    "резервное копирование, пока нет хранилища",
    "резервное копирование, хранилища ещё нет",
    "резервное копирование. Подходящего хранилища не хватает.",
    "резервное копирование. I don't have storage.",
    "резервное копирование. I do not already have storage.",
    "резервное копирование. Уже есть офис, нужно хранилище.",
    "резервное копирование. I already have office software but need storage.",
    "резервное копирование. Без хранилища пока не обойтись.",
    "резервное копирование. Хранилище уже есть, но нужно новое хранилище.",
    "резервное копирование. I already have storage but want new storage.",
])
def test_a1_requested_or_missing_storage_is_kept(products, query):
    cards = bundle(query, products)
    assert {c["product_key"] for c in cards} == {"group:173614", "group:412674"}
    assert all("Не добавлены роли" not in c["applicability_limits"] for c in cards)


@pytest.mark.parametrize("suffix", [
    "токены уже есть", "носитель ключа не нужен", "без токенов",
    "I already have tokens", "I don't need a token",
])
def test_a2_signing_companion_uses_role_vocabulary(products, suffix):
    cards = bundle("Нужна электронная подпись. " + suffix, products)
    assert [c["product_key"] for c in cards] == ["group:22268"]
    assert "Не добавлены роли: носитель ключа" in cards[0]["applicability_limits"]


@pytest.mark.parametrize("suffix", ["пока нет токенов", "нужен носитель ключа",
                                    "I don't have tokens"])
def test_a2_missing_signing_companion_stays(products, suffix):
    cards = bundle("Нужна электронная подпись. " + suffix, products)
    assert {c["product_key"] for c in cards} == {"group:22268", "group:37267"}


def test_a2_base_is_never_dropped(products):
    cards = bundle("Нужно резервное копирование. Резервное копирование уже есть.", products)
    assert "group:173614" in {c["product_key"] for c in cards}


def test_a2_explicit_required_metadata_is_respected(products, tmp_path):
    data = yaml.safe_load((ROOT / "knowledge/bundle_templates.yaml").read_text())
    template = next(t for t in data["templates"] if t["id"] == "backup_storage")
    template["roles"][1]["required"] = True
    (tmp_path / "bundle_templates.yaml").write_text(yaml.safe_dump(data))
    cards = bundle("Нужно резервное копирование. Хранилище уже есть.", products, tmp_path)
    assert {c["product_key"] for c in cards} == {"group:173614", "group:412674"}


def test_a2_metadata_labels_drive_matching_without_catalogue_special_cases(products, tmp_path):
    data = yaml.safe_load((ROOT / "knowledge/bundle_templates.yaml").read_text())
    template = next(t for t in data["templates"] if t["id"] == "backup_storage")
    template["roles"][1]["role"] = "архив"
    renamed = deepcopy(products)
    for product in renamed:
        product.product_key = "synthetic:" + product.product_key
    for role in template["roles"]:
        role["product_keys"] = ["synthetic:" + key for key in role["product_keys"]]
    data["templates"] = [template]
    (tmp_path / "bundle_templates.yaml").write_text(yaml.safe_dump(data))
    cards = bundle("Нужно резервное копирование. Архив уже есть.", renamed, tmp_path)
    assert [c["role"] for c in cards] == ["резервное копирование"]
    assert "Не добавлены роли: архив" in cards[0]["applicability_limits"]


def test_a1_omission_is_explained_even_when_limit_reached(products):
    cards = bundle("Нужно резервное копирование без хранилища", products, limit=1)
    assert len(cards) == 1
    assert "Не добавлены роли: хранилище" in cards[0]["applicability_limits"]


@pytest.mark.parametrize("query,expected", [
    ("Нужно резервное копирование. Без хранилища не обойтись.", "group:412674"),
    ("Нужно резервное копирование, без хранилища никак", "group:412674"),
    ("Need backup. Without storage it is useless.", "group:412674"),
    ("Нужна электронная подпись. Без токена не обойтись.", "group:37267"),
    ("Нужно резервное копирование. Не хотим переплачивать за хранилище.", "group:412674"),
    ("Need backup. We don't want to overpay for storage.", "group:412674"),
    ("Нужна электронная подпись. Не хотим терять токены.", "group:37267"),
    ("Need backup. We don't want to lose storage.", "group:412674"),
    ("Нужно резервное копирование. Без хранилища работать невозможно.", "group:412674"),
    ("Need backup. Without storage we cannot work.", "group:412674"),
    ("Need backup. We don't need to replace storage.", "group:412674"),
])
def test_review_required_companions_and_unrelated_negated_actions(products, query, expected):
    cards = bundle(query, products)
    assert expected in {c["product_key"] for c in cards}
    assert all("Не добавлены роли" not in c["applicability_limits"] for c in cards)


@pytest.mark.parametrize("suffix", [
    "Не хотим хранилище", "Не хотим покупать новое хранилище",
    "We don't want to buy new storage", "We don't need additional storage",
])
def test_review_direct_refusals_still_omit_companions(products, suffix):
    cards = bundle("Нужно резервное копирование. " + suffix, products)
    assert [c["product_key"] for c in cards] == ["group:173614"]
    assert "Не добавлены роли: хранилище" in cards[0]["applicability_limits"]


@pytest.mark.parametrize("suffix", [
    "хранилище не надо", "хранилище покупать не надо", "хранилище имеется",
    "Хранилище есть.", "У нас есть хранилище.", "Хранилищем уже располагаем",
    "storage already in place", "no storage needed",
])
def test_review_storage_ownership_and_refusal_variants(products, suffix):
    cards = bundle("Нужно резервное копирование. " + suffix, products)
    assert [c["product_key"] for c in cards] == ["group:173614"]
    assert "Не добавлены роли: хранилище" in cards[0]["applicability_limits"]


@pytest.mark.parametrize("suffix", [
    "Хранилище уже есть, но оно переполнено, нужно новое",
    "Хранилище уже есть? Если нет, добавьте.",
])
def test_review_replacement_and_ownership_question_keep_storage(products, suffix):
    cards = bundle("Нужно резервное копирование. " + suffix, products)
    assert {c["product_key"] for c in cards} == {"group:173614", "group:412674"}
    assert all("Не добавлены роли" not in c["applicability_limits"] for c in cards)


@pytest.mark.parametrize("suffix", ["антивирус уже есть", "без антивируса"])
def test_review_protection_role_aliases(products, suffix):
    cards = bundle("Нужен удалённый доступ. " + suffix, products)
    assert [c["product_key"] for c in cards] == ["group:360667"]
    assert "Не добавлены роли: защита" in cards[0]["applicability_limits"]


def test_review_requested_product_name_keeps_its_role(products):
    # Synthetic availability: both office candidates are unavailable in the feed.
    available = deepcopy(products)
    for product in available:
        if product.product_key == "group:344604":
            for variant in product.variants:
                variant.available = True
    cards = bundle("Рабочее место на Astra. Офис не нужен, но нужен МойОфис", available)
    assert "офис" in {c["role"] for c in cards}
    assert all("Не добавлены роли: офис" not in c["applicability_limits"] for c in cards)
