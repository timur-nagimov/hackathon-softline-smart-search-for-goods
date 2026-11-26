"""Selected-price audit; invented prices/currencies are explicitly synthetic controls."""

import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from lxml import html

from search.api import create_app
from search.badges import badges_for_variant
from search.build import load_products
from search.export_session import build_session, render_session
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"
CASES = [
    ("micro-usd", 0.000000125, "USD", None),
    ("large-eur", 1234567890123.125, "EUR", None),
    ("max-usd", sys.float_info.max, "USD", None),
    ("subnormal-jpy", float.fromhex("0x0.0000000000001p-1022"), "JPY", None),
    ("unknown-eur-oldprice", None, "EUR", 731.125),
    ("fraction-chf-discount", 731.125, "CHF", 733.625),
]
QUERY = "Synthetic Nimbus на 2 года"


def synthetic_product(price, currency, oldprice):
    """A discounted ruble sibling must not supply the selected SKU's data."""
    return Product(
        "group:audit-synthetic", "Synthetic Nimbus", available=True,
        min_price=min(0.01, price) if price is not None else 0.01,
        raw_fields={"catalog_date": "2026-11-25 14:12", "synthetic": True},
        variants=[
            Variant("cheap-rur", "Synthetic Nimbus 12 месяцев",
                    "https://example.invalid/cheap", price=0.01, oldprice=9,
                    available=True, params=[
                        {"name": "Срок действия", "value": "12 мес.", "unit": None}]),
            Variant("selected-foreign", "Synthetic Nimbus 24 месяца",
                    "https://example.invalid/A%2Fb?x=1&x=2#selected", price=price,
                    oldprice=oldprice, currency=currency, available=True, params=[
                        {"name": "Срок действия", "value": "24 мес.", "unit": None}],
                    raw_fields={"synthetic": True, "source_price": repr(price),
                                "optional": {"missing_price": None, "observed_zero": "0.00"}}),
        ],
    )


def exercise(products, query, tmp_path):
    """Use real model/JSON/loader/rank/HTTP/export boundaries, and compare full responses."""
    before = deepcopy(products)
    path = tmp_path / "products.json"
    path.write_text(json.dumps([p.to_dict() for p in products], ensure_ascii=False,
                               allow_nan=False), encoding="utf-8")
    source_bytes = path.read_bytes()
    loaded = load_products(path)
    assert loaded == products
    ranked = search(query, loaded)
    session = build_session([query], loaded)
    expected = session["queries"][0]["response"]
    with TestClient(create_app(index_dir=path)) as client:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        actual = response.json()
        actual.pop("catalog")
        assert actual == expected
        card = actual["results"][0]
        selection = client.get("/variant-badges", params={
            "product_key": card["product_key"], "sku": card["selected_sku"], "q": query})
        assert selection.status_code == 200
    card = expected["results"][0]
    ranked_card = ranked["results"][0]
    assert (ranked_card["selected_sku"], ranked_card["price"], ranked_card["url"]) == (
        card["selected_sku"], card["price"], card["url"])
    variant = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    source = next(v for p in products for v in p.variants if v.sku == card["selected_sku"])
    assert variant == source.to_dict()
    assert card["price"] == source.price and card["url"] == source.url
    document = html.fromstring(render_session(session))
    article = document.xpath("//article")[0]
    price_text = article.xpath('.//p[@class="price"]/text()')[0]
    if source.price is None:
        assert price_text == "Цена по запросу"
    else:
        amount, currency = price_text.rsplit(" ", 1)
        assert Decimal(amount) == Decimal(str(source.price))
        assert currency == source.currency and "e" not in amount.lower()
    assert source.url in article.xpath(".//a/@href")
    assert session["source"]["catalog_dates"] == ["2026-11-25 14:12"]
    assert loaded == before and products == before and path.read_bytes() == source_bytes
    # Returned nested evidence must remain a snapshot of caller/source inputs.
    variant["params"].append({"name": "synthetic-edit", "value": "x", "unit": None})
    assert loaded == before and products == before
    variant["params"].pop()
    return card, selection.json(), price_text


@pytest.mark.parametrize("case,price,currency,oldprice", CASES, ids=[c[0] for c in CASES])
def test_a1_a2_constrained_foreign_amount_roundtrip(tmp_path, case, price, currency, oldprice):
    product = synthetic_product(price, currency, oldprice)
    card, selection, _ = exercise([product], QUERY, tmp_path)
    assert card["selected_sku"] == "selected-foreign"
    assert card["constraint_status"] == {"duration_months": "match"}
    assert selection["constraint_status"] == {"duration_months": "match"}
    labels = [b["label"] for b in card["badges"]]
    assert labels == (["Акция"] if price is not None and oldprice is not None else [])
    assert len(selection["badges"]) == len(labels)
    if selection["badges"]:
        assert selection["badges"][0]["conditions"] == {
            "sku": "selected-foreign", "price": price, "oldprice": oldprice}


