"""Summarize completed browser observations without treating padding as relevance."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = ["group:121231", "group:391338", "group:3761", "group:22268", "group:306539",
            None, "group:46421", "group:414326", "group:437421", "group:165034"]


def main():
    result = {}
    screen_lines = ["# Captured screens", "", "External images were blocked by QA; APIs are real.",
                    "No synthetic catalogue or website response was supplied.", ""]
    for scope, folder in [("fixture", HERE), ("full", HERE / "full")]:
        report = json.loads((folder / "live-observations.json").read_text())
        flows = report["flows"]
        checks = []
        for i, row in enumerate(flows[:10]):
            keys = [card["product_key"] for card in row["results"]]
            passed = (set(keys[:4]) == {"group:173614", "group:173615", "group:442025",
                                       "group:444870"} if i == 5 else keys[0] == EXPECTED[i])
            checks.append({"query": row["query"], "passed": passed, "top_four": keys[:4]})
        result[scope] = {
            "checked_head": report["checked_head"], "population": report["population"],
            "screens": len(report["screenshots"]), "nonempty_searches": len(flows),
            "official": checks,
            "minimum_distinct_keys": min(len({r["product_key"] for r in f["results"]})
                                         for f in flows),
            "all_have_sections_and_reasons": all(
                c["section"] and c["explanation"] for f in flows for c in f["results"]),
            "page_errors": report["page_errors"],
            "overflow_screens": [s["file"] for s in report["screenshots"]
                                 if s.get("horizontal_overflow")],
            "server_reaped": report["server_reaped"],
            "listener_connect_errno": report["listener_connect_errno"],
        }
        for screen in report["screenshots"]:
            path = folder / screen["file"]
            screen_lines.append(f'- [{scope}: {screen["query"]!r}, {screen["mode"]}]'
                                f'({path.relative_to(HERE)})')
    reports = json.loads((HERE / "report-observations.json").read_text())
    result["reports"] = {"screens": len(reports["screenshots"]),
                         "page_errors": reports["page_errors"],
                         "overflow": [s["file"] for s in reports["screenshots"]
                                      if s.get("horizontal_overflow")]}
    for screen in reports["screenshots"]:
        screen_lines.append(f'- [{screen["query"]}]({screen["file"]})')
    result["inspector_followup"] = json.loads((HERE / "inspector-mobile.json").read_text())
    for label in ("inspector-mobile-viewport", "inspector-desktop-viewport"):
        screen_lines.append(f'- [{label}]({label}.png)')
    result["screenshot_sha256"] = {
        str(path.relative_to(HERE)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(HERE.rglob("*.png"))
    }
    (HERE / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    (HERE / "screens.md").write_text("\n".join(screen_lines) + "\n")
    print({k: {a: b for a, b in v.items() if a != "official"}
           for k, v in result.items() if k != "screenshot_sha256"})


if __name__ == "__main__":
    main()
