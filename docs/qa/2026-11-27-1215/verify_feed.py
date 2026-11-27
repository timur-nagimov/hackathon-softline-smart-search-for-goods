"""Verify our retained original feed against the independently published handoff hash."""

import hashlib
import json
from pathlib import Path

EXPECTED = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
feed = ROOT / "data/feed.xml"
with feed.open("rb") as stream:
    actual = hashlib.file_digest(stream, "sha256").hexdigest()
report = {
    "path": "data/feed.xml",
    "regular_consumer_owned_file": feed.is_file() and not feed.is_symlink(),
    "bytes": feed.stat().st_size,
    "expected_sha256": EXPECTED,
    "actual_sha256": actual,
    "expected_source": "docs/data-handoff.md; original full-feed audit 2026-11-26-1225",
    "catalogue_date": "2026-11-25",
    "acquired": "2026-11-27 via scripts/fetch_data.sh",
    "source": "https://drive.usercontent.google.com/download?"
    "id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t",
}
(HERE / "feed-verification.json").write_text(json.dumps(report, indent=2) + "\n")
assert actual == EXPECTED and report["regular_consumer_owned_file"], report
print(json.dumps(report))
