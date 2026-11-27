"""Settling the served catalogue keeps GC on, changes no response and leaks nothing."""

import gc
import json
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

import search.api as api
from search import heap, project_path
from search.agent.tools import CatalogTools
from search.feed import parse_feed

FIXTURE = "tests/fixtures/feed_sample.xml"
REQUESTS = [
    ("/search", {"q": "антивирус кроме Kaspersky"}),
    ("/search", {"q": "kaspersky"}),
    ("/search", {"q": "ьшскщыщае"}),  # «microsoft» typed on the Russian layout
    ("/search", {"q": "Windows Server 2022 Standard на 16 ядер"}),
    ("/search", {"q": "офис для дома на 5 пользователей", "context": "smallwindowsbusiness"}),
    ("/search", {"q": ""}),
    ("/suggest", {"q": "kas"}),
    ("/suggest", {"q": "антив"}),
    ("/suggest", {"q": "ьшскщ"}),
    ("/suggest", {"q": "1с"}),
    ("/suggest", {"q": ""}),
]


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path(FIXTURE))


def _untracked(objects):
    """Objects the cycle detector does not see: gc.get_objects() skips frozen ones."""
    seen = {id(o) for o in gc.get_objects()}
    return [gc.is_tracked(o) and id(o) not in seen for o in objects]


def test_a2_lifespan_settles_once_with_gc_enabled_and_thresholds(products, monkeypatch, tmp_path):
    calls = []
    settle, release = api.settle_long_lived, api.release_long_lived
    monkeypatch.setattr(api, "settle_long_lived", lambda: calls.append("settle") or settle())
    monkeypatch.setattr(api, "release_long_lived", lambda: calls.append("release") or release())
    threshold = gc.get_threshold()
    assert gc.isenabled()
    with TestClient(api.create_app(products=products, baseline_dir=tmp_path)) as client:
        assert calls == ["settle"]
        assert gc.isenabled() and gc.get_threshold() == threshold
        snapshot = client.app.state.products
        assert snapshot and all(_untracked([snapshot, *snapshot]))
        for path, params in REQUESTS:
            assert client.get(path, params=params).status_code == 200
        assert calls == ["settle"]
        assert gc.isenabled() and gc.get_threshold() == threshold
    assert calls == ["settle", "release"]
    assert gc.isenabled() and gc.get_threshold() == threshold
    # Released objects are visible to the cycle detector again.
    assert not any(_untracked([snapshot, *snapshot]))


def test_a2_responses_are_byte_identical_without_settling(products, monkeypatch, tmp_path):
    def responses():
        with TestClient(api.create_app(products=products, baseline_dir=tmp_path)) as client:
            replies = [client.get(path, params=params) for path, params in REQUESTS]
        assert [r.status_code for r in replies] == [200] * len(REQUESTS)
        return [r.content for r in replies]

    settled = responses()
    monkeypatch.setattr(api, "settle_long_lived", lambda: 0)
    monkeypatch.setattr(api, "release_long_lived", lambda: None)
    plain = responses()
    assert settled == plain
    assert any(json.loads(body).get("results") for body in plain[:5])
    assert any(json.loads(body) for body in plain[6:])


# Two complete lifespans in a fresh interpreter, so pytest's own heap is never frozen.
_LIFESPAN_PROBE = """
import gc, json, sys, tempfile, weakref
from fastapi.testclient import TestClient
import search.api as api
import search.suggest
from search import project_path
from search.feed import parse_feed

if "without-release" in sys.argv:
    api.release_long_lived = lambda: None
if "without-suggest-clear" in sys.argv:
    search.suggest.clear_cache = lambda: None
products = parse_feed(project_path(sys.argv[1]))


def cycle():
    with tempfile.TemporaryDirectory() as baseline:
        app = api.create_app(products=products, baseline_dir=baseline)
        with TestClient(app) as client:
            ok = all(
                client.get(path, params={"q": q}).status_code == 200
                for path, q in (("/search", "антивирус кроме Kaspersky"), ("/suggest", "kas"))
            )
            serving = gc.get_freeze_count()
            snapshot = app.state.products
            refs = [weakref.ref(o) for p in snapshot for o in (p, *p.variants)]
        return ok, serving, weakref.ref(app), refs


gc.collect()
baseline_frozen = gc.get_freeze_count()
report = []
for _ in range(int(sys.argv[2])):
    ok, serving, app_ref, refs = cycle()
    gc.collect()
    report.append({
        "ok": ok,
        "frozen_while_serving": serving - baseline_frozen,
        "frozen_after": gc.get_freeze_count() - baseline_frozen,
        "app_alive": app_ref() is not None,
        "snapshot_alive": sum(ref() is not None for ref in refs),
        "snapshot_objects": len(refs),
        "gc_enabled": gc.isenabled(),
        "threshold": list(gc.get_threshold()),
    })
print(json.dumps(report))
"""


