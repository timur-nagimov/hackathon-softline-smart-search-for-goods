"""Synthetic offline row validation; no website quality claim is made here."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import capture_baseline as capture  # noqa: E402
from scripts.import_baseline import import_saved  # noqa: E402

DATE = "2026-11-26T10:09:08+00:00"
QUERY = "synthetic Ω archive / 備份"
NAME = "Synthetic Ω archive — резерв 🗄️"
URL = capture.SITE + "/synthetic/архив/?edition=Ω&lang=日本語"
ROW = {"name": NAME, "url": URL, "product_key": None}


def imported(tmp_path, rows=None, products=()):
    saved = tmp_path / "synthetic.json"
    saved.write_text(json.dumps([ROW] if rows is None else rows, ensure_ascii=False))
    root = tmp_path / "cache"
    record = import_saved(
        saved, query=QUERY, source_url=capture.source_url(QUERY), fetched_at=DATE,
        saved_by="synthetic-row-regression", root=root, products=products,
    )
    return root, record


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def run_cli(root, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("Cache replay must not dispatch transport or limiter")

    class NoRequests:
        run = staticmethod(forbidden)

    client = capture.Capture(root, transport=forbidden, now=lambda: DATE, limiter=NoRequests())
    monkeypatch.setattr(capture, "Capture", lambda root: client)
    monkeypatch.setattr(sys, "argv", ["capture", "--query", QUERY, "--cache", str(root)])
    code = capture.main()
    return client, code, json.loads(capsys.readouterr().out)


INVALID_ROWS = [
    {},
    *[{k: v for k, v in ROW.items() if k != field} for field in ROW],
    *[dict(ROW, name=value) for value in (None, "", " \t\u2003\n", 7, False, [], {})],
    *[dict(ROW, url=value) for value in (
        None, "", " \t", 7, False, [], {}, "/relative/", "//store.softline.ru/a/",
        "http://store.softline.ru/a/", "https://example.org/a/",
        "https://store.softline.ru.evil.test/a/", "https://store.softline.ru@evil.test/a/",
        "https://[broken/",
    )],
    *[dict(ROW, product_key=value) for value in ("", " \u2003", 7, False, [], {})],
]


@pytest.mark.parametrize("row", INVALID_ROWS)
def test_a1_cli_rejects_malformed_cached_rows(tmp_path, monkeypatch, capsys, row):
    root, record = imported(tmp_path)
    target = capture.cache_path(root, QUERY, DATE[:10])
    # Keep the original intact and hash-verifiable; damage only the cached row.
    record["results"] = [ROW, row]
    capture.write_json(target, record)
    before = snapshot(root)
    client, code, report = run_cli(root, monkeypatch, capsys)
    assert code == 2
    assert report["available"] == 0 and report["missing"] == 1
    assert report["statuses"] == {QUERY: "unavailable_provenance"}
    assert "result" in report["diagnostics"][QUERY].lower()
    assert client.get(QUERY)["results"] == []
    assert snapshot(root) == before


@pytest.mark.parametrize("key", [None, "group:Ω-83", "url:" + URL])
def test_a2_unicode_observations_preserve_mapping(tmp_path, monkeypatch, capsys, key):
    products = [] if key is None else [{"name": NAME, "product_key": key}]
    root, record = imported(tmp_path, products=products)
    before = snapshot(root)
    client, code, report = run_cli(root, monkeypatch, capsys)
    assert code == 0 and report["available"] == 1 and report["missing"] == 0
    assert report["statuses"] == {QUERY: "ok"} and report["diagnostics"] == {}
    replay = client.get(QUERY)
    assert replay == record
    assert replay["results"] == [dict(ROW, product_key=key)]
    assert snapshot(root) == before


def test_a2_valid_observed_empty_remains_available(tmp_path, monkeypatch, capsys):
    root, record = imported(tmp_path, rows=[])
    before = snapshot(root)
    client, code, report = run_cli(root, monkeypatch, capsys)
    assert code == 0 and report["available"] == 1 and report["missing"] == 0
    assert report["statuses"] == {QUERY: "ok"} and report["diagnostics"] == {}
    assert client.get(QUERY) == record and record["results"] == []
    assert snapshot(root) == before
