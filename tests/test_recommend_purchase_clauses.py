"""Purchase requirements qualify an alternative request without proving SKU suitability."""

import pytest
import yaml
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.recommend import recommend


@pytest.fixture(scope="module")
def catalogue_search():
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    target = next(p for p in products if p.product_key == "group:433206")
    relations = yaml.safe_load(project_path("knowledge/relations.yaml").read_text())
    evidence = next(
        row for row in relations["unavailable_source_alternatives"]
        if row["id"] == "finereader_contentreader"
    )
    with TestClient(create_app(products=products)) as client:
        yield client, target, evidence


@pytest.mark.parametrize(("query", "requirements"), [
    ("ABBYY FineReader", {}),
    ("ABBYY FineReader для Windows", {"os": ["Windows"]}),
    ("ABBYY FineReader для 10 пользователей", {"users": 10}),
    ("ABBYY FineReader на 2 года", {"duration_months": 24}),
    ("ABBYY FineReader для Windows на 2 года для 10 пользователей",
     {"os": ["Windows"], "duration_months": 24, "users": 10}),
    ("ABBYY FineReader для 10 пользователей на 2 года для Windows",
     {"os": ["Windows"], "duration_months": 24, "users": 10}),
    ("for Windows ABBYY FineReader for 4 users", {"os": ["Windows"], "users": 4}),
])
def test_search_keeps_the_sourced_alternative_and_its_licence_caveat(
    catalogue_search, query, requirements
):
    client, target, evidence = catalogue_search
    response = client.get("/search", params={"q": query})
    response.raise_for_status()
    data = response.json()
    for field, value in requirements.items():
        assert data["understanding"]["constraints"][field] == value
    cards = data["results"] + data["recommendations"]
    [alternative] = [card for card in cards if card.get("provenance") == evidence]
    assert alternative["product_key"] == target.product_key
    assert alternative["section"] == "Альтернатива"
    assert alternative["evidence_status"] == "functional_alternative"
    assert alternative["compatibility_badge_eligible"] is False
    assert alternative["source"] == evidence["source_url"]
    assert alternative["date"] == evidence["verified_on"]
    assert evidence["caveat"] in alternative["explanation"]
    variant = next(v for v in target.variants if v.sku == alternative["selected_sku"])
    assert (alternative["url"], alternative["price"]) == (variant.url, variant.price)
    if variant.sku == "525822":
        # This fixture SKU is a single-user, 12-month subscription.
        for field in requirements.keys() & {"users", "duration_months"}:
            assert alternative.get("constraint_status", {}).get(field) != "match"


@pytest.mark.parametrize("query", [
    "модуль для ABBYY FineReader на 2 года",
    "ABBYY FineReader plugin для 10 пользователей",
    "совместимо с ABBYY FineReader на 2 года",
    "ABBYY FineReader для 10 пользователей не нужен",
])
def test_incidental_or_negated_search_does_not_create_the_alternative(catalogue_search, query):
    client, target, _ = catalogue_search
    response = client.get("/search", params={"q": query})
    response.raise_for_status()
    data = response.json()
    assert all(
        card["product_key"] != target.product_key or card.get("relation") != "alternative"
        for card in data["results"] + data["recommendations"]
    )


def test_new_sourced_family_accepts_purchase_clauses_only_while_missing(tmp_path):
    variant = Variant("synthetic-target", "Silver Reed", "https://example.org/reed", price=123)
    target = Product("group:synthetic-target", "Silver Reed", variants=[variant])
    edge = {
        "id": "synthetic_quill_reed", "source_name": "North Quill Pro",
        "source_status": "not_in_feed", "target": target.product_key,
        "direction": "source_to_target", "type": "alternative",
        "reason": "Synthetic functional alternative.", "caveat": "Verify licence terms.",
        "verified_on": "2025-01-01", "verified_by": "Synthetic tester",
        "source_url": "https://example.org/evidence", "evidence_status": "functional_alternative",
    }
    (tmp_path / "relations.yaml").write_text(
        yaml.safe_dump({"unavailable_source_alternatives": [edge]})
    )
    source = Product("group:synthetic-source", "North Quill Pro Standard")
    for query in (
        "for 4 users North Quill Pro on 3 years",
        "North Quill Pro on 3 years for 4 users",
    ):
        [card] = recommend(query, [target], [], tmp_path)
        assert card["provenance"] == edge and card["selected_sku"] == variant.sku
        card["variants"][0]["name"] = "Caller edit"
        assert variant.name == "Silver Reed"
        assert recommend(query, [source, target], [], tmp_path) == []
    [again] = recommend("North Quill Pro for 4 users", [target], [], tmp_path)
    assert again["variants"][0]["name"] == variant.name
    assert recommend("plugin for North Quill Pro for 4 users", [target], [], tmp_path) == []
