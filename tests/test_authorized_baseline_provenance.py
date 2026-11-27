"""Synthetic offline pages test provenance, never claim website quality evidence."""

import copy
import hashlib
import json
import socket
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.baseline import WebsiteBaseline
from search.baseline_cache import validate_cached_record
from search.models import Product

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.capture_baseline import Capture, cache_path, source_url, write_json  # noqa: E402
from scripts.import_baseline import import_authorized, import_saved  # noqa: E402

QUERY = "синтетический архив / №1371 & сервер?"
DATE = "2026-11-26T20:55:21.152804Z"
# The instruction is real; all page content in these tests is synthetic.
AUTHORIZATION = {
    "kind": "user_instruction",
    "reference": "person:3210",
    "authorized_by": "person:3210",
    "scope": "https://store.softline.ru/search/",
}
ROWS = [
    {"name": "Synthetic Zeta", "url": "https://store.softline.ru/synthetic-zeta/"},
    {"name": "Synthetic Alpha", "url": "https://store.softline.ru/synthetic-alpha/"},
]
HTML = ('<!doctype html>\r\n' + "\n".join(
    f'<a class="product-name" href="{row["url"]}">{row["name"]}</a>' for row in ROWS
)).encode()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Offline imports/replay must never make network requests")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


def imported(tmp_path, *, suffix=".html", body=HTML, changes=None):
    raw = tmp_path / ("synthetic" + suffix)
    raw.write_bytes(body)
    root = tmp_path / "cache"
    kwargs = {
        "query": QUERY,
        "source_url": source_url(QUERY),
        "fetched_at": DATE,
        "collector": "synthetic automated test collector",
        "robots": {"allowed": False, "source_url": "https://store.softline.ru/robots.txt"},
        "authorization": copy.deepcopy(AUTHORIZATION),
        "http_status": 200,
        "root": root,
    }
    kwargs.update(changes or {})
    record = import_authorized(raw, **kwargs)
    return root, record


def replay(root):
    def forbidden(*args, **kwargs):
        pytest.fail("Cache replay must never invoke transport or rate limiter")

    class NoRequests:
        run = staticmethod(forbidden)

    return Capture(root, transport=forbidden, now=lambda: DATE, limiter=NoRequests()).get(QUERY)


def pairs(rows):
    return [(row["name"], row["url"]) for row in rows]


def test_a1_offline_import_replays_in_cache_http_and_website(tmp_path):
    body = HTML
    root, record = imported(tmp_path, body=body)
    target = cache_path(root, QUERY, DATE[:10])
    original_cache = target.read_bytes()
    original_hash = hashlib.sha256(body).hexdigest()
    validate_cached_record(record, query=QUERY, day=DATE[:10], folder=target.parent)
    assert record["status"] == "ok"
    assert record["provenance"] == "automated_authorized"
    assert record["http_status"] == 200 and record["robots"]["allowed"] is False
    assert record["authorization"] == AUTHORIZATION
    assert record["collector"] == "synthetic automated test collector"
    assert "saved_by" not in record
    assert record["fetched_at"] == DATE and record["source_url"] == source_url(QUERY)
    assert record["sha256"] == original_hash
    assert (target.parent / record["raw_path"]).read_bytes() == body
    assert replay(root) == record
    baseline = WebsiteBaseline([root], [Product("group:1371", ROWS[1]["name"])])
    response, evidence = baseline.observation(QUERY)
    assert pairs(response["results"]) == pairs(ROWS)
    assert response["results"][0]["product_key"].startswith("unmapped-site:")
    assert response["results"][1]["product_key"] == "group:1371"
    assert evidence["status"] == "ok"
    assert evidence["provenance"] == "automated_authorized"
    assert evidence["raw_sha256"] == original_hash
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        result = client.get("/search", params={"q": QUERY, "mode": "site"})
    assert result.status_code == 200
    assert result.json()["baseline"]["status"] == "available"
    assert pairs(result.json()["results"]) == pairs(ROWS)
    assert target.read_bytes() == original_cache


