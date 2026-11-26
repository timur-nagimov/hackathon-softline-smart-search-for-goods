"""Verify the original optical-fix DEV observations locally, without running search."""

import argparse
import gzip
import hashlib
import json
import re
from itertools import zip_longest
from pathlib import Path

# Independent pin for the published evidence package (see the dated handoff in README.md).
MANIFEST_SHA256 = "a32ddcd3dbd036632d64ba516a08f207e5a7ded58c3ac9c914b3fab2668df4d5"
ARMS = ("before", "after")
ARCHIVES = {"before-dev.jsonl.gz", "after-dev.jsonl.gz", "controls.json.gz"}
REQUIRED = ARCHIVES | {"comparison.json", "capture.py"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def body_digest(body):
    encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def check_control_rows(path, count):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        controls = json.load(stream)
    require(isinstance(controls, list) and len(controls) == count, "camera control count")
    seen = set()
    for row in controls:
        backend, entry = row["backend"], row["entry"]
        require(backend in {"sqlite", "memory"} and entry in {"search", "http"}, "camera backend")
        body = row["after"] if entry == "search" else row["response"]
        query = body["query"]
        if entry == "search":
            require(row["before"]["query"] == query, "camera query mismatch")
            require(row["before"]["understanding"]["constraints"].get("version") == "2.8",
                    "missing baseline camera control")
        require("version" not in body["understanding"]["constraints"], "camera version constraint")
        require(body["results"] and body["results"][0].get("selected_sku"), "camera selection")
        key = (backend, entry, query)
        require(key not in seen, "duplicate camera control")
        seen.add(key)
    queries = {query for _, _, query in seen}
    require(len(seen) == 4 * len(queries), "incomplete camera control matrix")
    return len(controls)


def read_pairs(directory, comparison, consume_pair):
    hashes = comparison["response_sha256"]
    changes = comparison["changes"]
    require(isinstance(hashes, list) and isinstance(changes, list), "incorrect comparison lists")
    seen, changed_ids = set(), []
    with (gzip.open(directory / "before-dev.jsonl.gz", "rb") as before,
          gzip.open(directory / "after-dev.jsonl.gz", "rb") as after):
        for number, (old_line, new_line, expected) in enumerate(
                zip_longest(before, after, hashes), 1):
            require(None not in (old_line, new_line, expected), f"incomplete pair at {number}")
            old = json.loads(old_line)
            same_line = old_line == new_line
            new = old if same_line else json.loads(new_line)
            qid = old["query_id"]
            require(isinstance(qid, str) and qid and qid not in seen, f"duplicate ID at {number}")
            require(qid == new["query_id"] == expected["query_id"], f"ID/order at {number}")
            seen.add(qid)
            left, right = old["response"], new["response"]
            require(left["query"] == right["query"], f"before/after query differs at {qid}")
            lh = body_digest(left)
            rh = lh if same_line else body_digest(right)
            require((lh, rh) == (expected["before"], expected["after"]), f"body SHA at {qid}")
            if lh != rh:
                index = len(changed_ids)
                require(index < len(changes), f"unreported change at {qid}")
                change = changes[index]
                require(change["query_id"] == qid and body_digest(change["before"]) == lh
                        and body_digest(change["after"]) == rh, f"inconsistent change at {qid}")
                changed_ids.append(qid)
            if consume_pair is not None:
                consume_pair(qid, left, right)
    require(len(changed_ids) == len(changes), "unobserved extra changed rows")
    return len(seen), changed_ids


def verify(directory, *, expected_manifest_sha256, consume_pair=None, replay_metrics=False):
    """Check every stored byte and body; optionally deliver each complete pair to a reader."""
    directory = Path(directory)
    manifest_path = directory / "manifest.json"
    try:
        require(file_digest(manifest_path) == expected_manifest_sha256, "manifest SHA mismatch")
        manifest = json.loads(manifest_path.read_bytes())
        require(manifest["schema_version"] == 1, "unknown manifest schema")
        for key in ("baseline_revision", "candidate_revision"):
            require(re.fullmatch("[0-9a-f]{40}", manifest[key]), f"invalid {key}")
        files = manifest["files"]
        require(REQUIRED <= files.keys(), "missing original artifacts in manifest")
        require(sum(p.stat().st_size for p in directory.rglob("*") if p.is_file()) <= 50 * 2**20,
                "evidence exceeds 50 MiB")
        for name, record in files.items():
            require(Path(name).name == name and name not in {".", ".."}, "invalid artifact name")
            path = directory / name
            require(path.is_file() and not path.is_symlink(), f"missing regular artifact {name}")
            require(path.stat().st_size == record["bytes"], f"artifact size mismatch: {name}")
            require(file_digest(path) == record["sha256"], f"artifact SHA mismatch: {name}")
        if replay_metrics:
            from replay_metrics import ReplayMetrics

            require(consume_pair is None, "choose either metric replay or a pair consumer")
            replay = ReplayMetrics(directory)
            consume_pair = replay.add
        comparison = json.loads((directory / "comparison.json").read_bytes())
        for key in ("expected_and_observed", "runtime_inputs", "baseline_understand_sha256"):
            if key in manifest:
                require(manifest[key] == comparison[key], f"capture input differs: {key}")
        require(comparison["seed"] == 0, "unexpected capture seed")
        require(comparison["files"] == {name: files[name] for name in ARCHIVES},
                "capture archive identities disagree")
        count, changed = read_pairs(directory, comparison, consume_pair)
        require(count == comparison["dev_pairs"] == manifest["rows"], "DEV population mismatch")
        metrics = comparison["metrics"]
        require(set(metrics) == set(ARMS) and all(isinstance(m, dict) for m in metrics.values()),
                "incomplete aggregate objects")
        require(changed or metrics["before"] == metrics["after"],
                "unchanged bodies changed metrics")
        if replay_metrics:
            replay.verify(metrics)
        return {"rows": count, "changed_ids": changed, "metrics": metrics,
                "controls": check_control_rows(directory / "controls.json.gz",
                                               manifest["control_count"])}
    except (KeyError, TypeError, OSError, EOFError, IndexError) as exc:
        raise ValueError(f"invalid or incomplete optical evidence: {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        result = verify(args.directory, expected_manifest_sha256=MANIFEST_SHA256,
                        replay_metrics=True)
    except ValueError as exc:
        parser.exit(1, f"Verification failed: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
