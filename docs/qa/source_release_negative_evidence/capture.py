"""Record tiny synthetic public responses; exit nonzero for a strict oracle failure."""

import argparse
import hashlib
import json
import platform
import runpy
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from search import project_path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path,
                        help="New output only; historical records are immutable")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Refusing to overwrite historical output")
    test_path = project_path("tests/test_source_release_negative_evidence.py")
    suite = runpy.run_path(str(test_path))
    records = []
    siblings = []
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        root = Path(temp)
        for item in suite["CASES"]:
            for entry in suite["ENTRY_POINTS"]:
                knowledge = root / (item["id"] + "-" + entry)
                knowledge.mkdir()
                row = suite["observe"](item, entry, knowledge)
                row["passes_independent_oracle"] = row["actual"] in item["allowed"]
                records.append(row)
        for dimension in ("version", "year"):
            for recommendation in (False, True):
                knowledge = root / f"{dimension}-{recommendation}"
                knowledge.mkdir()
                row = suite["observe_siblings"](dimension, knowledge,
                                                recommendation=recommendation)
                row["passes_independent_oracle"] = (
                    row["selected"]["selected_sku"] == row["expected_selected_sku"]
                )
                siblings.append(row)
    production = ["src/search/" + name + ".py" for name in (
        "rank", "normalize", "understand", "api", "models", "recommend", "context",
    )]
    payload = {
        "captured_at": datetime.now(UTC).isoformat(), "synthetic": True,
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "hostname": platform.node(), "python": platform.python_version(),
        "test_sha256": digest(test_path), "capture_sha256": digest(Path(__file__)),
        "production_sha256": {p: digest(project_path(p)) for p in production},
        "case_inputs_sha256": hashlib.sha256(json.dumps(
            suite["CASES"], ensure_ascii=False, sort_keys=True,
        ).encode()).hexdigest(),
        "records": records, "sibling_records": siblings,
        "limitations": [
            "Synthetic cases, not observations from the original feed.",
            "No live server, full feed, benchmark or canonical check is used.",
            "Context preserves the query verdict; its profile has no release/year field.",
            "Recommendation evaluates replacement identity; source release is not transferred.",
            "Direct SKU evidence omits interpretation; the oracle retains the expected constraint.",
        ],
    }
    all_rows = records + siblings
    payload["summary"] = {
        "source_cases": len(suite["CASES"]), "checks": len(all_rows),
        "passed": sum(row["passes_independent_oracle"] for row in all_rows),
        "failed": sum(not row["passes_independent_oracle"] for row in all_rows),
    }
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(payload["summary"]))
    return int(payload["summary"]["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
