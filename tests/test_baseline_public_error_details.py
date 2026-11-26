"""Synthetic cached evidence: public diagnostics must never quote exception details."""

import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.baseline import WebsiteBaseline
from search.baseline_cache import validate_cached_record
from search.models import Product

SECRET = "SYNTHETIC_SECRET_1364"
PRIVATE = "/srv/private/audit-only/customer-token.txt"
QUERY = "synthetic public cache boundary"
DAY = "2026-11-26"
GENERIC = "Недостоверный снимок"


@pytest.fixture
def cache(tmp_path):
    folder = tmp_path / DAY
    folder.mkdir()
    rows = [
        {"name": "Unknown synthetic", "url": "https://store.softline.ru/unknown/",
         "product_key": None},
        {"name": "Known synthetic", "url": "https://store.softline.ru/known/",
         "product_key": "group:synthetic"},
    ]
    raw = folder / "original.saved.json"
    raw.write_bytes(json.dumps(rows).encode())
    record = {
        "query": QUERY, "source_url": "https://store.softline.ru/search/?" + urlencode(
            {"query": QUERY}
        ),
        "fetched_at": DAY + "T12:00:00Z", "status": "ok", "results": rows,
        "provenance": "manual_import", "saved_by": "synthetic test",
        "raw_path": raw.name, "sha256": hashlib.sha256(raw.read_bytes()).hexdigest(),
    }
    metadata = folder / (hashlib.sha256(QUERY.encode()).hexdigest() + ".json")
    metadata.write_text(json.dumps(record), encoding="utf-8")
    return tmp_path, metadata, raw, record


def assert_unavailable(response):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    data = response.json()
    assert data["baseline"]["status"] == "unavailable_provenance"
    assert data["baseline"]["reason"] == GENERIC
    assert all(data["baseline"][key] is None for key in ("source", "date", "original_status"))
    assert data["results"] == data["recommendations"] == []
    for private in (SECRET, PRIVATE, "customer-token.txt", "Traceback", "PermissionError"):
        assert private not in response.text


def fail_read(monkeypatch, target, method, error):
    original = getattr(Path, method)

    def read(path, *args, **kwargs):
        if path == target:
            raise error
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, method, read)


@pytest.mark.parametrize("location", ["metadata", "raw"])
@pytest.mark.parametrize("error", [
    PermissionError(13, SECRET, PRIVATE),
    OSError(5, SECRET, PRIVATE),
    UnicodeDecodeError("utf-8", b"\xff", 0, 1, SECRET + PRIVATE),
])
def test_io_failures_are_generic_and_next_request_recovers(cache, monkeypatch, location, error):
    root, metadata, raw, _ = cache
    before = metadata.read_bytes(), raw.read_bytes()
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        params = {"q": QUERY, "mode": "site"}
        valid = client.get("/search", params=params).json()
        with monkeypatch.context() as patch:
            fail_read(patch, metadata if location == "metadata" else raw,
                      "read_text" if location == "metadata" else "read_bytes", error)
            assert_unavailable(client.get("/search", params=params))
        assert client.get("/search", params=params).json() == valid
    assert (metadata.read_bytes(), raw.read_bytes()) == before


@pytest.mark.parametrize("body", [
    b'{"' + SECRET.encode() + b'":', b"\xff" + SECRET.encode(),
    json.dumps({"query": QUERY, "fetched_at": SECRET + PRIVATE}).encode(),
])
def test_actual_malformed_metadata_is_unavailable_and_unchanged(cache, body):
    root, metadata, raw, _ = cache
    metadata.write_bytes(body)
    before = metadata.read_bytes(), raw.read_bytes()
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        assert_unavailable(client.get("/search", params={"q": QUERY, "mode": "site"}))
    assert (metadata.read_bytes(), raw.read_bytes()) == before


@pytest.mark.parametrize("location", ["metadata_hash", "raw_hash"])
def test_website_baseline_read_failure_is_unavailable_and_recovers(cache, monkeypatch, location):
    root, metadata, raw, _ = cache
    before = metadata.read_bytes(), raw.read_bytes()
    baseline = WebsiteBaseline([root], [Product("group:synthetic", "Known synthetic")])
    valid = baseline.observation(QUERY)
    original = Path.open
    target = metadata if location == "metadata_hash" else raw

    def denied(path, *args, **kwargs):
        if path == target:
            raise PermissionError(13, SECRET, PRIVATE)
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", denied)
        response, evidence = baseline.observation(QUERY)
        assert response is None
        assert evidence["status"] == "unavailable_provenance"
        assert evidence["reason"] == GENERIC
        assert SECRET not in json.dumps(evidence)
        assert PRIVATE not in json.dumps(evidence)
    assert baseline.observation(QUERY) == valid
    assert (metadata.read_bytes(), raw.read_bytes()) == before


@pytest.mark.parametrize("field", ["fetched_at", "source_url", "status"])
def test_validation_exception_content_is_not_public(cache, field):
    root, metadata, raw, record = cache
    record[field] = SECRET + PRIVATE
    metadata.write_text(json.dumps(record), encoding="utf-8")
    before = metadata.read_bytes(), raw.read_bytes()
    with pytest.raises(ValueError):
        validate_cached_record(record, query=QUERY, day=DAY, folder=metadata.parent)
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        assert_unavailable(client.get("/search", params={"q": QUERY, "mode": "site"}))
    assert (metadata.read_bytes(), raw.read_bytes()) == before


def test_corrupted_raw_original_is_not_empty_observation_and_recovers(cache):
    root, metadata, raw, _ = cache
    original = raw.read_bytes()
    raw.write_bytes(b"\xff{" + SECRET.encode())
    before = metadata.read_bytes(), raw.read_bytes()
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        params = {"q": QUERY, "mode": "site"}
        assert_unavailable(client.get("/search", params=params))
        assert (metadata.read_bytes(), raw.read_bytes()) == before
        raw.write_bytes(original)
        assert client.get("/search", params=params).json()["baseline"]["status"] == "available"


@pytest.mark.parametrize("provenance", ["manual_import", "automated"])
def test_valid_order_provenance_and_bytes_survive(cache, provenance):
    root, metadata, raw, record = cache
    record.update(provenance=provenance, http_status=200, robots={"allowed": True})
    metadata.write_text(json.dumps(record), encoding="utf-8")
    before = metadata.read_bytes(), raw.read_bytes()
    validate_cached_record(record, query=QUERY, day=DAY, folder=metadata.parent)
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        data = client.get("/search", params={"q": QUERY, "mode": "site"}).json()
    assert data["baseline"]["status"] == "available"
    assert data["baseline"]["source"] == record["source_url"]
    assert data["baseline"]["date"] == record["fetched_at"]
    assert [row["name"] for row in data["results"]] == [row["name"] for row in record["results"]]
    baseline = WebsiteBaseline([root], [Product("group:synthetic", "Known synthetic")])
    response, evidence = baseline.observation(QUERY)
    assert evidence["status"] == "ok"
    assert evidence["provenance"] == provenance
    assert response["results"][0]["product_key"].startswith("unmapped-site:")
    assert response["results"][1]["product_key"] == "group:synthetic"
    assert (metadata.read_bytes(), raw.read_bytes()) == before
