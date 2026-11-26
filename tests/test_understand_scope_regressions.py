"""Identity regressions on genuine feed rows and explicitly synthetic adversarial rows."""

import os
from copy import deepcopy
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed
from search.models import Product, QueryUnderstanding, Variant
from search.normalize import correct_layout
from search.suggest import suggest
from search.understand import understand


@pytest.fixture(scope="module")
def catalog():
    if index := os.environ.get("SEARCH_SCOPE_PRODUCTS"):
        return load_products(index)
    return parse_feed(Path(__file__).parent / "fixtures" / "feed_sample.xml")


def product_keys(result):
    return {entity["product_key"] for entity in result.entities if "product_key" in entity}


@pytest.mark.parametrize("edition", ["Common", "Education"])
@pytest.mark.parametrize("qualifier", ["", " для 12 пользователей на 2 года продление"])
def test_a1_absent_explicit_edition_keeps_identity(catalog, edition, qualifier):
    result = understand(f"Astra Linux {edition} Edition{qualifier}", catalog)
    assert result.entities == []
    expected = {
        "edition": f"{edition.lower()} edition", "os": ["Astra Linux"],
        "unavailable_identity": f"astra linux {edition.lower()} edition",
    }
    if qualifier:
        expected.update(users=12, duration_months=24, license_type="renewal")
    assert result.constraints == expected
    assert "typo" not in result.mechanisms
    assert product_keys(understand("astra linux", catalog)) == {"group:121231"}
    assert product_keys(understand("Astra Linux Special Edition", catalog)) == {"group:121231"}


def test_a1_available_explicit_edition_wins(catalog):
    # Explicitly synthetic available edition; not a claim about the feed inventory.
    common = Product("synthetic:common", "Astra Linux Common Edition", "Астра")
    result = understand("Astra Linux Common Edition на 2 года", [*catalog, common])
    assert product_keys(result) == {common.product_key}
    assert result.constraints["edition"] == "common edition"
    assert result.constraints["duration_months"] == 24


@pytest.mark.parametrize("query", ["офис 365", "office 365"])
def test_a2_family_excludes_genuine_third_party_mention(catalog, query):
    assert any(p.product_key == "group:279605" for p in catalog)
    result = understand(query, catalog)
    assert "group:165034" in product_keys(result)
    assert "group:279605" not in product_keys(result)
    assert result.sources[0]["to"] == "family:Microsoft 365"
    third_party = next(p for p in catalog if p.product_key == "group:279605")
    assert product_keys(understand(third_party.name, catalog)) == {third_party.product_key}


@pytest.mark.parametrize(
    ("query", "name", "vendor"),
    [
        ("офис 365", "Backup for Microsoft 365", "Other"),
        ("office 365", "Поддержка Microsoft 365", "Microsoft"),
        ("офис 365", "Microsoft 365 Technical Support", "Other"),
        ("офис 365", "Microsoft 365 Connector", "Other"),
        ("microsoft office", "Connector for Microsoft Office", "Other"),
        ("maxpatrol", "Integration for MaxPatrol SIEM", "Other"),
        ("мдаемон", "Миграция на MDaemon", "Other"),
    ],
)
def test_a2_incidental_family_mentions_remain_exactly_discoverable(catalog, query, name, vendor):
    incidental = Product("synthetic:incidental", name, vendor)
    products = [*catalog, incidental]
    assert incidental.product_key not in product_keys(understand(query, products))
    assert product_keys(understand(name, products)) == {incidental.product_key}


def test_a2_family_accepts_descriptors_and_separator_variants():
    products = [
        Product("synthetic:cloud", "Облачная платформа Microsoft 365 Business Basic"),
        Product("synthetic:split", "Max Patrol SIEM 10"),
        Product("synthetic:lookalike", "MaxPatrolPlus SIEM"),
    ]
    assert product_keys(understand("офис 365", products)) == {"synthetic:cloud"}
    assert product_keys(understand("maxpatrol", products)) == {"synthetic:split"}


def test_a1_explicit_edition_is_not_fuzzily_replaced():
    products = [Product("synthetic:special", "Example Suite Special Edition")]
    result = understand("Example Suite Common Edition", products)
    assert result.entities == []
    assert result.constraints == {"edition": "common edition"}


def test_a1_unavailable_edition_keeps_year_version_and_device_constraints(catalog):
    result = understand(
        "Astra Linux Common Edition 1.7 2024 для 4 устройств новая лицензия", catalog
    )
    assert result.entities == []
    assert result.constraints == {
        "edition": "common edition",
        "version": "1.7",
        "year": 2024,
        "devices": 4,
        "os": ["Astra Linux"],
        "license_type": "new",
        "unavailable_identity": "astra linux common edition 1.7 2024",
    }


