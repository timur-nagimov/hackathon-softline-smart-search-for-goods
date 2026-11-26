"""One-shot tiny synthetic public-entry audit; no feed, installs or listeners."""

import argparse
import importlib.util
import json
import subprocess
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEST = ROOT / "tests/test_source_capacity_negative_evidence.py"
spec = importlib.util.spec_from_file_location("negative_capacity_audit", TEST)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("observations.json")
    )
    output = parser.parse_args().output
    if output.exists():
        raise FileExistsError(f"Preserve historical evidence; choose a new --output: {output}")
    rows = []
    for witness in audit.CASES:
        for entry in ("search", "selection", "context"):
            observation = audit.observe(witness, entry)
            try:
                audit.assert_expected(observation)
            except AssertionError:
                observation["verdict"] = "FAIL"
            else:
                observation["verdict"] = "PASS"
            rows.append(observation)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    sources = ["src/search/rank.py", "src/search/api.py", "src/search/context.py",
               "src/search/understand.py", "src/search/models.py"]
    report = {
        "scope": "Entirely synthetic; no original feed or full-catalogue claims.",
        "source_revision": revision,
        "source_sha256": {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in sources},
        "test_sha256": sha256(TEST.read_bytes()).hexdigest(),
        "command": "uv run --offline --no-sync python "
                   "docs/qa/source_capacity_negative_evidence/record.py",
        "observations": rows,
        "counts": {verdict: sum(row["verdict"] == verdict for row in rows)
                   for verdict in ("PASS", "FAIL")},
    }
    with output.open("x") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"revision": revision, "counts": report["counts"]}))
    for row in rows:
        print(row["case"]["id"], row["entry"], row["actual_status"], row["verdict"])


if __name__ == "__main__":
    main()
