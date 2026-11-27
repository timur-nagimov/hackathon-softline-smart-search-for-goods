"""Wait for the scripted fetch, independently hash it, then build the full index once."""

import hashlib
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
feed = ROOT / "data/feed.xml"
deadline = time.monotonic() + 300
while not feed.exists():
    if time.monotonic() > deadline:
        raise RuntimeError("Scripted fetch did not finish")
    time.sleep(1)
with feed.open("rb") as stream:
    actual = hashlib.file_digest(stream, "sha256").hexdigest()
expected = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
assert actual == expected
assert not feed.is_symlink()
(HERE / "feed-verification.json").write_text(
    json.dumps(
        {
            "actual_sha256": actual,
            "independently_expected_sha256": expected,
            "expected_source": "docs/data-handoff.md",
            "consumer_owned_regular_file": True,
            "acquired": "2026-11-27",
            "command": "bash scripts/fetch_data.sh",
        },
        indent=2,
    )
    + "\n"
)
with (HERE / "build-full.log").open("w") as log:
    subprocess.run(
        ["uv", "run", "--offline", "--no-sync", "python", "-m", "search.build", "data/feed.xml"],
        cwd=ROOT,
        stdout=log,
        stderr=log,
        check=True,
    )
print((HERE / "build-full.log").read_text())
