"""Offline tests. All result HTML/JSON in these tests is explicitly synthetic."""

import importlib.util
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.capture_baseline import (  # noqa: E402
    SITE,
    Capture,
    SiteLimiter,
    cache_path,
    digest,
    map_names,
    parse_results,
    read_queries,
    robots_policy,
    source_url,
)
from scripts.import_baseline import import_saved  # noqa: E402

FIXTURES = ROOT / "tests/fixtures/baseline"
DATE = "2026-11-26T12:00:00+00:00"
ALLOW = b"User-agent: *\nAllow: /\nCrawl-delay: 3\n"
HTML = b'<a class="product-name" href="/synthetic/item/">Synthetic Product</a>'


class FakeClock:
    def __init__(self):
        self.time, self.waits = 100.0, []

    def now(self):
        return self.time

    def sleep(self, duration):
        self.waits.append(duration)
        self.time += duration


def capture(tmp_path, response, policy=ALLOW):
    calls, clock = [], FakeClock()

    def transport(url):
        calls.append(url)
        return (200, policy, {}) if url.endswith("robots.txt") else response

    limiter = SiteLimiter(tmp_path, clock.now, clock.sleep)
    return Capture(tmp_path, transport, lambda: DATE, limiter), calls, clock


def test_actual_robots_denies_search_and_replays_without_network(tmp_path):
    policy = (FIXTURES / "robots.txt").read_bytes()
    client, calls, _ = capture(tmp_path, (200, HTML, {}), policy)
    first = client.get("сервер")
    assert first["status"] == "unavailable_robots"
    assert first["results"] == [] and first["http_status"] is None
    assert first["source_url"] == source_url("сервер")
    assert first["fetched_at"] == DATE
    assert first["robots"]["allowed"] is False
    assert first["robots"]["sha256"] == digest(policy)
    assert len(calls) == 1 and calls[0].endswith("robots.txt")
    assert client.get("сервер") == first
    client.get("distinct novel query")
    assert len(calls) == 1


@pytest.mark.parametrize(
    "code,body,status",
    [
        (429, b"Slow down", "unavailable_http_429"),
        (403, b"Forbidden", "unavailable_http_403"),
        (302, b"redirect", "unavailable_http_302"),
        (0, b"offline", "unavailable_network"),
        (200, b'<div class="SmartCaptcha">Challenge</div>', "unavailable_captcha"),
        (200, b'<a class="product-name" href="/a/">unfinished', "unavailable_parse"),
        (200, b"<html>unknown markup", "unavailable_parse"),
    ],
)
def test_unavailable_response_preserves_raw_and_provenance(tmp_path, code, body, status):
    client, calls, clock = capture(tmp_path, (code, body, {"Retry-After": "60"}))
    record = client.get("novel query")
    assert record["status"] == status and record["results"] == []
    assert record["robots"]["allowed"] is True
    assert record["http_status"] == code
    assert record["sha256"] == digest(body)
    assert (tmp_path / DATE[:10] / record["raw_path"]).read_bytes() == body
    assert len(calls) == 2 and clock.waits == [3.0]
    assert client.get("novel query") == record
    assert len(calls) == 2


def test_success_cache_dated_replay_and_new_day(tmp_path):
    client, calls, clock = capture(tmp_path, (200, HTML, {}))
    first = client.get("synthetic")
    assert first["status"] == "ok"
    assert first["results"][0] == {
        "name": "Synthetic Product",
        "url": "https://store.softline.ru/synthetic/item/",
        "product_key": None,
    }
    assert client.get("synthetic") == first and len(calls) == 2
    client.now = lambda: "2026-11-27T12:00:00+00:00"
    assert client.get("synthetic")["fetched_at"].startswith("2026-11-27")
    assert len(calls) == 4
    assert clock.waits == [3.0, 2.0, 3.0]
    assert cache_path(tmp_path, "synthetic", DATE[:10]).exists()