def test_a1_explicit_empty_is_observed(tmp_path):
    body = '<div class="search-no-results">Ничего не найдено</div>'.encode()
    root, record = imported(tmp_path, body=body)
    assert record["status"] == "ok" and record["results"] == []
    assert replay(root) == record
    assert WebsiteBaseline([root], []).observation(QUERY)[0] == {"results": []}


@pytest.mark.parametrize("http_status", [403, 429, 503])
@pytest.mark.parametrize("body", [
    HTML,
    b'<div class="smart-captcha">Synthetic challenge</div>' + HTML,
    '<div class="search-no-results">Ничего не найдено</div>'.encode(),
])
def test_a1_non_200_originals_remain_unavailable_in_all_entry_points(tmp_path, http_status, body):
    root, record = imported(tmp_path, body=body, changes={"http_status": http_status})
    target = cache_path(root, QUERY, DATE[:10])
    before = target.read_bytes()
    original_hash = hashlib.sha256(body).hexdigest()
    validate_cached_record(record, query=QUERY, day=DATE[:10], folder=target.parent)
    assert record == {
        "query": QUERY, "source_url": source_url(QUERY), "fetched_at": DATE,
        "status": f"unavailable_http_{http_status}", "results": [],
        "http_status": http_status, "provenance": "automated_authorized",
        "collector": "synthetic automated test collector",
        "robots": {"allowed": False, "source_url": "https://store.softline.ru/robots.txt"},
        "authorization": AUTHORIZATION, "raw_path": target.stem + ".saved.html",
        "sha256": original_hash,
    }
    assert (target.parent / record["raw_path"]).read_bytes() == body
    assert replay(root) == record
    baseline = WebsiteBaseline([root], [Product("group:1371", ROWS[1]["name"])])
    response, evidence = baseline.observation(QUERY)
    assert response is None
    assert evidence["status"] == record["status"]
    assert evidence["raw_sha256"] == original_hash
    rankings, report = baseline.evaluate_queries([{"query_id": "synthetic", "query": QUERY}])
    assert rankings == {"synthetic": None}
    assert report["raw_results"] == report["mapped_results"] == 0
    assert report["statuses"] == {record["status"]: 1}
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        result = client.get("/search", params={"q": QUERY, "mode": "site"})
    assert result.status_code == 200
    assert result.json()["baseline"]["status"] == record["status"]
    assert result.json()["baseline"]["original_status"] == record["status"]
    assert result.json()["results"] == result.json()["recommendations"] == []
    assert target.read_bytes() == before


def test_a1_http_200_challenge_keeps_its_parser_status(tmp_path):
    root, record = imported(tmp_path, body=b'<div class="smart-captcha">Challenge</div>' + HTML)
    assert record["http_status"] == 200
    assert record["status"] == "unavailable_captcha" and record["results"] == []
    assert replay(root) == record
    assert WebsiteBaseline([root], []).observation(QUERY)[0] is None
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        result = client.get("/search", params={"q": QUERY, "mode": "site"})
    assert result.status_code == 200
    assert result.json()["baseline"]["status"] == "unavailable_captcha"
    assert result.json()["results"] == []


@pytest.mark.parametrize("suffix", [".json", ".JSON"])
def test_a2_authorized_mode_requires_original_html_while_manual_json_is_unchanged(tmp_path, suffix):
    body = json.dumps(ROWS, indent=3).encode()
    with pytest.raises(ValueError, match="original HTML"):
        imported(tmp_path, body=body, suffix=suffix)
    assert not (tmp_path / "cache").exists()
    if suffix == ".json":
        raw = tmp_path / ("synthetic" + suffix)
        record = import_saved(raw, query=QUERY, source_url=source_url(QUERY), fetched_at=DATE,
                              saved_by="synthetic human saver", root=tmp_path / "cache")
        assert record["provenance"] == "manual_import"
        assert pairs(record["results"]) == pairs(ROWS)
        assert replay(tmp_path / "cache") == record


