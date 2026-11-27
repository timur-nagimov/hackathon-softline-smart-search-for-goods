"""Committed observations retain acquisition status and evidence-owned policy."""

import json
import shutil

import pytest

from search import baseline as module
from search import project_path
from search.build import build_index, load_products


def read(relative):
    return json.loads(project_path(relative).read_text())


@pytest.fixture(scope="module")
def products(tmp_path_factory):
    index = tmp_path_factory.mktemp("provenance-index")
    build_index(project_path("tests/fixtures/feed_sample.xml"), index)
    return load_products(index)


@pytest.fixture
def evidence(tmp_path, monkeypatch):
    for relative in ("docs/evidence", "tests/fixtures/genuine_site"):
        shutil.copytree(project_path(relative), tmp_path / relative,
                        ignore=shutil.ignore_patterns("*.blob", "__pycache__"))
    monkeypatch.setattr(module, "project_path", lambda relative: tmp_path / relative)
    return tmp_path


def edit(root, relative, change):
    path = root / relative
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False))


def test_a1_original_status_and_repair_preserve_screenshot_ranking(products):
    manifest = read("docs/evidence/site_results_manifest.json")
    probe = read("tests/fixtures/genuine_site/sources.json")[0]
    response = module.default_site_response("сервер", products)
    baseline = response["baseline"]
    assert baseline["status"] == "available"
    assert baseline["original_status"] == probe["status"] == "unavailable_captcha"
    assert baseline["repair"] == manifest["selector_validation"]
    assert baseline["repair"]["repair_task"] == "T-1347"
    # The committed evidence does not identify a repair author or timestamp.
    assert baseline["repaired_by"] is None
    assert baseline["repaired_at"] is None
    assert [r["name"] for r in response["results"]] == (
        manifest["server_screenshot"]["dom_result_names"][:10])
    records = read("docs/evidence/site_results.json")
    astra = next(r for r in records if r["query"] == "astra linux")
    baseline = module.default_site_response("astra linux", products)["baseline"]
    assert baseline["original_status"] == astra["status"] == "ok"
    assert "repair" not in baseline


def test_a1_passes_recorded_policy_and_original_status_to_validator(monkeypatch):
    manifest = read("docs/evidence/site_results_manifest.json")
    probe = read("tests/fixtures/genuine_site/sources.json")[0]
    seen = []
    validate = module.validate_provenance

    def observe(record):
        seen.append(record)
        validate(record)

    monkeypatch.setattr(module, "validate_provenance", observe)
    assert module.default_site_response("сервер", [])["baseline"]["status"] == "available"
    assert seen == [{
        "provenance": manifest["final_provenance"], "http_status": probe["http_status"],
        "collector": probe["saved_by"], "robots": manifest["robots"],
        "authorization": manifest["authorization"], "status": probe["status"],
        "results": probe["results"],
    }]


@pytest.mark.parametrize("query", ["сервер", "astra linux", "qzxvplm123"])
@pytest.mark.parametrize("field,key,value", [
    ("robots", "decision", "allowed"),
    ("robots", "allowed", True),
    ("authorization", "reference", "person:other"),
    ("authorization", "authorized_by", "person:other"),
])
@pytest.mark.parametrize("location", ["manifest", "record"])
def test_a2_policy_disagreement_refuses_rows(evidence, query, field, key, value, location):
    # Warm the snapshot cache first: file edits must invalidate it.
    assert module.default_site_response(query, [])["baseline"]["status"] == "available"
    if location == "manifest":
        edit(evidence, "docs/evidence/site_results_manifest.json",
             lambda data: data[field].update({key: value}))
    else:
        edit(evidence, "docs/evidence/site_results.json",
             lambda data: data[0][field].update({key: value}))
    response = module.default_site_response(query, [])
    assert response["baseline"]["status"] == "unavailable_provenance"
    assert field in response["baseline"]["reason"]
    assert response["results"] == []


@pytest.mark.parametrize("identity", ["person9999", "person32100", "prefixperson3210"])
def test_a2_probe_authorization_requires_complete_manifest_identity(evidence, identity):
    edit(evidence, "tests/fixtures/genuine_site/sources.json",
         lambda data: data[0].update(authorization=identity + "; test instruction"))
    response = module.default_site_response("сервер", [])
    assert response["baseline"]["status"] == "unavailable_provenance"
    assert "authorization" in response["baseline"]["reason"]


def test_a1_repair_attribution_is_read_without_invention(evidence):
    attribution = {"repaired_by": "agent:test-repair", "repaired_at": "2026-11-27T12:00:00Z"}
    edit(evidence, "tests/fixtures/genuine_site/sources.json",
         lambda data: data[0].update(attribution))
    baseline = module.default_site_response("сервер", [])["baseline"]
    assert baseline["status"] == "available"
    for field, value in attribution.items():
        assert baseline[field] == baseline["repair"][field] == value


def test_a2_no_authorization_identity_literal_in_adapter():
    source = project_path("src/search/baseline.py").read_text()
    assert "person3210" not in source
    assert "person:3210" not in source
