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
    live = json.loads((HERE / "live-observations.json").read_text())
    commercial = json.loads((HERE / "commercial-browser-observations.json").read_text())
    refresh = json.loads((HERE / "version-refresh.json").read_text())
    ranked = json.loads((HERE / "ranked-observations.json").read_text())
    images = []
    for screen in (browser["screenshots"] + live["screenshots"] + commercial
                   + refresh["screenshots"]):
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
    live_address = urlsplit(live["base"])
    with socket.socket() as connection:
        connection.settimeout(1)
        live_listener = connection.connect_ex((live_address.hostname, live_address.port))
    refresh_address = urlsplit(refresh["base"])
    with socket.socket() as connection:
        connection.settimeout(1)
        refresh_listener = connection.connect_ex((refresh_address.hostname, refresh_address.port))
    live_card_counts = [len({c["product_key"] for c in flow["results"]}) for flow in live["flows"]]
    check_file = HERE / "check-final.log"
    check_text = check_file.read_text() if check_file.exists() else ""
    project_check = bool(re.search(r"=+ \d+ passed(?:, \d+ warnings?)? in ", check_text))
    project_check = (
        project_check and "FAILED " not in check_text and "All checks passed!" in check_text
    )
    summary = ranked_summary(ranked["queries"])
    refresh_summary = ranked_summary(refresh["flows"])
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
        "live_server_reaped": live["server_reaped"], "live_listener_connect_errno": live_listener,
        "live_flows": len(live["flows"]), "live_minimum_distinct_results": min(live_card_counts),
        "live_http_edges": len(live["http_edges"]), "live_page_errors": live["page_errors"],
        "live_overflow_screens": [s["file"] for s in live["screenshots"]
                                  if s["horizontal_overflow"]],
        "refresh_card_structure": refresh_summary,
        "refresh_server_reaped": refresh["server_reaped"],
        "refresh_listener_connect_errno": refresh_listener,
        "refresh_page_errors": refresh["page_errors"],
        "refresh_overflow_screens": [s["file"] for s in refresh["screenshots"]
                                     if s["horizontal_overflow"]],
        "project_check_latest_passed": project_check,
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
        and live_listener != 0 and live["server_reaped"]
        and bool(live_card_counts) and min(live_card_counts) >= 4
        and not live["page_errors"] and not evidence["live_overflow_screens"]
        and refresh_summary["all_card_structure_checks_pass"]
        and refresh["server_reaped"] and refresh_listener != 0
        and not refresh["page_errors"] and not evidence["refresh_overflow_screens"]
        and summary["all_card_structure_checks_pass"]
        and not empty["all_card_structure_checks_pass"]
        and not failing["all_card_structure_checks_pass"]
        and all(link["exists"] for link in links) and not outside
    )
    evidence["ready_to_submit"] = evidence["artifact_checks_pass"] and project_check
    (HERE / "artifact-verification.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    if not evidence["ready_to_submit"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
