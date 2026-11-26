"""Record real entry-point results without overwriting shared generated reports."""

import hashlib
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
UV = ["uv", "run", "--offline", "--no-sync", "python"]


def main():
    qa = str(HERE.relative_to(ROOT))
    empty = HERE / "empty-audit-control.csv"
    empty.write_text((ROOT / "data/eval/queries.csv").read_text().splitlines()[0] + "\n")
    commands = {
        "bad-port": ["bash", "scripts/demo.sh", "--port", "0"],
        "smoke": ["bash", "scripts/demo.sh", "--smoke", "--port", "8127"],
        "fixture-build": UV + ["-m", "search.build", "tests/fixtures/feed_sample.xml",
                               "--output", "data/qa-fixture-index"],
        "full-build": UV + ["-m", "search.build", "data/feed.xml",
                            "--output", "data/qa-full-build"],
        "eval": UV + ["-m", "search.eval", "--split", "test", "--latency-samples", "10",
                      "--output", qa + "/current-metrics.md",
                      "--json-output", qa + "/current-metrics.json"],
        "analytics": UV + ["-m", "search.analytics", "--metrics", qa + "/current-metrics.json",
                           "--output", qa + "/current-analytics.html"],
        "catalog": UV + ["-m", "search.catalog_audit", "--index", "data/index"],
        "effect": UV + ["-m", "search.effect", "--index", "data/index"],
        "readme": UV + ["scripts/update_readme_metrics.py", "--check"],
        "eval-empty": UV + ["-m", "search.eval", "--queries", str(empty),
                            "--output", qa + "/must-not-exist.md",
                            "--json-output", qa + "/must-not-exist.json"],
        "eval-wrong-split": UV + ["-m", "search.eval", "--split", "nonsense"],
        "analytics-mismatch": UV + ["-m", "search.analytics", "--index", "data/qa-fixture-index",
                                    "--output", qa + "/mismatch-must-not-exist.html"],
        "bench": UV + ["-m", "search.bench", "--iterations", "5", "--warmup", "1",
                       "--output", qa + "/full-bench.json"],
    }
    report = {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "commands": {}, "artifacts": {}}
    for name, command in commands.items():
        start = time.monotonic()
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1200)
        (HERE / f"cli-{name}.log").write_text(result.stdout + result.stderr)
        report["commands"][name] = {"command": command, "exit": result.returncode,
                                     "elapsed_seconds": time.monotonic() - start}
        (HERE / "cli-observations.json").write_text(json.dumps(report, indent=2) + "\n")
        print(name, result.returncode, flush=True)
    for name in ["README.md", "docs/pitch.md", "reports/metrics.md", "reports/metrics.json",
                 "reports/analytics.html", "data/eval/queries.csv", "data/eval/challenge.csv",
                 "tests/fixtures/feed_sample.xml"]:
        path = ROOT / name
        report["artifacts"][name] = {"exists": path.is_file(), "bytes": path.stat().st_size,
                                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    report["full_build_metadata"] = json.loads(
        (ROOT / "data/qa-full-build/metadata.json").read_text())
    report["negative_outputs_absent"] = all(not (HERE / name).exists() for name in (
        "must-not-exist.md", "must-not-exist.json", "mismatch-must-not-exist.html"))
    (HERE / "cli-observations.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
