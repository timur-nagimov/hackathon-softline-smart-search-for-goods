"""Independent, synthetic HTTP failure/redaction oracles; no sockets or live evidence."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant

PRIVATE = "/srv/private/audit-only/customer-token.txt"
SECRET = "SYNTHETIC_SECRET_1364"


def observe(label, response):
    """Emit complete client status, content type and body for the dated report."""
    print(json.dumps({
        "case": label, "status": response.status_code,
        "content_type": response.headers.get("content-type"), "body": response.text,
    }, ensure_ascii=False))


def assert_redacted(response):
    for internal in (PRIVATE, SECRET, "Traceback (most recent call last)", "PermissionError"):
        assert internal not in response.text


@pytest.fixture
def application(tmp_path):
    products = [Product(
        product_key="group:synthetic-1364", name="Audit Example",
        variants=[Variant(sku="audit-sku", name="Audit licence",
                          url="https://example.invalid/audit", available=True)],
        available=True,
    )]
    original = deepcopy(products)
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<main>audit page</main>", encoding="utf-8")
    app = create_app(products=products, baseline_dir=tmp_path / "baseline", web_root=web)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield app, client, tmp_path
    assert products == original, "HTTP requests changed the caller's catalogue"


@pytest.mark.parametrize("route,params,status", [
    ("/search", {"mode": "site", "q": "я" * 1000}, 200),
    ("/variant-badges", {"product_key": "group:synthetic-1364", "sku": "audit-sku",
                         "q": "\x0b"}, 422),
    ("/variant-badges", {"product_key": "group:synthetic-1364", "sku": "audit-sku",
                         "q": "\t"}, 200),
    ("/variant-badges", {"product_key": "group:synthetic-1364", "sku": "unknown"}, 404),
])
def test_a1_boundary_rejection_and_recovery(application, route, params, status):
    app, client, _ = application
    supplied = deepcopy(params)
    before = deepcopy(app.state.query_constraints)
    response = client.get(route, params=params)
    observe(f"boundary-{status}-{params.get('sku', 'maximum-unicode')}", response)
    recovery = client.get("/variant-badges", params={
        "product_key": "group:synthetic-1364", "sku": "audit-sku",
    })
    observe("boundary-recovery", recovery)
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    assert_redacted(response)
    if status >= 400:
        assert "results" not in response.json()
    assert recovery.status_code == 200 and recovery.json()["badges"] == []
    assert params == supplied and app.state.query_constraints == before


@pytest.mark.parametrize("route,dependency", [
    ("/search", "search"), ("/suggest", "suggest"), ("/", "landing-read"),
])
def test_a1_unexpected_read_failure_is_redacted_and_recovers(application, monkeypatch,
                                                           route, dependency):
    app, client, root = application
    healthy = client.get(route)
    before = deepcopy(app.state.products)

    def fail(*args, **kwargs):
        raise PermissionError(13, SECRET, PRIVATE)

    with monkeypatch.context() as patch:
        if dependency == "landing-read":
            read_text = Path.read_text

            def read(path, *args, **kwargs):
                if path == root / "web/index.html":
                    return fail()
                return read_text(path, *args, **kwargs)

            patch.setattr(Path, "read_text", read)
        else:
            # State redirects attributes into this mapping; pytest 9.2 setattr
            # restoration assumes ordinary instance attributes and deletes them.
            patch.setitem(app.state._state, dependency, fail)
        response = client.get(route)
    recovery = client.get(route)
    observe(f"unexpected-{dependency}", response)
    observe(f"unexpected-{dependency}-recovery", recovery)
    assert response.status_code == 500
    assert response.headers["content-type"] == "text/plain; charset=utf-8"
    assert response.text == "Internal Server Error"
    assert_redacted(response)
    assert recovery.status_code == healthy.status_code == 200
    assert recovery.content == healthy.content
    assert app.state.products == before


@pytest.mark.parametrize("dependency", ["cache-json-read", "raw-original-read"])
def test_a1_cache_io_error_does_not_disclose_internal_detail(application, monkeypatch, dependency):
    app, client, root = application
    query = "audit cache boundary"
    folder = root / "baseline/2026-11-27"
    folder.mkdir(parents=True)
    raw = folder / "synthetic-original.json"
    raw.write_bytes(b"[]")
    cache = folder / (hashlib.sha256(query.encode()).hexdigest() + ".json")
    cache.write_text(json.dumps({
        "query": query, "status": "ok", "fetched_at": "2026-11-27T00:00:00Z",
        "source_url": "https://store.softline.ru/search/?query=audit+cache+boundary",
        "results": [], "provenance": "manual_import", "saved_by": "synthetic audit",
        "raw_path": raw.name, "sha256": hashlib.sha256(raw.read_bytes()).hexdigest(),
    }), encoding="utf-8")
    original = {path: path.read_bytes() for path in (cache, raw)}
    params = {"q": query, "mode": "site"}
    healthy = client.get("/search", params=params)
    method, target = (
        ("read_text", cache) if dependency == "cache-json-read" else ("read_bytes", raw)
    )
    reader = getattr(Path, method)

    def read(path, *args, **kwargs):
        if path == target:
            raise PermissionError(13, SECRET, PRIVATE)
        return reader(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, method, read)
        response = client.get("/search", params=params)
    recovery = client.get("/search", params=params)
    observe(dependency, response)
    observe(f"{dependency}-recovery", recovery)
    assert healthy.status_code == recovery.status_code == response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json()["baseline"]["status"] == "unavailable_provenance"
    assert response.json()["results"] == response.json()["recommendations"] == []
    assert recovery.content == healthy.content
    assert recovery.json()["baseline"]["status"] == "available"
    assert {path: path.read_bytes() for path in original} == original
    assert app.state.products
    assert_redacted(response)