@pytest.mark.parametrize("query,sku,price", [
    ("mdaemon на 2 года на 9 пользователей", "477649", 88380),
    ("TeamViewer", "61065", None),
])
def test_a1_a2_genuine_constrained_and_raw_zero(tmp_path, query, sku, price):
    digest = hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    offer = ET.parse(FIXTURE).find(f"./shop/offers/offer[@id='{sku}']")
    products = parse_feed(FIXTURE)
    product = next(p for p in products if any(v.sku == sku for v in p.variants))
    card, selection, _ = exercise([product], query, tmp_path)
    assert card["selected_sku"] == sku and card["price"] == price
    variant = next(v for v in card["variants"] if v["sku"] == sku)
    assert variant["url"] == offer.findtext("url")
    assert variant["currency"] == offer.findtext("currencyId")
    assert variant["raw_fields"]["fields"]["price"] == [offer.findtext("price")]
    if price is None:
        assert Decimal(offer.findtext("price")) == 0
        assert not selection["badges"] and not card["badges"]
    else:
        assert Decimal(offer.findtext("price")) == Decimal(price)
        assert selection["constraint_status"] == {"duration_months": "match", "users": "match"}
    assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == digest


@pytest.mark.parametrize("invalid", [False, "731.125", -0.0, -0.125, 1e309])
def test_a2_altered_saved_amount_rejected_without_overwrite(tmp_path, invalid):
    payload = synthetic_product(731.125, "CHF", None).to_dict()
    payload["variants"][1]["price"] = invalid
    index = tmp_path / "index"
    index.mkdir()
    path = index / "products.json"
    path.write_text(json.dumps([payload]), encoding="utf-8")
    (index / "search.sqlite3").write_text("unused: validation must fail before FTS")
    before = path.read_bytes()
    with pytest.raises(ValueError, match="price must be a finite positive number or None"):
        load_products(index)
    output = tmp_path / "saved.html"
    output.write_text("previous observation")
    process = subprocess.run([
        sys.executable, "-m", "search.export_session", "--index", str(index),
        "--query", QUERY, "--output", str(output),
    ], text=True, capture_output=True, timeout=30)
    assert process.returncode == 2 and "Traceback" not in process.stderr
    assert "price must be a finite positive number or None" in process.stderr
    assert output.read_text() == "previous observation" and path.read_bytes() == before


@pytest.mark.parametrize("competitor_currency,expected_count", [("USD", 1), ("RUR", 0)])
def test_a1_a2_same_amounts_require_same_currency(competitor_currency, expected_count):
    """Positive evidence control prevents a vacuously passing cross-currency gate."""
    from datetime import UTC, datetime

    now = datetime(2026, 11, 26, 12, tzinfo=UTC)
    configuration = {
        "duration_months": 24, "devices": 7, "users": 9, "tax": "VAT included",
        "availability": "in_stock", "conditions": {
            "license_type": "new", "customer": "business", "tax": "VAT included",
            "delivery": "digital", "region": "RU", "membership": "public",
            "quantity": "one", "combinability": "standalone"}}
    variant = Variant("synthetic-usd", "Synthetic Nimbus", "https://example.invalid/usd",
                      price=731.125, currency="USD", available=True, vendor_code="SYN-USD",
                      raw_fields={"commercial_configuration": deepcopy(configuration)})
    product = Product("group:synthetic-usd", "Synthetic Nimbus", variants=[variant])
    own = {**deepcopy(configuration), "article": "SYN-USD", "currency": "USD", "price": 731.125}
    row = {"product_key": product.product_key, "sku": variant.sku,
           "store": "Synthetic competitor", "source_url": "https://example.invalid/competitor",
           "checked_at": now.isoformat(), "own_offer": own,
           "competitor_offer": {**deepcopy(own), "currency": competitor_currency,
                                "price": 733.625}}
    before = deepcopy((product, row))
    badges = badges_for_variant(product, variant, prices=[row], now=now)
    assert len(badges) == expected_count
    if badges:
        assert badges[0]["delta"] == 2.5
        assert badges[0]["label"].endswith("2.5 USD")
    assert (product, row) == before
