"""Audit regression controls. Browser execution is an explicit one-shot, not a test server."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("live_audit", ROOT / "scripts/audit_live_demo.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def synthetic_complete():
    """Synthetic report-validator control, never catalogue/browser evidence."""
    return {
        "flows": [
            {"layout": layout, "query": q, "cards_ok": True}
            for layout in ("desktop", "mobile")
            for q in audit.QUERIES
        ],
        **{
            key: [{}, {}]
            for key in ("licence", "site", "escape", "latest_query", "suggestion_selection")
        },
        "browser_closed": True,
        "server_closed": True,
        "port_refuses_connection": True,
    }


@pytest.mark.parametrize("damage", ["empty", "failed", "duplicate", "cleanup", "phase", "js"])
def test_a2_empty_failing_rerun_cannot_reuse_success(damage):
    data = synthetic_complete()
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
    for change in data["licence"]:
        assert change["before"]["price"] != change["after"]["price"]
        assert change["before"]["link"] != change["after"]["link"]
        assert change["chosen_variant"]["url"] == change["after"]["link"]
    for site in data["site"]:
        assert site["query"] == "astra linux"
        assert site["baseline"]["status"].startswith("unavailable")
    assert all(row.get("status", 200) == 200 for row in data["responses"])
