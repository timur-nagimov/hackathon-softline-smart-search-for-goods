"""Fractional query terms through real entries; novel catalogues are synthetic."""

from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.models import Product, Variant
from search.normalize import correct_layout, normalize
from search.rank import search
from search.understand import understand


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("fractional-genuine")
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(scope="module", params=["memory", "http-memory", "http-sqlite"])
def entry(request, genuine, tmp_path_factory):
    products, index = genuine
    if request.param == "memory":
        yield lambda query: search(query, products)
        return
    options = {"products": products} if request.param == "http-memory" else {"index_dir": index}
    with TestClient(create_app(
        **options, baseline_dir=tmp_path_factory.mktemp("fractional-cache")
    )) as client:
        def query_api(query):
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            return response.json()
        yield query_api


@pytest.mark.parametrize(("query", "months", "version", "key"), [
    ("AnyDesk на 1,5 года", 18, None, "group:306539"),
    ("AnyDesk на 0.5 года", 6, None, "group:306539"),
    ("AnyDesk на1,5года", 18, None, "group:306539"),
    ("AnyDesk на0.5года", 6, None, "group:306539"),
    ("КриптоПро CSP 5.0 на 1,5 года", 18, "5.0", "group:22268"),
    ("на 1,5 года КриптоПро CSP 5.0", 18, "5.0", "group:22268"),
    ("AnyDesk на 18 месяцев", 18, None, "group:306539"),
    ("AnyDesk на 0.25 years", 3, None, "group:306539"),
    ("AnyDesk на 1,25 года", 15, None, "group:306539"),
])
def test_a1_a2_genuine_public_search(entry, query, months, version, key):
    response = entry(query)
    parsed = response["understanding"]
    assert parsed["normalized"] == normalize(query)
    assert parsed["constraints"] == {
        "duration_months": months, **({"version": version} if version else {}),
    }
    assert parsed["entities"][0]["product_key"] == key
    assert "unavailable_identity" not in parsed["constraints"]
    assert len({card["product_key"] for card in response["results"]}) >= 4
    card = response["results"][0]
    assert card["product_key"] == key
    assert card["relevant"]
    assert card["constraint_status"]["duration_months"] in {"conflict", "unknown"}
    if version:
        assert card["constraint_status"]["version"] == "match"
    else:
        assert "version" not in card["constraint_status"]


@pytest.mark.parametrize("value", [
    "0", "0.1", "1,01", "0.3333333333333333", "-1.5", "+1.5",
    "0.99999999999999999999999999999",
    "1.2.5", "1..5", "1,,5", "1/5", ".5", "1.", "1,", "1 . 5",
    "--1.5", "- 1.5", "−1.5", "1, 5", "/1.5",
    "1e2", "1.5e-1", "1.5e", "½", "1⁄5",
])
def test_a2_invalid_or_nonintegral_terms_are_unparsed(entry, value):
    response = entry(f"AnyDesk на {value} года")
    constraints = response["understanding"]["constraints"]
    assert "duration_months" not in constraints
    assert "version" not in constraints
    assert all("duration_months" not in c["constraint_status"] for c in response["results"])


@pytest.mark.parametrize("value", [
    "1.5e- 1", "1.5e--1", "1.5e - - 1", "1.5e+ +1", "1.5e 1",
    "1.5e+- 1", "1.5ee--1", "1,5E−\t1", "2.75e+ 2", "0.25e-- 2",
    "1.5e1.5", "1.5e1e- 2",
    "1.5e-1 5", "1.5e- 1 5", "2.75e+2 3.25", "0.25e -- 2 7",
])
@pytest.mark.parametrize("identity", ["anydesk", "csp-before", "csp-after"])
def test_b1_malformed_exponents_cannot_supply_version_or_suffix_term(entry, value, identity):
    term = f"на {value} года"
    if identity == "anydesk":
        query, key, expected = f"AnyDesk {term}", "group:306539", {}
    else:
        product = "КриптоПро CSP 5.0"
        query = f"{product} {term}" if identity == "csp-before" else f"{term} {product}"
        key, expected = "group:22268", {"version": "5.0"}
    response = entry(query)
    assert response["understanding"]["constraints"] == expected
    assert response["results"][0]["product_key"] == key
    assert all("duration_months" not in c["constraint_status"] for c in response["results"])
    if expected:
        assert response["results"][0]["constraint_status"]["version"] == "match"


def test_b1_exponent_lexical_boundaries_preserve_unrelated_native_version():
    for marker in ["e", " e ", "ee"]:
        for exponent in ["", "- 1", "--1", "-1 5", "1e - 2", "−1 5.25"]:
            term = f"for 2.75{marker}{exponent} years"
            product = "Prism Ledger v03.009.07"
            for query in [f"{term} {product}", f"{product} {term}"]:
                assert understand(query, []).constraints == {"version": "03.009.07"}


@pytest.mark.parametrize("version", ["5.0", "03.009.07"])
@pytest.mark.parametrize("term", ["на 0.25 года", "for 1,25 years", "на 2.75 года"])
@pytest.mark.parametrize("order", ["before", "after"])
def test_a2_novel_versions_and_term_orders(version, term, order):
    name = f"Prism Ledger v{version}"
    product = Product("synthetic:prism", name)
    query = f"{term} {name}" if order == "before" else f"{name} {term}"
    result = understand(query, [product])
    expected_months = 3 if "0.25" in term else 15 if "1,25" in term else 33
    assert result.constraints == {"version": version, "duration_months": expected_months}
    assert result.entities[0]["product_key"] == product.product_key


