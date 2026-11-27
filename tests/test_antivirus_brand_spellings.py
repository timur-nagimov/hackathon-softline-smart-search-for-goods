"""Public search spelling regressions on the genuine committed catalogue fixture."""

import csv
import shutil

import pytest
import yaml
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed

ALIAS_IDS = {
    "drweb-brand", "drweb-merged", "drweb-cyrillic", "drweb-russian-name",
    "kaspersky-brand", "kaspersky-russian-name", "kaspersky-genitive",
}


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.fixture(scope="module")
def client(products, tmp_path_factory):
    with TestClient(create_app(
        products=products, baseline_dir=tmp_path_factory.mktemp("antivirus-baseline"),
    )) as client:
        yield client


@pytest.mark.parametrize("query,vendor", [
    ("drweb", "Доктор Веб"), ("др веб", "Доктор Веб"),
    ("доктор веб", "Доктор Веб"), ("dr.web на 1 год", "Доктор Веб"),
    ("вкцуи", "Доктор Веб"), ("kasperski", "Лаборатория Касперского"),
    ("касперски", "Лаборатория Касперского"),
    ("касперский антивирус", "Лаборатория Касперского"),
    # Additional case/separator and layout controls. The short-name adjacent
    # transposition regression (drwbe) is retained in T-1705's acceptance contract.
    ("ДР—ВЕБ!", "Доктор Веб"),
    ("лфызукылн", "Лаборатория Касперского"),
])
def test_a1_brand_is_first_relevant_card(client, products, query, vendor):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    body = response.json()
    first = body["results"][0]
    by_key = {p.product_key: p for p in products}
    assert by_key[first["product_key"]].vendor == vendor
    assert first["relevant"]
    if query == "dr.web на 1 год":
        assert body["understanding"]["constraints"]["duration_months"] == 12
        assert first["constraint_status"]["duration_months"] == "match"
        selected = next(v for v in first["variants"] if v["sku"] == first["selected_sku"])
        assert "1 год" in selected["name"]


@pytest.mark.parametrize("query,vendor", [
    ("антивирус кроме drweb", "Доктор Веб"),
    ("антивирус без др веб", "Доктор Веб"),
    ("антивирус кроме касперского", "Лаборатория Касперского"),
    ("антивирус без касперского", "Лаборатория Касперского"),
    ("антивирус не касперский", "Лаборатория Касперского"),
])
def test_a2_excluded_brand_is_absent(client, products, query, vendor):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    by_key = {p.product_key: p for p in products}
    body = response.json()
    assert body["results"]
    assert body["understanding"]["constraints"]["excluded_entities"]
    assert all(by_key[c["product_key"]].vendor != vendor for c in body["results"])


def test_a2_other_frozen_queries_keep_complete_search_results(client, products, tmp_path):
    """Compare the same current pipeline with and without exactly this task's rows.

    Preserve all frozen rows and labels. Brand-family queries are the intended
    changes; every other frozen query must retain its complete public response.
    """
    knowledge = tmp_path / "previous-knowledge"
    shutil.copytree(project_path("knowledge"), knowledge)
    aliases_path = knowledge / "aliases.yaml"
    document = yaml.safe_load(aliases_path.read_text())
    assert ALIAS_IDS <= {row["id"] for row in document["entries"]}
    document["entries"] = [r for r in document["entries"] if r["id"] not in ALIAS_IDS]
    aliases_path.write_text(yaml.safe_dump(document, allow_unicode=True))
    checked = 0
    with TestClient(create_app(
        products=products, knowledge_dir=knowledge, baseline_dir=tmp_path / "baseline",
    )) as previous:
        for name in ("queries.csv", "challenge.csv"):
            with project_path(f"data/eval/{name}").open() as stream:
                rows = list(csv.DictReader(stream))
            for row in rows:
                if any(token in row["family"].casefold() for token in (
                    "каспер", "kaspersky", "доктор веб", "drweb", "dr.web",
                )):
                    continue
                query = row["query"]
                before = previous.get("/search", params={"q": query})
                after = client.get("/search", params={"q": query})
                assert before.status_code == after.status_code == 200
                assert before.json() == after.json(), row["query_id"]
                checked += 1
    assert checked >= 600
