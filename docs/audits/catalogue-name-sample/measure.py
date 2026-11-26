"""Evidence orchestration only; calls the unchanged public diagnostic CLI."""

import gzip
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OFFSETS = [0, 2000, 4000, 6000, 8000, 10000, 12000]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def prepare():
    """Freeze inputs before running any search; local full data is independently verified."""
    index = Path("data/catalogue-name-sample/index").resolve()
    products = sorted(json.loads((index / "products.json").read_text()),
                      key=lambda p: p["product_key"])
    assert len(products) == 12538
    selected = [p for offset in OFFSETS for p in products[offset:offset + 10]]
    plan = {
        "offsets": OFFSETS, "limit": 10, "order": "product_key ascending (lexicographic)",
        "population": 12538, "selected": 70, "index": str(index),
        "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "verification": json.loads((ROOT / "verification.json").read_text()),
        "names": [{"product_key": p["product_key"], "query": p["name"]} for p in selected],
        "knowledge": {str(p): digest(p) for p in sorted(Path("knowledge").rglob("*"))
                      if p.is_file()},
    }
    write(ROOT / "plan.json", plan)
    with gzip.GzipFile(filename=str(ROOT / "selected-source.json.gz"), mode="wb", mtime=0) as f:
        f.write(json.dumps(selected, ensure_ascii=False).encode())


def measure():
    plan = json.loads((ROOT / "plan.json").read_text())
    for offset in plan["offsets"]:
        command = ["uv", "run", "--offline", "--no-sync", "python", "-m",
                   "search.audit_reachability", "--index", plan["index"], "--limit", "10",
                   "--offset", str(offset), "--output", str(ROOT / f"report-{offset}.json"),
                   "--raw-output", str(ROOT / f"raw-{offset}.json")]
        result = subprocess.run(command, env={**os.environ, "PYTHONHASHSEED": "0"},
                                capture_output=True, text=True)
        write(ROOT / f"command-{offset}.json", {"argv": command, "PYTHONHASHSEED": "0",
                                               "returncode": result.returncode,
                                               "stdout": result.stdout, "stderr": result.stderr})
        raw = ROOT / f"raw-{offset}.json"
        if raw.exists():
            with gzip.GzipFile(filename=str(raw) + ".gz", mode="wb", mtime=0) as f:
                f.write(raw.read_bytes())
            raw.unlink()
        print(offset, result.returncode, result.stdout, flush=True)


if __name__ == "__main__":
    import sys

    {"prepare": prepare, "measure": measure}[sys.argv[1]]()