BAD_AUTHORIZATIONS = [None, True, False, [], "person:3210", {}]
for field in AUTHORIZATION:
    for value in (None, True, False, 3210, "", " \t\n", [], {}):
        BAD_AUTHORIZATIONS.append({**AUTHORIZATION, field: value})
    BAD_AUTHORIZATIONS.append({k: v for k, v in AUTHORIZATION.items() if k != field})
BAD_AUTHORIZATIONS.extend([
    {**AUTHORIZATION, "scope": "https://store.softline.ru/search"},
    {**AUTHORIZATION, "scope": "https://store.softline.ru/"},
    {**AUTHORIZATION, "scope": "http://store.softline.ru/search/"},
    {**AUTHORIZATION, "scope": "https://store.softline.ru/search/?query=x"},
    {**AUTHORIZATION, "kind": "robots_permission"},
])


def assert_unavailable(root, record):
    target = cache_path(root, QUERY, DATE[:10])
    write_json(target, record)
    with pytest.raises(ValueError):
        validate_cached_record(record, query=QUERY, day=DATE[:10], folder=target.parent)
    assert replay(root)["status"] == "unavailable_provenance"
    assert WebsiteBaseline([root], []).observation(QUERY)[0] is None


@pytest.mark.parametrize("http_status", [200, 429])
@pytest.mark.parametrize("authorization", BAD_AUTHORIZATIONS)
def test_a2_malformed_authorization_rejects_import_and_all_replay(
    tmp_path, authorization, http_status
):
    with pytest.raises(ValueError):
        imported(tmp_path, changes={"authorization": authorization, "http_status": http_status})
    assert not (tmp_path / "cache").exists()
    root, record = imported(tmp_path, changes={"http_status": http_status})
    record["authorization"] = authorization
    assert_unavailable(root, record)


@pytest.mark.parametrize("http_status", [200, 403])
@pytest.mark.parametrize("field", ["authorization", "collector", "robots", "http_status"])
def test_a2_missing_new_mode_metadata_is_unavailable(tmp_path, field, http_status):
    root, record = imported(tmp_path, changes={"http_status": http_status})
    del record[field]
    assert_unavailable(root, record)


def test_a2_http_replay_rejects_damaged_authorized_records(tmp_path):
    root, original = imported(tmp_path)
    target = cache_path(root, QUERY, DATE[:10])
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        for changes in (
            {"authorization": {**AUTHORIZATION, "reference": True}},
            {"provenance": "automated"},  # Authorization cannot grant another mode.
            {"sha256": "0" * 64},
            {"source_url": source_url("different query")},
            {"fetched_at": "2026-11-25T20:55:21Z"},
        ):
            write_json(target, {**original, **changes})
            result = client.get("/search", params={"q": QUERY, "mode": "site"})
            assert result.status_code == 200
            assert result.json()["baseline"]["status"] == "unavailable_provenance"
            assert result.json()["baseline"]["reason"] == "Недостоверный снимок"
            assert all(result.json()["baseline"][field] is None
                       for field in ("source", "date", "original_status"))
            assert result.json()["results"] == []


