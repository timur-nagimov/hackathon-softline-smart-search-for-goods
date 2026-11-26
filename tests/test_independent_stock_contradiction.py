"""Independent synthetic XML-to-public-output stock audit; no live observations.

Run directly to print complete reproducible inputs and public outputs as JSON.
The oracle uses the original XML rather than production selection helpers.
"""

import json
import xml.etree.ElementTree as ET
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed
from search.rank import search
from search.recommend import recommend
from search.suggest import suggest

QUERY = "Synthetic Nimbus 7.2"
NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
# (availability XML attribute, raw price text, currency, version).
# Omission and explicit false are intentionally different source evidence.
CASES = {
    "missing-zero-vs-stocked-wrong-version": (
        (None, "0", "USD", "7.2"), ("true", "1", "RUB", "6.1"), "wanted", False,
    ),
    "false-foreign-price-vs-stocked-wrong-version": (
        ("false", "125.5", "EUR", "7.2"), ("true", "1", "USD", "6.1"), "wanted", False,
    ),
    "stocked-missing-price-vs-false-priced": (
        ("true", None, "EUR", "7.2"), ("false", "1", "RUB", "7.2"), "wanted", False,
    ),
    "unconfirmed-zero-vs-false-priced": (
        (None, "0", "USD", "7.2"), ("false", "19.75", "EUR", "7.2"), "sibling", True,
    ),
}


def synthetic_xml(case):
    root = ET.Element("yml_catalog", date="2026-11-25 12:00")
    shop = ET.SubElement(root, "shop")
    categories = ET.SubElement(shop, "categories")
    for key, name, parent in (
        ("business", "Synthetic business software", None),
        ("nimbus", "Synthetic Nimbus", "business"),
        ("replacement", "Synthetic Cirrus", "business"),
    ):
        attrs = {"id": key}
        if parent:
            attrs["parentId"] = parent
        ET.SubElement(categories, "category", attrs).text = name
    offers = ET.SubElement(shop, "offers")
    rows = [
        ("wanted", "nimbus", CASES[case][0]),
        ("sibling", "nimbus", CASES[case][1]),
        ("replacement-zero", "replacement", ("true", "0", "RUB", "7.2")),
        ("replacement-cheap", "replacement", ("false", "1", "USD", "7.2")),
    ]
    for sku, group, (available, price, currency, version) in rows:
        attrs = {"id": sku, "group_id": group}
        if available is not None:
            attrs["available"] = available
        offer = ET.SubElement(offers, "offer", attrs)
        family = "Nimbus" if group == "nimbus" else "Cirrus"
        for key, value in (
            ("name", f"Synthetic {family} {version}"),
            ("url", f"https://example.test/{sku}"),
            ("categoryId", "business"), ("currencyId", currency), ("price", price),
        ):
            if value is not None:
                ET.SubElement(offer, key).text = value
        for key, value in (("Тип продукта", "софт"), ("Версия", version)):
            ET.SubElement(offer, "param", name=key).text = value
    return ET.tostring(root, encoding="unicode")


def observe(case, directory):
    source = directory / "synthetic.xml"
    source.write_text(synthetic_xml(case), encoding="utf-8")
    before_bytes = source.read_bytes()
    products = parse_feed(source)
    before = deepcopy(products)
    knowledge = directory / "empty-knowledge"
    knowledge.mkdir(exist_ok=True)
    direct = {
        "search": search(QUERY, products, knowledge_dir=knowledge),
        "suggest": suggest(QUERY, products, knowledge_dir=knowledge),
        "recommend": recommend(
            QUERY, products, ["group:nimbus"], knowledge, now=NOW,
        ),
    }
    with TestClient(create_app(products=products, knowledge_dir=knowledge)) as client:
        for path in ("search", "suggest"):
            response = client.get("/" + path, params={"q": QUERY})
            assert response.status_code == 200
            direct["http_" + path] = response.json()
    assert products == before
    assert source.read_bytes() == before_bytes
    return {"input_xml": source.read_text(), "query": QUERY, "outputs": direct}


