"""Synthetic offline cache controls; none are genuine website observations."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.capture_baseline import Capture, cache_path, source_url  # noqa: E402
from scripts.import_baseline import import_saved  # noqa: E402
from search.metrics import evaluate  # noqa: E402

QUERY = "synthetic cache audit / сервер №17"
DATE = "2026-11-26T12:00:00+00:00"


def imported(tmp_path, body=b"[]", date=DATE):
    saved = tmp_path / "synthetic.json"
    saved.write_bytes(body)
    root = tmp_path / "cache"
    record = import_saved(
        saved, query=QUERY, source_url=source_url(QUERY), fetched_at=date,
        saved_by="synthetic-audit-control", root=root,
    )
    return root, record


def offline(root, date=DATE):
    def forbidden(url):
        pytest.fail(f"Offline integrity audit attempted transport: {url}")

    return Capture(root, transport=forbidden, now=lambda: date)


def assert_rejected_or_unavailable(client):
    # Explicit rejection or an unavailable record are both valid contracts.
    # Neither may turn unproven input into a quality observation.
    try:
        record = client.get(QUERY)
    except ValueError:
        return
    assert record["status"].startswith("unavailable_")
    assert record["results"] == []


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_a1_missing_or_hash_contradictory_original_is_not_available(tmp_path, damage):
    root, record = imported(tmp_path)
    original = root / DATE[:10] / record["raw_path"]
    if damage == "missing":
        original.unlink()
    else:
        original.write_bytes(b'[ {"name": "different synthetic observation"} ]')
    assert_rejected_or_unavailable(offline(root))


@pytest.mark.parametrize("field,value", [
    ("query", "another query sharing the cache filename"),
    ("source_url", source_url("another query")),
    ("fetched_at", "2026-11-25T12:00:00+00:00"),
])
def test_a1_duplicate_or_mismatched_cached_identity_is_not_available(tmp_path, field, value):
    root, record = imported(tmp_path)
    record[field] = value
    cache_path(root, QUERY, DATE[:10]).write_text(json.dumps(record))
    assert_rejected_or_unavailable(offline(root))


@pytest.mark.parametrize("body", [b'{"status":', b"null", b"[]"])
def test_a1_malformed_cache_document_does_not_become_zero_results(tmp_path, body):
    target = cache_path(tmp_path, QUERY, DATE[:10])
    target.parent.mkdir(parents=True)
    target.write_bytes(body)
    assert_rejected_or_unavailable(offline(tmp_path))


@pytest.mark.parametrize("body", [b"[", b"null", b"{}", b'[null]', b'[{"name":"x"}]'])
def test_a1_malformed_import_creates_no_observation(tmp_path, body):
    with pytest.raises(ValueError):
        imported(tmp_path, body)
    assert not cache_path(tmp_path / "cache", QUERY, DATE[:10]).exists()


def test_a1_explicit_empty_import_replays_as_observed_not_unavailable(tmp_path):
    root, record = imported(tmp_path)
    assert record["status"] == "ok" and record["results"] == []
    assert offline(root).get(QUERY) == record
    row = {"query_id": "audit", "answerable": True, "expected_product_keys": "group:17"}
    report = evaluate([row], {"audit": record})
    assert report["aggregate"]["counts"]["observed"] == 1
    assert report["aggregate"]["empty_rate"] == 1
    assert report["aggregate"]["hit_at_1"] == 0


def test_a1_unknown_mapping_is_acquired_but_not_product_quality_evidence(tmp_path):
    body = b'[{"name":"Synthetic unmapped","url":"https://store.softline.ru/audit/"}]'
    root, record = imported(tmp_path, body)
    replay = offline(root).get(QUERY)
    assert replay == record and replay["status"] == "ok"
    assert len(replay["results"]) == 1 and replay["results"][0]["product_key"] is None
    # Do not remove the unknown row and silently score the remaining list as empty.
    row = {"query_id": "audit", "answerable": True, "expected_product_keys": "group:17"}
    with pytest.raises(ValueError, match="product_key"):
        evaluate([row], {"audit": replay})


def test_a2_public_cli_rejects_missing_original_without_network(tmp_path):
    date = datetime.now(UTC).isoformat()
    root, record = imported(tmp_path, date=date)
    (root / date[:10] / record["raw_path"]).unlink()
    wrapper = (
        "import runpy,socket,sys; "
        "socket.socket.connect=lambda *a,**k: sys.exit('network forbidden in audit'); "
        "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
    )
    result = subprocess.run(
        [sys.executable, "-c", wrapper, str(ROOT / "scripts/capture_baseline.py"),
         "--query", QUERY, "--cache", str(root)],
        capture_output=True, text=True, check=False,
    )
    assert "network forbidden" not in result.stderr
    assert result.returncode == 2, (result.stdout, result.stderr)
    report = json.loads(result.stdout)
    assert report["available"] == 0 and report["missing"] == 1
    assert report["statuses"] == {QUERY: "unavailable_provenance"}
    assert report["diagnostics"] == {
        QUERY: "Cached raw original is missing or is not a regular file",
    }
