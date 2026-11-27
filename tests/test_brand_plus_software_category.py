"""A brand or product name beside a software-category phrase ranks that brand first.

Catalogue: the committed fixture plus SYNTHETIC cards for the B2B products the fixture
lacks. A synthetic card copies only the identity fields that the sourced intents scope
on (product key, name, vendor, product type, category) from the retained 2026-11-25
feed projection in tests/test_b2b_category_intents.py. Its variant, SKU, URL, price,
stock and description are invented and say so. The scoped brand members are made
unavailable and unpriced, the other members available and priced, so brand-first
order must come from identity evidence rather than from commerce tie-breakers.
"""

import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search import understand as understand_module
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"
SECURITY = ["Антивирусы и безопасность", "Интернет и Сеть"]
SCANNERS = ["Антивирусы и безопасность", "Программы для защиты информации"]
NETWORK = ["Сеть и интернет", "Сетевые утилиты"]
KASPERSKY = "Лаборатория Касперского"

# (product key, catalogue name, catalogue vendor, category id, category path, named brand)
SYNTHETIC_IDENTITIES = [
    ("group:447309", "Ideco NGFW Novum", "Ideco", "3656", SECURITY, True),
    ("group:43606", "UserGate NGFW", "UserGate", "650", SECURITY, False),
    ("group:38664", "Межсетевой экран ИКС", "А-реал Консалтинг", "3205", NETWORK, False),
    ("group:44003", "Smoothwall Advanced Firewall Software Appliance", "SmoothWall Ltd",
     "3656", SECURITY, True),
    ("group:48722", "Zoho ManageEngine Firewall Analyzer", "Zoho Corporation Pvt. Ltd.",
     "3205", NETWORK, True),
    ("group:99114", "SECURITY Anti Spam", "IceWarp", "1267",
     ["Сеть и интернет", "Почтовые клиенты"], True),
    ("group:35143", "SPAMfighter Exchange Модуль ", "SPAMfighter", "3656", SECURITY, True),
    ("group:33366", "RedCheck", "АЛТЭКС-СОФТ", "687", SCANNERS, True),
    ("group:244109", "Zoho ManageEngine Vulnerability Manager Plus",
     "Zoho Corporation Pvt. Ltd.", "687", SCANNERS, False),
    ("group:279738", "F-Secure Elements Vulnerability Management", "F-Secure", "687",
     SCANNERS, False),
    ("group:65631", "WinGate VPN 8", "Qbik New Zealand Limited", "4742", SECURITY, False),
    ("group:61018", "Программный комплекс «LirVPN»", "ЛИССИ-Софт", "3656", SECURITY, False),
    ("group:52577", "Криптоком «МагПро OpenVPN ГОСТ»", "Криптоком", "3656", SECURITY, False),
    ("group:42020", "Код безопасности: АПКШ «Континент»", "Код безопасности", "687",
     SCANNERS, True),
]

FIREWALLS = {"group:38664", "group:43606", "group:447309", "group:44003"}
ANTISPAM = {"group:99114", "group:123659", "group:35143"}
SCANNER_SCOPE = {"group:46421", "group:244109", "group:279738", "group:33366"}
VPN = {"group:65631", "group:61018", "group:52577", "group:42020"}

# Query, the named brand's members and the complete category scope they lead.
BRAND_QUERIES = [
    ("Ideco NGFW", {"group:447309"}, FIREWALLS),
    ("IceWarp антиспам", {"group:99114"}, ANTISPAM),
    ("RedCheck сканер уязвимостей", {"group:33366"}, SCANNER_SCOPE),
    # Inputs of our own: a vendor form without its legal suffix, a vendor in the
    # objective, a quoted catalogue title and a later product word.
    ("Smoothwall firewall", {"group:44003"}, FIREWALLS),
    ("SPAMfighter антиспам", {"group:35143"}, ANTISPAM),
    ("континент vpn", {"group:42020"}, VPN),
    ("антиспам для exchange", {"group:35143"}, ANTISPAM),
]


