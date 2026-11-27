"""Print a compact per-flow table from a T-1522 walkthrough observation file."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

report = json.loads((HERE / f"{sys.argv[1]}-observations.json").read_text())
for flow in report["flows"]:
    top = "; ".join(f"{c['name'][:38]}[{(c.get('section') or '')[:12]}"
                    f"{'' if c.get('relevant') else ',irr'}]" for c in flow["top4"])
    print(f"{flow['label'][:44]:44} {flow['http_status']} {flow['intent']} "
          f"n={flow['result_count']}/{flow['distinct_keys']} rel={flow['relevant_count']} "
          f"rec={len(flow['recommendations'])} | {top}")
    if flow["constraints"]:
        print(f"{'':44} constraints={flow['constraints']} excluded={flow['excluded']}")
    if flow["http_status"] != 200 or not flow["visible_cards"]:
        print(f"{'':44} status_text={flow['status_text'][:140]!r}")
for row in report["suggestions"]:
    print("suggest", row["prefix"], row["http_status"], row["visible"], row["options"],
          row["queries"][:2], row["categories"][:2], row["products"][:3])
for edge in report["http_edges"]:
    print("edge", edge["path"], edge["status"], edge["body"][:90].replace("\n", " "))
