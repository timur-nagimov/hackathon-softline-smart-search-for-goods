"""Bounded HTTP audit: validators, failed selections, and mixed app snapshots.

The genuine subset preserves complete source variants. Only snapshot B and the
injected transient exception are synthetic controls; neither edits source files.
Set HTTP_AUDIT_RECORD=1 to replace the report's generated HTTP transcript.
"""

import hashlib
import json
import os
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier, Lock

import fastapi
import httpx
import pytest
import starlette
from fastapi.testclient import TestClient
from lxml import etree

from search import api, project_path
from search.feed import parse_feed

FEED = project_path("tests/fixtures/feed_sample.xml")
REPORT = project_path("docs/parallel-audits/audit-http-cache.md")
ASTRA = "group:121231"
CSP = "group:22268"
ANYDESK = "group:306539"
OFFICE = "group:391338"
ASTRA_URL = "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/"
SELECTIONS = [
    (ASTRA, "517989", "Astra Linux на 12 месяцев",
     {"duration_months": "match", "os": "match"}),
    (ASTRA, "517989", "Astra Linux на 37 месяцев",
     {"duration_months": "conflict", "os": "match"}),
    (ASTRA, "482091", "Astra Linux на 12 месяцев",
     {"duration_months": "match", "os": "match"}),
    (CSP, "197894", "КриптоПро CSP версия 5.0 на 17 устройств",
     {"version": "match", "devices": "unknown"}),
    (CSP, "197894", "КриптоПро CSP версия 4.0", {"version": "conflict"}),
    (ANYDESK, "402265", "AnyDesk на 37 месяцев", {"duration_months": "conflict"}),
]


def selection(key, sku, query=None):
    params = {"product_key": key, "sku": sku}
    if query is not None:
        params["q"] = query
    return "/variant-badges", params


@pytest.fixture(scope="module")
def audit(tmp_path_factory):
    root = tmp_path_factory.mktemp("http-cache-audit")
    source_paths = [FEED, *project_path("knowledge").rglob("*")]
    source_paths = [p for p in source_paths if p.is_file()]
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    chosen = {
        ASTRA: {"517989", "482091"}, CSP: {"197894"},
        ANYDESK: {"402265"}, OFFICE: {"473582"},
    }
    products = [p for p in parse_feed(FEED) if p.product_key in chosen]
    offers = {o.get("id"): o for o in etree.parse(str(FEED)).findall(".//offer")}
    for product in products:
        product.variants = [v for v in product.variants if v.sku in chosen[product.product_key]]
        product.min_price = min(v.price for v in product.variants if v.price is not None)
        product.available = any(v.available for v in product.variants)
        for variant in product.variants:
            offer = offers[variant.sku]
            assert offer.get("group_id") == product.product_key.removeprefix("group:")
            assert offer.findtext("url") == variant.url
            assert offer.findtext("name") == variant.name
            assert float(offer.findtext("price")) == variant.price
            assert offer.get("available") == str(variant.available).lower()
            assert (float(offer.findtext("oldprice")) if offer.findtext("oldprice")
                    else None) == variant.oldprice
            assert [{"name": p.get("name"), "value": (p.text or "").strip(),
                     "unit": p.get("unit")} for p in offer.findall("param")] == variant.params
    before = deepcopy(products)
    records, lock = {}, Lock()

    def get(client, path, params=None, *, headers=None, label="genuine"):
        response = client.get(path, params=params, headers=headers)
        # JSON responses are stored whole. Asset bodies are represented by bytes/hash:
        # their checked source content is not another generated copy of web assets.
        content_type = response.headers.get("content-type", "")
        body = response.json() if content_type == "application/json" else {
            "text": response.text if response.status_code >= 400 else None,
            "bytes": len(response.content),
            "sha256": hashlib.sha256(response.content).hexdigest(),
        }
        record = {"snapshot": label, "path": path, "params": params,
                  "request_headers": headers, "status": response.status_code,
                  "headers": dict(response.headers), "body": body}
        key = json.dumps([label, path, params, headers], sort_keys=True)
        with lock:
            if key in records:
                assert records[key] == record, "Repeated HTTP request changed its complete output"
            records[key] = record
        return response

    yield products, root, get
    assert products == before
    assert {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths} == hashes
    if os.environ.get("HTTP_AUDIT_RECORD") == "1":
        metadata = {
            "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "utc": datetime.now(UTC).isoformat(), "python": platform.python_version(),
            "fastapi": fastapi.__version__, "starlette": starlette.__version__,
            "httpx": httpx.__version__, "feed_sha256": hashes[str(FEED)],
            "test_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "source_skus": {p.product_key: [v.sku for v in p.variants] for p in products},
        }
        prefix = REPORT.read_text().split("<!-- generated transcript -->")[0]
        transcript = json.dumps({"metadata": metadata, "observations": list(records.values())},
                                ensure_ascii=False, indent=2)
        REPORT.write_text(
            prefix + "<!-- generated transcript -->\n\n```json\n" + transcript + "\n```\n"
        )