def synthetic_card(number, key, name, vendor, category_id, path, brand):
    variant = Variant(
        sku=f"synthetic-{number}",
        name=f"{vendor} {name} (синтетическая тестовая лицензия)",
        url=f"https://example.invalid/synthetic/{number}",
        price=None if brand else 1000.0 + number,
        available=not brand,
        description="Синтетическая тестовая карточка, не данные каталога.",
    )
    return Product(
        product_key=key, name=name, vendor=vendor, category_ids=[category_id],
        category_path=list(path), product_type="софт", variants=[variant],
        min_price=variant.price, available=variant.available,
        description="Синтетическая тестовая карточка, не данные каталога.",
    )


@pytest.fixture(scope="module")
def products():
    fixture = parse_feed(FIXTURE)
    keys = {p.product_key for p in fixture}
    synthetic = [synthetic_card(number, *identity)
                 for number, identity in enumerate(SYNTHETIC_IDENTITIES)
                 if identity[0] not in keys]
    assert len(synthetic) == len(SYNTHETIC_IDENTITIES)
    return fixture + synthetic


@pytest.fixture(scope="module")
def memory_client(products):
    with TestClient(create_app(products=products)) as connection:
        yield connection


@pytest.fixture(scope="module")
def fts_client(products, tmp_path_factory):
    index = tmp_path_factory.mktemp("brand-index")
    (index / "products.json").write_text(
        json.dumps([p.to_dict() for p in products], ensure_ascii=False), encoding="utf-8",
    )
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description,"
                   "tokenize='unicode61')")
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
            (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), p.description)
            for p in products
        ])
    with TestClient(create_app(index_dir=index)) as connection:
        yield connection


@pytest.fixture(params=["memory", "fts"])
def client(request):
    """Brand order must hold in memory and with weighted BM25 evidence alike."""
    return request.getfixturevalue(f"{request.param}_client")


@pytest.fixture
def without_brand_scope(monkeypatch):
    """The category path as it was before brand scoping, for unchanged comparisons."""
    def disable():
        monkeypatch.setattr(understand_module, "_software_brand_scope",
                            lambda selected, *args: selected)
    return disable


def payload(client, query):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    return response.json()


def ranking(client, query, body):
    """The /search cards, or every card of the same engine and snapshot past ten."""
    if body["relevant_count"] <= len(body["results"]):
        return body["results"]
    state = client.app.state
    return state.search(query, state.products, index_dir=state.index,
                        knowledge_dir=ROOT / "knowledge", limit=len(state.products))["results"]


def assert_brand_first(client, query, brand, scope):
    body = payload(client, query)
    assert body["understanding"]["intent"] == "software_category"
    assert body["results"][0]["product_key"] in brand
    assert body["relevant_count"] == len(scope)
    cards = ranking(client, query, body)
    relevant = [card["product_key"] for card in cards if card["relevant"]]
    # The brand leads; every other category member is still relevant after it.
    assert set(relevant[:len(brand)]) == brand
    assert set(relevant) == scope
    for card in cards:
        if card["product_key"] in brand:
            assert "Найдено по точному названию" in card["explanation"]
            assert "Соответствует области категории" in card["explanation"]
            assert card["section"] == "По намерению"
    return relevant


@pytest.mark.parametrize(("query", "brand", "scope"), BRAND_QUERIES)
def test_a1_named_brand_leads_its_software_category(client, query, brand, scope):
    assert_brand_first(client, query, brand, scope)