def _lifespan_probe(cycles, *flags):
    result = subprocess.run(
        [sys.executable, "-c", _LIFESPAN_PROBE, FIXTURE, str(cycles), *flags],
        capture_output=True, text=True, timeout=300, cwd=project_path("."),
    )
    assert result.returncode == 0, result.stderr[-4000:]
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_a3_two_lifespans_free_app_and_snapshot_in_a_subprocess():
    state = gc.isenabled(), gc.get_threshold(), gc.get_freeze_count()
    cycles = _lifespan_probe(2)
    assert len(cycles) == 2
    for cycle in cycles:
        assert cycle["ok"]
        assert cycle["frozen_while_serving"] > cycle["snapshot_objects"]
        assert cycle["frozen_after"] == 0
        assert not cycle["app_alive"]
        assert cycle["snapshot_objects"] > 0 and cycle["snapshot_alive"] == 0
        assert cycle["gc_enabled"] and cycle["threshold"] == list(state[1])
    # The probe ran elsewhere: this process's collector is exactly as it was.
    assert (gc.isenabled(), gc.get_threshold(), gc.get_freeze_count()) == state


def test_a3_probe_detects_frozen_or_cached_retention():
    # Controls: the same probe sees the leak when either shutdown step is missing.
    [frozen] = _lifespan_probe(1, "without-release")
    assert frozen["ok"] and frozen["app_alive"]
    assert frozen["snapshot_objects"] > 0
    assert frozen["snapshot_alive"] == frozen["snapshot_objects"]
    assert frozen["frozen_after"] > frozen["snapshot_objects"]
    [cached] = _lifespan_probe(1, "without-suggest-clear")
    assert cached["ok"] and not cached["app_alive"] and cached["frozen_after"] == 0
    assert cached["snapshot_alive"] == cached["snapshot_objects"] > 0


def test_nested_settles_stay_frozen_until_the_last_release(products):
    threshold = gc.get_threshold()
    heap.settle_long_lived()
    try:
        heap.settle_long_lived()
        heap.release_long_lived()
        # Another snapshot is still served: its objects stay out of cycle detection.
        assert all(_untracked(products))
    finally:
        heap.release_long_lived()
    assert not any(_untracked(products))
    assert gc.isenabled() and gc.get_threshold() == threshold
    with pytest.raises(RuntimeError, match="without a matching"):
        heap.release_long_lived()


def test_gc_pauses_observes_collections_without_preventing_them():
    before = len(gc.callbacks)
    with heap.gc_pauses() as pauses:
        assert len(gc.callbacks) == before + 1
        gc.collect(0)
        gc.collect()
    assert len(gc.callbacks) == before
    assert [generation for generation, _, _ in pauses] == [0, 2]
    assert all(wall >= 0 and cpu >= 0 for _, wall, cpu in pauses)


def test_measurement_reports_trace_latencies_and_gc_pauses(products):
    tools = CatalogTools(products)
    threshold = list(gc.get_threshold())
    report = heap.measure_search_catalog(
        tools, "антивирус кроме Kaspersky", {"vendors_exclude": ["Kaspersky"]}, calls=4, warm=1,
    )
    measured = [round(call.latency_ms, 3) for call in tools.calls[1:]]
    assert len(tools.calls) == 5 and report["latencies_ms"] == measured
    assert report["settled"] and report["frozen_objects"] > len(products)
    assert report["settle_ms"]["wall"] > 0 and report["settle_ms"]["cpu"] >= 0
    assert report["gc_enabled"] and report["gc_threshold"] == threshold
    assert report["latency_ms"]["max"] == max(measured)
    assert report["latency_ms"]["p95"] == max(measured)  # Nearest rank of four calls.
    assert report["cpu_ms"]["max"] == max(report["cpu_ms_per_call"])
    assert len(report["cpu_ms_per_call"]) == len(report["gc_pause_ms_per_call"]) == 4
    assert set(report["gc"]) == {"0", "1", "2"}
    assert all(
        {"collections", "total_ms", "max_ms", "cpu_total_ms", "cpu_max_ms"} == set(stats)
        for stats in report["gc"].values()
    )
    assert not any(_untracked(products))


def test_measurement_cli_on_a_built_fixture_index(tmp_path):
    from search.build import build_index

    build_index(project_path(FIXTURE), tmp_path / "index")
    result = subprocess.run(
        [sys.executable, "-m", "search.heap", "--index", str(tmp_path / "index"),
         "--calls", "2", "--warm", "1"],
        capture_output=True, text=True, timeout=300, cwd=project_path("."),
    )
    assert result.returncode == 0, result.stderr[-4000:]
    report = json.loads(result.stdout)
    assert report["settled"] and report["calls"] == 2 and len(report["latencies_ms"]) == 2
    assert report["filters"] == {"vendors_exclude": ["Kaspersky"]}
    assert report["products"] == len(parse_feed(project_path(FIXTURE)))
    assert report["gc_enabled"] and len(report["load_average_before"]) == 3


def test_a1_record_names_verified_feed_runnable_commands_and_follow_up():
    record = project_path("docs/heap.md").read_text(encoding="utf-8")
    handoff = project_path("docs/data-handoff.md").read_text(encoding="utf-8")
    sha = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    assert sha in handoff and sha in record
    commands = [
        line.split("python -m search.heap", 1)[1].split()
        for line in record.splitlines() if line.startswith("uv run") and "search.heap" in line
    ]
    assert len(commands) == 2
    parsed = [heap._parser().parse_args(command) for command in commands]
    assert [args.settle for args in parsed] == [False, True]
    assert all(args.calls == 30 and args.query == "антивирус кроме Kaspersky" for args in parsed)
    for heading in ("CPU ms", "wall ms", "p50", "p95", "max", "T-1631"):
        assert heading in record