def assert_source_card(card, offers):
    """Check source bindings without consulting parsed models or shared selectors."""
    sku = card.get("selected_sku")
    if sku is None:  # Suggestions identify the selected SKU by its exact URL.
        sku = next(key for key, offer in offers.items() if offer.findtext("url") == card["url"])
    offer = offers[sku]
    raw = offer.findtext("price")
    price = float(raw) if raw is not None and float(raw) > 0 else None
    assert card["price"] == price
    assert card["url"] == offer.findtext("url")
    if "price_label" in card:
        currency = offer.findtext("currencyId")
        symbol = "₽" if currency in {"RUB", "RUR"} else currency
        assert card["price_label"] == (
            "Цена по запросу" if price is None else f"{price:g} {symbol}"
        )
    if "variants" in card:
        for variant in card["variants"]:
            original = offers[variant["sku"]]
            assert variant["available"] is (original.get("available") == "true")
            assert variant["currency"] == original.findtext("currencyId")
            assert variant["raw_fields"]["attributes"] == original.attrib
    return sku


def assert_observation(case, record):
    offers = {
        o.get("id"): o
        for o in ET.fromstring(record["input_xml"]).findall("./shop/offers/offer")
    }
    outputs = record["outputs"]
    expected_sku, alternative = CASES[case][2:]
    for entry in ("search", "http_search"):
        cards = outputs[entry]["results"]
        assert len({c["product_key"] for c in cards}) == 2  # Only two real families supplied.
        first = cards[0]
        assert first["product_key"] == "group:nimbus" and first["relevant"]
        assert first["constraint_status"] == {"version": "match"}
        assert assert_source_card(first, offers) == expected_sku
        available = offers[expected_sku].get("available") == "true"
        assert first["score_components"]["availability"] == (2 if available else 0)
        for card in cards:
            assert_source_card(card, offers)
            assert card["section"] and card["explanation"]
    for entry in ("suggest", "http_suggest"):
        cards = outputs[entry]["products"]
        assert len(cards) == 1 and cards[0]["product_key"] == "group:nimbus"
        assert assert_source_card(cards[0], offers) == expected_sku
    for cards in (outputs["recommend"], outputs["http_search"]["recommendations"]):
        assert len(cards) == int(alternative)
        for card in cards:
            assert assert_source_card(card, offers) == "replacement-zero"
            assert card["relation"] == "alternative"
            assert card["compatibility_badge_eligible"] is False
            observations = card["provenance"]["catalog_observations"]
            assert observations["source"]["sku"] == expected_sku
            assert observations["target"]["sku"] == "replacement-zero"
            for observation in observations.values():
                assert observation["url"] == offers[observation["sku"]].findtext("url")
                assert observation["date"] == "2026-11-25"


@pytest.mark.parametrize("case", CASES)
def test_a1_public_stock_boundaries(case, tmp_path):
    assert_observation(case, observe(case, tmp_path))


@pytest.mark.parametrize("corruption", ["stock", "price", "currency", "sku", "provenance"])
def test_a2_independent_oracle_rejects_corrupted_public_outputs(corruption, tmp_path):
    case = "unconfirmed-zero-vs-false-priced"
    record = observe(case, tmp_path)
    assert_observation(case, record)
    changed = deepcopy(record)
    card = changed["outputs"]["http_search"]["results"][0]
    selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    if corruption == "stock":
        selected["available"] = True
    elif corruption == "price":
        card["price"] = 0
    elif corruption == "currency":
        selected["currency"] = "RUB"
    elif corruption == "sku":
        card["selected_sku"] = "wanted"
    else:
        recommendation = changed["outputs"]["http_search"]["recommendations"][0]
        recommendation["provenance"]["catalog_observations"]["target"]["sku"] = "replacement-cheap"
    with pytest.raises(AssertionError):
        assert_observation(case, changed)
    assert_observation(case, record)


if __name__ == "__main__":
    records = {}
    with TemporaryDirectory() as temporary:
        for case in CASES:
            directory = Path(temporary) / case
            directory.mkdir()
            records[case] = observe(case, directory)
    print(json.dumps(records, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))