def test_a2_authorized_raw_read_failure_is_generic_and_recovers(tmp_path, monkeypatch):
    root, record = imported(tmp_path)
    target = cache_path(root, QUERY, DATE[:10])
    raw = target.parent / record["raw_path"]
    before = target.read_bytes(), raw.read_bytes()
    original_open = Path.open
    private = "/synthetic-private/authorized-capture-token"

    def denied(path, *args, **kwargs):
        if path == raw:
            raise PermissionError(13, "synthetic private collector detail", private)
        return original_open(path, *args, **kwargs)

    baseline = WebsiteBaseline([root], [])
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        params = {"q": QUERY, "mode": "site"}
        valid = client.get("/search", params=params).json()
        with monkeypatch.context() as patch:
            patch.setattr(Path, "open", denied)
            response = client.get("/search", params=params)
            assert response.status_code == 200
            assert response.json()["baseline"]["status"] == "unavailable_provenance"
            assert response.json()["baseline"]["reason"] == "Недостоверный снимок"
            assert response.json()["results"] == response.json()["recommendations"] == []
            assert private not in response.text
            assert "synthetic private collector detail" not in response.text
            observed, evidence = baseline.observation(QUERY)
            assert observed is None
            assert evidence["status"] == "unavailable_provenance"
            assert evidence["reason"] == "Недостоверный снимок"
            assert private not in json.dumps(evidence)
        assert client.get("/search", params=params).json() == valid
    assert baseline.observation(QUERY)[1]["status"] == "ok"
    assert (target.read_bytes(), raw.read_bytes()) == before


@pytest.mark.parametrize("http_status", [100, 199, 201, 204, 301, 304, 399, 400, 499, 500, 599])
def test_a2_only_http_200_can_authorize_an_observation(tmp_path, http_status):
    root, record = imported(tmp_path, changes={"http_status": http_status})
    assert record["status"] == f"unavailable_http_{http_status}"
    assert record["results"] == [] and replay(root) == record
    # Even an alleged successful empty ranking is not available under a non-200 status.
    record["status"] = "ok"
    assert_unavailable(root, record)


@pytest.mark.parametrize("http_status", [None, True, False, 200.0, 403.0, "429", -1, 0, 99,
                                        600, 1000, [], {}])
def test_a2_malformed_http_statuses_are_rejected_on_import_and_unavailable_replay(
    tmp_path, http_status
):
    with pytest.raises(ValueError):
        imported(tmp_path, changes={"http_status": http_status})
    assert not (tmp_path / "cache").exists()
    root, record = imported(tmp_path, changes={"http_status": 429})
    record["http_status"] = http_status
    assert_unavailable(root, record)


@pytest.mark.parametrize("status,results", [
    ("ok", []),
    ("ok", [{**ROWS[0], "product_key": "group:1371"}]),
    ("unavailable_http_403", [{**ROWS[0], "product_key": "group:1371"}]),
])
def test_a2_failed_records_cannot_be_promoted_to_empty_or_nonempty_rankings(
    tmp_path, status, results
):
    root, record = imported(tmp_path, changes={"http_status": 403})
    record.update(status=status, results=results)
    assert_unavailable(root, record)
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        response = client.get("/search", params={"q": QUERY, "mode": "site"})
    assert response.status_code == 200
    assert response.json()["baseline"]["status"] == "unavailable_provenance"
    assert response.json()["baseline"]["reason"] == "Недостоверный снимок"
    assert response.json()["results"] == response.json()["recommendations"] == []


@pytest.mark.parametrize("damage", ["raw_bytes", "query", "url", "authorization", "raw_metadata"])
def test_a2_failed_record_tampering_is_generic_in_public_responses(tmp_path, damage):
    root, record = imported(tmp_path, changes={"http_status": 429})
    target = cache_path(root, QUERY, DATE[:10])
    private = "synthetic-private-collector-token"
    if damage == "raw_bytes":
        (target.parent / record["raw_path"]).write_bytes(HTML + private.encode())
    elif damage == "query":
        record["query"] = private
    elif damage == "url":
        record["source_url"] = source_url(private)
    elif damage == "authorization":
        record["authorization"] = {**AUTHORIZATION, "scope": private}
    else:
        del record["raw_path"], record["sha256"]
    assert_unavailable(root, record)
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        response = client.get("/search", params={"q": QUERY, "mode": "site"})
    assert response.status_code == 200
    assert response.json()["baseline"]["status"] == "unavailable_provenance"
    assert response.json()["baseline"]["reason"] == "Недостоверный снимок"
    assert all(response.json()["baseline"][field] is None
               for field in ("source", "date", "original_status"))
    assert response.json()["results"] == response.json()["recommendations"] == []
    assert private not in response.text


