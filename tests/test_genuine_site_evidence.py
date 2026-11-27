"""Checks for genuine, source-attributed website evidence; no network requests."""

import csv
import hashlib
import io
import json
import struct
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

import pytest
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


def test_a1_frozen_cohort_original_rankings_and_conservative_mapping():
    root = FIXTURES.parents[2]
    corpus = root / "data/eval/queries.csv"
    frozen = {r["query"]: r["query_id"] for r in csv.DictReader(corpus.open())
              if r["split"] == "test"}
    records = json.loads((root / "docs/evidence/site_results.json").read_text())
    manifest = json.loads((root / "docs/evidence/site_results_manifest.json").read_text())
    assert hashlib.sha256(corpus.read_bytes()).hexdigest() == manifest["corpus_sha256"]
    assert manifest["products_sha256"] == (
        "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
    )
    assert manifest["products_count"] == 12538
    assert manifest["mapping_sqlite_sha256"] == (
        "68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6"
    )
    assert len(frozen) == manifest["frozen_test_count"] == 169
    queries = [record["query"] for record in records]
    assert len(queries) == len(set(queries)) >= 100
    assert len(queries) == manifest["available_distinct_test_queries"]
    assert manifest["full_response_parser_matches"] == len(queries)
    assert manifest["final_provenance"] == "automated_authorized"
    assert set(queries) <= set(frozen)
    originals = {s["query"]: s for s in manifest["original_responses"]}
    snapshot = json.loads((FIXTURES / "cohort_sources.json").read_text())
    assert manifest["original_responses"] == snapshot["original_responses"]
    assert set(originals) == set(queries)
    mapped = unmapped = 0
    for record in records:
        query = record["query"]
        source = originals[query]
        assert record["sha256"] == source["sha256"]
        assert source["query_id"] == frozen[query]
        assert source["http_status"] == 200
        assert record["status"] == "ok"
        assert record["provenance"] == "automated_authorized"
        assert record["http_status"] == 200
        assert "agent:A-1355" in record["collector"]
        assert record["robots"]["allowed"] is False
        assert record["robots"]["sha256"] == (
            "37095455e0a2a30a6055b17aa8116509a0f80baa6452ca80b13a13c2d20c7ec1"
        )
        assert record["authorization"] == {
            "kind": "user_instruction", "reference": "person:3210",
            "authorized_by": "person:3210", "scope": "https://store.softline.ru/search/",
        }
        assert record["source_url"] == source["source_url"]
        assert parse_qs(urlsplit(source["source_url"]).query)["query"] == [query]
        assert record["fetched_at"] == source["fetched_at"]
        assert datetime.fromisoformat(source["fetched_at"]).utcoffset() is not None
        assert source["saved_by"] == "agent:A-1355"
        assert len(source["sha256"]) == 64 and source["raw_size"] > 100_000
        snippet = (root / source["snippet_path"]).read_bytes()
        assert hashlib.sha256(snippet).hexdigest() == source["snippet_sha256"]
        anchors = html.fragments_fromstring(snippet.decode("utf-8"))
        assert len(anchors) == len(record["results"]) <= 10
        for anchor, result in zip(anchors, record["results"], strict=True):
            assert result["name"] == " ".join(anchor.text_content().split())
            assert urlsplit(result["url"]).netloc == "store.softline.ru"
            assert result["url"] == urljoin("https://store.softline.ru", anchor.get("href"))
            candidates = manifest["mapping_audit"][" ".join(result["name"].casefold().split())]
            assert result["product_key"] == (candidates[0] if len(candidates) == 1 else None)
            mapped += result["product_key"] is not None
            unmapped += result["product_key"] is None
    assert (mapped, unmapped) == (manifest["mapped_rows"], manifest["unmapped_rows"])
    excluded = manifest["unavailable_redirects"]
    assert set(queries).isdisjoint(s["query"] for s in excluded)
    assert set(queries) | {s["query"] for s in excluded} == set(frozen)