@pytest.mark.parametrize("term", ["на 1,5 года", "на 0.25 года", "на 1,25 года"])
def test_a2_corrected_identity_retains_native_constraints(genuine, term):
    products, _ = genuine
    query = correct_layout("AnyDesk", "en_to_ru") + f" {term} для 9 устройств продление"
    result = understand(query, products)
    assert result.entities[0]["product_key"] == "group:306539"
    assert "layout" in result.mechanisms
    assert result.constraints == {
        "duration_months": 18 if "1,5" in term else 3 if "0.25" in term else 15,
        "devices": 9, "license_type": "renewal",
    }


@pytest.mark.parametrize("order", ["before", "after"])
def test_a2_layout_with_native_version_and_fractional_term(order):
    product = Product("synthetic:journal", "Журнал Объект")
    identity = correct_layout(product.name, "ru_to_en")
    suffix = "CSP5.0 2024 для 9 пользователей на Linux продление"
    query = f"на 1,25 года {identity} {suffix}" if order == "before" else (
        f"{identity} {suffix} на 1,25 года"
    )
    result = understand(query, [product])
    assert result.entities[0]["product_key"] == product.product_key
    assert result.entities[0]["mechanism"] == "layout"
    assert result.constraints == {
        "version": "5.0", "year": 2024, "duration_months": 15,
        "users": 9, "os": ["Linux"], "license_type": "renewal",
    }


def test_a2_sourced_alias_evidence_survives_fractional_term(genuine):
    products, _ = genuine
    original = understand("анидеск", products)
    result = understand("анидеск на 1,25 года", products)
    assert result.entities == original.entities
    assert result.sources == original.sources
    assert result.sources
    assert result.constraints == {"duration_months": 15}


def test_a2_unavailable_identity_keeps_fractional_term(entry):
    response = entry("Microsoft 365 Business Premium на 1,25 года")
    assert response["understanding"]["constraints"] == {
        "duration_months": 15, "unavailable_identity": "microsoft 365 business premium",
    }
    assert response["understanding"]["entities"] == []
    assert response["relevant_count"] == 0
    assert all(not c["relevant"] for c in response["results"])


@pytest.mark.parametrize(("query", "expected"), [
    ("Prism Ledger 1.25", {"version": "1.25"}),
    ("Prism Ledger version 7", {"version": "7"}),
    ("Prism Ledger 2024 на 2 года", {"year": 2024, "duration_months": 24}),
    ("Prism Ledger на 36 месяцев", {"duration_months": 36}),
    ("Prism Ledger на 1 год", {"duration_months": 12}),
    ("Prism Ledger for 3 months", {"duration_months": 3}),
    ("Prism Ledger 1.25 на 0.1 года", {"version": "1.25"}),
    ("на 1.2.5 года Prism Ledger 7.4", {"version": "7.4"}),
    ("Prism Ledger 5.0 1.5 года", {"version": "5.0", "duration_months": 18}),
    ("1.5 года Prism Ledger 5.0", {"version": "5.0", "duration_months": 18}),
])
def test_a2_native_versions_and_integer_controls(query, expected):
    assert understand(query, []).constraints == expected


@pytest.mark.parametrize("term", [
    "1.25 years", "  1,25   года", "for  1.25 years", "на\t1,25\tгода",
    "НА １．２５ ГОДА", "1.2500000000000000000000000000 years",
])
def test_a2_spacing_case_unicode_and_exact_arithmetic(term):
    assert understand(f"Prism Ledger {term}", []).constraints == {"duration_months": 15}


def test_a2_long_unknown_numeric_text_does_not_stall(tmp_path):
    # An invalid long number without a unit must not trigger ambiguous span retries.
    import subprocess
    import sys

    script = tmp_path / "unknown_numeric.py"
    script.write_text(
        "from search.understand import understand\n"
        "for query in ['1.' * 150 + 'x', '1.5e - ' * 60 + 'x',\n"
        "              '1.5e' + ' -' * 150 + 'x', '1.5e' + '1' * 150 + 'x']:\n"
        "    result = understand(query, [])\n"
        "    assert 'duration_months' not in result.constraints\n"
    )
    subprocess.run([sys.executable, str(script)], check=True, timeout=10)


def test_a2_selected_sku_uses_existing_term_evidence(tmp_path):
    # Synthetic SKU evidence deliberately orders the cheaper wrong term first.
    product = Product("synthetic:prism", "Prism Ledger", variants=[
        Variant(f"synthetic:{months}", "Prism Ledger", f"https://example.test/{months}",
                price=months, params=[{"name": "Срок действия", "value": f"{months} мес.",
                                      "unit": None}])
        for months in [12, 3, 15, 18, 33]
    ])
    products = [product] + [Product(f"synthetic:other:{i}", f"Other Utility {i}") for i in range(3)]
    original = deepcopy(products)
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        for value, months in [("0.25", 3), ("1,25", 15), ("1.5", 18), ("2.75", 33)]:
            response = client.get("/search", params={"q": f"Prism Ledger на {value} года"})
            assert response.status_code == 200
            card = response.json()["results"][0]
            assert card["selected_sku"] == f"synthetic:{months}"
            assert card["constraint_status"] == {"duration_months": "match"}
    assert products == original
