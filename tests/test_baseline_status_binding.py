"""Synthetic offline records bind rankings and failure labels to HTTP evidence."""

import copy
import json
import socket
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.baseline import WebsiteBaseline
from search.baseline_cache import validate_cached_record, validate_provenance

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.capture_baseline import Capture, cache_path, source_url, write_json  # noqa: E402
from scripts.import_baseline import import_authorized, import_saved  # noqa: E402

QUERY = "синтетический статус / №1572 & сервер?"
DATE = "2026-11-27T10:15:00Z"
HTML = b'<a class="product-name" href="/synthetic/">Synthetic status product</a>'
ROW = {"name": "Synthetic status product", "url": "https://store.softline.ru/synthetic/",
       "product_key": None}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Status binding tests must stay offline")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


def stored(tmp_path, http_status=403):
    raw = tmp_path / "synthetic.html"
    raw.write_bytes(HTML)
    root = tmp_path / "cache"
    record = import_authorized(
        raw, query=QUERY, source_url=source_url(QUERY), fetched_at=DATE,
        collector="synthetic collector", robots={"allowed": False},
        authorization={"kind": "user_instruction", "reference": "synthetic instruction",
                       "authorized_by": "synthetic test", "scope": "https://store.softline.ru/search/"},
        http_status=http_status, root=root,
    )
    return root, record


def validate(root, record):
    validate_cached_record(record, query=QUERY, day=DATE[:10], folder=root / DATE[:10])


def replay(root):
    def forbidden(*args, **kwargs):
        pytest.fail("Cache replay must never invoke transport or limiter")

    class NoRequests:
        run = staticmethod(forbidden)

    return Capture(root, transport=forbidden, now=lambda: DATE, limiter=NoRequests()).get(QUERY)


@pytest.mark.parametrize("http_status", [201, 301, 403, 429, 503])
@pytest.mark.parametrize("provenance", ["manual_import", "automated", "automated_authorized"])
@pytest.mark.parametrize("status,results", [
    ("ok", []), ("ok", [ROW]), ("unavailable_http_403", [ROW]),
])
def test_a1_non_200_cannot_be_a_ranking_in_any_mode(
    tmp_path, http_status, provenance, status, results
):
    root, record = stored(tmp_path, http_status)
    record.update(provenance=provenance, saved_by="synthetic saver", status=status, results=results)
    record["robots"] = {"allowed": True}
    with pytest.raises(ValueError):
        validate(root, record)
    with pytest.raises(ValueError):
        validate_provenance(record)


@pytest.mark.parametrize("results", [[], [ROW]])
def test_a1_manual_relabelled_403_is_unavailable_through_all_consumers(tmp_path, results):
    root, record = stored(tmp_path)
    record.update(
        provenance="manual_import", saved_by="synthetic saver", status="ok", results=results
    )
    target = cache_path(root, QUERY, DATE[:10])
    write_json(target, record)
    before = target.read_bytes()
    with pytest.raises(ValueError, match="Non-200 .*evidence cannot contain an available ranking"):
        validate(root, record)
    captured = replay(root)
    assert captured["status"] == "unavailable_provenance" and captured["results"] == []
    ranking, evidence = WebsiteBaseline([root], []).observation(QUERY)
    assert ranking is None and evidence["status"] == "unavailable_provenance"
    with TestClient(create_app(products=[], baseline_dir=root)) as client:
        response = client.get("/search", params={"q": QUERY, "mode": "site"})
    assert response.status_code == 200
    assert response.json()["baseline"]["status"] == "unavailable_provenance"
    assert response.json()["results"] == response.json()["recommendations"] == []
    assert target.read_bytes() == before


@pytest.mark.parametrize("status", ["unavailable_captcha", "unavailable_http_429"])
def test_a2_authorized_failure_label_must_match_http_status(tmp_path, status):
    root, record = stored(tmp_path)
    record["status"] = status
    with pytest.raises(ValueError, match="Authorized .*status"):
        validate(root, record)
    write_json(cache_path(root, QUERY, DATE[:10]), record)
    assert replay(root)["status"] == "unavailable_provenance"


@pytest.mark.parametrize("kind", ["authorized_200", "authorized_captcha", "authorized_403",
                                 "manual", "manual_no_http_field", "robots_allowed"])
def test_a2_existing_valid_records_are_unchanged(tmp_path, kind):
    root, record = stored(tmp_path, 403 if kind == "authorized_403" else 200)
    if kind == "authorized_captcha":
        record.update(status="unavailable_captcha", results=[])
    elif kind.startswith("manual"):
        saved = tmp_path / "manual.json"
        saved.write_text(json.dumps([ROW]))
        root = tmp_path / "manual-cache"
        record = import_saved(saved, query=QUERY, source_url=source_url(QUERY), fetched_at=DATE,
                              saved_by="synthetic saver", root=root)
        if kind == "manual_no_http_field":
            del record["http_status"]
    elif kind == "robots_allowed":
        record.update(provenance="automated", robots={"allowed": True})
    before = copy.deepcopy(record)
    validate(root, record)
    assert record == before
    write_json(cache_path(root, QUERY, DATE[:10]), record)
    assert replay(root) == before
