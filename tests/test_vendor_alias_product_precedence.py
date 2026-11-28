"""Short vendor aliases must preserve longer identities through real FTS /search."""

import shutil
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("vendor-product-index")
    build_index(ROOT / "tests/fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(scope="module")
def client(catalogue, tmp_path_factory):
    scratch = tmp_path_factory.mktemp("vendor-product")
    knowledge = scratch / "knowledge"
    shutil.copytree(ROOT / "knowledge", knowledge)
    path = knowledge / "intents.yaml"
    document = yaml.safe_load(path.read_text())
    # T1558 proposed rows, retained from 0f8853c. This temporary knowledge keeps
    # that task's production YAML and provenance ownership separate from ours.
    for row_id, source, vendor, slug, mechanism in [
        ("drweb-brand", "Dr.Web", "Доктор Веб", "drweb", "normalization"),
        ("drweb-merged", "drweb", "Доктор Веб", "drweb", "normalization"),
        ("drweb-cyrillic", "др веб", "Доктор Веб", "drweb", "transliteration"),
        ("drweb-russian-name", "доктор веб", "Доктор Веб", "drweb", "alias"),
        ("kaspersky-russian-name", "касперский", "Лаборатория Касперского",
         "kaspersky", "transliteration"),
        ("kaspersky-genitive", "касперского", "Лаборатория Касперского",
         "kaspersky", "alias"),
    ]:
        if row_id not in {row["id"] for row in document["entries"]}:
            document["entries"].append({
                "id": row_id, "type": "alias", "source": source, "target": f"vendor:{vendor}",
                "direction": "source_to_target",
                "source_url": f"https://store.softline.ru/{slug}/",
                "verified_on": "2026-11-27", "verified_by": "agent:A-1923",
                "evidence_status": "proposed", "mechanism": mechanism,
                "scope": "Vendor identity only; preserve product, edition, OS, duration, "
                         "counts and renewal constraints.",
                "note": "Committed feed fixture supports the brand/vendor identity; spelling "
                        "interpretation is proposed, not observed customer usage. "
                        "See knowledge/sources.md.",
            })
    path.write_text(yaml.safe_dump(document, allow_unicode=True))
    _, index = catalogue
    app = create_app(index_dir=index, knowledge_dir=knowledge, baseline_dir=scratch / "baseline")
    with TestClient(app) as client:
        assert app.state.index == (index / "products.json").resolve().parent
        assert (app.state.index / "search.sqlite3").is_file()
        yield client


def lookup(client, query):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    return response.json()


@pytest.fixture(scope="module")
def baseline_client(catalogue, tmp_path_factory):
    with TestClient(create_app(
        index_dir=catalogue[1], baseline_dir=tmp_path_factory.mktemp("vendor-baseline"),
    )) as client:
        yield client


@pytest.mark.parametrize("query,key", [
    ("Касперского Endpoint Security Cloud", "group:4052"),
    ("касперский endpoint security cloud", "group:4052"),
    ("касперского total security", "group:3971"),
])
def test_a1_short_vendor_does_not_replace_longer_product(client, query, key):
    result = lookup(client, query)
    assert result["understanding"]["intent"] == "product"
    assert result["results"][0]["product_key"] == key
    assert result["results"][0]["relevant"]


@pytest.mark.parametrize("suffix,expected", [
    (" на 2 года для 10 пользователей под Windows новая лицензия",
     {"duration_months": 24, "users": 10, "os": ["Windows"], "license_type": "new"}),
    (" версия 5.0 на 12 устройств продление",
     {"version": "5.0", "devices": 12, "license_type": "renewal"}),
])
def test_a1_constraints_and_selected_sku_evidence_survive_vendor_spelling(client, suffix, expected):
    result = lookup(client, "касперского endpoint security cloud" + suffix)
    canonical = lookup(client, "Kaspersky Endpoint Security Cloud" + suffix)
    assert result["understanding"]["constraints"] == canonical["understanding"]["constraints"]
    assert result["understanding"]["constraints"] == expected
    first = result["results"][0]
    assert first["product_key"] == "group:4052" and first["relevant"]
    assert first["selected_sku"] == canonical["results"][0]["selected_sku"]
    assert first["constraint_status"] == canonical["results"][0]["constraint_status"]
    evidence = client.get("/variant-badges", params={
        "q": result["query"], "product_key": first["product_key"], "sku": first["selected_sku"],
    })
    assert evidence.status_code == 200
    assert evidence.json()["constraint_status"] == first["constraint_status"]


@pytest.mark.parametrize("query,key", [
    ("касперский embedded systems security", "group:4033"),
    ("касперского password manager для бизнеса", "group:443377"),
    ("др веб mail security suite", "group:4115"),
    ("доктор веб server security suite", "group:4092"),
])
def test_a2_novel_longer_forms_resolve_catalogue_names(client, query, key):
    result = lookup(client, query)
    assert result["understanding"]["intent"] == "product"
    assert result["results"][0]["product_key"] == key
    assert result["results"][0]["relevant"]
    assert result["understanding"]["sources"]


@pytest.mark.parametrize("query,vendor", [
    ("касперский", "Лаборатория Касперского"),
    ("касперского", "Лаборатория Касперского"),
    ("drweb", "Доктор Веб"), ("др веб", "Доктор Веб"),
    ("касперский антивирус", "Лаборатория Касперского"),
])
def test_a2_bare_vendor_and_category_requests_still_work(client, catalogue, query, vendor):
    result = lookup(client, query)
    assert result["understanding"]["intent"] == "vendor"
    by_key = {p.product_key: p for p in catalogue[0]}
    assert by_key[result["results"][0]["product_key"]].vendor == vendor
    assert result["results"][0]["relevant"]


@pytest.mark.parametrize("query,key", [
    ("AnyDesk", "group:306539"), ("TeamViewer", "group:61968"),
    ("Kaspersky Small Office Security", "group:3761"),
    ("Dr.Web Mail Security Suite", "group:4115"),
])
def test_a2_exact_product_names_keep_priority(client, baseline_client, query, key):
    result = lookup(client, query)
    assert result == lookup(baseline_client, query)
    assert result["results"][0]["product_key"] == key
    assert result["results"][0]["relevant"]


@pytest.mark.parametrize("query", [
    "касперский endpoint security cloud unknownplan",
    "касперского manager", "др веб mail security suite unknownplan",
])
def test_a2_unknown_or_noninitial_labels_do_not_create_product_identities(client, query):
    result = lookup(client, query)
    assert not any(e["kind"] == "product" for e in result["understanding"]["entities"])


@pytest.mark.parametrize("query,vendor", [
    ("антивирус кроме drweb", "Доктор Веб"),
    ("антивирус без Dr.Web", "Доктор Веб"),
    ("антивирус без drweb", "Доктор Веб"),
    ("антивирус кроме доктор веб", "Доктор Веб"),
    ("антивирус без др веб", "Доктор Веб"),
    ("антивирус кроме касперского", "Лаборатория Касперского"),
    ("антивирус без касперского", "Лаборатория Касперского"),
    ("антивирус не касперский", "Лаборатория Касперского"),
    ("антивирус кроме касперский", "Лаборатория Касперского"),
    ("антивирус без касперский", "Лаборатория Касперского"),
])
def test_a3_retained_scoped_vendor_exclusions(client, catalogue, query, vendor):
    result = lookup(client, query)
    assert result["understanding"]["constraints"]["excluded_entities"]
    assert result["results"]
    by_key = {p.product_key: p for p in catalogue[0]}
    assert all(by_key[card["product_key"]].vendor != vendor for card in result["results"])


def test_a3_longer_product_disjunction_and_exclusion_keep_both_scopes(client):
    query = "касперский endpoint security cloud или AnyDesk для 10 пользователей"
    result = lookup(client, query)
    assert result["understanding"]["constraints"] == {"users": 10}
    assert {e["product_key"] for e in result["understanding"]["entities"]} == {
        "group:4052", "group:306539",
    }
    assert {c["product_key"] for c in result["results"][:2] if c["relevant"]} == {
        "group:4052", "group:306539",
    }
    excluded = lookup(client, query + " без касперского")
    assert excluded["understanding"]["constraints"]["users"] == 10
    assert {c["product_key"] for c in excluded["results"] if c["relevant"]} == {
        "group:306539",
    }