@pytest.mark.parametrize("query", ["windows server", "windows ser", "купить windows server"])
def test_a3_windows_server_source_is_narrower_than_server_software(catalog, query):
    before = deepcopy(catalog)
    result = understand(query, catalog)
    scope = result.entities[0]
    assert scope["semantic_category"] == "server-software"
    assert scope["product_keys"]
    members = [p for p in catalog if p.product_key in scope["product_keys"]]
    assert all("windows server" in p.name.lower() for p in members)
    assert not any(
        word in p.name.lower()
        for p in members
        for word in ("project", "sharepoint", "biztalk", "exchange", "cal")
    )
    generic = understand("ПО для сервера", catalog).entities[0]
    assert set(scope["product_keys"]) < set(generic["product_keys"])
    assert result.sources[0]["from"] == "windows server"
    assert result.sources[0]["scope"] == "Windows Server OS; not hardware mentioning Windows."
    assert QueryUnderstanding.from_dict(result.to_dict()) == result
    assert catalog == before


@pytest.mark.parametrize("family", ["VM", "SIEM"])
def test_a3_explicit_security_family_and_constraints_survive(family):
    # Isolated synthetic availability keeps this source-payload check independent of
    # whether a supplied full catalogue has another exact name for the same family.
    product = Product(f"synthetic:{family}", f"MaxPatrol {family} 2.0", "Positive Technologies")
    result = understand(
        f"max patrol {family} на Linux для 7 устройств на 3 года продление",
        [Product("group:437421", "MaxPatrol EPP"), product],
    )
    assert product_keys(result) == {product.product_key}
    assert result.constraints == {
        "os": ["Linux"], "devices": 7, "duration_months": 36, "license_type": "renewal"
    }
    assert result.sources[0]["to"] == f"family:MaxPatrol {family}"
    assert result.sources[0]["date"] and result.sources[0]["source"]


def test_a3_platform_edition_does_not_replace_requested_security_product():
    products = [
        Product("synthetic:vm", "MaxPatrol VM 2.0"),
        Product("group:437421", "MaxPatrol EPP"),
        Product("group:121231", "Astra Linux Special Edition"),
    ]
    result = understand("max patrol vm на Astra Linux Common Edition", products)
    assert product_keys(result) == {"synthetic:vm"}
    assert result.constraints == {"os": ["Astra Linux"], "os_edition": "common edition"}
    assert result.sources[0]["to"] == "family:MaxPatrol VM"


def test_a3_suggestion_prefix_consumes_resolved_windows_server_scope(catalog):
    # Explicitly synthetic application identities sharing misleading OS ancestry.
    products = [
        *catalog,
        *[
            Product(
                f"synthetic:{application}",
                f"Microsoft {application} Server",
                "Microsoft Corporation",
                category_path=["Операционные системы", "Операционные системы Windows"],
                variants=[Variant(application, application, f"https://example.invalid/{application}")],
            )
            for application in ("Project", "SharePoint", "BizTalk", "Exchange")
        ],
    ]
    result = suggest("windows ser", products, limit=100)
    assert result["products"]
    assert all("windows server" in card["name"].lower() for card in result["products"])
    assert all(not card["product_key"].startswith("synthetic:") for card in result["products"])
    assert result["queries"][0]["sources"][0]["from"] == "windows server"
    assert all(card["url"] and card["explanation"] for card in result["products"])


def test_a3_specific_source_prefix_beats_incidental_vendor_token():
    # Synthetic reproduction of the SER vendor collision found in the full feed.
    products = [
        Product("synthetic:os", "Microsoft Windows Server 2025", "Microsoft Corporation"),
        Product("synthetic:workflow", "Document Workflow", "SER"),
    ]
    result = understand("windows ser", products)
    assert result.entities[0]["semantic_category"] == "server-software"
    assert result.entities[0]["product_keys"] == ["synthetic:os"]
    assert result.entities[0]["mechanism"] == "prefix"
    assert understand("SER", products).entities[0]["vendor"] == "SER"


@pytest.mark.parametrize("edition", ["common", "education"])
@pytest.mark.parametrize("qualifiers", ["", " for 8 devices on 2 years renewal"])
def test_b1_layout_correction_preserves_absent_explicit_edition(catalog, edition, qualifiers):
    query = correct_layout(f"astra linux {edition} edition{qualifiers}", "en_to_ru")
    result = understand(query, catalog)
    assert result.entities == []
    expected = {
        "edition": f"{edition} edition", "os": ["Astra Linux"],
        "unavailable_identity": f"astra linux {edition} edition",
    }
    if qualifiers:
        expected.update(devices=8, duration_months=24, license_type="renewal")
    assert result.constraints == expected
    assert "layout" in result.mechanisms
    assert "typo" not in result.mechanisms