@pytest.fixture
def client(audit):
    products, root, _ = audit
    with TestClient(api.create_app(products=products, baseline_dir=root / "absent"),
                    raise_server_exceptions=False) as client:
        yield client
        assert client.app.state.products == products


def expected_selection(key, sku, query=None, verdicts=None):
    badges = []
    if sku == "517989":
        badges = [{"label": "Акция", "source": ASTRA_URL, "date": "2026-11-25",
                   "evidence_status": "feed", "conditions": {
                       "sku": "517989", "price": 5100.0, "oldprice": 6150.0,
                   }, "sku": "517989"}]
    result = {"product_key": key, "sku": sku, "badges": badges}
    if query is not None:
        result.update(query=query, constraint_status=verdicts)
    return result


@pytest.mark.parametrize("key,sku,query,verdicts", SELECTIONS)
def test_a1_selection_evidence_before_and_after_unrelated_search(audit, client, key, sku,
                                                              query, verdicts):
    _, _, get = audit
    path, params = selection(key, sku, query)
    expected = expected_selection(key, sku, query, verdicts)
    direct = get(client, path, params)
    assert direct.status_code == 200
    assert direct.json() == expected
    assert direct.headers["content-type"] == "application/json"
    # Unrelated cached interpretation must not replace this query's requirements.
    other = get(client, "/search", {"q": "Microsoft Office 2024 на 23 пользователя"})
    assert other.status_code == 200
    assert other.json()["query"] == "Microsoft Office 2024 на 23 пользователя"
    assert get(client, path, params).json() == expected


@pytest.mark.parametrize("path,mime", [("/app.js", "text/javascript"),
                                      ("/style.css", "text/css")])