def test_genuine_rankings_replay_through_real_site_search_api(tmp_path, monkeypatch):
    """Portable source spans use labelled synthetic wrappers, never full-HTTP claims.

    replay.py separately exercises every genuine full-response cache record.
    """
    monkeypatch.syspath_prepend(str(FIXTURES.parents[2]))

    from fastapi.testclient import TestClient

    from scripts.import_baseline import import_authorized
    from search.api import create_app

    def forbidden(*args, **kwargs):
        raise AssertionError("Evidence replay must not acquire network data")

    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    records = json.loads(
        (FIXTURES.parents[2] / "docs/evidence/site_results.json").read_text()
    )
    manifest = json.loads(
        (FIXTURES.parents[2] / "docs/evidence/site_results_manifest.json").read_text()
    )
    sources = {s["query"]: s for s in manifest["original_responses"]}
    cache = tmp_path / "synthetic-wrapper-cache"
    for number, record in enumerate(records):
        snippet = (FIXTURES.parents[2] / sources[record["query"]]["snippet_path"]).read_bytes()
        raw = (b'<html><head><meta charset="utf-8"></head><body>'
               b'<div class="b-search__result">' + snippet + b'</div></body></html>')
        path = tmp_path / f"synthetic-wrapper-{number}.html"
        path.write_bytes(raw)
        imported = import_authorized(
            path, query=record["query"], source_url=record["source_url"],
            fetched_at=record["fetched_at"], collector="pytest: explicitly synthetic HTML wrapper",
            robots=record["robots"],
            authorization={"kind": "user_instruction", "reference": "test:synthetic-wrapper",
                           "authorized_by": "pytest", "scope": "https://store.softline.ru/search/"},
            http_status=200, root=cache,
            products=[{"name": r["name"], "product_key": r["product_key"]}
                      for r in record["results"] if r["product_key"] is not None],
        )
        assert imported["sha256"] == hashlib.sha256(raw).hexdigest()
    with TestClient(create_app(products=[], baseline_dir=cache)) as client:
        for record in records:
            response = client.get("/search", params={"q": record["query"], "mode": "site"})
            assert response.status_code == 200
            result = response.json()
            assert result["baseline"]["status"] == "available"
            assert result["baseline"]["source"] == record["source_url"]
            assert result["baseline"]["date"] == record["fetched_at"]
            assert [{k: r[k] for k in ("name", "url", "product_key")}
                    for r in result["results"]] == record["results"]


def test_a2_actual_dated_server_screenshot():
    root = FIXTURES.parents[2]
    screenshot = json.loads((FIXTURES / "screenshot-source.json").read_text())
    raw = (root / screenshot["path"]).read_bytes()
    verified = (root / screenshot["verified_path"]).read_bytes()
    assert raw == verified
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", raw[16:24]) == (1440, 1600)
    # Pin the independently retained original, so changing both the PNG and its
    # metadata cannot admit a denial image or a generated replacement.
    assert hashlib.sha256(raw).hexdigest() == screenshot["sha256"] == (
        "f125af8aea6e3715756f645b40856a43e9852a07112a3018711bf90ee4b122e8"
    )
    assert len(raw) == screenshot["size"] == 339242
    assert screenshot["path"] == "docs/assets/server-before.png"
    assert screenshot["verified_path"] == "docs/assets/server-before-verified.png"
    assert datetime.fromisoformat(screenshot["captured_at"]).utcoffset() is not None
    assert screenshot["captured_at"] == "2026-11-26T21:20:28.397277+00:00"
    assert screenshot["collector"] == "agent:A-1355; Playwright Chromium live navigation"
    assert screenshot["final_url"] == screenshot["source_url"]
    assert urlsplit(screenshot["source_url"]).netloc == "store.softline.ru"
    assert urlsplit(screenshot["source_url"]).path == "/search/"
    assert parse_qs(urlsplit(screenshot["source_url"]).query)["query"] == ["сервер"]
    assert screenshot["http_status"] == 200
    assert screenshot["visually_verified_by"] == "agent:A-1355"
    assert screenshot["browser_closed"] is True
    assert screenshot["visual_observation"]
    assert screenshot["visible_result_count"] == 389
    assert screenshot["observed_heading"] == "По запросу «сервер» найдено"
    assert screenshot["dom_result_names"][:8] == [
        "Альт СП 10", "РЕД Виртуализация", "«Альт Домен»", "Wondershare PDFelement",
        "С-Терра Клиент", "Кибер Бэкап Расширенная редакция", "CryptExpert", "Альт Сервер 11",
    ]


def test_selector_validation_preserves_the_genuine_empty_evidence_gap():
    root = FIXTURES.parents[2]
    manifest = json.loads((root / "docs/evidence/site_results_manifest.json").read_text())
    selectors = manifest["selector_validation"]
    assert selectors["result_full_response_matches"] == 155
    assert selectors["genuine_empty_observed"] is False
    assert selectors["empty_blocker"]
    assert selectors["repair_task"] == "T-1347"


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


def test_current_projection_preserves_historical_mapping_provenance():
    manifest = json.loads(
        (FIXTURES.parents[2] / "docs/evidence/site_results_manifest.json").read_text()
    )
    current = manifest["mapping_replay"]
    assert current["verification_type"] == "exact_original_catalogue_projection"
    assert current["sha256"] == manifest["products_sha256"]
    assert current["products_count"] == manifest["products_count"] == 12538
    assert len(current["projection_sha256"]) == 64
    assert current["historical_sqlite_reused"] is False
    assert manifest["runtime_replay"]["api_available_queries"] == 155
    assert manifest["runtime_replay"]["website_baseline_ok_queries"] == 155
    assert manifest["runtime_replay"]["network_requests"] == 0