def test_b1_review_reproducer(catalog):
    result = understand("фыекф дштгч сщььщт увшешщт", catalog)
    assert result.entities == []
    assert result.constraints == {
        "edition": "common edition", "os": ["Astra Linux"],
        "unavailable_identity": "astra linux common edition",
    }


def test_b1_layout_correction_keeps_available_edition_and_generic_preference(catalog):
    # Synthetic availability is explicitly separate from the genuine catalogue.
    common = Product("synthetic:common", "Astra Linux Common Edition", "Астра")
    result = understand("фыекф дштгч сщььщт увшешщт", [*catalog, common])
    assert product_keys(result) == {common.product_key}
    assert result.constraints == {"edition": "common edition", "os": ["Astra Linux"]}
    assert result.entities[0]["mechanism"] == "layout"
    assert product_keys(understand("фыекф дштгч", catalog)) == {"group:121231"}


def test_b1_layout_platform_edition_is_separate_from_requested_product():
    products = [Product("synthetic:vm", "MaxPatrol VM 2.0")]
    query = correct_layout("max patrol vm on astra linux common edition", "en_to_ru")
    result = understand(query, products)
    assert product_keys(result) == {"synthetic:vm"}
    assert result.constraints == {"os": ["Astra Linux"], "os_edition": "common edition"}
    assert result.sources[0]["to"] == "family:MaxPatrol VM"
    assert result.entities[0]["mechanism"] == "layout"


def test_b1_layout_guess_cannot_override_exact_catalogue_name():
    query = "фыекф дштгч сщььщт увшешщт"
    products = [
        Product("synthetic:literal", query),
        Product("group:121231", "Astra Linux Special Edition"),
    ]
    result = understand(query, products)
    assert product_keys(result) == {"synthetic:literal"}
    assert result.constraints == {}
    assert result.entities[0]["mechanism"] == "exact"


def test_b1_layout_correction_cannot_discard_an_original_edition_constraint(catalog):
    query = correct_layout("astra linux", "en_to_ru") + " common edition"
    result = understand(query, catalog)
    assert result.entities == []
    assert result.constraints == {
        "edition": "common edition", "os": ["Astra Linux"],
        "unavailable_identity": "astra linux common edition",
    }


def test_b1_layout_correction_does_not_request_a_platform_as_the_product(catalog):
    query = correct_layout("nonexistentworkflow on astra linux common edition", "en_to_ru")
    result = understand(query, catalog)
    assert result.entities == []
    assert result.constraints == {"os_edition": "common edition", "os": ["Astra Linux"]}


def test_b1_transliterated_edition_cannot_admit_a_different_edition(catalog):
    result = understand("астра линукс коммон едитион", catalog)
    assert result.entities == []
    # This is mechanical transliteration, not evidence that two plan names are aliases.
    assert result.constraints == {
        "edition": "kommon edition", "os": ["Astra Linux"],
        "unavailable_identity": "астра линукс коммон едитион",
    }
    assert "translit" in result.mechanisms


def test_b1_transliterated_platform_edition_does_not_replace_requested_product():
    result = understand(
        "max patrol vm на Astra Linux коммон едитион",
        [Product("synthetic:vm", "MaxPatrol VM 2.0")],
    )
    assert product_keys(result) == {"synthetic:vm"}
    assert result.constraints == {"os_edition": "kommon edition", "os": ["Astra Linux"]}


@pytest.mark.parametrize("query", ["asrta linux common edition", "астра линукс common edition"])
def test_b1_corrected_family_cannot_discard_explicit_edition(catalog, query):
    result = understand(query, catalog)
    assert result.entities == []
    assert result.constraints["edition"] == "common edition"


def test_b1_layout_identity_guard_survives_an_inline_native_platform_clause(catalog):
    query = (
        correct_layout("astra", "en_to_ru")
        + " на Linux "
        + correct_layout("linux common edition", "en_to_ru")
    )
    result = understand(query, catalog)
    assert result.entities == []
    assert result.constraints == {
        "edition": "common edition", "os": ["Linux"],
        "unavailable_identity": "astra linux common edition",
    }


def test_b1_exact_cyrillic_edition_identity_remains_discoverable():
    # Synthetic canonical title checks the same mechanical transform on both sides.
    product = Product("synthetic:cyrillic", "Программа Система коммон едитион")
    result = understand(product.name, [product])
    assert product_keys(result) == {product.product_key}
    assert result.constraints == {"edition": "kommon edition"}
    assert result.entities[0]["mechanism"] == "exact"
