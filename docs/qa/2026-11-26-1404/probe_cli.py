"""One-shot CLI QA observations, not an automated product acceptance test."""

import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
UV = ["uv", "run", "--offline", "--no-sync", "python"]
commands = [
    ["bash", "scripts/install.sh"],
    ["bash", "scripts/demo.sh", "--smoke"],
    ["bash", "scripts/demo.sh", "--port", "not-a-port"],
    UV + ["-m", "search.build", "tests/fixtures/feed_sample.xml"],
    UV + ["-m", "search.eval", "--split", "test"],
    UV + ["-m", "search.bench"],
    UV + ["-m", "search.analytics"],
    UV + ["scripts/make_fixture.py", "--validate", "tests/fixtures/feed_sample.xml"],
    UV + ["scripts/import_baseline.py", "--help"],
    UV + ["scripts/capture_baseline.py", "--help"],
]
observations = []
for command in commands:
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60)
    observations.append({
        "command": command, "exit": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr,
    })
    print(" ".join(command), "->", result.returncode)
raw = (ROOT / "tests/fixtures/feed_sample.xml").read_bytes()
xml = ET.fromstring(raw)
provenance = json.loads((ROOT / "tests/fixtures/feed_provenance.json").read_text())
with (ROOT / "data/eval/queries.csv").open() as stream:
    rows = list(csv.DictReader(stream))
facts = {
    "fixture_sha256": hashlib.sha256(raw).hexdigest(),
    "fixture_bytes": len(raw), "fixture_offers": len(xml.findall(".//offer")),
    "fixture_categories": len(xml.findall(".//category")),
    "manifest_fixture_sha256": provenance["fixture_sha256"],
    "corpus_rows": len(rows), "corpus_splits": dict(Counter(r["split"] for r in rows)),
    "corpus_sha256": hashlib.sha256((ROOT / "data/eval/queries.csv").read_bytes()).hexdigest(),
}
print(json.dumps(facts, indent=2))
(HERE / "cli-observations.json").write_text(json.dumps({
    "checked_head": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip(),
    "commands": observations, "facts": facts,
}, ensure_ascii=False, indent=2) + "\n")
