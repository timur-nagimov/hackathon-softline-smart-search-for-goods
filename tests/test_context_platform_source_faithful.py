"""Independent T-1431 successor; historical T-1387 evidence stays unchanged.

Literal expectations follow SPEC F2/F3/F4, not a call to the platform helper.
All rows and relationships here are synthetic. Normal imports are intentional:
this is a strict integrated regression gate, not an automatic diagnostic overlay.
"""

import json
import sqlite3
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.context import apply_context
from search.models import Product, Variant
from search.rank import search

EXPLICIT_QUERIES = (
    "антивирус на Linux на 13 пользователей новая лицензия",
    "новая лицензия антивирус на 13 пользователей на Linux",
    "антивирус на Linux на 13 пользователей продление",
)


def parameter(name, value):
    return {"name": name, "value": value, "unit": None}


def product(key, *, platform=None, description="", devices=7, license_type="новая"):
    # Exact original T-1387 input fields, including null prices and raw provenance.
    params = [
        parameter("К-во пользователей", "13"),
        parameter("К-во узлов", str(devices)),
        parameter("Тип лицензии", license_type),
    ]
    if platform is not None:
        params.append(parameter("Операционная система", platform))
    return Product(
        f"synthetic:{key}", f"Антивирус Synthetic {key}", category_path=["Антивирусы"],
        variants=[Variant(
            f"synthetic-sku-{key}", "Synthetic licence", f"https://example.test/{key}",
            params=params, description=description,
            raw_fields={"synthetic": True, "provenance": [{"note": "invented test row"}]},
        )],
    )


def profile(**preferences):
    return {
        "schema_version": 1, "id": "synthetic-conflict-audit",
        "label": "Синтетический аудит противоречий профиля", "synthetic": True,
        **preferences,
    }


