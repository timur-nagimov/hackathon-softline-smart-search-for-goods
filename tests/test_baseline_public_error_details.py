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
