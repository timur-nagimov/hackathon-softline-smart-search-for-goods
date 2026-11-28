"""HTTP encoding equivalence on a genuine built fixture, without network acquisition."""

import hashlib
import shutil
from datetime import UTC, datetime
from unittest.mock import patch
from urllib.parse import quote
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.badges import load_badges
from search.build import build_index, load_products
from search.rank import search
from search.recommend import recommend
from search.suggest import suggest

FEED = project_path("tests/fixtures/feed_sample.xml")
QUERIES = [
    "  Ёжик Mixed CASE 739  ",
    "астра Linux + офис",
    "AnyDesk+731",
    "AnyDesk 731",
    "КриптоПро 73% & Office #829",
    "C++/C# 'лицензия' \"Edition\"",
    "%2B",
    "%20",
    "%26q%3DAstra",
    "%252B %2520 %D0%81",
    "буква%2fраздел%23хвост",
    "A&B=q=серв#731",
    "\tAnyDesk\nна 1 год\t",
    "КриптоПро CSP (5.0); на 17 устройств — 3 года",
    "Office: 2024 / на 23 пользователя; новая лицензия",
    "AnyDesk на 37 месяцев & 29 устройств",
    "мдае",
    "фыек",
    "серв",
]


class AuditDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 26, 12, tzinfo=UTC).astimezone(tz)


def _hashes(paths):
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


@pytest.fixture(scope="module")
def transport(tmp_path_factory):
    root = tmp_path_factory.mktemp("query-transport")
    knowledge = root / "knowledge"
    source_files = [FEED, *sorted(project_path("knowledge").rglob("*"))]
    source_files = [p for p in source_files if p.is_file()]
    source_before = _hashes(source_files)
    shutil.copytree(project_path("knowledge"), knowledge)
    index = root / "index"
    build_index(FEED, index, aliases_path=knowledge / "aliases.yaml")
    products = load_products(index)
    fixed_files = [*index.rglob("*"), *knowledge.rglob("*")]
    fixed_files = [p for p in fixed_files if p.is_file()]
    fixed_before = _hashes(fixed_files)
    with patch("search.badges.datetime", AuditDateTime), TestClient(
        create_app(index_dir=index, knowledge_dir=knowledge, baseline_dir=root / "baseline")
    ) as client:
        yield client, products, index, knowledge
    # Query execution must neither rewrite the source evidence nor mutate its built index.
    assert _hashes(source_files) == source_before
    assert _hashes(fixed_files) == fixed_before
    assert {p for p in index.rglob("*") if p.is_file()} == {
        p for p in fixed_files if p.is_relative_to(index)
    }


def _direct(endpoint, query, products, index, knowledge):
    if endpoint == "/suggest":
        return suggest(query, products, knowledge_dir=knowledge)
    result = search(query, products, index_dir=index, knowledge_dir=knowledge)
    matched = [c["product_key"] for c in result["results"] if c["relevant"]]
    result["recommendations"] = recommend(query, products, matched, knowledge)
    by_key = {p.product_key: p for p in products}
    for card in result["results"]:
        product = by_key[card["product_key"]]
        variant = next(v for v in product.variants if v.sku == card["selected_sku"])
        card["badges"] = load_badges(product, variant, knowledge_dir=knowledge)
    result["catalog"] = {
        "label": "Репрезентативная выборка фида (не полный каталог)",
        "fixture": False,
        "count": len(products),
        "source_population": "representative_sample",
        "source_sha256": hashlib.sha256(FEED.read_bytes()).hexdigest(),
        "source_scope_evidence": "verified_fixture",
    }
    return result


def _request(client, endpoint, query, encoding):
    if encoding == "params":
        return client.get(endpoint, params={"q": query})
    # Encode every UTF-8 byte, independently of httpx's parameter encoder.
    encoded = "".join(f"%{byte:02X}" for byte in query.encode("utf-8"))
    return client.get(f"{endpoint}?q={encoded}")