@pytest.mark.parametrize("response", [(429, b"slow", {}), (200, b"SmartCaptcha", {})])
def test_access_control_stops_subsequent_queries_across_instances(tmp_path, response):
    client, calls, _ = capture(tmp_path, response)
    first = client.get("first")
    assert first["status"] in {"unavailable_captcha", "unavailable_http_429"}
    second = Capture(
        tmp_path, lambda url: pytest.fail("No further requests permitted"), lambda: DATE
    )
    record = second.get("second")
    assert record["status"] == "unavailable_stopped" and record["results"] == []
    assert record["stopped_by"]["source_url"] == source_url("first")
    assert len(calls) == 2


def test_import_maps_catalog_names_but_discards_external_keys(tmp_path):
    path = tmp_path / "synthetic.json"
    path.write_text(
        json.dumps(
            [
                {
                    "name": "Synthetic Product",
                    "url": "https://store.softline.ru/synthetic/",
                    "product_key": "untrusted-key",
                }
            ]
        )
    )
    result = import_saved(
        path,
        query="q",
        source_url=source_url("q"),
        fetched_at=DATE,
        saved_by="synthetic-test",
        root=tmp_path / "cache",
        products=[{"name": "Synthetic Product", "product_key": "software:42"}],
    )
    assert result["results"][0]["product_key"] == "software:42"


def test_limiter_shared_across_instances_and_enforces_minimum(tmp_path):
    clock = FakeClock()
    SiteLimiter(tmp_path, clock.now, clock.sleep).run(lambda: None, 0)
    SiteLimiter(tmp_path, clock.now, clock.sleep).run(lambda: None, 0)
    assert clock.waits == [2.0]
    with pytest.raises(RuntimeError):
        SiteLimiter(tmp_path, clock.now, clock.sleep).run(
            lambda: (_ for _ in ()).throw(RuntimeError())
        )
    assert clock.waits == [2.0, 2.0]


@pytest.mark.parametrize(
    "policy,url,allowed,delay",
    [
        ("User-agent: *\nDisallow: /search/", source_url("x"), False, 2),
        ("User-agent: *\nDisallow: /\nAllow: /search/", source_url("x"), True, 2),
        ("User-agent: *\nDisallow: /*?query=*", source_url("x"), False, 2),
        (
            "User-agent: *\nDisallow: /\n"
            "User-agent: SoftlineResearchBaseline\nAllow: /\nCrawl-delay: 4",
            source_url("x"),
            True,
            4,
        ),
    ],
)
def test_robots_rules(policy, url, allowed, delay):
    assert robots_policy(policy, url) == (allowed, delay)


def test_robots_html_error_fails_closed(tmp_path):
    client, calls, _ = capture(tmp_path, (200, HTML, {}), b"<html>upstream error</html>")
    assert client.get("query")["status"] == "unavailable_robots"
    assert len(calls) == 1


def test_parser_is_conservative_and_distinguishes_genuine_empty():
    assert parse_results(b'<a href="/random/">Navigation</a>') == (
        "unavailable_parse",
        [],
    )
    assert parse_results("Ничего не найдено".encode()) == ("unavailable_parse", [])
    empty = '<div class="search-results-empty">Ничего не найдено</div>'
    assert parse_results(empty.encode()) == ("ok", [])
    assert parse_results(HTML + b"SmartCaptcha") == ("unavailable_captcha", [])


@pytest.mark.parametrize(
    "html",
    [
        '<html><script>var empty = "Ничего не найдено";</script><div>upstream error</div></html>',
        '<div class="search-results-empty"><script>"Ничего не найдено"</script></div>',
        '<div class="search-results-empty" hidden>Ничего не найдено</div>',
        '<div aria-hidden="true"><div class="search-no-results">Ничего не найдено</div></div>',
        '<template><div class="search-no-results">Ничего не найдено</div></template>',
        "<style>/* Ничего не найдено */</style>",
    ],
)
def test_hidden_or_unstructured_empty_text_is_not_evidence(html):
    assert parse_results(html.encode()) == ("unavailable_parse", [])