def test_a1_dr_web_antivirus_puts_dr_web_before_kaspersky(client, products):
    body = payload(client, "dr.web антивирус")
    category = [e for e in body["understanding"]["entities"] if "brand" not in e][0]
    scope = set(category["product_keys"])
    by_key = {p.product_key: p for p in products}
    dr_web = {key for key in scope if by_key[key].name.startswith("Dr.Web")}
    assert dr_web and len(scope) > len(dr_web)
    relevant = assert_brand_first(client, "dr.web антивирус", dr_web, scope)
    vendors = [by_key[key].vendor for key in relevant]
    assert KASPERSKY in vendors[len(dr_web):] and KASPERSKY not in vendors[:len(dr_web)]


def test_a1_two_named_brands_both_lead(memory_client, products):
    query = "dr.web или kaspersky антивирус"
    by_key = {p.product_key: p for p in products}
    category = [e for e in payload(memory_client, query)["understanding"]["entities"]
                if "brand" not in e][0]
    brands = {key for key in category["product_keys"]
              if by_key[key].name.startswith(("Dr.Web", "Kaspersky"))}
    assert_brand_first(memory_client, query, brands, set(category["product_keys"]))


def test_a1_firewall_analyzer_stays_in_top_four(client):
    body = payload(client, "firewall analyzer")
    top = [card["product_key"] for card in body["results"][:4]]
    assert "group:48722" in top
    card = next(c for c in body["results"] if c["product_key"] == "group:48722")
    assert card["relevant"] and card["section"] == "Точное совпадение"
    # The enumerated firewall scope still follows the named product.
    relevant = {c["product_key"] for c in body["results"] if c["relevant"]}
    assert relevant == FIREWALLS | {"group:48722"}
    assert body["understanding"]["intent"] == "software_category"


def test_a1_brand_entity_precedes_the_complete_category(products):
    result = understand("Ideco NGFW", products)
    brand, category = result.entities[:2]
    assert brand["kind"] == category["kind"] == "category"
    assert brand["semantic_category"] == category["semantic_category"] == "firewalls"
    assert brand["brand"] == "Ideco" and brand["mechanism"] == "exact"
    assert brand["product_keys"] == ["group:447309"]
    assert "brand" not in category and category["mechanism"] == "alias"
    assert set(category["product_keys"]) == FIREWALLS
    assert result.intent == "software_category"
    assert "exact" in result.mechanisms and "alias" in result.mechanisms


@pytest.mark.parametrize("query", [
    # Bare categories.
    "антивирус", "межсетевой экран", "vpn", "антиспам",
    # Corrected spellings are no stronger than the category phrase itself.
    "айдеко ngfw", "drweb антивирус",
    # A brand without members in this scope, and purchase words that name no member.
    "kaspersky межсетевой экран", "антивирус на 2 года",
    # Hardware keeps its own vendor intersection.
    "ноутбук lenovo",
])
def test_a2_requests_without_a_literal_brand_are_unchanged(
    memory_client, without_brand_scope, query,
):
    after = payload(memory_client, query)
    assert not any("brand" in entity for entity in after["understanding"]["entities"])
    without_brand_scope()
    assert payload(memory_client, query) == after


def test_a2_kaspersky_exclusion_still_holds(memory_client, products):
    by_key = {p.product_key: p for p in products}
    for query, first in (("antivirus кроме kaspersky", None),
                         ("dr.web антивирус кроме kaspersky", "Dr.Web")):
        body = payload(memory_client, query)
        assert body["understanding"]["intent"] == "software_category"
        assert body["relevant_count"] > 0
        assert all(by_key[c["product_key"]].vendor != KASPERSKY for c in body["results"])
        if first:
            assert by_key[body["results"][0]["product_key"]].name.startswith(first)


def test_a2_brand_only_reorders_the_relevant_scope(memory_client, without_brand_scope):
    after = {query: payload(memory_client, query) for query, _, _ in BRAND_QUERIES}
    without_brand_scope()
    for query, _, scope in BRAND_QUERIES:
        before = payload(memory_client, query)
        for body in (before, after[query]):
            assert {c["product_key"] for c in body["results"] if c["relevant"]} == scope
            assert body["understanding"]["intent"] == "software_category"
