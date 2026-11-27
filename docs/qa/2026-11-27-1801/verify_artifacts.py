"""Verify this audit's artifacts, scope and cleanup; no product tests are added."""

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
expected = [
    "office2019-browser-diagnostic.json",
    "fixture-observations.json",
    "fixture-agent-observations.json",
    "replay-agent-observations.json",
    "events-agent-observations.json",
    "full-observations.json",
    "full-agent-observations.json",
    "report-observations.json",
]
reports = {}
files = set()
for name in expected:
    report = json.loads((HERE / name).read_text())
    screenshots = report.get("screenshots", report.get("screens", []))
    assert screenshots, name
    assert not report["page_errors"], (name, report["page_errors"])
    if "server_reaped" in report:
        assert report["server_reaped"] and report["listener_connect_errno"] != 0, name
    for shot in screenshots:
        path = HERE / shot["file"]
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        assert actual == shot["sha256"], path
        files.add(shot["file"])
    reports[name] = {
        "checked_head": report.get("checked_head"),
        "screens": len(screenshots),
        "flows": len(report.get("flows", report.get("runs", []))),
        "overflow": [s["file"] for s in screenshots if s.get("horizontal_overflow")],
        "server_reaped": report.get("server_reaped"),
        "listener_connect_errno": report.get("listener_connect_errno"),
    }
assert files == {p.name for p in HERE.glob("*.jpg")}

status = (ROOT / "docs/STATUS.md").read_text()
rows = [
    line.split(" | ")
    for line in status.splitlines()
    if any(f" | {s} | " in line for s in ("working", "broken", "missing"))
]
assert len(rows) == 114
for number in range(1, 20):
    assert any(row[0] == f"| AC-{number}" for row in rows)

scope_base = subprocess.check_output(
    ["git", "merge-base", "HEAD", "origin/main"], cwd=ROOT, text=True
).strip()
changed = subprocess.check_output(
    ["git", "diff", "--name-only", "-z", scope_base], cwd=ROOT, text=True
).rstrip("\0").split("\0")
untracked = subprocess.check_output(
    ["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=ROOT, text=True
).rstrip("\0").split("\0")
for path in changed + untracked:
    if not path:
        continue
    assert path == "docs/STATUS.md" or path == "scripts/demo.sh" or path.startswith("docs/qa/")

result = {
    "reports": reports,
    "unique_screens": len(files),
    "ledger_rows": len(rows),
    "statuses": dict(Counter(row[1] for row in rows)),
    "allowed_paths_only": True,
    "scope_base": scope_base,
    "changed_paths": len(changed),
    "feed": json.loads((HERE / "feed-verification.json").read_text()),
}
(HERE / "artifact-verification.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
