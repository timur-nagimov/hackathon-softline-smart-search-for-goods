"""Raw selected-SKU duration evidence through real search/build/HTTP entry points.

All generated catalogue rows are synthetic. The final test uses the unchanged
versioned feed fixture. No helper implementation or interpretation is replaced.
"""

import hashlib
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from lxml import etree

from search import project_path
from search.api import create_app
from search.build import build_index, load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search

FAMILY = "Synthetic Saffron"
KEY = "group:synthetic-saffron"


def term(value, unit=None):
    return {"name": "Срок действия", "value": value, "unit": unit}


def variant(sku="subject", *, fields=(), title="", price=137):
    return Variant(
        sku, FAMILY + ("; " + title if title else ""),
        f"https://example.test/synthetic-saffron/{sku}",
        price=price, available=True, params=list(fields),
    )


@pytest.fixture(params=["memory", "fts"])
def catalog(request, tmp_path):
    """Use a fresh real XML build for FTS; never construct a pretend SQLite index."""
    def prepare(variants, *, family=FAMILY):
        products = [Product(KEY, family, variants=variants, available=True)]
        products.extend(
            Product(
                f"group:filler-{name}", f"Synthetic {name}", available=True,
                variants=[Variant(name, f"Synthetic {name}", f"https://example.test/{name}",
                                  price=23, available=True)],
            )
            for name in ("Juniper", "Cobalt", "Tamarind")
        )
        if request.param == "memory":
            return products, None
        root = etree.Element("yml_catalog", date="2026-11-25 12:00")
        shop = etree.SubElement(root, "shop")
        categories = etree.SubElement(shop, "categories")
        etree.SubElement(categories, "category", id="software").text = "Программы"
        offers = etree.SubElement(shop, "offers")
        for product in products:
            group = product.product_key.removeprefix("group:")
            etree.SubElement(categories, "category", id=group,
                             parentId="software").text = product.name
            for row in product.variants:
                offer = etree.SubElement(offers, "offer", id=row.sku,
                                         group_id=group, available="true")
                for name, value in (
                    ("name", row.name), ("url", row.url), ("price", str(row.price)),
                    ("currencyId", "RUR"), ("categoryId", "software"),
                ):
                    etree.SubElement(offer, name).text = value
                etree.SubElement(offer, "param", name="Тип продукта").text = "софт"
                for p in row.params:
                    attributes = {"name": p["name"]}
                    if p.get("unit") is not None:
                        attributes["unit"] = p["unit"]
                    etree.SubElement(offer, "param", **attributes).text = p["value"]
        source = etree.tostring(root, encoding="utf-8", xml_declaration=True)
        feed = tmp_path / "synthetic.xml"
        feed.write_bytes(source)
        output = tmp_path / "index"
        stats = build_index(feed, output)
        assert stats["source_sha256"] == hashlib.sha256(source).hexdigest()
        assert feed.read_bytes() == source
        loaded = load_products(output)
        target = next(p for p in loaded if p.product_key == KEY)
        for original, restored in zip(variants, target.variants, strict=True):
            assert restored.name == original.name
            assert restored.params[1:] == original.params
            assert (restored.sku, restored.price, restored.url) == (
                original.sku, original.price, original.url,
            )
        assert (output / "search.sqlite3").is_file()
        return loaded, output
    return prepare


def selection(client, sku, query):
    response = client.get("/variant-badges", params={"product_key": KEY, "sku": sku, "q": query})
    assert response.status_code == 200
    result = response.json()
    assert (result["product_key"], result["sku"], result["query"]) == (KEY, sku, query)
    return result["constraint_status"]


def target_card(response, expected, *, sku="subject", price=137):
    assert len({p["product_key"] for p in response["results"]}) == 4
    card = next(p for p in response["results"] if p["product_key"] == KEY)
    assert card["relevant"]
    assert card["constraint_status"] == {"duration_months": expected}
    assert (card["selected_sku"], card["price"], card["url"]) == (
        sku, price, f"https://example.test/synthetic-saffron/{sku}",
    )
    selected = next(v for v in card["variants"] if v["sku"] == sku)
    assert (selected["price"], selected["url"]) == (card["price"], card["url"])
    if expected != "match":
        assert f"duration_months ({expected})" in card["explanation"]
    return card


