"""Public compound-term regressions on a tiny, explicitly synthetic catalogue."""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant
from search.normalize import correct_layout, normalize
from search.rank import search
from search.recommend import recommend
from search.understand import understand


@pytest.fixture
def catalog():
    products = []
    for key, name in [("source", "Synthetic Source"), ("other", "Synthetic Meridian"),
                      ("backup", "Synthetic Archive"), ("tools", "Synthetic Tools")]:
        variants = [
            Variant(
                sku=f"{key}-{months}", name=f"{name} licence",
                url=f"https://example.org/{key}/{months}?source=original",
                price=months * 100 + 0.25, available=key != "source",
                params=[{"name": "Срок действия", "value": f"{months} месяцев", "unit": None}],
            )
            for months in [6, 12, 18, 30]
        ]
        products.append(Product(
            product_key=f"synthetic:{key}", name=name, vendor="Synthetic Publisher",
            category_ids=["synthetic-business" if key in {"source", "other"} else key],
            variants=variants, min_price=600.25, available=key != "source",
        ))
    return products


@pytest.fixture
def client(catalog, tmp_path):
    with TestClient(create_app(
        products=catalog, knowledge_dir=tmp_path, baseline_dir=tmp_path / "baseline",
    )) as api:
        yield api


def assert_selected(card, prefix, months):
    assert card["product_key"] == f"synthetic:{prefix}"
    assert card["selected_sku"] == f"{prefix}-{months}"
    assert card["price"] == months * 100 + 0.25
    assert card["url"] == f"https://example.org/{prefix}/{months}?source=original"
    selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    assert selected["params"][0] == {
        "name": "Срок действия", "value": f"{months} месяцев", "unit": None,
    }
    assert card["constraint_status"]["duration_months"] == "match"


ACCEPTED = [
    ("лицензия на 1 год и 6 месяцев", 18),
    ("лицензия на 1 год 6 месяцев", 18),
    ("лицензия на1год6месяцев", 18),
    ("на 2 года и 6 месяцев", 30),
    ("на 6 месяцев и 1 год", 18),
    ("на 6 месяцах 1 году", 18),
    ("for 6 months and 1 year", 18),
    ("for 1year6months", 18),
    ("for 1.5 years and 0 months", 18),
    ("на 0,5 года и 12 месяцев", 18),
    ("for 6months+1year", 18),
    ("на\u00a01\u00a0год\u00a0и\u00a06\u00a0месяцев", 18),
    ("на 6 месяцев", 6),
    ("на 1 год", 12),
    ("на 12 месяцев", 12),
    ("на 18 месяцев", 18),
    ("на 1,5 года", 18),
    ("for 1.5 years", 18),
]


@pytest.mark.parametrize("term,months", ACCEPTED)
def test_a1_a2_understand_rank_http_and_recommend(client, catalog, tmp_path, term, months):
    query = f"Synthetic Source {term}"
    original = [p.to_dict() for p in catalog]
    parsed = understand(query, catalog, tmp_path)
    assert parsed.constraints == {"duration_months": months}
    assert parsed.entities[0]["product_key"] == "synthetic:source"
    assert parsed.normalized == normalize(query)
    direct = search(query, catalog, knowledge_dir=tmp_path)
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    for body in [direct, response.json()]:
        assert body["understanding"]["constraints"] == {"duration_months": months}
        assert len({c["product_key"] for c in body["results"]}) == 4
        assert body["results"][0]["relevant"]
        assert_selected(body["results"][0], "source", months)
    cards = recommend(query, catalog, ["synthetic:source"], tmp_path,
                      now=datetime(2026, 11, 26, tzinfo=UTC))
    (alternative,) = cards
    assert_selected(alternative, "other", months)
    assert alternative["relation"] == "alternative"
    selection = client.get("/variant-badges", params={
        "product_key": "synthetic:source", "sku": f"source-{months}", "q": query,
    })
    assert selection.status_code == 200
    assert selection.json()["constraint_status"] == {"duration_months": "match"}
    assert [p.to_dict() for p in catalog] == original


REJECTED = [
    "на 1 год или 6 месяцев", "for 1 year or 6 months",
    "от 1 года до 6 месяцев", "between 1 year and 6 months",
    "на 1 год – 6 месяцев", "for 1 year ~ 6 months",
    "на -1 год и 6 месяцев", "на +1 год и 6 месяцев",
    "на 1 год и -6 месяцев", "for 1 year and +6 months",
    "на 1.5e- 1 5 года и 6 месяцев", "for 1e2 years and 6 months",
    "на 1 год и 2.75e+2 3.25 месяцев", "на 1..5 года и 6 месяцев",
    "на 1, 5 года и 6 месяцев", "на 1/2 года и 6 месяцев",
    "на ½ года и 6 месяцев", "for 0.1 year and 6 months",
    "for 1 year and 0.5 months", "на 1 год и месяцев",
    "на 1 год и 6 месяцев и 2 года",
    "на 1 год и 6 месяцев; for 2 years and 6 months",
]


