"""Inventory T-1587 evidence, including image hashes and child-server cleanup."""

import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    inventory = {"walks": {}, "reports": {}, "ledger": {}}
    for scope in ("fixture", "full"):
        report = json.loads((HERE / f"{scope}-observations.json").read_text())
        assert report["server_reaped"] and report["listener_connect_errno"] != 0
        assert not report["page_errors"], report["page_errors"]
        for screen in report["screenshots"]:
            path = HERE / screen["file"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == screen["sha256"]
        inventory["walks"][scope] = {
            "screens": len(report["screenshots"]),
            "flows": len(report["flows"]),
            "suggestions": len(report["suggestions"]),
            "page_errors": report["page_errors"],
            "overflow": [s["file"] for s in report["screenshots"]
                         if s["horizontal_overflow"]],
            "server_reaped": report["server_reaped"],
            "listener_connect_errno": report["listener_connect_errno"],
        }
    report = json.loads((HERE / "report-observations.json").read_text())
    for screen in report["screens"]:
        assert hashlib.sha256((HERE / screen["file"]).read_bytes()).hexdigest() == (
            screen["sha256"]
        )
    inventory["reports"] = {
        "screens": len(report["screens"]),
        "page_errors": report["page_errors"],
        "overflow": [s["file"] for s in report["screens"] if s["horizontal_overflow"]],
    }
    site = json.loads((HERE / "site-observations.json").read_text())
    assert site["server_reaped"] and site["listener_connect_errno"] != 0
    assert not site["page_errors"]
    for screen in site["flows"]:
        assert hashlib.sha256((HERE / screen["file"]).read_bytes()).hexdigest() == (
            screen["sha256"]
        )
    inventory["site"] = {
        "screens": len(site["flows"]),
        "server_reaped": site["server_reaped"],
        "listener_connect_errno": site["listener_connect_errno"],
    }
    status = (ROOT / "docs/STATUS.md").read_text()
    rows = re.findall(r"^\| ([^|]+) \| (working|broken|missing) \|", status, re.M)
    assert len(rows) >= 114
    for number in range(1, 20):
        assert any(name.strip() == f"AC-{number}" for name, _ in rows)
    inventory["ledger"] = {
        "rows": len(rows),
        **{state: sum(row[1] == state for row in rows)
           for state in ("working", "broken", "missing")},
    }
    inventory["images"] = len(list(HERE.glob("*.jpg")))
    (HERE / "artifact-verification.json").write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(inventory, ensure_ascii=False))


if __name__ == "__main__":
    main()