@pytest.mark.parametrize(
    "fields,title,months,expected",
    [
        pytest.param([term("не12месяцев")], "", 12, "conflict", id="attached-ru"),
        pytest.param([term("not12months")], "", 12, "conflict", id="attached-en"),
        pytest.param([term("не12", "месяцев")], "", 12, "conflict", id="excluded-unit-ru"),
        pytest.param([term("not12", "months")], "", 12, "conflict", id="excluded-unit-en"),
        pytest.param([term("не 12 месяцев")], "", 12, "conflict", id="negative-ru"),
        pytest.param([term("not 12 months")], "", 12, "conflict", id="negative-en"),
        pytest.param([term("12 months not supported")], "", 12, "conflict", id="inverse-en"),
        pytest.param([term("12 месяцев не включено")], "", 12, "conflict", id="inverse-ru"),
        pytest.param([term("кроме 12 месяцев")], "", 12, "conflict", id="except-ru"),
        pytest.param([term("excluding 12 months")], "", 12, "conflict", id="excluding-en"),
        pytest.param([term("12", "месяцев")], "", 12, "match", id="unit-months"),
        pytest.param([term("1", "год")], "", 12, "match", id="unit-year"),
        pytest.param([term("18months")], "", 18, "match", id="positive-eighteen"),
        pytest.param([term("2 years")], "", 24, "match", id="positive-years"),
        pytest.param([term("12 months"), term("not12months")], "", 12, "conflict",
                     id="positive-then-exclusion"),
        pytest.param([term("not12months"), term("12 months")], "", 12, "conflict",
                     id="exclusion-then-positive"),
        pytest.param([term("12 months"), term("18 months")], "", 12, "conflict",
                     id="contradictory-order-one"),
        pytest.param([term("18 months"), term("12 months")], "", 12, "conflict",
                     id="contradictory-order-two"),
        pytest.param([term("неизвестно")], "12 months", 12, "unknown", id="opaque-field"),
        pytest.param([], "12 months", 12, "match", id="title-positive"),
        pytest.param([term("")], "12 months", 12, "match", id="blank-field"),
        pytest.param([], "not12months", 12, "conflict", id="title-exclusion"),
        pytest.param([term("12 months")], "not12months", 12, "conflict", id="title-veto"),
        pytest.param([term("12 months")], "18 months", 12, "conflict", id="title-other"),
        pytest.param([term("not12months")], "12 months", 12, "conflict", id="no-title-repair"),
        pytest.param([term("perpetual")], "", 12, "conflict", id="perpetual-en"),
        pytest.param([term("бессрочная")], "", 12, "conflict", id="perpetual-ru"),
        pytest.param([term("not perpetual")], "", 12, "unknown", id="denied-perpetual"),
        pytest.param([term("12 months")], "perpetual", 12, "conflict", id="title-perpetual"),
        pytest.param([term(".12 months")], "", 12, "unknown", id="leading-dot"),
        pytest.param([term(",12 месяцев")], "", 12, "unknown", id="leading-comma"),
        pytest.param([term("1.5 years")], "", 18, "unknown", id="fractional-year"),
        pytest.param([term("12,0 months")], "", 12, "unknown", id="fractional-month"),
        pytest.param([term("-12 months")], "", 12, "unknown", id="signed-number"),
        pytest.param([term("112 months")], "", 12, "conflict", id="numeric-boundary"),
        pytest.param([term("не менее 12 месяцев")], "", 12, "unknown", id="quantifier"),
        pytest.param([term("12 months + 6 months")], "", 18, "unknown", id="no-source-sum"),
        pytest.param([term("not18months")], "", 12, "unknown", id="other-exclusion"),
        pytest.param([], "", 12, "unknown", id="no-evidence"),
        pytest.param([term("12 months"), term("неизвестно")], "", 12, "match",
                     id="legacy-opaque-repeat"),
        pytest.param([term("неизвестно"), term("12 months")], "", 12, "match",
                     id="legacy-opaque-repeat-reversed"),
        pytest.param([term("12", "months"), term("1", "year")], "", 12, "match",
                     id="equivalent-unit-repeats"),
        pytest.param([term("12 months")], "unknown 12 months", 12, "unknown",
                     id="uncertain-title"),
        pytest.param([term("12 months")], "not18months; 12 months", 12, "unknown",
                     id="punctuated-multiple-terms"),
    ],
)
def test_selected_duration_through_search_and_direct_then_cached_selection(
    catalog, fields, title, months, expected,
):
    products, index = catalog([variant(fields=fields, title=title)])
    before = deepcopy(products)
    query = f"{FAMILY} на {months} месяцев"
    response = search(query, products, index_dir=index)
    assert response["understanding"]["constraints"] == {"duration_months": months}
    target_card(response, expected)
    options = {"index_dir": index} if index else {"products": products}
    with TestClient(create_app(**options)) as client:
        assert selection(client, "subject", query) == {"duration_months": expected}
        http = client.get("/search", params={"q": query})
        assert http.status_code == 200
        target_card(http.json(), expected)
        assert selection(client, "subject", query) == {"duration_months": expected}
    assert products == before


