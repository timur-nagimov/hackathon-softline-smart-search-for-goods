"""One-shot acceptance artifact verification; does not run or replace project tests."""

import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    ledger = (ROOT / "docs/STATUS.md").read_text()
    rows = [line.split("|")[1:4] for line in ledger.splitlines()
            if re.search(r"\| (working|broken|missing) \|", line)]
    names = {row[0].strip() for row in rows}
    for i in range(1, 20):
        assert f"AC-{i}" in names
    for i in range(1, 9):
        assert any(name.startswith(f"F{i}") for name in names)
    for i in range(1, 12):
        assert any(name.startswith(f"F9.{i} ") for name in names)
    assert len(rows) == 114
    assert len(names) == len(rows)
    summary = json.loads((HERE / "summary.json").read_text())
    post_merge = json.loads((HERE / "post-merge-observations.json").read_text())
    assert post_merge["server_reaped"] and post_merge["listener_connect_errno"] != 0
    assert not post_merge["page_errors"]
    assert not any(shot["horizontal_overflow"] for shot in post_merge["screenshots"])
    screenshots = summary["screenshot_sha256"] | {
        shot["file"]: shot["sha256"] for shot in post_merge["screenshots"]}
    assert len(screenshots) == 215 + 14
    assert set(screenshots) == {str(p.relative_to(HERE)) for p in HERE.rglob("*.png")}
    for name, expected in screenshots.items():
        payload = (HERE / name).read_bytes()
        assert payload.startswith(b"\x89PNG\r\n\x1a\n")
        assert hashlib.sha256(payload).hexdigest() == expected
    for scope in ("fixture", "full"):
        data = summary[scope]
        assert all(row["passed"] for row in data["official"])
        assert data["nonempty_searches"] == 72
        assert data["minimum_distinct_keys"] >= 4
        assert data["all_have_sections_and_reasons"]
        assert data["server_reaped"] and data["listener_connect_errno"] != 0
        assert not data["page_errors"] and not data["overflow_screens"]
    assert not summary["reports"]["page_errors"]
    assert summary["reports"]["overflow"] == ["product-evidence-mobile.png"]
    mobile = summary["inspector_followup"]
    assert mobile["document_width"] == 603 and mobile["viewport"] == 390
    assert mobile["desktop"] == {"viewport": 1280, "document_width": 1280}
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", "origin/main"], cwd=ROOT, text=True
    ).splitlines()
    assert all(name == "docs/STATUS.md" or name.startswith("docs/qa/")
               or name == "scripts/demo.sh" for name in changed)
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", ledger):
        assert (ROOT / "docs" / target).exists(), target
    checks = [json.loads((HERE / f"{name}.json").read_text())
              for name in ("check-after-T1443", "check-after-T1347", "check-after-T1465")]
    for check in checks:
        assert check["runs"] == 1 and not check["filtered"]
        assert check["exit_code"] == 0 and check["ruff"] == "All checks passed!"
        assert check["passed"] == check["collected"] > 0
    final_check = checks[-1]
    result = {"requirements": len(rows), "statuses": dict(Counter(r[1].strip() for r in rows)),
              "screenshots": len(screenshots),
              "nonempty_searches": 144 + len(post_merge["flows"]),
              "all_official_checks_pass": True, "all_demo_servers_reaped": True,
              "authored_paths_owned": True, "tracked_changed_paths": len(changed),
              "canonical_check": (f"exit {final_check['exit_code']}; {final_check['passed']} "
                                  f"passed; {final_check['wall_seconds']:.3f}s wall at "
                                  f"{final_check['head'][:7]}")}
    (HERE / "artifact-verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    main()