@pytest.mark.parametrize("field,value", [
    ("collector", None), ("collector", True), ("collector", " \t"),
    ("http_status", None), ("http_status", 403), ("http_status", True),
    ("http_status", 200.0), ("http_status", "200"),
    ("robots", None), ("robots", {}), ("robots", {"allowed": None}),
    ("robots", {"allowed": 0}), ("robots", {"allowed": "false"}),
])
def test_a2_new_mode_requires_http_collector_and_actual_boolean_decision(tmp_path, field, value):
    if field == "http_status" and value == 403:
        # Valid failure metadata is importable, but cannot authorize a ranking.
        (tmp_path / "failure").mkdir()
        failed_root, failed = imported(tmp_path / "failure", changes={field: value})
        assert failed["status"] == "unavailable_http_403" and failed["results"] == []
        assert replay(failed_root) == failed
    else:
        with pytest.raises(ValueError):
            imported(tmp_path, changes={field: value})
    root, record = imported(tmp_path)
    record[field] = value
    assert_unavailable(root, record)


@pytest.mark.parametrize("field,value", [
    ("query", "different synthetic query"),
    ("source_url", source_url("different synthetic query")),
    ("source_url", "https://example.org/search/?query=x"),
    ("fetched_at", "2026-11-25T20:55:21Z"),
    ("fetched_at", "2026-11-26T20:55:21"),
    ("fetched_at", "invalid"),
    ("sha256", "0" * 64), ("sha256", None),
    ("raw_path", "../synthetic.html"), ("raw_path", "missing.html"),
])
def test_a2_authorization_does_not_override_query_url_date_or_raw_identity(tmp_path, field, value):
    root, record = imported(tmp_path)
    record[field] = value
    assert_unavailable(root, record)


def test_a2_raw_tamper_and_joint_query_url_tamper_are_not_observations(tmp_path):
    root, record = imported(tmp_path)
    target = cache_path(root, QUERY, DATE[:10])
    raw = target.parent / record["raw_path"]
    raw.write_bytes(HTML + b"changed")
    assert_unavailable(root, record)
    raw.write_bytes(HTML)
    changed = "different synthetic query"
    record.update(query=changed, source_url=source_url(changed))
    write_json(target, record)
    assert replay(root)["status"] == "unavailable_provenance"
    assert WebsiteBaseline([root], []).observation(changed)[0] is None


@pytest.mark.parametrize("mode,allowed,valid", [
    ("manual_import", None, True),
    ("automated", True, True),
    ("automated", False, False),
    ("automated", None, False),
    ("automated_authorized", True, True),
])
def test_a2_existing_modes_keep_their_gates(tmp_path, mode, allowed, valid):
    root, record = imported(tmp_path)
    record.update(provenance=mode, robots={"allowed": allowed})
    if mode == "manual_import":
        record.update(saved_by="synthetic manual saver", http_status=None)
    if not valid:
        assert_unavailable(root, record)
        return
    write_json(cache_path(root, QUERY, DATE[:10]), record)
    assert replay(root) == record
    assert WebsiteBaseline([root], []).observation(QUERY)[1]["status"] == "ok"


def test_a2_manual_import_defaults_and_no_overwrite_remain(tmp_path):
    raw = tmp_path / "manual.html"
    raw.write_bytes(HTML)
    root = tmp_path / "cache"
    record = import_saved(raw, query=QUERY, source_url=source_url(QUERY), fetched_at=DATE,
                          saved_by="synthetic human saver", root=root)
    assert record["provenance"] == "manual_import"
    assert record["http_status"] is None and record["robots"]["allowed"] is None
    assert "authorization" not in record and "collector" not in record
    assert replay(root) == record
    before = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
    with pytest.raises(FileExistsError):
        imported(tmp_path)
    assert {path: path.read_bytes() for path in root.rglob("*") if path.is_file()} == before
