"""Default committed site adapter: no network, restoration or evidence writes."""

import json
import shutil

import pytest

from search import project_path
from search.baseline import default_site_response
from search.models import Product


@pytest.fixture(autouse=True)
def offline_default(monkeypatch):
    monkeypatch.delenv("SEARCH_BASELINE_DIR", raising=False)

    def forbidden(*args, **kwargs):
        raise AssertionError("Default baseline must work offline")

    monkeypatch.setattr("urllib.request.urlopen", forbidden)


def test_a1_default_project_root_fixture_index(tmp_path, monkeypatch):
    from search.build import build_index, load_products

    index = tmp_path / "index"
    build_index(project_path("tests/fixtures/feed_sample.xml"), index)
    products = load_products(index)
    monkeypatch.chdir(tmp_path)
    data = default_site_response("astra linux", products)
    source = next(row for row in json.loads(project_path(
        "docs/evidence/site_results.json").read_text()) if row["query"] == "astra linux")
    assert data["baseline"]["status"] == "available"
    assert data["baseline"]["date"] == source["fetched_at"]
    assert data["baseline"]["source"] == source["source_url"]
    assert [row["name"] for row in data["results"][:2]] == [
        "Программа КриптоПро CSP 5.0", "Astra Linux Special Edition"]
    assert len(data["results"]) == 10
    assert data["results"][1]["product_key"] == "group:121231"


def test_a2_all_committed_rankings_are_read_only_and_available():
    records = json.loads(project_path("docs/evidence/site_results.json").read_text())
    paths = [*project_path("docs/evidence").glob("*.json"),
             *project_path("tests/fixtures/genuine_site").rglob("*")]
    before = {path: path.read_bytes() for path in paths if path.is_file()}
    for record in records:
        data = default_site_response(record["query"], [])
        assert data["baseline"]["status"] == "available", record["query"]
        assert data["baseline"]["date"] == record["fetched_at"]
        assert data["baseline"]["source"] == record["source_url"]
        assert [row["name"] for row in data["results"]] == [
            row["name"] for row in record["results"]]
        assert all(row["product_key"] is None and row["url"] is None
                   for row in data["results"])
    missing = default_site_response("unrecorded own-input 1750", [])
    assert missing["baseline"]["status"] == "unavailable_missing"
    assert "Нет сохранённого снимка" in missing["baseline"]["reason"]
    assert missing["results"] == []
    assert len(records) >= 100
    assert before == {path: path.read_bytes() for path in before}


@pytest.fixture
def copied_evidence(tmp_path, monkeypatch):
    import search.baseline as module

    for relative in ("docs/evidence", "tests/fixtures/genuine_site"):
        shutil.copytree(project_path(relative), tmp_path / relative,
                        ignore=shutil.ignore_patterns("*.blob", "__pycache__"))
    monkeypatch.setattr(module, "project_path", lambda path: tmp_path / path)
    return tmp_path


@pytest.mark.parametrize("query", ["astra linux", "антивирь", "сервер"])
def test_a2_tampered_snippet_is_refused(copied_evidence, query):
    assert default_site_response(query, [])["baseline"]["status"] == "available"
    for path in (copied_evidence / "tests/fixtures/genuine_site").rglob("*.html"):
        path.write_bytes(path.read_bytes() + b"tampered")
    data = default_site_response(query, [])
    assert data["baseline"]["status"] == "unavailable_provenance"
    assert data["results"] == []
    assert data["baseline"]["source"] is None


@pytest.mark.parametrize("change", ["authorization", "rows", "source_url"])
def test_source_metadata_and_observed_rows_must_agree(copied_evidence, change):
    path = copied_evidence / "docs/evidence/site_results.json"
    records = json.loads(path.read_text())
    query = records[0]["query"]
    if change == "authorization":
        records[0]["authorization"]["scope"] = "https://invalid.example/"
    elif change == "rows":
        records[0]["results"].reverse()
    else:
        records[0]["source_url"] = "https://invalid.example/search/"
    path.write_text(json.dumps(records))
    data = default_site_response(query, [])
    assert data["baseline"]["status"] == "unavailable_provenance"
    assert data["results"] == []


def test_name_mapping_uses_current_catalogue_and_refuses_ambiguity():
    products = [Product("current:one", "  ASTRA  LINUX SPECIAL EDITION "),
                Product("duplicate:one", "Программа КриптоПро CSP 5.0"),
                Product("duplicate:two", "Программа КриптоПро CSP 5.0")]
    data = default_site_response("astra linux", products)
    assert data["baseline"]["status"] == "available"
    assert data["results"][0]["product_key"] is None
    assert data["results"][0]["url"] is None
    assert data["results"][1]["product_key"] == "current:one"
    assert data["results"][1]["url"].startswith("https://store.softline.ru/")
    assert default_site_response("astra linux", [Product("near", "Astra Linux")])[
        "results"][1]["product_key"] is None


def test_initial_probe_uses_its_attributed_source_and_preserves_observed_rows():
    data = default_site_response("сервер", [])
    assert data["baseline"]["status"] == "available"
    assert data["baseline"]["date"] == "2026-11-26T20:55:21.152804+00:00"
    assert data["baseline"]["source"] == (
        "https://store.softline.ru/search/?query=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80")
    assert len(data["results"]) == 10
    assert data["results"][0]["name"] == "Альт СП 10"
