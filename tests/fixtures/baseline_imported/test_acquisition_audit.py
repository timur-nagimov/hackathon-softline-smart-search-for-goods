"""Audit missing evidence; offline policy replays are not website captures."""

import csv
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts import capture_baseline  # noqa: E402

HERE = Path(__file__).resolve().parent
AUDIT = json.loads((HERE / "audit.json").read_text())


def test_a1_missing_inventory_exactly_covers_frozen_test_split():
    corpus = ROOT / "data/eval/queries.csv"
    assert hashlib.sha256(corpus.read_bytes()).hexdigest() == AUDIT["corpus_sha256"]
    with corpus.open(newline="") as stream:
        expected = [r for r in csv.DictReader(stream) if r["split"] == "test"]
    inventory = HERE / "missing-test-queries.csv"
    assert hashlib.sha256(inventory.read_bytes()).hexdigest() == AUDIT["inventory_sha256"]
    with inventory.open(newline="") as stream:
        missing = list(csv.DictReader(stream))
    assert [(r["query_id"], r["query"]) for r in missing] == [
        (r["query_id"], r["query"]) for r in expected
    ]
    assert len({r["query"] for r in missing}) == AUDIT["missing_test_responses"] == 169
    for row in missing:
        url = urlsplit(row["source_url"])
        assert (url.scheme, url.netloc, url.path) == (
            "https", "store.softline.ru", "/search/"
        )
        assert parse_qs(url.query) == {"query": [row["query"]]}
        assert row["evidence_status"] == "missing_not_supplied"
        assert row["mapping_status"] == "not_verified_no_snapshot_or_index"
    assert AUDIT["usable_test_responses"] == AUDIT["verified_product_mappings"] == 0
    assert AUDIT["minimum_shortfall"] == AUDIT["minimum_required"] == 100
    assert AUDIT["ac9_complete"] is False
    assert AUDIT["imported_records"] == []


def test_a1_real_capture_entry_point_reports_missing_for_entire_cohort(
    tmp_path, monkeypatch, capsys
):
    """Replay the genuine saved robots policy; forbid every transport call."""
    evidence = ROOT / "tests/fixtures/baseline"
    denied = json.loads((evidence / "server-denied.json").read_text())
    policy = (evidence / "robots.txt").read_bytes()
    assert hashlib.sha256(policy).hexdigest() == denied["robots"]["sha256"]
    day = denied["fetched_at"][:10]
    folder = tmp_path / day
    folder.mkdir()
    (folder / "robots.txt").write_bytes(policy)
    (folder / "robots.json").write_text(json.dumps(denied["robots"]))

    def forbidden_transport(url):
        raise AssertionError(f"Offline acquisition audit attempted network: {url}")

    client = capture_baseline.Capture(
        tmp_path, transport=forbidden_transport, now=lambda: denied["fetched_at"]
    )
    monkeypatch.setattr(capture_baseline, "Capture", lambda root: client)
    monkeypatch.setattr(sys, "argv", [
        "capture_baseline.py", "--queries", str(ROOT / "data/eval/queries.csv"),
        "--cache", str(tmp_path),
    ])
    assert capture_baseline.main() == 2
    report = json.loads(capsys.readouterr().out)
    assert report["planned"] == report["recorded"] == report["missing"] == 169
    assert report["available"] == 0
    assert set(report["statuses"].values()) == {"unavailable_robots"}
    # A punctuation/transliteration variant outside the acquisition cohort also
    # observes the same policy; it is not counted as an extra frozen query.
    novel = client.get("неизвестный сервер №17 / backup?!")
    assert novel["status"] == "unavailable_robots"
    assert novel["results"] == [] and novel["http_status"] is None


def test_a2_screenshot_explicitly_absent_and_not_substituted_by_denial():
    # This immutable audit predates authorized acquisition. Its absence finding
    # describes that snapshot, while genuine_site checks the later live capture.
    assert hashlib.sha256((HERE / "audit.json").read_bytes()).hexdigest() == (
        "eae87c49471ff7cc89be550305078b31f429b30a86c8d2ca64f9d5adba9b281b"
    )
    assert AUDIT["audited_at"] == "2026-11-26"
    assert AUDIT["audited_by"] == "agent:A-1025"
    screenshot = AUDIT["screenshot"]
    assert screenshot["status"] == "absent"
    assert screenshot["query"] == "сервер" and screenshot["split"] == "dev"
    assert screenshot["content_inspected"] is False
    assert screenshot["fetched_at"] is screenshot["saved_by"] is screenshot["sha256"] is None
    assert screenshot["original_path"] == "docs/assets/server-before.png"
    assert screenshot["verified_path"] == "docs/assets/server-before-verified.png"
    assert AUDIT["imported_records"] == []
    with (HERE / "missing-test-queries.csv").open(newline="") as stream:
        inventory = list(csv.DictReader(stream))
    assert len(inventory) == AUDIT["missing_test_responses"] == 169
    assert {row["evidence_status"] for row in inventory} == {"missing_not_supplied"}
    with (ROOT / "data/eval/queries.csv").open(newline="") as stream:
        row = next(r for r in csv.DictReader(stream) if r["query"] == "сервер")
    assert row["split"] == "dev"
    denied = json.loads((ROOT / "tests/fixtures/baseline/server-denied.json").read_text())
    assert denied["source_url"] == screenshot["source_url"]
    assert denied["status"] == "unavailable_robots"
    assert denied["http_status"] is None and denied["robots"]["allowed"] is False
    assert AUDIT["html_selector_verification"] == "not_verified_no_genuine_saved_page"
