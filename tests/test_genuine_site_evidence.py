"""Checks for genuine, source-attributed website evidence; no network requests."""

import csv
import hashlib
import json
import struct
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from lxml import html

FIXTURES = Path(__file__).parent / "fixtures/genuine_site"


def test_genuine_probe_sources_and_original_anchor_bytes():
    sources = json.loads((FIXTURES / "sources.json").read_text())
    assert {s["query"] for s in sources} == {"сервер", "astra linux", "qzxvplm123"}
    for source in sources:
        assert source["http_status"] == 200
        assert source["saved_by"] == "agent:A-1355"
        assert datetime.fromisoformat(source["fetched_at"]).utcoffset() is not None
        assert len(source["sha256"]) == 64 and source["raw_size"] > 400_000
        url = urlsplit(source["source_url"])
        assert url.netloc == "store.softline.ru" and url.path == "/search/"
        assert parse_qs(url.query)["query"] == [source["query"]]
        raw = (FIXTURES / source["snippet_path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source["snippet_sha256"]
        anchors = html.fragments_fromstring(raw.decode("utf-8"))
        assert len(anchors) == (5 if source["query"] == "qzxvplm123" else 10)
        assert all("b-product-item__description" in a.get("class") for a in anchors)
    server = html.fragments_fromstring((FIXTURES / "server-anchors.html").read_text())
    assert [a.text_content() for a in server[:4]] == [
        "Альт СП 10", "РЕД Виртуализация", "«Альт Домен»", "Wondershare PDFelement"
    ]


def test_widget_reference_is_attributed_nonchallenge_source_span():
    raw = (FIXTURES / "server-widget-reference.html").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "34b972910218b3df36e520bb03aeae2542e750112e8efd98686c0b7ea3eec370"
    )
    fragment = html.fromstring(raw).xpath("//link")[0]
    assert fragment.tag == "link" and fragment.get("rel") == "preconnect"
    assert fragment.get("href") == "//smartcaptcha.yandexcloud.net"


def test_captured_frozen_cohort_has_attributed_unchanged_source_spans():
    snapshot = json.loads((FIXTURES / "cohort_sources.json").read_text())
    corpus = FIXTURES.parents[2] / "data/eval/queries.csv"
    frozen = {r["query"]: r["query_id"] for r in csv.DictReader(corpus.open())
              if r["split"] == "test"}
    assert hashlib.sha256(corpus.read_bytes()).hexdigest() == snapshot["corpus_sha256"]
    sources = snapshot["original_responses"]
    assert len(sources) == len({s["query"] for s in sources}) >= 100
    for source in sources:
        assert source["query_id"] == frozen[source["query"]]
        assert source["http_status"] == 200
        assert source["saved_by"] == "agent:A-1355"
        assert datetime.fromisoformat(source["fetched_at"]).utcoffset() is not None
        assert parse_qs(urlsplit(source["source_url"]).query)["query"] == [source["query"]]
        raw = (FIXTURES.parents[2] / source["snippet_path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source["snippet_sha256"]
    excluded = snapshot["unavailable_redirects"]
    assert all(s["http_status"] == 302 for s in excluded)
    assert {s["query"] for s in sources}.isdisjoint(s["query"] for s in excluded)
    assert {s["query"] for s in sources + excluded} == set(frozen)






def test_a2_actual_dated_server_screenshot():
    root = FIXTURES.parents[2]
    screenshot = json.loads((FIXTURES / "screenshot-source.json").read_text())
    raw = (root / screenshot["path"]).read_bytes()
    verified = (root / screenshot["verified_path"]).read_bytes()
    assert raw == verified
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", raw[16:24]) == (1440, 1600)
    assert hashlib.sha256(raw).hexdigest() == screenshot["sha256"]
    assert len(raw) == screenshot["size"]
    assert datetime.fromisoformat(screenshot["captured_at"]).utcoffset() is not None
    assert parse_qs(urlsplit(screenshot["source_url"]).query)["query"] == ["сервер"]
    assert screenshot["http_status"] == 200
    assert screenshot["visually_verified_by"] == "agent:A-1355"
    assert screenshot["browser_closed"] is True
    assert screenshot["visual_observation"]
    assert screenshot["visible_result_count"] == 389




def test_browser_routing_releases_shared_lock_before_playwright_reentry(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(FIXTURES.parents[2]))
    import fcntl
    import importlib.util
    from types import SimpleNamespace

    from scripts.capture_baseline import SiteLimiter

    spec = importlib.util.spec_from_file_location("screenshot_helper", FIXTURES / "screenshot.py")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    requests = []

    def reenter_playwright():
        assert len(requests) == 1
        with (tmp_path / ".site-lock").open("a+") as lock:
            # A lock held across continue_ fails immediately here, reproducing
            # the live callback deadlock without blocking the test process.
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    route = SimpleNamespace(
        request=SimpleNamespace(url="https://store.softline.ru/styles/2025/styles.css"),
        continue_=reenter_playwright,
    )
    helper.reserve_and_continue(SiteLimiter(tmp_path), route, requests)
    assert requests[0]["url"] == route.request.url


def test_lossless_acquisition_transport_keeps_historical_drafts_explicit():
    evidence = FIXTURES.parents[2] / "docs/evidence"
    path = evidence / "site-acquisition-20261126.blob"
    manifest = json.loads(path.with_name(path.name + ".manifest.json").read_text())
    assert manifest["original_filename"] == "site-evidence-acquisition-20261126.tar.gz"
    assert path.stat().st_size == manifest["size_bytes"] == 12115822
    with path.open("rb") as stream:
        observed = hashlib.file_digest(stream, "sha256").hexdigest()
    assert observed == manifest["sha256"] == (
        "2d449492eb79cd871967ebd67570813c4bd0bcc96e5bc9add7ae29a993a2e90f"
    )
    assert manifest["purpose"] == "acquisition_only_historical_drafts"
    assert manifest["final_cache_validated"] is False
    assert manifest["authorization_reference"] == "person:3210"
    counts = manifest["available_rankings"], manifest["excluded_exact_product_redirects"]
    assert counts == (155, 14)
