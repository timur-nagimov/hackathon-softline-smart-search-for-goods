"""Public search spelling regressions on the genuine committed catalogue fixture."""

import csv
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import yaml
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed

ALIAS_IDS = {
    "drweb-brand", "drweb-merged", "drweb-cyrillic", "drweb-russian-name",
    "kaspersky-russian-name", "kaspersky-genitive",
}
# Actual origin/main after T-1742 merged. Keep its literal bytes as the baseline
# even after this task merges and origin/main itself contains the new rows.
BASELINE_REVISION = "929e544e891d5d6d260e8b2a869405e3c0b38450"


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
    ("вкцуи", "Доктор Веб"),
    ("dr.web антивирус", "Доктор Веб"),
    ("касперский антивирус", "Лаборатория Касперского"),
    # Additional case/separator control. Compound alias-brand ranking and short
    # transpositions remain outside this sourced vocabulary integration.
    ("ДР—ВЕБ!", "Доктор Веб"),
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
    ("антивирус без Dr.Web", "Доктор Веб"),
    ("антивирус без drweb", "Доктор Веб"),
    ("антивирус кроме доктор веб", "Доктор Веб"),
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


@pytest.mark.parametrize("query,expected", [
    ("kaspersky small ofice security", "Kaspersky Small Office Security"),
    ("Kaspersky Endpoint Security", "Kaspersky Endpoint Security Cloud"),
])
def test_a2_longer_product_names_keep_priority(client, query, expected):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    first = response.json()["results"][0]
    assert first["relevant"] and first["name"] == expected


@pytest.mark.parametrize("query,key,name", [
    ("касперский endpoint security cloud", "group:4052", "Kaspersky Endpoint Security Cloud"),
    ("Касперского Endpoint Security Cloud", "group:4052", "Kaspersky Endpoint Security Cloud"),
    ("касперского total security", "group:3971", "Kaspersky Total Security для бизнеса"),
])
def test_review_mixed_script_product_names_keep_priority(
    client, products, tmp_path, query, key, name,
):
    knowledge = _baseline_knowledge(tmp_path)
    with TestClient(create_app(
        products=products, knowledge_dir=knowledge, baseline_dir=tmp_path / "baseline",
    )) as previous:
        baseline = previous.get("/search", params={"q": query})
    assert baseline.status_code == 200
    before = baseline.json()["results"][0]
    assert before["relevant"] and before["product_key"] == key
    assert before["name"] == name
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    first = response.json()["results"][0]
    assert first["relevant"]
    assert first["product_key"] == key
    assert first["name"] == name


def _other_frozen_queries():
    for name in ("queries.csv", "challenge.csv"):
        with project_path(f"data/eval/{name}").open() as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            if not any(token in row["family"].casefold() for token in (
                "каспер", "kaspersky", "доктор веб", "drweb", "dr.web",
            )):
                yield row


def _baseline_knowledge(tmp_path):
    """Use the literal reviewed main data, retaining identical other inputs."""
    knowledge = tmp_path / "previous-knowledge"
    shutil.copytree(project_path("knowledge"), knowledge)
    baseline = subprocess.check_output(
        ["git", "show", f"{BASELINE_REVISION}:knowledge/intents.yaml"],
        cwd=project_path("."),
    )
    current_rows = yaml.safe_load(project_path("knowledge/intents.yaml").read_bytes())["entries"]
    baseline_rows = yaml.safe_load(baseline)["entries"]
    assert ALIAS_IDS <= {row["id"] for row in current_rows}
    assert [row for row in current_rows if row["id"] not in ALIAS_IDS] == baseline_rows
    (knowledge / "intents.yaml").write_bytes(baseline)
    return knowledge


def _compare_queries(client, products, tmp_path, rows):
    """Compare complete public responses against literal main alias data."""
    knowledge = _baseline_knowledge(tmp_path)
    checked = 0
    with TestClient(create_app(
        products=products, knowledge_dir=knowledge, baseline_dir=tmp_path / "baseline",
    )) as previous:
        for row in rows:
            query = row["query"]
            before = previous.get("/search", params={"q": query})
            after = client.get("/search", params={"q": query})
            assert before.status_code == after.status_code == 200
            assert before.json() == after.json(), row["query_id"]
            checked += 1
    return checked


def test_a2_other_frozen_queries_keep_complete_search_results(client, products, tmp_path):
    # Keep routine checks cheap; the full corpus comparison is the one-off below.
    representatives = {"сервер", "астра линукс", "мдаемон", "офис", "крипто про"}
    rows = [r for r in _other_frozen_queries() if r["query"] in representatives]
    assert {r["query"] for r in rows} == representatives
    assert _compare_queries(client, products, tmp_path, rows) == 5


if __name__ == "__main__":
    # One-off full regression evidence, deliberately outside pytest collection:
    # uv run --offline --no-sync python tests/test_antivirus_brand_spellings.py
    catalogue = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    with TemporaryDirectory(prefix="antivirus-comparison-", dir=project_path("data")) as scratch:
        scratch = Path(scratch)
        with TestClient(create_app(
            products=catalogue, baseline_dir=scratch / "current-baseline",
        )) as current:
            count = _compare_queries(current, catalogue, scratch, _other_frozen_queries())
    assert count >= 600
    print(f"PASS: identical complete /search responses for {count} other-family frozen queries")