def test_robots_bom_preserves_search_denial():
    policy = "\ufeffUser-agent: *\nDisallow: /search/\n"
    assert robots_policy(policy, source_url("новый запрос")) == (False, 2.0)


@pytest.mark.parametrize(
    "response,first_status",
    [
        ((200, b"SmartCaptcha", {}), "unavailable_captcha"),
        ((429, b"slow down", {}), "unavailable_http_429"),
    ],
)
def test_queued_dispatch_observes_stop_written_by_first_capture(tmp_path, response, first_status):
    day = tmp_path / DATE[:10]
    day.mkdir()
    policy = b"User-agent: *\nAllow: /\n"
    (day / "robots.txt").write_bytes(policy)
    (day / "robots.json").write_text(
        json.dumps(
            {
                "http_status": 200,
                "sha256": digest(policy),
                "source_url": SITE + "/robots.txt",
                "fetched_at": DATE,
            }
        )
    )
    barrier, first_done = threading.Barrier(2), threading.Event()
    calls = []

    class QueuedLimiter(SiteLimiter):
        def run(self, action, interval=2):
            barrier.wait(timeout=5)
            if self.queued:
                assert first_done.wait(timeout=5)
            return super().run(action, interval)

    def transport(url):
        calls.append(url)
        assert not (day / "site-stopped.json").exists()
        return response

    def worker(query):
        limiter = QueuedLimiter(tmp_path, lambda: 100, lambda seconds: None)
        limiter.queued = query == "synthetic-second"
        try:
            return Capture(tmp_path, transport, lambda: DATE, limiter).get(query)
        finally:
            if not limiter.queued:
                first_done.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        records = list(pool.map(worker, ["synthetic-first", "synthetic-second"]))
    assert [r["status"] for r in records] == [first_status, "unavailable_stopped"]
    assert calls == [source_url("synthetic-first")]
    assert records[1]["results"] == [] and records[1]["http_status"] is None
    assert records[1]["stopped_by"]["source_url"] == calls[0]


def test_blocking_response_is_persisted_before_limiter_action_returns(tmp_path):
    client, _, _ = capture(tmp_path, (200, b"SmartCaptcha", {}))
    original_run = client.limiter.run
    actions = 0

    def checked_run(action, interval=2):
        def checked_action():
            nonlocal actions
            result = action()
            actions += 1
            if actions == 2:  # First action fetched robots; second dispatched search.
                stop = json.loads((tmp_path / DATE[:10] / "site-stopped.json").read_text())
                assert stop["status"] == "unavailable_captcha"
            return result

        return original_run(checked_action, interval)

    client.limiter.run = checked_run
    assert client.get("synthetic")["status"] == "unavailable_captcha"


def test_mapping_exact_unique_only():
    rows = [
        {"name": "  Exact Name ", "product_key": None},
        {"name": "Exact Nam", "product_key": None},
        {"name": "Ambiguous", "product_key": None},
    ]
    catalog = [
        {"name": "exact name", "product_key": "software:1"},
        {"name": "Ambiguous", "product_key": "software:2"},
        {"name": "Ambiguous", "product_key": "software:3"},
    ]
    assert [r["product_key"] for r in map_names(rows, catalog)] == [
        "software:1",
        None,
        None,
    ]