def test_a1_asset_validators_do_not_cross_contaminate_dynamic_responses(audit, client, path, mime):
    _, _, get = audit
    asset = get(client, path)
    assert asset.status_code == 200
    assert asset.headers["content-type"] == mime + "; charset=utf-8"
    assert asset.content == project_path("web" + path).read_bytes()
    assert int(asset.headers["content-length"]) == len(asset.content)
    etag = asset.headers["etag"]
    assert etag.startswith('"') and etag.endswith('"')
    assert asset.headers["last-modified"]
    assert "cache-control" not in asset.headers
    for headers in ({"If-None-Match": etag}, {"If-None-Match": '"audit-other-entity"'},
                    {"If-Modified-Since": asset.headers["last-modified"]}):
        conditional = get(client, path, headers=headers)
        # FileResponse supplies validators but currently sends a full 200. No
        # conditional-GET optimization is promised by SPEC or Cache-Control.
        assert conditional.status_code == 200
        assert conditional.content == asset.content
        assert conditional.headers["etag"] == etag
    # Test only the range capability the response actually declares.
    assert asset.headers["accept-ranges"] == "bytes"
    partial = get(client, path, headers={"Range": "bytes=2-8", "If-Range": etag})
    assert partial.status_code == 206
    assert partial.content == asset.content[2:9]
    assert partial.headers["content-range"] == f"bytes 2-8/{len(asset.content)}"
    stale_range = get(client, path, headers={
        "Range": "bytes=2-8", "If-Range": '"audit-other-entity"',
    })
    assert stale_range.status_code == 200
    assert stale_range.content == asset.content
    for endpoint, params in [selection(ASTRA, "517989"),
                             ("/suggest", {"q": "AnyDesk на 37 месяцев"}),
                             ("/search", {"q": "КриптоПро CSP версия 4.0", "mode": "site"})]:
        dynamic = get(client, endpoint, params, headers={"If-None-Match": etag})
        assert dynamic.status_code == 200
        assert dynamic.headers["content-type"] == "application/json"
        assert "etag" not in dynamic.headers and "cache-control" not in dynamic.headers
    page = get(client, "/")
    assert page.status_code == 200
    assert page.headers["content-type"] == "text/html; charset=utf-8"
    assert "etag" not in page.headers and "cache-control" not in page.headers


def test_a1_errors_and_missing_evidence_then_valid_selection(audit, client):
    _, _, get = audit
    valid = selection(ASTRA, "517989", "Astra Linux на 37 месяцев")
    expected = expected_selection(ASTRA, "517989", valid[1]["q"],
                                  {"duration_months": "conflict", "os": "match"})
    bad_requests = [
        (*selection(ASTRA, "197894", valid[1]["q"]), 404),
        (*selection(CSP, "517989", valid[1]["q"]), 404),
        (*selection(ASTRA, "517989", "\x07audit"), 422),
        ("/variant-badges", {"product_key": ASTRA, "q": valid[1]["q"]}, 422),
        ("/search", {"q": valid[1]["q"], "mode": "stale"}, 422),
        ("/suggest", {"q": "\x0eaudit"}, 422),
    ]
    for path, params, status in bad_requests:
        failed = get(client, path, params)
        assert failed.status_code == status
        assert failed.headers["content-type"] == "application/json"
        assert "etag" not in failed.headers and "cache-control" not in failed.headers
        if status == 404:
            assert failed.json() == {"detail": "Product or SKU not found"}
        else:
            assert failed.json()["detail"]
            assert all(e["loc"][0] == "query" for e in failed.json()["detail"])
        assert get(client, *valid).json() == expected
    missing = get(client, "/search", {"q": "Astra Linux на 37 месяцев", "mode": "site"})
    assert missing.status_code == 200
    assert missing.json() == {
        "query": "Astra Linux на 37 месяцев", "understanding": {}, "results": [],
        "recommendations": [], "baseline": {
            "status": "unavailable_missing", "reason": "Нет сохранённого снимка для этого запроса",
            "source": None, "date": None, "original_status": None,
        },
    }
    assert get(client, *valid).json() == expected


def test_a2_transient_internal_selection_failure_does_not_poison_retry(audit, client, monkeypatch):
    _, _, get = audit
    request = selection(ASTRA, "517989", "Astra Linux на 12 месяцев")
    expected = expected_selection(ASTRA, "517989", request[1]["q"],
                                  {"duration_months": "match", "os": "match"})
    assert get(client, *request).json() == expected

    def fail(*args, **kwargs):
        raise RuntimeError("synthetic transient selected-feed failure")

    with monkeypatch.context() as patch:
        patch.setattr(api, "selected_feed_badges", fail)
        error = get(client, *request, label="synthetic-transient-error")
        assert error.status_code == 500
        assert error.text == "Internal Server Error"
        assert error.headers["content-type"] == "text/plain; charset=utf-8"
    assert get(client, *request).json() == expected
    assert get(client, *selection(CSP, "197894")).json() == expected_selection(CSP, "197894")


