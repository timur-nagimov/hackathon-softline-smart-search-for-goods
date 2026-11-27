"""Verify this audit's real artifacts; not a product test or quality threshold."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    reports = {}
    for scope in ("fixture", "full", "post-merge", "retry"):
        report = json.loads((HERE / f"{scope}-observations.json").read_text())
        assert report["server_reaped"] and report["listener_connect_errno"] != 0
        assert not report["page_errors"]
        for shot in report["screenshots"]:
            assert digest(HERE / shot["file"]) == shot["sha256"]
        reports[scope] = {
            "screens": len(report["screenshots"]), "flows": len(report["flows"]),
            "server_reaped": report["server_reaped"],
            "listener_connect_errno": report["listener_connect_errno"],
            "page_errors": report["page_errors"],
        }
        if scope == "retry":
            assert not any(shot["horizontal_overflow"] for shot in report["screenshots"])
            pasted = report["paste_edit"]["value"]
            assert len(pasted) == 1000 and pasted.startswith("HEAD") and pasted.endswith("tail")
            assert report["paste_edit"]["notice"]
    report = json.loads((HERE / "report-observations.json").read_text())
    for shot in report["screens"]:
        assert digest(HERE / shot["file"]) == shot["sha256"]
    reports["reports"] = {"screens": len(report["screens"]), "errors": report["page_errors"]}
    rows = [line.split(" | ") for line in (ROOT / "docs/STATUS.md").read_text().splitlines()
            if " | working | " in line or " | broken | " in line or " | missing | " in line]
    assert len(rows) >= 114
    reports["ledger"] = {key: sum(row[1] == key for row in rows)
                         for key in ("working", "broken", "missing")}
    reports["ledger"]["rows"] = len(rows)
    for number in range(1, 20):
        assert any(row[0] == f"| AC-{number}" for row in rows)
    reports["feed"] = {
        "sha256": digest(ROOT / "data/feed.xml"),
        "independently_expected":
        "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148",
        "expected_source": "docs/data-handoff.md",
        "regular_consumer_owned_file": not (ROOT / "data/feed.xml").is_symlink(),
    }
    assert reports["feed"]["sha256"] == reports["feed"]["independently_expected"]
    (HERE / "artifact-verification.json").write_text(json.dumps(reports, indent=2) + "\n")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