@pytest.mark.parametrize("endpoint", ["/search", "/suggest"])
@pytest.mark.parametrize("encoding", ["params", "manual"])
@pytest.mark.parametrize("query", QUERIES)
def test_a1_decodes_once_and_preserves_complete_semantics(transport, endpoint, encoding, query):
    client, products, index, knowledge = transport
    expected = _direct(endpoint, query, products, index, knowledge)
    response = _request(client, endpoint, query, encoding)
    assert response.status_code == 200
    actual = response.json()
    if endpoint == "/search":
        assert actual["query"] == query
        assert len({c["product_key"] for c in actual["results"]}) >= 4
        assert all(c["section"] and c["explanation"] for c in actual["results"])
    # Includes nested constraints, scores, selected SKU, evidence, badges and suggestions.
    assert actual == expected


CONTROLS = [
    (
        "КриптоПро CSP (5.0)", "group:22268", "411620", 1850.0,
        "https://store.softline.ru/kripto-pro/-411620/", {"version": "5.0"},
    ),
    (
        "Microsoft Office 2024 для дома и бизнеса", "group:391338", "473582", 36584.0,
        "https://store.softline.ru/microsoft/ep2-06605-473582/", {"year": 2024},
    ),
    (
        "AnyDesk\tна 1 год", "group:306539", "402265", 37358.0,
        "https://store.softline.ru/anydesk/-402265/", {"duration_months": 12},
    ),
]


@pytest.mark.parametrize("encoding", ["params", "manual"])
@pytest.mark.parametrize("query,key,sku,price,url,constraints", CONTROLS)
def test_a2_constrained_controls_keep_source_sku(
    transport, encoding, query, key, sku, price, url, constraints
):
    client, products, index, knowledge = transport
    # Literal expected IDs/prices/URLs are checked independently against original XML.
    offer = ElementTree.parse(FEED).find(f".//offer[@id='{sku}']")
    assert offer is not None
    assert key == f"group:{offer.attrib['group_id']}"
    assert float(offer.findtext("price")) == price
    assert offer.findtext("url") == url
    source_text = ElementTree.tostring(offer, encoding="unicode")
    assert {"411620": "5.0", "473582": "2024", "402265": "12 мес."}[sku] in source_text
    if sku == "411620":
        assert offer.findtext("param[@name='Тип лицензии']") == "Полная версия"
    response = _request(client, "/search", query, encoding)
    assert response.status_code == 200
    actual = response.json()
    assert actual == _direct("/search", query, products, index, knowledge)
    assert actual["query"] == query
    assert actual["understanding"]["constraints"] == constraints
    card = actual["results"][0]
    assert card["relevant"]
    assert (card["product_key"], card["selected_sku"], card["price"], card["url"]) == (
        key, sku, price, url
    )
    assert all(card["constraint_status"][k] == "match" for k in constraints)


@pytest.mark.parametrize("endpoint", ["/search", "/suggest"])
@pytest.mark.parametrize(
    "wire,decoded",
    [("%", "%"), ("%2", "%2"), ("%GG", "%GG"), ("%FF", "\ufffd"),
     ("%C3%28", "\ufffd("), ("%E2%82", "\ufffd")],
)
def test_a2_observed_malformed_encoding_behavior(transport, endpoint, wire, decoded):
    """Pin observed ASGI decoding; malformed requests have no acceptance guarantee."""
    client, products, index, knowledge = transport
    response = client.get(f"{endpoint}?q={wire}")
    assert response.status_code == 200
    assert response.json() == _direct(endpoint, decoded, products, index, knowledge)


@pytest.mark.parametrize("endpoint", ["/search", "/suggest"])
def test_a1_form_plus_and_percent_escape_are_distinct(transport, endpoint):
    client, products, index, knowledge = transport
    for wire, decoded in [("AnyDesk+731", "AnyDesk 731"), ("AnyDesk%2B731", "AnyDesk+731"),
                          (quote("%2B", safe=""), "%2B")]:
        response = client.get(f"{endpoint}?q={wire}")
        assert response.status_code == 200
        assert response.json() == _direct(endpoint, decoded, products, index, knowledge)
