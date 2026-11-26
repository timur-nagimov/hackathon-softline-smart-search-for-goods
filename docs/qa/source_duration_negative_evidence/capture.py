"""Capture tiny synthetic public-entry evidence, without changing test verdicts.

Run from the checkout: uv run --offline --no-sync python
docs/qa/source_duration_negative_evidence/capture.py
"""

import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
BASE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    namespace = runpy.run_path(str(ROOT / "tests/test_source_duration_negative_evidence.py"))
    evidence = {
        "scope": "Synthetic source-duration audit; no original-feed or full-feed claims",
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "source_hashes": {str(path.relative_to(ROOT)): digest(path) for path in (
            ROOT / "src/search/rank.py", ROOT / "src/search/api.py",
            ROOT / "src/search/understand.py", ROOT / "src/search/feed.py",
            ROOT / "src/search/build.py", BASE / "cases.json", BASE / "synthetic-feed.xml",
            ROOT / "tests/test_source_duration_negative_evidence.py",
        )},
        "cases": namespace["CASES"],
        "outcomes": [],
    }
    with tempfile.TemporaryDirectory(prefix="negative-duration-") as temporary:
        def mktemp(name):
            path = Path(temporary) / name
            path.mkdir()
            return path

        catalogue = namespace["catalogue"].__wrapped__(SimpleNamespace(mktemp=mktemp))
        evidence["raw_products"] = [p.to_dict() for p in catalogue[0]]
        for mode in ("memory", "fts", "http-memory", "http-fts"):
            generator = namespace["entry"].__wrapped__(SimpleNamespace(param=mode), catalogue)
            entry = next(generator)
            for case in namespace["CASES"]:
                outcome = entry(case)
                try:
                    namespace["check_outcome"](case, outcome)
                except AssertionError:
                    passed = False
                else:
                    passed = True
                evidence["outcomes"].append({
                    "case_id": case["id"], "entry": mode, "passed_strict_oracle": passed,
                    "actual": outcome,
                })
            try:
                next(generator)
            except StopIteration:
                pass
            else:
                raise AssertionError("entry fixture did not finish")
    evidence["summary"] = {
        "outcomes": len(evidence["outcomes"]),
        "passed": sum(row["passed_strict_oracle"] for row in evidence["outcomes"]),
        "failed": sum(not row["passed_strict_oracle"] for row in evidence["outcomes"]),
    }
    (BASE / "observed.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(evidence["summary"]))


if __name__ == "__main__":
    main()
