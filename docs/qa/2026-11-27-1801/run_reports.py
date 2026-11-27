"""Resume sequential reports and agent QA after the full browser walk."""

import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
deadline = time.monotonic() + 600
while not (HERE / "full-agent-observations.json").exists() or not json.loads(
    (HERE / "full-agent-observations.json").read_text()
).get("server_reaped"):
    if time.monotonic() > deadline:
        raise RuntimeError("Full browser walk did not finish")
    time.sleep(1)
while True:
    metadata = ROOT / "data/index/metadata.json"
    if metadata.exists() and json.loads(metadata.read_text()).get("products") == 12538:
        break
    if time.monotonic() > deadline:
        raise RuntimeError("Full catalogue build did not finish")
    time.sleep(1)

base = ["uv", "run", "--offline", "--no-sync"]
browser = [
    "uv",
    "run",
    "--offline",
    "--no-project",
    "--python",
    "/opt/homebrew/bin/python3.13",
    "--with",
    "playwright==1.65.2",
    "python",
]
commands = [
    ("reports", ["bash", str(HERE / "reports.sh")]),
    ("capture-reports", browser + [str(HERE / "capture_reports.py")]),
    (
        "agent-eval",
        base
        + [
            "python",
            "-m",
            "search.agent.evaluate",
            "--index",
            "data/index",
            "--feed",
            "data/feed.xml",
            "--split",
            "all",
            "--main-dev-per-phenomenon",
            "3",
            "--final",
            "--out",
            str(HERE / "agent-metrics"),
        ],
    ),
]
for name, command in commands:
    print("Starting " + name, flush=True)
    with (HERE / f"{name}.log").open("w") as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=log)
    print(f"Finished {name}: exit={result.returncode}", flush=True)
    if result.returncode:
        print((HERE / f"{name}.log").read_text()[-2000:], flush=True)
