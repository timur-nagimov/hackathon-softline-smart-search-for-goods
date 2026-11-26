"""Audit regression controls. Browser execution is an explicit one-shot, not a test server."""

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("live_audit", ROOT / "scripts/audit_live_demo.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def archived_complete():
    """Load unchanged historical observations; mutations below are validator controls."""
    return json.loads((ROOT / "docs/audits/live-demo-flows/real-run/evidence.json").read_text())


@pytest.mark.parametrize("recording", ["real-run", "20261126T1453Z-follow-up"])
@pytest.mark.parametrize(
    "phase", ["licence", "site", "escape", "latest_query", "suggestion_selection"]
)
@pytest.mark.parametrize("row_index", [0, 1])
@pytest.mark.parametrize("malformed", [None, 73, 2.5, "unrecorded", [], ["desktop"], False])
def test_a1_malformed_phase_rows_are_incomplete(recording, phase, row_index, malformed):
    """Synthetic row damage must not inherit either recorded run's success."""
    path = ROOT / "docs/audits/live-demo-flows" / recording / "evidence.json"
    data = json.loads(path.read_text())
    data[phase][row_index] = malformed
    data["summary"] = {"complete": True, "flow_count": 30, "cards_pass": 30}
    original = copy.deepcopy(data)

    summary = audit.summarize(data)

    assert summary["complete"] is False
    assert summary["flow_count"] == summary["cards_pass"] == 30
    assert any(
        f"{phase}[{row_index}]" in error and "expected object" in error
        for error in summary["invalid_observations"]
    )
    assert "cleanup complete: False" in audit.render_report(data)
    assert data == original


@pytest.mark.parametrize("recording", ["real-run", "20261126T1453Z-follow-up"])
def test_a2_recorded_complete_summaries_are_unchanged(recording):
    path = ROOT / "docs/audits/live-demo-flows" / recording / "evidence.json"
    data = json.loads(path.read_text())
    original = copy.deepcopy(data)
    assert audit.summarize(data) == {
        "flow_count": 30,
        "cards_pass": 30,
        "complete": True,
        "invalid_observations": [],
    }
    assert data == original


def test_a2_recorded_empty_failed_run_remains_incomplete():
    path = (
        ROOT / "docs/audits/live-demo-flows/20261126T1452Z-failed-sandbox/evidence.json"
    )
    data = json.loads(path.read_text())
    data["summary"] = {"complete": True, "flow_count": 30, "cards_pass": 30}
    summary = audit.summarize(data)
    assert summary["complete"] is False
    assert summary["flow_count"] == summary["cards_pass"] == 0
    assert any("run error:" in error for error in summary["invalid_observations"])
    assert "checks: 0/0" in audit.render_report(data)


@pytest.mark.parametrize("damage", ["empty", "failed", "duplicate", "cleanup", "phase", "js"])
def test_a2_empty_failing_rerun_cannot_reuse_success(damage):
    data = archived_complete()
    assert audit.summarize(data)["complete"]
    if damage == "empty":
        data["flows"] = []
    elif damage == "failed":
        data["error"] = "Synthetic browser failure"
    elif damage == "duplicate":
        data["flows"][0] = copy.deepcopy(data["flows"][1])
    elif damage == "cleanup":
        data["server_closed"] = False
    elif damage == "phase":
        data["site"] = []
    else:
        data["page_errors"] = ["Synthetic JavaScript failure"]
    data["summary"] = {"complete": True}  # stale conclusion must be ignored
    assert not audit.summarize(data)["complete"]
    assert "cleanup complete: False" in audit.render_report(data)


def test_a1_a2_archived_real_entry_evidence():
    data = json.loads((ROOT / "docs/audits/live-demo-flows/real-run/evidence.json").read_text())
    assert audit.summarize(data)["complete"], data.get("error")
    assert data["mocked_api_responses"] is False
    assert data["population"]["products"] > 12000
    assert data["input_hashes"] == audit.EXPECTED_HASHES
    for flow in data["flows"]:
        assert len(flow["cards"]) >= 4
        assert len({c["key"] for c in flow["cards"]}) == len(flow["cards"])
        assert all(c["reason"] and c["section"] for c in flow["cards"])
        if flow["query"] == "astra linux":
            assert flow["cards"][0]["key"] == "group:121231"
            assert len(flow["recommendations"]) >= 3
            assert flow["recommendations_visible"]
            for relation in flow["recommendations"]:
                assert relation["source"] in flow["recommendations_dom"]
                assert relation["date"] in flow["recommendations_dom"]
        if flow["query"] == audit.QUERIES[-1]:
            assert all("Популярное" in card["section"] for card in flow["cards"])
        if flow["query"] == "365":
            assert any(
                not badge["hidden"] and "Акция" in badge["text"]
                for badge in flow["cards"][0]["badges"]
            )
    for change in data["licence"]:
        assert change["before"]["price"] != change["after"]["price"]
        assert change["before"]["link"] != change["after"]["link"]
        assert change["chosen_variant"]["url"] == change["after"]["link"]
    for site in data["site"]:
        assert site["query"] == "astra linux"
        assert site["baseline"]["status"].startswith("unavailable")
    assert all(row.get("status", 200) == 200 for row in data["responses"])
    assert not data["page_errors"]
    assert not data["network_images_loaded"]
    assert data["external_aborted"]
    assert all(row["type"] == "image" for row in data["external_aborted"])


def test_a2_report_cli_recomputes_stale_summary(tmp_path):
    data = archived_complete()
    data["flows"] = []
    data["summary"] = {"complete": True, "flow_count": 30, "cards_pass": 30}
    evidence = tmp_path / "evidence.json"
    evidence.write_text(json.dumps(data))
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/audit_live_demo.py"),
            "--render-evidence",
            str(evidence),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 1
    summary = json.loads(result.stdout)["summary"]
    assert summary["complete"] is False
    assert summary["flow_count"] == summary["cards_pass"] == 0
    assert summary["invalid_observations"]
    assert "checks: 0/0" in (tmp_path / "report.md").read_text()


@pytest.mark.parametrize(
    "phase", ["licence", "site", "escape", "latest_query", "suggestion_selection"]
)
@pytest.mark.parametrize(
    "damage",
    ["empty_records", "duplicate_layout", "wrong_layout", "missing_layout", "missing_phase"],
)
def test_a1_phase_contents_and_layouts(phase, damage):
    data = archived_complete()
    if damage == "empty_records":
        data[phase] = [{}, {}]
    elif damage == "duplicate_layout":
        data[phase][1] = copy.deepcopy(data[phase][0])
    elif damage == "wrong_layout":
        data[phase][0]["layout"] = "tablet"
    elif damage == "missing_layout":
        del data[phase][0]["layout"]
    else:
        del data[phase]
    summary = audit.summarize(data)
    assert not summary["complete"]
    assert any(phase in e for e in summary["invalid_observations"])
    assert "cleanup complete: False" in audit.render_report(data)


@pytest.mark.parametrize(
    "damage", ["empty_cards", "duplicate_key", "missing_reason", "wrong_layout", "cached_false"]
)
def test_a1_card_observations_override_flags(damage):
    data = archived_complete()
    if damage == "empty_cards":
        for flow in data["flows"]:
            flow["cards"] = []
            assert flow["cards_ok"] is True
    elif damage == "duplicate_key":
        data["flows"][0]["cards"][1]["key"] = data["flows"][0]["cards"][0]["key"]
    elif damage == "missing_reason":
        del data["flows"][0]["cards"][0]["reason"]
    elif damage == "wrong_layout":
        data["flows"][0]["layout"] = "tablet"
    else:
        for flow in data["flows"]:
            flow["cards_ok"] = False
        assert audit.summarize(data)["complete"]
        return
    summary = audit.summarize(data)
    assert not summary["complete"]
    assert summary["invalid_observations"]
    if damage == "empty_cards":
        assert summary["cards_pass"] == 0


@pytest.mark.parametrize(
    "damage",
    [
        "price",
        "url",
        "sku",
        "identity",
        "before_flow",
        "unchanged",
        "selected_query",
        "site_query",
        "latest_identity",
        "escape_false",
    ],
)
def test_a1_mismatched_phase_observations(damage):
    data = archived_complete()
    change = data["licence"][0]
    if damage == "price":
        change["chosen_variant"]["price"] += 1
    elif damage == "url":
        change["after"]["link"] = change["before"]["link"]
    elif damage == "sku":
        change["chosen_variant"]["sku"] += "9"
    elif damage == "identity":
        change["after"]["key"] = "group:306539"
    elif damage == "before_flow":
        change["before"]["reason"] = "Unrecorded observation"
    elif damage == "unchanged":
        change["after"] = copy.deepcopy(change["before"])
        change["chosen_variant"] = copy.deepcopy(change["initial_variant"])
    elif damage == "selected_query":
        data["suggestion_selection"][0]["query"] = "other"
    elif damage == "site_query":
        data["site"][0]["query"] = "anydesk"
    elif damage == "latest_identity":
        data["latest_query"][0]["first"] = "group:306539"
    else:
        data["escape"][0]["closed"] = False
    summary = audit.summarize(data)
    assert not summary["complete"]
    assert summary["invalid_observations"]


def test_a1_intact_history_retains_supported_conclusion():
    data = archived_complete()
    summary = audit.summarize(data)
    assert summary == {
        "flow_count": 30,
        "cards_pass": 30,
        "complete": True,
        "invalid_observations": [],
    }


def test_a1_all_placeholder_phases_reject_historical_success():
    data = archived_complete()
    for phase in ("licence", "site", "escape", "latest_query", "suggestion_selection"):
        data[phase] = [{}, {}]
    summary = audit.summarize(data)
    assert summary["cards_pass"] == 30
    assert not summary["complete"]
    assert all(
        any(phase in e for e in summary["invalid_observations"])
        for phase in ("licence", "site", "escape", "latest_query", "suggestion_selection")
    )


def test_a2_fresh_real_licence_cards_match_original_response_and_manifest():
    folder = ROOT / "docs/audits/live-demo-flows/20261126T1453Z-follow-up"
    data = json.loads((folder / "evidence.json").read_text())
    assert audit.summarize(data)["complete"], audit.summarize(data)["invalid_observations"]
    assert data["population"] == {"products": 12538, "variants": 136040}
    assert data["input_hashes"] == audit.EXPECTED_HASHES
    assert "#1824" in data["input_handoff"]
    assert data["mocked_api_responses"] is False
    assert data["network_images_loaded"] is False
    assert data["date_utc"].startswith("2026-11-26T")
    assert data["source_hashes"]
    assert len(data["head"]) == 40 and len(data["audit_sha256"]) == 64
    assert all(len(value) == 64 for value in data["source_hashes"].values())
    manifest = json.loads((folder / "artifact-hashes.json").read_text())
    for filename, expected in manifest.items():
        assert audit.sha(folder / filename) == expected, filename
    assert {row["layout"] for row in data["licence"]} == {"desktop", "mobile"}
    for row in data["licence"]:
        raw = folder / row["original_response"]
        response = json.loads(raw.read_bytes())
        product = response["results"][0]
        assert product["product_key"] == row["before"]["key"] == row["after"]["key"]
        assert product["selected_sku"] == row["initial_variant"]["sku"]
        assert row["initial_variant"] in product["variants"]
        assert row["chosen_variant"] in product["variants"]
        assert audit.variant_matches(row["before"], row["initial_variant"])
        assert audit.variant_matches(row["after"], row["chosen_variant"])
        observed = [
            r
            for r in data["responses"]
            if r.get("layout") == row["layout"] and r.get("sha256") == audit.sha(raw)
        ]
        assert observed
        assert all(
            r["status"] == 200 and r["body_source"].startswith("original_browser_response")
            for r in observed
        )
        for state in ("before", "after"):
            screenshot = folder / row["screenshots"][state]
            assert screenshot.name in manifest
            assert screenshot.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            assert screenshot.stat().st_size > 10000
    assert all(
        data[key] is True for key in ("browser_closed", "server_closed", "port_refuses_connection")
    )