def test_a2_overlapping_search_and_selection_with_parallel_errors(audit, client, monkeypatch):
    _, _, get = audit
    requests = [("/search", {"q": "AnyDesk на 37 месяцев"}),
                selection(CSP, "197894", "КриптоПро CSP версия 5.0 на 17 устройств"),
                selection(OFFICE, "197894", "Microsoft Office 2024 на 23 пользователя"),
                selection(ASTRA, "517989", "\x07audit")]
    serial = [get(client, *r).json() for r in requests]
    assert serial[0]["query"] == requests[0][1]["q"]
    assert serial[0]["understanding"]["constraints"] == {"duration_months": 37}
    assert len({c["product_key"] for c in serial[0]["results"]}) == 4
    assert serial[1] == expected_selection(CSP, "197894", requests[1][1]["q"],
                                           {"version": "match", "devices": "unknown"})
    before = deepcopy(client.app.state.products)
    for order in ((0, 1, 2, 3), (3, 2, 1, 0)):
        entered, computed, start = Barrier(2), Barrier(2), Barrier(4)

        def wrap(delegate, entered=entered, computed=computed):
            def call(*args, **kwargs):
                entered.wait(timeout=10)
                result = delegate(*args, **kwargs)
                computed.wait(timeout=10)
                return result
            return call

        def worker(position, start=start):
            start.wait(timeout=10)
            response = get(client, *requests[position])
            assert response.status_code == (200, 200, 404, 422)[position]
            return position, response.json()

        with monkeypatch.context() as patch:
            patch.setitem(client.app.state._state, "search", wrap(client.app.state.search))
            patch.setattr(api, "selected_feed_badges", wrap(api.selected_feed_badges))
            with ThreadPoolExecutor(max_workers=4) as pool:
                actual = list(pool.map(worker, order))
        assert all(body == serial[position] for position, body in actual)
        assert client.app.state.products == before
    # Caller mutation of decoded nested evidence cannot affect the next HTTP response.
    decoded = get(client, *selection(ASTRA, "517989")).json()
    decoded["badges"][0]["conditions"]["price"] = -123
    assert get(client, *selection(ASTRA, "517989")).json() == expected_selection(ASTRA, "517989")


def test_a2_two_apps_same_sku_have_independent_selected_evidence(audit, client):
    products, root, get = audit
    synthetic = deepcopy(products)
    target = next(p for p in synthetic if p.product_key == ASTRA)
    variant = next(v for v in target.variants if v.sku == "517989")
    # Explicit synthetic control: same identity/URL, altered availability and term.
    variant.available = False
    for param in variant.params:
        if param["name"] == "Срок действия":
            param["value"] = "37 мес."
    variant.description = variant.description.replace("12 мес.", "37 мес.")
    synthetic_before = deepcopy(synthetic)
    query = "Astra Linux на 37 месяцев"
    path, params = selection(ASTRA, "517989", query)
    with TestClient(api.create_app(products=synthetic, baseline_dir=root / "absent")) as other:
        # Both real /search calls populate independent interpretation caches.
        for active, label in ((client, "genuine"), (other, "synthetic-B")):
            response = get(active, "/search", {"q": query}, label=label)
            assert response.status_code == 200
            assert response.json()["understanding"]["constraints"] == {
                "duration_months": 37, "os": ["Astra Linux"],
            }
        # Mutate caller inputs after startup. Both applications retain their snapshots.
        variant.params.clear()
        synthetic.clear()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(get, client, path, params)
            second = pool.submit(get, other, path, params, label="synthetic-B")
            a, b = first.result(timeout=15), second.result(timeout=15)
        assert a.json() == expected_selection(ASTRA, "517989", query,
                                              {"duration_months": "conflict", "os": "match"})
        assert b.json() == {"product_key": ASTRA, "sku": "517989", "badges": [],
                            "query": query, "constraint_status": {
                                "duration_months": "match", "os": "match",
                            }}
        assert other.app.state.products == synthetic_before
        assert client.app.state.products == products