@pytest.mark.parametrize("bad", ["не12месяцев", "not12months", "12 months not supported", ""])
def test_positive_sibling_wins_but_cannot_certify_explicitly_selected_other_sku(catalog, bad):
    variants = [
        variant("cheaper", fields=[term(bad)], price=1),
        variant("correct", fields=[term("12", "месяцев")]),
    ]
    products, index = catalog(variants)
    before = deepcopy(products)
    query = f"{FAMILY} на 12 месяцев"
    response = search(query, products, index_dir=index)
    target_card(response, "match", sku="correct")
    options = {"index_dir": index} if index else {"products": products}
    with TestClient(create_app(**options)) as client:
        for warm in (False, True):
            if warm:
                result = client.get("/search", params={"q": query})
                assert result.status_code == 200
                target_card(result.json(), "match", sku="correct")
            assert selection(client, "correct", query) == {"duration_months": "match"}
            assert selection(client, "cheaper", query) == {
                "duration_months": "conflict" if bad else "unknown",
            }
    assert products == before


def test_group_title_never_certifies_unknown_selected_sku(catalog):
    products, index = catalog([variant()], family=FAMILY + " 12 months")
    response = search(FAMILY + " на 12 месяцев", products, index_dir=index)
    target_card(response, "unknown")


@pytest.mark.parametrize("bad", ["not12months", "не12месяцев", "perpetual", ""])
def test_fallback_card_does_not_inherit_positive_sibling_duration(catalog, bad):
    products, index = catalog([
        variant("cheaper", fields=[term(bad)], price=1),
        variant("correct", fields=[term("12 months")]),
    ])
    before = deepcopy(products)
    query = "Synthetic Juniper на 12 месяцев"

    def check_fallback(response):
        card = next(p for p in response["results"] if p["product_key"] == KEY)
        assert not card["relevant"]
        assert card["constraint_status"] == {"duration_months": "unknown"}
        assert (card["selected_sku"], card["price"], card["url"]) == (
            "cheaper", 1, "https://example.test/synthetic-saffron/cheaper",
        )

    check_fallback(search(query, products, index_dir=index))
    options = {"index_dir": index} if index else {"products": products}
    with TestClient(create_app(**options)) as client:
        expected = {"duration_months": "conflict" if bad else "unknown"}
        assert selection(client, "cheaper", query) == expected
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        check_fallback(response.json())
        assert selection(client, "cheaper", query) == expected
    assert products == before


def test_other_constraints_stay_independent(catalog):
    params = [
        term("not12months"),
        {"name": "К-во пользователей до", "value": "7", "unit": None},
        {"name": "Тип лицензии", "value": "Новая", "unit": None},
    ]
    products, index = catalog([variant(fields=params)])
    response = search(FAMILY + " новая лицензия на 12 месяцев для 7 пользователей",
                      products, index_dir=index)
    card = next(p for p in response["results"] if p["product_key"] == KEY)
    assert card["constraint_status"] == {
        "duration_months": "conflict", "users": "match", "license_type": "match",
    }


def test_unchanged_genuine_fixture_positive_duration_price_and_url():
    path = project_path("tests/fixtures/feed_sample.xml")
    source = path.read_bytes()
    products = parse_feed(path)
    before = deepcopy(products)
    response = search("КриптоПро CSP 5.0 новая лицензия на 1 год", products)
    card = response["results"][0]
    assert (card["product_key"], card["selected_sku"], card["price"]) == (
        "group:22268", "411620", 1850,
    )
    original = next(v for p in products for v in p.variants if v.sku == "411620")
    assert card["constraint_status"]["duration_months"] == "match"
    assert card["url"] == original.url
    assert products == before
    assert path.read_bytes() == source
