"""Two product choices through the real offline HTTP, memory and FTS pipeline."""

import csv
import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.models import Product
from search.rank import search
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("disjunction-index")
    build_index(ROOT / "tests/fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(params=["memory", "fts", "http"])
def entry(request, catalogue, tmp_path):
    products, index = catalogue
    if request.param == "http":
        with TestClient(create_app(products=products, index_dir=index,
                                   baseline_dir=tmp_path)) as client:
            def lookup(query):
                response = client.get("/search", params={"q": query})
                assert response.status_code == 200
                return response.json()
            yield lookup
    else:
        yield lambda query: search(query, products, index if request.param == "fts" else None)


@pytest.mark.parametrize("separator", ["или", "or", "/"])
@pytest.mark.parametrize("parts,keys", [
    (("МойОфис", "Р7-Офис"), ({"group:344604", "group:414853"},
                               {"group:222227", "group:222293", "group:330399"})),
    (("astra linux", "ред ос"), ({"group:121231"}, {"group:165644"})),
    (("AnyDesk", "КриптоПро CSP 5.0"), ({"group:306539"}, {"group:22268"})),
])
def test_a1_both_choices_are_bounded_exact_matches(entry, separator, parts, keys):
    response = entry(f"{parts[0]} {separator} {parts[1]}")
    assert "unavailable_identity" not in response["understanding"]["constraints"]
    top = response["results"][:4]
    for choice in keys:
        matching = [card for card in top if card["product_key"] in choice]
        assert 1 <= len(matching) <= 2
        assert all(card["section"] == "Точное совпадение" and card["relevant"]
                   for card in matching)
    assert response["relevant_count"] <= 4
    assert all("не найден" not in card["explanation"] for card in top)


@pytest.mark.parametrize("query", ["Kaspersky или qzxv", "qzxv / Kaspersky"])
def test_a2_unknown_choice_is_explained_without_hiding_known_choice(entry, query):
    response = entry(query)
    relevant = [card for card in response["results"] if card["relevant"]]
    assert 1 <= len(relevant) <= 2
    assert all(card["name"].startswith("Kaspersky") for card in relevant)
    assert all("qzxv" in card["explanation"] and "не распознана" in card["explanation"]
               for card in relevant)
    assert "unavailable_identity" not in response["understanding"]["constraints"]


def test_a2_fixture_literal_slashes_keep_one_identity(catalogue):
    products, index = catalogue
    names = [p for p in products if "/" in p.name]
    assert names
    for product in names:
        response = search(product.name, products, index)
        assert response["results"][0]["product_key"] == product.product_key
        assert {e["product_key"] for e in response["understanding"]["entities"]
                if e["kind"] == "product"} == {product.product_key}


@pytest.mark.parametrize("separator", ["или", "or", "/"])
def test_a2_synthetic_literal_separator_beats_two_resolvable_halves(separator):
    # Synthetic collision: all three literal names really exist in this catalogue.
    name = f"Nebula {separator} Cobalt"
    products = [Product("synthetic:whole", name), Product("synthetic:left", "Nebula"),
                Product("synthetic:right", "Cobalt"), Product("synthetic:padding", "Utility")]
    response = search(name, products)
    assert response["results"][0]["product_key"] == "synthetic:whole"
    assert response["relevant_count"] == 1


def test_a2_synthetic_literal_year_and_purchase_clause_are_preserved():
    products = [Product("synthetic:whole", "Nebula 2024 / Cobalt"),
                Product("synthetic:left", "Nebula 2024"), Product("synthetic:right", "Cobalt")]
    result = understand("Nebula 2024 / Cobalt на 5 пользователей", products)
    assert [entity["product_key"] for entity in result.entities] == ["synthetic:whole"]
    assert result.constraints == {"year": 2024, "users": 5}


def test_a1_identical_choices_are_deduplicated(catalogue):
    products, index = catalogue
    response = search("AnyDesk/AnyDesk", products, index)
    assert response["relevant_count"] == 1
    assert response["results"][0]["product_key"] == "group:306539"
    assert len({card["product_key"] for card in response["results"]}) >= 4


def test_a2_shared_category_keeps_members_and_brand_priorities(entry):
    response = entry("dr.web или kaspersky антивирус")
    parsed = response["understanding"]
    assert parsed["intent"] == "software_category"
    category = next(e for e in parsed["entities"] if e["kind"] == "category" and "brand" not in e)
    assert len(category["product_keys"]) > 4
    assert response["relevant_count"] == len(category["product_keys"])
    assert all(card["name"].startswith(("Dr.Web", "Kaspersky"))
               for card in response["results"][:4])


@pytest.mark.parametrize("query", ["AnyDesk на /1.5 года", "AnyDesk / 2 года"])
def test_a2_bare_term_is_not_an_unknown_product_choice(entry, query):
    response = entry(query)
    assert "duration_months" not in response["understanding"]["constraints"]
    assert all("не распознана" not in card["explanation"] for card in response["results"])


@pytest.mark.parametrize("query", ["AnyDesk OR Unknown Plan", "AnyDesk or Unreleased Edition"])
def test_a2_unknown_plan_suffix_keeps_whole_identity_guard(entry, query):
    parsed = entry(query)["understanding"]
    assert parsed["entities"] == []
    assert "unavailable_identity" in parsed["constraints"]


def test_a2_frozen_interpretations_are_unchanged(catalogue, monkeypatch):
    products, _ = catalogue
    module = importlib.import_module("search.understand")
    with (ROOT / "data/eval/queries.csv").open() as stream:
        queries = [row["query"] for row in csv.DictReader(stream) if row["split"] == "test"]
    assert queries
    actual = [understand(query, products).to_dict() for query in queries]
    monkeypatch.setattr(module, "_disjunction", lambda *args: None)
    assert actual == [understand(query, products).to_dict() for query in queries]


@pytest.fixture(scope="module")
def http_client(catalogue, tmp_path_factory):
    products, index = catalogue
    with TestClient(create_app(products=products, index_dir=index,
                               baseline_dir=tmp_path_factory.mktemp("slash-baseline"))) as client:
        yield client


@pytest.mark.parametrize("query", [
    "LENOVO Thinkbook 16/512",
    "Lenovo Thinkbook 16 16/512",
    "Lenovo 8/256",
    "Acer Aspire 8/512",
    "ASUS 32/1024",
    "LENOVO Thinkbook или Kaspersky",
    "цена Infortrend JBOD 2U/25bay (GS) dual redundant controller expansion enclosure "
    "8x 12Gb SAS ports, 2x(PSU+FAN",
    "HPE Storage MSL 1/8 Gen3 0-drive Tape",
    "TP-LINK 3G/LTE",
    "Lahey/GNU Fortran (LGF Shasta)",
    "MaxPatrol EPP или SIEM пока не решил",
    "AnyDesk на 2 года или TeamViewer",
])
def test_a2_specs_literal_fragments_and_ambiguous_phrases_keep_http_baseline(
    http_client, monkeypatch, query,
):
    response = http_client.get("/search", params={"q": query})
    assert response.status_code == 200
    module = importlib.import_module("search.understand")
    monkeypatch.setattr(module, "_disjunction", lambda *args: None)
    baseline = http_client.get("/search", params={"q": query})
    assert baseline.status_code == 200
    assert response.json() == baseline.json()
    assert all("не распознана" not in card["explanation"] for card in response.json()["results"])
    if query == "LENOVO Thinkbook 16/512":
        assert "thinkbook" in response.json()["results"][0]["name"].casefold()


@pytest.mark.parametrize("query", [
    "цена Lahey/GNU Fortran (LGF Shasta)",
    "alhey/gnu fortran (lgf shasta)",
])
def test_a2_synthetic_full_name_with_prefix_or_typo_keeps_http_identity(
    catalogue, tmp_path, monkeypatch, query,
):
    products, _ = catalogue
    # Explicit synthetic supplement: this name is absent from the fixture.
    whole = Product("synthetic:lahey-gnu", "Lahey/GNU Fortran (LGF Shasta)")
    with TestClient(create_app(products=[*products, whole], baseline_dir=tmp_path)) as client:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        module = importlib.import_module("search.understand")
        monkeypatch.setattr(module, "_disjunction", lambda *args: None)
        baseline = client.get("/search", params={"q": query})
        assert baseline.status_code == 200
        assert response.json() == baseline.json()
        assert response.json()["results"][0]["product_key"] == whole.product_key
        assert response.json()["relevant_count"] == 1
