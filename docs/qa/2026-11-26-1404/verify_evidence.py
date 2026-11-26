"""One-shot QA artifact inventory, not an added product test or quality evaluator."""

import json
import re
import socket
import struct
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def ranked_summary(cases):
    """No observations, or a failing observation, must never imply success."""
    valid = [
        len({c["product_key"] for c in case["cards"]}) >= 4
        and all(c.get("section") and c.get("explanation") for c in case["cards"])
        and all(c["selected_price_and_url_match"] for c in case["cards"])
        for case in cases
    ]
    return {
        "observations": len(cases), "all_card_structure_checks_pass": bool(valid) and all(valid),
    }


def main():
    ledger = (ROOT / "docs/STATUS.md").read_text()
    previous = (HERE / "STATUS-before-T1140.txt").read_text()
    pattern = r"^\| ([^|]+) \| (working|broken|missing) \|"
    rows = re.findall(pattern, ledger, re.M)
    old_rows = re.findall(pattern, previous, re.M)
    browser = json.loads((HERE / "demo-observations.json").read_text())
    ranked = json.loads((HERE / "ranked-observations.json").read_text())
    images = []
    for screen in browser["screenshots"]:
        data = (HERE / screen["file"]).read_bytes()
        images.append({
            "file": screen["file"], "valid_png": data[:8] == b"\x89PNG\r\n\x1a\n",
            "dimensions": list(struct.unpack(">II", data[16:24])), "bytes": len(data),
        })
    links = []
    for document in (ROOT / "docs/STATUS.md", HERE / "README.md"):
        for target in re.findall(r"\]\(([^)]+)\)", document.read_text()):
            if not target.startswith(("https:", "http:", "#")):
                links.append({"document": str(document.relative_to(ROOT)), "target": target,
                              "exists": (document.parent / target.split("#")[0]).exists()})
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", "origin/main"], cwd=ROOT, text=True
    ).splitlines()
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, text=True
    ).splitlines()
    outside = [p for p in changed + untracked if not (
        p == "docs/STATUS.md" or p == "scripts/demo.sh" or p.startswith("docs/qa/")
    )]
    address = next(line.split("http://", 1)[1] for line in browser["startup"] if "http://" in line)
    listener = urlsplit("http://" + address)
    with socket.socket() as connection:
        connection.settimeout(1)
        listener_result = connection.connect_ex((listener.hostname, listener.port))
    summary = ranked_summary(ranked["queries"])
    empty = ranked_summary([])
    failing = ranked_summary([{"cards": []}])
    evidence = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "requirement_rows": len(rows), "statuses": dict(Counter(status for _, status in rows)),
        "all_previous_requirement_names_retained": {r[0] for r in rows} == {r[0] for r in old_rows},
        "all_thirteen_acceptance_ids": all(any(name == f"AC-{n}" for name, _ in rows)
                                           for n in range(1, 14)),
        "screenshots": images, "http_requests": len(browser["responses"]),
        "server_exit": browser["server_exit"], "listener_connect_errno": listener_result,
        "ranked_card_structure": summary,
        "empty_observation_control": empty, "failing_observation_control": failing,
        "links": links, "outside_owned_authored_paths": outside,
        "limits": "Card structure/price/URL agreement does not establish selected-SKU compliance. "
                  "Manual observations are not frozen-test quality or HTTP latency metrics.",
    }
    evidence["artifact_checks_pass"] = (
        bool(rows) and evidence["all_previous_requirement_names_retained"]
        and evidence["all_thirteen_acceptance_ids"] and bool(images)
        and all(p["valid_png"] for p in images) and listener_result != 0
        and summary["all_card_structure_checks_pass"]
        and not empty["all_card_structure_checks_pass"]
        and not failing["all_card_structure_checks_pass"]
        and all(link["exists"] for link in links) and not outside
    )
    (HERE / "artifact-verification.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    if not evidence["artifact_checks_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
