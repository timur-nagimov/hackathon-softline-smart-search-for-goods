"""Replay the real fixture command on the downloaded, ignored feed; save facts."""

import hashlib
import json
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
source = ROOT / "data/feed.xml"
digest = hashlib.sha256()
with source.open("rb") as stream:
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
validation = subprocess.run(
    ["uv", "run", "--offline", "--no-sync", "python", "scripts/make_fixture.py",
     "--validate", str(source)],
    cwd=ROOT, capture_output=True, text=True, timeout=120,
)
with tempfile.TemporaryDirectory(prefix="demo-feed-replay-", dir=ROOT / "data") as work:
    output = Path(work) / "feed_sample.xml"
    manifest = Path(work) / "provenance.json"
    command = [
        "uv", "run", "--offline", "--no-sync", "python", "scripts/make_fixture.py",
        str(source), "--output", str(output), "--provenance", str(manifest),
    ]
    replay = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "source_url": "https://drive.usercontent.google.com/download?"
        "id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t",
        "acquisition_record": "README.md#data-verification records the original manual "
        "fetch command/result; this replay does not perform a download.",
        "validator_command": "uv run --offline --no-sync python scripts/make_fixture.py "
        "--validate data/feed.xml",
        "validator_exit": validation.returncode, "validator_stdout": validation.stdout,
        "validator_stderr": validation.stderr,
        "source_sha256": digest.hexdigest(), "source_bytes": source.stat().st_size,
        "replay_command": "uv run --offline --no-sync python scripts/make_fixture.py "
        "data/feed.xml --output <ignored-temp>/feed_sample.xml "
        "--provenance <ignored-temp>/provenance.json",
        "replay_exit": replay.returncode, "replay_stdout": replay.stdout,
        "replay_stderr": replay.stderr,
    }
    if replay.returncode == 0:
        provenance = json.loads(manifest.read_text())
        report.update({
            "fixture_bytes_identical": output.read_bytes()
            == (ROOT / "tests/fixtures/feed_sample.xml").read_bytes(),
            "provenance_identical": provenance
            == json.loads((ROOT / "tests/fixtures/feed_provenance.json").read_text()),
            "replayed_counts": {key: provenance[key] for key in [
                "source_offers", "source_categories", "fixture_offers", "fixture_categories",
                "fixture_bytes", "fixture_sha256", "projection_counts", "hardware_scope_counts",
            ]},
        })
(HERE / "full-feed-observations.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print(json.dumps(report, ensure_ascii=False, indent=2))
