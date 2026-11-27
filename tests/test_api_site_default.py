"""HTTP site mode reads the committed captures by default, with no env or writes."""

import hashlib
import json
import shutil

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.baseline import WebsiteBaseline, default_site_response
from search.build import build_index, load_products


@pytest.fixture(scope="module")
def products(tmp_path_factory):
    index = tmp_path_factory.mktemp("index")
    build_index(project_path("tests/fixtures/feed_sample.xml"), index)
    return load_products(index)


@pytest.fixture(autouse=True)
def default_env(monkeypatch):
    monkeypatch.delenv("SEARCH_BASELINE_DIR", raising=False)


def committed(query):
    rows = json.loads(project_path("docs/evidence/site_results.json").read_text())
    return next(row for row in rows if row["query"] == query)


def site(products, query, **kwargs):
    with TestClient(create_app(products=products, **kwargs)) as client:
        response = client.get("/search", params={"q": query, "mode": "site"})
    assert response.status_code == 200
    return response.json()


def test_default_site_mode_returns_committed_capture(products):
    record = committed("astra linux")
    data = site(products, "astra linux")
    assert data["baseline"]["status"] == "available"
    assert data["baseline"]["date"] == record["fetched_at"]
    assert data["baseline"]["source"] == record["source_url"]
    assert data["baseline"]["captured_query"] == "astra linux"
    assert [row["name"] for row in data["results"]] == [row["name"] for row in record["results"]]


def test_query_without_capture_reports_no_snapshot(products):
    data = site(products, "нет такого снимка T-1595")
    assert data["baseline"]["status"] == "unavailable_missing"
    assert "Нет сохранённого снимка" in data["baseline"]["reason"]
    assert data["results"] == []


@pytest.mark.parametrize("query", ["Astra Linux", " astra  linux ", "ASTRA\tLINUX"])
def test_lookup_folds_case_and_whitespace(products, query):
    data = site(products, query)
    assert data["baseline"]["status"] == "available"
    assert data["baseline"]["captured_query"] == "astra linux"
    assert data["baseline"]["source"] == committed("astra linux")["source_url"]


def test_probe_query_is_found_case_folded(products):
    data = site(products, "Сервер")
    assert data["baseline"]["status"] == "available"
    assert data["baseline"]["captured_query"] == "сервер"
    assert len(data["results"]) == 10


def test_explicit_baseline_dir_takes_precedence(products, tmp_path):
    data = site(products, "astra linux", baseline_dir=tmp_path)
    assert data["baseline"]["status"] == "unavailable_missing"
    assert data["results"] == []


def test_explicit_env_baseline_takes_precedence(products, tmp_path, monkeypatch):
    monkeypatch.setenv("SEARCH_BASELINE_DIR", str(tmp_path))
    assert site(products, "astra linux")["baseline"]["status"] == "unavailable_missing"


def test_site_mode_with_context_is_still_rejected(products):
    with TestClient(create_app(products=products)) as client:
        response = client.get(
            "/search", params={"q": "astra linux", "mode": "site", "context": "x"}
        )
    assert response.status_code == 400


def test_tampered_capture_is_refused(products, tmp_path, monkeypatch):
    import search.baseline as module

    for relative in ("docs/evidence", "tests/fixtures/genuine_site"):
        shutil.copytree(project_path(relative), tmp_path / relative,
                        ignore=shutil.ignore_patterns("*.blob", "__pycache__"))
    monkeypatch.setattr(module, "project_path", lambda path: tmp_path / path)
    with TestClient(create_app(products=products)) as client:
        ok = client.get("/search", params={"q": "astra linux", "mode": "site"}).json()
        assert ok["baseline"]["status"] == "available"
        for path in (tmp_path / "tests/fixtures/genuine_site").rglob("*.html"):
            path.write_bytes(path.read_bytes() + b"tampered")
        data = client.get("/search", params={"q": "astra linux", "mode": "site"}).json()
    assert data["baseline"]["status"] == "unavailable_provenance"
    assert data["results"] == []
    assert data["baseline"]["source"] is None


def test_evidence_json_and_name_map_are_built_once(products, monkeypatch):
    import search.baseline as module

    default_site_response("astra linux", products)
    loads, folds = [], []
    real_loads = module.json.loads
    monkeypatch.setattr(
        module.json, "loads", lambda *a, **k: loads.append(1) or real_loads(*a, **k)
    )
    real_name = module._name
    monkeypatch.setattr(module, "_name", lambda v: folds.append(v) or real_name(v))
    for _ in range(3):
        assert default_site_response("Astra Linux", products)["baseline"]["status"] == "available"
    assert loads == []
    assert len(folds) < 3 * len(products)


def test_eval_baseline_and_http_read_the_same_validated_inputs(products, tmp_path):
    query = "astra linux"
    record = committed(query)
    root = tmp_path / "cache"
    root.mkdir()
    snippet = project_path(next(
        row["snippet_path"]
        for row in json.loads(
            project_path("docs/evidence/site_results_manifest.json").read_text()
        )["original_responses"] if row["query"] == query))
    shutil.copy(snippet, root / "raw.html")
    imported = {
        "query": query, "fetched_at": record["fetched_at"], "source_url": record["source_url"],
        "status": "ok", "provenance": "manual_import", "saved_by": "test",
        "raw_path": "raw.html", "sha256": hashlib.sha256(snippet.read_bytes()).hexdigest(),
        "results": [{"name": row["name"], "url": row["url"]} for row in record["results"]],
    }
    (root / "record.json").write_text(json.dumps(imported))
    ranking, evidence = WebsiteBaseline([root], products).observation(query)
    http = site(products, query)
    assert evidence["status"] == "ok"
    assert evidence["fetched_at"] == http["baseline"]["date"]
    assert evidence["source_url"] == http["baseline"]["source"]
    assert [card["name"] for card in ranking["results"]] == [
        row["name"] for row in http["results"]]
    for card, row in zip(ranking["results"], http["results"], strict=True):
        if row["product_key"] is not None:
            assert card["product_key"] == row["product_key"]
