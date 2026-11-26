"""One-shot QA observations; synthetic metrics are not catalogue quality scores."""

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.metrics import evaluate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    rows = [{
        "query_id": "synthetic", "answerable": True,
        "expected_product_keys": "expected", "intent": "product",
    }]
    response = {
        "results": [
            {"product_key": key, "relevant": False}
            for key in ["expected", "padding-2", "padding-3", "padding-4"]
        ],
        "understanding": {"intent": "product"},
    }
    cases = {}
    cases["expected_only_in_fallback"] = evaluate(rows, {"synthetic": response})
    response["results"][0]["relevant"] = True
    cases["strict_expected"] = evaluate(rows, {"synthetic": response})
    for card in response["results"]:
        del card["relevant"]
    cases["unflagged_baseline"] = evaluate(rows, {"synthetic": response})
    cases["website_unavailable"] = evaluate(rows, {"synthetic": None})
    modules = ["rank", "suggest", "api", "eval", "analytics", "bench",
               "recommend", "badges", "catalog_audit", "effect"]
    paths = ["README.md", "docs/pitch.md", "reports/metrics.md", "reports/analytics.html",
             "web/index.html", "web/app.js", "web/style.css"]
    audit = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "captured_at": datetime.now(UTC).isoformat(),
        "synthetic_metric_observations": cases,
        "module_files": {name: (ROOT / f"src/search/{name}.py").exists() for name in modules},
        "artifact_files": {name: (ROOT / name).exists() for name in paths},
        "commercial_observations": {
            name: len(json.loads((ROOT / f"knowledge/{name}.json").read_text()))
            for name in ["promos", "prices"]
        },
        "first_parent_since_last_demo": subprocess.check_output(
            ["git", "log", "--first-parent", "--oneline", "b1ab3d7..origin/main"],
            cwd=ROOT, text=True,
        ),
    }
    (HERE / "integration-audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps({name: value["aggregate"] for name, value in cases.items()}, indent=2))


if __name__ == "__main__":
    main()
