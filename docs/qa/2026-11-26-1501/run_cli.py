"""Record actual CLI exit codes, commands and outputs for the current audit."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    commands = {
        "bad-port": ["bash", "scripts/demo.sh", "--port", "0"],
        "fixture-build": ["uv", "run", "--offline", "--no-sync", "python", "-m", "search.build",
                          "tests/fixtures/feed_sample.xml", "--output", "data/qa-fixture-index"],
        "full-build": ["uv", "run", "--offline", "--no-sync", "python", "-m", "search.build",
                       "data/feed.xml", "--output", "data/qa-full-build"],
        "eval": ["uv", "run", "--offline", "--no-sync", "python", "-m", "search.eval",
                 "--split", "test"],
        "analytics": ["uv", "run", "--offline", "--no-sync", "python", "-m", "search.analytics"],
        "catalog": ["uv", "run", "--offline", "--no-sync", "python", "-m",
                    "search.catalog_audit", "--index", "data/index"],
        "effect": ["uv", "run", "--offline", "--no-sync", "python", "-m", "search.effect",
                   "--index", "data/index"],
    }
    report = {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "commands": {}, "artifacts": {}}
    for name, command in commands.items():
        start = time.monotonic()
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=600)
        (HERE / f"cli-{name}.log").write_text(result.stdout + result.stderr)
        report["commands"][name] = {"command": command, "exit": result.returncode,
                                     "elapsed_seconds": time.monotonic() - start}
        print(name, result.returncode, flush=True)
    for name in ["README.md", "docs/pitch.md", "reports/metrics.md", "reports/analytics.html",
                 "data/eval/queries.csv", "tests/fixtures/feed_sample.xml"]:
        path = ROOT / name
        report["artifacts"][name] = {"exists": path.is_file()}
        if path.is_file():
            report["artifacts"][name].update(bytes=path.stat().st_size,
                                             sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    report["full_build_metadata"] = json.loads(
        (ROOT / "data/qa-full-build/metadata.json").read_text())
    (HERE / "cli-observations.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
