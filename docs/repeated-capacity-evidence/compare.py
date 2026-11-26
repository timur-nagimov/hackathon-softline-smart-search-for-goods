"""Compare every saved DEV response field and retain an unabridged change list."""

import gzip
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "data/t1249").resolve()
destination = Path(
    sys.argv[2] if len(sys.argv) > 2 else "docs/repeated-capacity-evidence/corrected"
)
destination.mkdir(parents=True, exist_ok=True)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(label):
    manifest = json.loads((root / f"{label}.json").read_text())
    raw = root / f"{label}-responses.jsonl.gz"
    assert digest(raw) == manifest["raw_sha256"]
    with gzip.open(raw, "rt", encoding="utf-8") as stream:
        responses = [json.loads(line) for line in stream]
    assert len(responses) == 466
    assert [r["row"] for r in responses] == manifest["rows"]
    return manifest, responses


def differences(before, after, path=""):
    if before == after:
        return []
    if isinstance(before, dict) and isinstance(after, dict) and before.keys() == after.keys():
        return [
            difference
            for key in sorted(before)
            for difference in differences(before[key], after[key], path + "/" + str(key))
        ]
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        return [
            difference
            for i, (left, right) in enumerate(zip(before, after, strict=True))
            for difference in differences(left, right, path + "/" + str(i))
        ]
    return [{"path": path, "before": before, "after": after}]


before, left = read("before")
after, right = read("after")
assert before["rows"] == after["rows"]
assert before["corpus"] == after["corpus"]
assert before["seed"] == after["seed"] == 0
hash_changes = differences(before["hashes"], after["hashes"])
assert [change["path"] for change in hash_changes] == ["/source/rank.py"]
changes = []
for old, new in zip(left, right, strict=True):
    assert old["row"] == new["row"]
    diff = differences(old["response"], new["response"])
    if diff:
        changes.append({"row": old["row"], "differences": diff})
(destination / "changes.json.gz").write_bytes(
    gzip.compress(json.dumps(changes, ensure_ascii=False, indent=2).encode("utf-8"), mtime=0)
)
report = {
    "scope": "Frozen DEV only; no held-out tuning; no latency claims",
    "changed_queries": len(changes),
    "changed_query_ids": [item["row"]["query_id"] for item in changes],
    "source_hash_changes": hash_changes,
    "response_changes_sha256": digest(destination / "changes.json.gz"),
    "metric_changes": differences(before["metrics"], after["metrics"]),
    "before_aggregate": before["metrics"]["aggregate"],
    "after_aggregate": after["metrics"]["aggregate"],
    "manifests": {
        label: {key: value for key, value in manifest.items() if key not in {"metrics", "rows"}}
        for label, manifest in (("before", before), ("after", after))
    },
}
(destination / "comparison.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print(
    json.dumps(
        {
            key: report[key]
            for key in (
                "changed_queries",
                "changed_query_ids",
                "before_aggregate",
                "after_aggregate",
            )
        },
        ensure_ascii=False,
        indent=2,
    )
)