@pytest.mark.parametrize("term", REJECTED)
def test_a2_rejected_compounds_never_fall_through(client, catalog, tmp_path, term):
    query = f"Synthetic Source {term}"
    assert understand(query, catalog, tmp_path).constraints == {}
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    direct = search(query, catalog, knowledge_dir=tmp_path)
    for body in [direct, response.json()]:
        assert body["understanding"]["constraints"] == {}
        assert body["results"][0]["product_key"] == "synthetic:source"
        assert body["results"][0]["relevant"]
        assert all("duration_months" not in c["constraint_status"] for c in body["results"])
    (card,) = recommend(query, catalog, ["synthetic:source"], tmp_path)
    assert "duration_months" not in card.get("constraint_status", {})
    assert "Срок действия: соответствует запросу" not in card["explanation"]


@pytest.mark.parametrize("term", ["на 1 год и 6 месяцев", "for 6 months and 1 year",
                                  "на 1.5e- 1 5 года и 6 месяцев"])
@pytest.mark.parametrize("order", ["before", "after"])
def test_a2_original_spans_preserve_identity_and_other_constraints(catalog, tmp_path, term, order):
    products = deepcopy(catalog)
    products[0].name = "Prism CSP Special Edition 2024"
    extra = [
        ("Версия", "5.0"), ("Год", "2024"), ("Редакция", "Special Edition"),
        ("К-во пользователей до", "17"), ("К-во узлов", "9"),
        ("Тип лицензии", "Полная"), ("Операционная система", "Linux"),
    ]
    for variant in products[0].variants:
        variant.params.extend({"name": k, "value": v, "unit": None} for k, v in extra)
    identity = "Prism CSP Special Edition 2024 CSP5.0 для 17 пользователей и 9 устройств "
    identity += "новая лицензия на Linux"
    query = f"{term} {identity}" if order == "before" else f"{identity} {term}"
    expected = {
        "edition": "special edition", "version": "5.0", "year": 2024,
        "users": 17, "devices": 9, "license_type": "new", "os": ["Linux"],
    }
    if "e-" not in term:
        expected["duration_months"] = 18
    assert understand(query, products, tmp_path).constraints == expected
    body = search(query, products, knowledge_dir=tmp_path)
    assert body["understanding"]["constraints"] == expected
    card = body["results"][0]
    assert card["product_key"] == "synthetic:source"
    assert card["relevant"]
    assert card["constraint_status"] == dict.fromkeys(expected, "match")
    if "duration_months" in expected:
        assert_selected(card, "source", 18)


@pytest.mark.parametrize("term,expected", [
    ("", {}), ("на 0.1 года", {}), ("на -1.5 года", {}),
    ("на 1.5e- 1 5 года", {}), ("на 6 месяцев", {"duration_months": 6}),
])
def test_a2_single_unknown_and_no_term_controls(client, catalog, tmp_path, term, expected):
    query = f"Synthetic Source {term}"
    parsed = understand(query, catalog, tmp_path)
    assert parsed.constraints == expected
    assert parsed.entities[0]["product_key"] == "synthetic:source"
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    card = response.json()["results"][0]
    assert card["selected_sku"] == "source-6"
    assert card["price"] == 600.25
    assert card["url"] == "https://example.org/source/6?source=original"
    assert card["constraint_status"] == dict.fromkeys(expected, "match")
    unknown = understand(f"unlisted quasar {term}", catalog, tmp_path)
    assert unknown.entities == []
    assert unknown.intent == "unknown"
    assert unknown.constraints == expected


def test_a2_layout_keeps_raw_compound_requirement(catalog, tmp_path):
    query = correct_layout("Synthetic Source", "en_to_ru") + " на 1 год и 6 месяцев"
    parsed = understand(query, catalog, tmp_path)
    assert parsed.constraints == {"duration_months": 18}
    assert parsed.entities[0]["product_key"] == "synthetic:source"
    assert "layout" in parsed.mechanisms


@pytest.mark.parametrize("term,months", [
    ("на 0.5 года и 6 месяцев", 12),
    ("на 1 год и 2024 месяцев", 2036),
    ("на 1.5e- 1 2027 года и 6 месяцев", None),
    ("на ½ года и 6 месяцев", None),
    ("на 1 год или 2.75 месяцев", None),
])
@pytest.mark.parametrize("order", ["before", "after"])
def test_a2_unicode_offset_changes_and_numeric_suffixes(tmp_path, term, months, order):
    # NFKC expands the ligature, casefold expands dotted I; helper spans refer
    # to the raw text and must be applied before either transformation.
    name = "İris ﬂux"
    product = Product("synthetic:unicode", name)
    identity = f"{name} CSP03.009.07 2024 для 17 пользователей и 9 устройств"
    query = f"{identity} {term}" if order == "after" else f"{term} {identity}"
    expected = {"version": "03.009.07", "year": 2024, "users": 17, "devices": 9}
    if months is not None:
        expected["duration_months"] = months
    parsed = understand(query, [product], tmp_path)
    assert parsed.constraints == expected
    assert parsed.entities[0]["product_key"] == product.product_key
    with TestClient(create_app(
        products=[product], knowledge_dir=tmp_path, baseline_dir=tmp_path / "baseline",
    )) as api:
        response = api.get("/search", params={"q": query})
    assert response.status_code == 200
    assert response.json()["understanding"]["constraints"] == expected
