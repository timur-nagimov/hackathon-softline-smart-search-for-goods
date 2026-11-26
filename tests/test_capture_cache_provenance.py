"""Synthetic offline observations exercise the public capture entry points."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import capture_baseline as capture  # noqa: E402
from scripts.import_baseline import import_saved  # noqa: E402

DATE = "2026-11-26T23:17:42+03:00"
QUERY = "синтетический сервер №93 / backup?!"


def imported(tmp_path, body=b"[]", suffix=".json", products=()):
    saved = tmp_path / ("synthetic" + suffix)
    saved.write_bytes(body)
    root = tmp_path / "cache"
    record = import_saved(
        saved,
        query=QUERY,
        source_url=capture.source_url(QUERY),
        fetched_at=DATE,
        saved_by="synthetic-provenance-test",
        root=root,
        products=products,
    )
    return root, record


def offline(root):
    def forbidden(*args, **kwargs):
        pytest.fail("Cached evidence must never trigger transport or the site limiter")

    class NoRequests:
        run = staticmethod(forbidden)

    return capture.Capture(root, transport=forbidden, now=lambda: DATE, limiter=NoRequests())


def run_cli(root, monkeypatch, capsys):
    client = offline(root)
    monkeypatch.setattr(capture, "Capture", lambda root: client)
    monkeypatch.setattr(sys, "argv", ["capture", "--query", QUERY, "--cache", str(root)])
    code = capture.main()
    return code, json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_a1_cli_rejects_lost_original_and_preserves_cache(tmp_path, monkeypatch, capsys, damage):
    root, record = imported(tmp_path)
    target = capture.cache_path(root, QUERY, DATE[:10])
    before = target.read_bytes()
    raw = target.parent / record["raw_path"]
    if damage == "missing":
        raw.unlink()
    else:
        raw.write_bytes(b'[ {"name":"changed synthetic observation"} ]')
    code, report = run_cli(root, monkeypatch, capsys)
    assert code == 2
    assert report["available"] == 0 and report["missing"] == 1
    assert report["statuses"] == {QUERY: "unavailable_provenance"}
    assert report["diagnostics"][QUERY]
    assert target.read_bytes() == before


@pytest.mark.parametrize("body,suffix", [
    (b"[]", ".json"),
    ('<div class="search-no-results">Ничего не найдено</div>'.encode(), ".html"),
])
def test_a1_cli_preserves_valid_observed_empty(tmp_path, monkeypatch, capsys, body, suffix):
    root, record = imported(tmp_path, body, suffix)
    assert offline(root).get(QUERY) == record
    code, report = run_cli(root, monkeypatch, capsys)
    assert code == 0
    assert report["available"] == 1 and report["missing"] == 0
    assert report["statuses"] == {QUERY: "ok"}


@pytest.mark.parametrize("body", [b"null", b"[]", b"false", b"42", b"{", b"\xff"])
def test_a1_malformed_cache_is_explicitly_unavailable(tmp_path, monkeypatch, capsys, body):
    target = capture.cache_path(tmp_path, QUERY, DATE[:10])
    target.parent.mkdir(parents=True)
    target.write_bytes(body)
    code, report = run_cli(tmp_path, monkeypatch, capsys)
    assert code == 2 and report["available"] == 0
    assert report["statuses"] == {QUERY: "unavailable_provenance"}
    assert target.read_bytes() == body


@pytest.mark.parametrize("field,value", [
    ("query", "another synthetic query"),
    ("source_url", capture.source_url("another synthetic query")),
    ("source_url", "https://example.org/search/?query=" + QUERY),
    ("source_url", ["invalid URL type"]),
    ("fetched_at", "2026-11-25T12:00:00Z"),
    ("fetched_at", "2026-11-26"),
    ("fetched_at", "2026-11-26T12:00:00"),
    ("fetched_at", "invalid date"),
    ("fetched_at", None),
    ("sha256", "0" * 64),
    ("sha256", None),
    ("raw_path", None),
    ("results", None),
    ("provenance", "unknown"),
    ("saved_by", " "),
])
def test_a2_cli_rejects_unproven_identity(tmp_path, monkeypatch, capsys, field, value):
    root, record = imported(tmp_path)
    record[field] = value
    capture.write_json(capture.cache_path(root, QUERY, DATE[:10]), record)
    code, report = run_cli(root, monkeypatch, capsys)
    assert code == 2 and report["available"] == 0 and report["missing"] == 1
    assert report["statuses"] == {QUERY: "unavailable_provenance"}
    assert report["diagnostics"][QUERY]


@pytest.mark.parametrize("location", ["absolute", "traversal", "symlink", "directory"])
def test_a2_unsafe_raw_original_is_unavailable(tmp_path, location):
    root, record = imported(tmp_path)
    target = capture.cache_path(root, QUERY, DATE[:10])
    outside = root / "outside.json"
    outside.write_bytes(b"[]")  # The correct hash alone cannot prove a safe location.
    if location == "absolute":
        record["raw_path"] = str((target.parent / record["raw_path"]).resolve())
    elif location == "traversal":
        record["raw_path"] = "../outside.json"
    elif location == "symlink":
        link = target.parent / "linked.json"
        link.symlink_to(outside)
        record["raw_path"] = link.name
    else:
        record["raw_path"] = "."
    capture.write_json(target, record)
    replay = offline(root).get(QUERY)
    assert replay["status"] == "unavailable_provenance" and replay["results"] == []
    assert replay["provenance_error"]


@pytest.mark.parametrize("mapped", [False, True])
def test_a2_observed_rows_keep_acquisition_and_mapping_status(
    tmp_path, monkeypatch, capsys, mapped
):
    name = "Synthetic unmapped / импорт"
    body = json.dumps([{"name": name, "url": capture.SITE + "/synthetic/93/"}]).encode()
    products = [{"name": name, "product_key": "group:93"}] if mapped else ()
    root, record = imported(tmp_path, body, products=products)
    replay = offline(root).get(QUERY)
    assert replay == record and replay["status"] == "ok"
    assert replay["results"][0]["product_key"] == ("group:93" if mapped else None)
    code, report = run_cli(root, monkeypatch, capsys)
    assert code == 0 and report["available"] == 1 and report["missing"] == 0
