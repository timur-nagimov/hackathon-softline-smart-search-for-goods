"""Brand identities from the retained feed; typo/layout queries are synthetic tests."""

import csv
import json
import shutil

import pytest
import yaml
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.fixture(scope="module")
def client(products, tmp_path_factory):
    with TestClient(create_app(
        products=products, baseline_dir=tmp_path_factory.mktemp("av-baseline"),
    )) as client:
        yield client


@pytest.mark.parametrize("query,vendor", [
    ("drweb", "Доктор Веб"), ("др веб", "Доктор Веб"),
    ("доктор веб", "Доктор Веб"), ("dr.web на 1 год", "Доктор Веб"),
    ("вкцуи", "Доктор Веб"), ("kasperski", "Лаборатория Касперского"),
    ("касперски", "Лаборатория Касперского"),
    ("касперский антивирус", "Лаборатория Касперского"),
    ("ДР.ВЕБ!", "Доктор Веб"), ("купить KASPERSKY", "Лаборатория Касперского"),
])
def test_a1_brand_is_first_relevant_card(client, products, query, vendor):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    data = response.json()
    first = data["results"][0]
    product = next(p for p in products if p.product_key == first["product_key"])
    assert product.vendor == vendor
    assert first["relevant"]
    assert len({c["product_key"] for c in data["results"]}) >= 4
    if query == "dr.web на 1 год":
        assert data["understanding"]["constraints"]["duration_months"] == 12
        assert first["constraint_status"]["duration_months"] == "match"
        assert first["selected_sku"] in {v.sku for v in product.variants}


@pytest.mark.parametrize("query,vendor", [
    ("антивирус кроме drweb", "Доктор Веб"),
    ("антивирус без др веб", "Доктор Веб"),
    ("антивирус кроме касперского", "Лаборатория Касперского"),
    ("антивирус без касперского", "Лаборатория Касперского"),
    ("антивирус не касперский", "Лаборатория Касперского"),
])
def test_a2_literal_brand_exclusions(client, products, query, vendor):
    data = client.get("/search", params={"q": query}).json()
    excluded = {p.product_key for p in products if p.vendor == vendor}
    assert data["results"][0]["product_key"] not in excluded
    assert all(c["product_key"] not in excluded for c in data["results"])
    assert any(e["kind"] == "vendor" and e["target"] == vendor
               for e in data["understanding"]["constraints"]["excluded_entities"])


def test_a2_frozen_other_queries_unchanged(products, tmp_path):
    """Compare public responses with pre-change knowledge; never alter frozen labels."""
    def stable(client, query):
        data = client.get("/search", params={"q": query}).json()
        return [(c["product_key"], c["selected_sku"], c["relevant"],
                 c["score"], c["constraint_status"]) for c in data["results"]]

    before = tmp_path / "knowledge"
    shutil.copytree(project_path("knowledge"), before)
    aliases = before / "aliases.yaml"
    doc = yaml.safe_load(aliases.read_text())
    doc["entries"] = [r for r in doc["entries"] if not r["id"].startswith("av-")]
    aliases.write_text(yaml.safe_dump(doc, allow_unicode=True))
    with TestClient(create_app(products=products, knowledge_dir=before)) as old:
        with TestClient(create_app(products=products)) as new:
            with project_path("data/eval/queries.csv").open() as stream:
                for row in csv.DictReader(stream):
                    # These vendors are intentionally improved by this task.
                    if row["family"] in {
                        "vendor:доктор веб", "vendor:лаборатория касперского",
                    }:
                        continue
                    assert stable(new, row["query"]) == stable(old, row["query"]), (
                        json.dumps(row, ensure_ascii=False)
                    )
