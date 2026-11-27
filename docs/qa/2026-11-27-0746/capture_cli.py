"""One-shot user CLI observations, including invalid inputs; no test or tuning."""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    observations = []
    for module, args in [
        ("search.inspect_product", ["--index", "data/index", "--product-key", "missing"]),
        ("search.explore_knowledge", ["--type", "wrong", "--output", str(HERE / "bad.html")]),
        ("search.export_session", ["--index", "data/index", "--query", "", "--output",
                                   str(HERE / "bad-session.html")]),
        ("search.eval", ["--split", "wrong"]),
        ("search.bench", ["--iterations", "0"]),
        ("search.analytics", ["--index", "data/index", "--metrics",
                              str(HERE / "full-metrics.json"), "--output",
                              str(HERE / "mismatched-analytics.html")]),
    ]:
        command = ["uv", "run", "--offline", "--no-sync", "python", "-m", module, *args]
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=90)
        observations.append({"command": command, "exit_code": result.returncode,
                             "stdout": result.stdout, "stderr": result.stderr})
    (HERE / "cli-edges.json").write_text(
        json.dumps(observations, ensure_ascii=False, indent=2) + "\n"
    )
    print([(row["command"][6], row["exit_code"]) for row in observations])


if __name__ == "__main__":
    main()