def test_catalogue_projection_streams_escaped_names_and_refuses_bad_hash(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(FIXTURES))
    from catalogue_projection import iter_product_names, product_names, provenance

    products = [
        {"product_key": "group:one", "name": 'Продукт { [ \\"', "variants": [1, 2]},
        {"product_key": "group:two", "name": "One name"},
        {"product_key": "group:three", "name": "One name"},
    ]
    expected = [{k: p[k] for k in ("product_key", "name")} for p in products]
    for chunk_size in (1, 7, 65536):
        assert list(iter_product_names(io.StringIO(json.dumps(products)), chunk_size)) == expected
    digest = provenance(expected)["projection_sha256"]
    assert digest == provenance(expected.copy())["projection_sha256"]
    assert digest != provenance(expected[::-1])["projection_sha256"]
    for raw in ('{}', '[', '[{"product_key": "x"', '[{},]', '[] trailing'):
        with pytest.raises((ValueError, KeyError)):
            list(iter_product_names(io.StringIO(raw), 1))
    path = tmp_path / "products.json"
    path.write_text(json.dumps(products))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        product_names(path)


def test_committed_archive_restores_original_pages_and_real_parser(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(FIXTURES))
    monkeypatch.syspath_prepend(str(FIXTURES.parents[2]))
    from restore import restore

    from scripts.capture_baseline import parse_results

    archive = FIXTURES.parents[2] / "docs/evidence/site-acquisition-20261126.blob"
    destination = tmp_path / "baseline"
    assert restore(archive, destination) == 823
    root = destination / "authorized-A1355"
    draft = json.loads((root / "draft/site_results.json").read_text())
    manifest = json.loads((root / "draft/site_results_manifest.json").read_text())
    final = json.loads((FIXTURES.parents[2] / "docs/evidence/site_results.json").read_text())
    assert [(r["query"], r["results"]) for r in draft] == [
        (r["query"], r["results"]) for r in final
    ]
    final_by_query = {r["query"]: r for r in final}
    for source, record in zip(manifest["original_responses"], draft, strict=True):
        raw = (root / "cohort" / Path(source["original_path"]).name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source["sha256"]
        assert source["sha256"] == final_by_query[record["query"]]["sha256"]
        assert len(raw) == source["raw_size"]
        status, results = parse_results(raw)
        assert status == "ok"
        assert [{k: row[k] for k in ("name", "url")} for row in results] == [
            {k: row[k] for k in ("name", "url")} for row in record["results"]
        ]
    final_manifest = json.loads(
        (FIXTURES.parents[2] / "docs/evidence/site_results_manifest.json").read_text()
    )
    assert final_manifest["unavailable_redirects"] == manifest["unavailable_redirects"]
    retained = root / "2026-11-26/server.raw"
    assert len(retained.read_bytes()) == 807390
    assert hashlib.sha256(retained.read_bytes()).hexdigest() == (
        "55bcefd9687d846b642508f98d9d8001e49a92540f5b5eb4fd4f7d7e26f4e8f5"
    )
    status, parsed = parse_results(retained.read_bytes())
    assert status == "ok"
    expected = html.fragments_fromstring((FIXTURES / "server-anchors.html").read_text())
    assert [{"name": r["name"], "url": r["url"]} for r in parsed] == [
        {"name": " ".join(a.text_content().split()),
         "url": urljoin("https://store.softline.ru", a.get("href"))} for a in expected
    ]
    retained.write_bytes(b"changed evidence")
    with pytest.raises(ValueError, match="Preserve changed acquisition evidence"):
        restore(archive, destination)
    assert retained.read_bytes() == b"changed evidence"
    damaged = tmp_path / "damaged.blob"
    damaged.write_bytes(b"not the original archive")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        restore(damaged, tmp_path / "absent")
    assert not (tmp_path / "absent").exists()


def test_finalizer_requires_preserved_original_drafts(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(FIXTURES))
    import importlib.util

    spec = importlib.util.spec_from_file_location("genuine_finalizer", FIXTURES / "finalize.py")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    monkeypatch.setattr(helper, "ROOT", tmp_path / "missing-originals")
    monkeypatch.setattr(helper, "OUTPUT", tmp_path)
    final = tmp_path / "site_results.json"
    final.write_text("[]")
    with pytest.raises(FileNotFoundError, match="Restore the original acquisition drafts"):
        helper.main()
    assert final.read_text() == "[]"
    assert not (tmp_path / "missing-originals").exists()