@pytest.fixture(params=[False, True], ids=["memory", "fts"])
def backend(request, tmp_path):
    def prepare(products):
        if not request.param:
            return None
        # Four-row synthetic index; real FTS5 reader/schema, no feed or build job.
        with sqlite3.connect(tmp_path / "search.sqlite3") as db:
            db.execute(
                "CREATE VIRTUAL TABLE products_fts USING fts5("
                "product_key UNINDEXED,name,vendor,aliases,category,description,"
                "tokenize='unicode61')"
            )
            db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
                (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), p.description)
                for p in products
            ])
        (tmp_path / "products.json").write_text(
            json.dumps([p.to_dict() for p in products], ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )
        return tmp_path

    return prepare


def assemble(query, products, index):
    response = search(query, products, index_dir=index)
    # This exercises both context consumers, not real recommendation generation.
    response["recommendations"] = deepcopy(response["results"])
    for card in response["recommendations"]:
        card.update(
            relation="complements", source="https://example.test/synthetic-relationship",
            date="2026-11-27", synthetic=True,
            evidence={"synthetic": True, "notes": [{"claim": "test fixture only"}]},
        )
    return response


def keys(response, section="results"):
    return [c["product_key"] for c in response[section]]


def assert_bound(card, variant):
    assert (card["selected_sku"], card["price"], card["url"]) == (
        variant.sku, variant.price, variant.url,
    )
    assert next(v for v in card["variants"] if v["sku"] == variant.sku) == variant.to_dict()


def contextual(response, products, preferences):
    before = deepcopy((response, products, preferences))
    assert apply_context(response, products, None) == response
    output = apply_context(response, products, preferences)
    assert (response, products, preferences) == before
    assert {k: v for k, v in output.items() if k not in {
        "context", "results", "recommendations",
    }} == {k: v for k, v in response.items() if k not in {"results", "recommendations"}}
    catalogue = {p.product_key: p for p in products}
    for section in ("results", "recommendations"):
        originals = {c["product_key"]: c for c in response[section]}
        assert len(output[section]) == len(originals)
        assert set(keys(output, section)) == set(originals)
        for card in output[section]:
            assert {k: v for k, v in card.items() if not k.startswith("context_")} == originals[
                card["product_key"]
            ]
            selected = next(v for v in catalogue[card["product_key"]].variants
                            if v.sku == card["selected_sku"])
            assert_bound(card, selected)
            assert card["context_evidence"]["params"] == selected.params
            assert "Синтетический" in card["context_explanation"]
    json.dumps(output, ensure_ascii=False, allow_nan=False)
    return output


@pytest.mark.parametrize("query", EXPLICIT_QUERIES)
def test_original_explicit_fields_leave_unmentioned_linux_unknown(backend, query):
    products = [product(key, platform=os, license_type=licence) for key, os, licence in (
        ("a", "Windows", "продление"), ("b", "Linux", "новая"),
        ("c", "Linux", "продление"), ("d", "Windows", "новая"),
    )]
    response = assemble(query, products, backend(products))
    output = contextual(response, products, profile(preferred_os=["Windows"], users=99, devices=7))
    assert output["understanding"]["constraints"] == {
        "os": ["Linux"], "users": 13,
        "license_type": "renewal" if "продление" in query else "new",
    }
    assert output["context"]["applied_preferences"] == {"devices": 7}
    assert output["context"]["ignored_preferences"] == {
        "os": {"value": ["Windows"], "reason": "explicit_query"},
        "users": {"value": 99, "reason": "explicit_query"},
    }
    for section in ("results", "recommendations"):
        assert keys(output, section) == keys(response, section)
        assert keys(output, section)[0] == (
            "synthetic:c" if "продление" in query else "synthetic:b"
        )
        for card in output[section]:
            assert card["context_status"] == {"devices": "match"}
            assert card["constraint_status"]["os"] == (
                "unknown" if card["product_key"] in {"synthetic:a", "synthetic:d"} else "match"
            )
            if card["constraint_status"]["os"] == "unknown":
                # A separate new/renewal conflict still needs the conflict section.
                # Unknown OS alone retains scope with an explicit warning.
                assert card["section"] == (
                    "Требует проверки ограничений"
                    if card["constraint_status"]["license_type"] == "conflict"
                    else "По намерению"
                )
                assert "Ограничения требуют проверки: os (unknown)" in card["explanation"]


@pytest.mark.parametrize("explicit_negative", [False, True], ids=["original-fields", "true-tie"])
def test_original_pseudo_tie_and_source_backed_equal_severity(backend, explicit_negative):
    products = [product(key, platform=os, devices=devices) for key, os, devices in (
        ("a", "Windows; Linux не поддерживается" if explicit_negative else "Windows", 7),
        ("b", "Linux", 8),
        ("c", "macOS; Linux not supported" if explicit_negative else "macOS", 7),
        ("d", "Linux", 8),
    )]
    response = assemble("антивирус", products, backend(products))
    preferences = profile(preferred_os=["Linux"], devices=7)
    output = contextual(response, products, preferences)
    expected = {
        "synthetic:a": {"os": "conflict" if explicit_negative else "unknown", "devices": "match"},
        "synthetic:b": {"os": "match", "devices": "conflict"},
        "synthetic:c": {"os": "conflict" if explicit_negative else "unknown", "devices": "match"},
        "synthetic:d": {"os": "match", "devices": "conflict"},
    }
    for section in ("results", "recommendations"):
        assert keys(response, section) == [f"synthetic:{key}" for key in "abcd"]
        # Search, not a manually fabricated card, established identical peer scores.
        assert len({json.dumps(c["score_components"], sort_keys=True)
                    for c in response[section]}) == 1
        assert len({(c["section"], c["relevant"], c["relation"] if "relation" in c else None)
                    for c in response[section]}) == 1
        assert keys(output, section) == [
            f"synthetic:{key}" for key in ("abcd" if explicit_negative else "acbd")
        ]
        for card in output[section]:
            assert card["context_status"] == expected[card["product_key"]]
            if explicit_negative:
                assert list(card["context_status"].values()).count("conflict") == 1
                assert "unknown" not in card["context_status"].values()
    assert apply_context(response, products, preferences) == output


# Includes all four original negative source strings, plus independent controls.
@pytest.mark.parametrize(("fields", "description", "expected"), [
    (("Windows",), "", "unknown"),
    (("macOS",), "", "unknown"),
    ((), "", "unknown"),
    (("x86-64",), "", "unknown"),
    (("Linux?",), "", "unknown"),
    (("Linux",), "", "match"),
    (("Windows; Linux не поддерживается",), "", "conflict"),
    (("Windows supported; Linux not supported",), "", "conflict"),
    ((), "Linux не поддерживается; Windows", "conflict"),
    (("Linux is not supported",), "", "conflict"),
    (("Linux", "Linux not supported"), "", "conflict"),
    (("Linux not supported", "Linux"), "", "conflict"),
    (("Linux",), "Linux не поддерживается", "conflict"),
])
def test_literal_source_statuses_in_explicit_search_and_context(
    backend, fields, description, expected,
):
    products = [product("source", description=description)]
    selected = products[0].variants[0]
    selected.price = 173.25
    selected.params.extend(parameter("Операционная система", text) for text in fields)
    before = deepcopy(products)
    index = backend(products)
    response = assemble("антивирус", products, index)
    preferences = profile(preferred_os=["Linux"])
    output = contextual(response, products, preferences)
    for section in ("results", "recommendations"):
        card = output[section][0]
        assert card["context_status"] == {"os": expected}
        assert card["context_evidence"]["description"] == description
        assert ("подтверждено данными выбранного SKU" in card["context_explanation"]) == (
            expected == "match"
        )
    explicit = search("антивирус на Linux", products, index_dir=index)
    assert explicit["understanding"]["constraints"] == {"os": ["Linux"]}
    assert explicit["results"][0]["constraint_status"] == {"os": expected}
    assert_bound(explicit["results"][0], selected)
    # Interleaving and editing one response cannot corrupt later requests or inputs.
    apply_context(response, products, profile(preferred_os=["Windows"]))
    edited = apply_context(response, products, preferences)
    edited["results"][0]["context_evidence"]["params"][0]["value"] = "edited"
    edited["recommendations"][0]["evidence"]["notes"][0]["claim"] = "edited"
    assert apply_context(response, products, preferences) == output
    assert products == before


def test_unrelated_query_and_invalid_price_or_url_binding(backend):
    products = [product(key, platform="Linux") for key in "abcd"]
    response = assemble("рецепт торта", products, backend(products))
    assert response["relevant_count"] == 0
    assert len(response["results"]) == 4
    output = contextual(response, products, profile(preferred_os=["Linux"]))
    assert keys(output) == keys(response)
    assert all(not c["relevant"] and c["section"].startswith("Популярное")
               for c in output["results"])
    for field, value in (("price", 999.5), ("url", "https://example.test/wrong-sku")):
        altered = deepcopy(response)
        altered["results"][0][field] = value
        before = deepcopy(altered)
        unbound = apply_context(altered, products, profile(preferred_os=["Linux"]))
        card = next(c for c in unbound["results"]
                    if c["product_key"] == altered["results"][0]["product_key"])
        assert card["context_status"] == {"os": "unknown"}
        assert card["context_evidence"] == {}
        assert altered == before


def test_http_selection_keeps_each_source_sku_price_and_url(backend):
    products = [product(key, platform="Windows") for key in "abcd"]
    unknown = products[0].variants[0]
    unknown.price = 173.25
    negative = deepcopy(unknown)
    negative.sku, negative.url, negative.price = "negative", "https://example.test/negative", 251.5
    negative.params[-1]["value"] = "Windows; Linux не поддерживается"
    positive = deepcopy(unknown)
    positive.sku, positive.url, positive.price = "positive", "https://example.test/positive", 811.75
    positive.params[-1]["value"] = "Linux"
    products[0].variants.extend([negative, positive])
    before = deepcopy(products)
    index = backend(products)
    app = create_app(index_dir=index) if index else create_app(products=products)
    with TestClient(app) as client:
        broad = client.get("/search", params={"q": "антивирус"})
        assert broad.status_code == 200
        broad = broad.json()
        assert_bound(next(c for c in broad["results"] if c["product_key"] == "synthetic:a"),
                     unknown)
        # The API has no profile parameter: apply public context to its actual response.
        output = apply_context(broad, products, profile(preferred_os=["Linux"]))
        assert next(c for c in output["results"] if c["product_key"] == "synthetic:a")[
            "context_status"
        ] == {"os": "unknown"}
        query = "антивирус на Linux"
        for variant, expected in (
            (unknown, "unknown"), (negative, "conflict"), (positive, "match"),
        ):
            selection = client.get("/variant-badges", params={
                "product_key": "synthetic:a", "sku": variant.sku, "q": query,
            })
            assert selection.status_code == 200
            assert selection.json()["constraint_status"] == {"os": expected}
        explicit = client.get("/search", params={"q": query})
        assert explicit.status_code == 200
        card = next(c for c in explicit.json()["results"] if c["product_key"] == "synthetic:a")
        assert card["constraint_status"] == {"os": "match"}
        assert_bound(card, positive)
        assert client.get("/variant-badges", params={
            "product_key": "synthetic:b", "sku": positive.sku, "q": query,
        }).status_code == 404
    assert products == before