def test_import_html_and_cli_json_preserve_external_provenance(tmp_path):
    saved = tmp_path / "synthetic.html"
    saved.write_bytes(HTML)
    record = import_saved(
        saved,
        query="synthetic",
        source_url=source_url("synthetic"),
        fetched_at=DATE,
        saved_by="synthetic-test",
        root=tmp_path / "cache",
    )
    assert record["status"] == "ok" and record["provenance"] == "manual_import"
    assert record["saved_by"] == "synthetic-test" and record["fetched_at"] == DATE
    assert record["robots"]["decision"] == "offline_manual_import_no_request"
    assert record["http_status"] is None
    assert record["sha256"] == digest(HTML)
    saved = tmp_path / "synthetic.json"
    saved.write_text(json.dumps(record["results"]))
    command = [
        sys.executable,
        str(ROOT / "scripts/import_baseline.py"),
        str(saved),
        "--query",
        "synthetic",
        "--source-url",
        source_url("synthetic"),
        "--fetched-at",
        DATE,
        "--saved-by",
        "synthetic-test",
        "--cache",
        str(tmp_path / "cli"),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    imported = json.loads(result.stdout)
    assert imported["results"] == record["results"]
    assert imported["robots"]["allowed"] is None


@pytest.mark.parametrize(
    "date,url,by",
    [
        ("2026-11-26", source_url("q"), "tester"),
        (DATE, source_url("different"), "tester"),
        (DATE, "https://example.com/search/?query=q", "tester"),
        (DATE, source_url("q"), ""),
    ],
)
def test_import_rejects_missing_or_mismatched_provenance(tmp_path, date, url, by):
    saved = tmp_path / "synthetic.html"
    saved.write_bytes(HTML)
    with pytest.raises(ValueError):
        import_saved(
            saved,
            query="q",
            source_url=url,
            fetched_at=date,
            saved_by=by,
            root=tmp_path,
        )


def test_import_captcha_and_no_overwrite(tmp_path):
    saved = tmp_path / "synthetic.html"
    saved.write_text("SmartCaptcha")
    kwargs = dict(
        query="q",
        source_url=source_url("q"),
        fetched_at=DATE,
        saved_by="synthetic-test",
        root=tmp_path,
    )
    assert import_saved(saved, **kwargs)["status"] == "unavailable_captcha"
    with pytest.raises(FileExistsError):
        import_saved(saved, **kwargs)


def test_csv_frozen_test_selection_and_cli_stop(tmp_path, monkeypatch, capsys):
    path = tmp_path / "queries.csv"
    path.write_text("query,split\nnovel,test\ntrain,dev\nnovel,test\nsecond,test\n")
    assert read_queries(path) == ["novel", "second"]
    spec = importlib.util.spec_from_file_location(
        "capture_cli", ROOT / "scripts/capture_baseline.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    client, calls, _ = capture(tmp_path / "cache", (429, b"slow", {}))
    monkeypatch.setattr(module, "Capture", lambda root: client)
    monkeypatch.setattr(sys, "argv", ["capture", "--queries", str(path)])
    assert module.main() == 2
    summary = json.loads(capsys.readouterr().out)
    assert summary["planned"] == 2 and summary["recorded"] == 1 and summary["missing"] == 2
    assert len(calls) == 2


def test_committed_dated_actual_record_is_denial_not_results():
    record = json.loads((FIXTURES / "server-denied.json").read_text())
    assert record["status"] == "unavailable_robots" and record["results"] == []
    assert record["provenance"] == "automated"
    assert record["robots"]["sha256"] == digest((FIXTURES / "robots.txt").read_bytes())
    assert record["fetched_at"].startswith("2026-11-26")


def test_capture_cli_replays_offline_from_other_cwd(tmp_path):
    date = datetime.now(UTC).isoformat()
    record = {
        "query": "synthetic",
        "fetched_at": date,
        "source_url": source_url("synthetic"),
        "status": "unavailable_robots",
        "results": [],
        "robots": {"allowed": False},
        "provenance": "synthetic_test",
    }
    target = cache_path(tmp_path / "data/baseline", "synthetic", date[:10])
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(record))
    # No socket can be opened even if a regression accidentally misses the cache.
    wrapper = (
        "import runpy,socket,sys; "
        "socket.socket.connect=lambda *a,**k: sys.exit('network forbidden in offline test'); "
        "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            wrapper,
            str(ROOT / "scripts/capture_baseline.py"),
            "--query",
            "synthetic",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=dict(os.environ, SEARCH_PROJECT_ROOT=str(tmp_path)),
        check=False,
    )
    assert result.returncode == 2
    assert json.loads(result.stdout)["statuses"] == {"synthetic": "unavailable_robots"}
