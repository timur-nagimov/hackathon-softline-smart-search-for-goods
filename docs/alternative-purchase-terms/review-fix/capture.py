"""Capture complete real HTTP responses and official DEV metrics on a fixed tree."""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from search import api, rank
from search import eval as evaluation

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=["before", "after"])
    parser.add_argument("--inputs", type=Path, default=Path("data/review-inputs"))
    parser.add_argument("--output", type=Path, default=Path("data/review-pair"))
    args = parser.parse_args()
    assert os.environ.get("PYTHONHASHSEED") == "0"
    args.output.mkdir(parents=True, exist_ok=True)
    expected = json.loads((args.inputs / "expected.json").read_text())
    assert len(expected) == 4
    for name, sha in expected.items():
        assert digest(args.inputs / name) == sha, name
    paths = subprocess.check_output(["git", "ls-files"], text=True).splitlines()
    paths += [str(args.inputs / name) for name in expected]
    paths += [str(args.inputs / "expected.json")]
    before = {name: digest(name) for name in paths}
    responses = []
    original_search, original_recommend = rank.search, api.recommend

    def dated_recommend(*positional, **kwargs):
        return original_recommend(*positional, **kwargs, now=NOW)

    api.recommend = dated_recommend
    try:
        with TestClient(api.create_app(index_dir=args.inputs / "index")) as client:
            def capture(query, *positional, **kwargs):
                response = client.get("/search", params={"q": query})
                response.raise_for_status()
                result = response.json()
                if len(responses) < 466:
                    responses.append(result)
                    if len(responses) % 25 == 0:
                        print(args.label, len(responses), flush=True)
                return result

            rank.search = capture
            evaluation.main([
                "--split", "dev", "--index", str(args.inputs / "index"),
                "--feed", str(args.inputs / "feed.xml"), "--latency-samples", "1",
                "--output", str(args.output / (args.label + ".md")),
                "--json-output", str(args.output / (args.label + ".metrics.json")),
            ])
    finally:
        rank.search, api.recommend = original_search, original_recommend
    assert len(responses) == 466
    raw = encode(responses)
    (args.output / (args.label + ".responses.json.gz")).write_bytes(gzip.compress(raw, mtime=0))
    assert before == {name: digest(name) for name in paths}, "Source/input tree changed"
    manifest = {
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "tree": before, "fixed_tree": True, "responses": len(responses),
        "entry_point": "Real full-index FastAPI /search; official search.eval DEV metrics",
        "hash_seed": "0", "recommendation_clock": NOW.isoformat(),
        "capture_script_sha256": digest(__file__),
        "uncompressed_sha256": hashlib.sha256(raw).hexdigest(),
        "artifacts": {
            args.label + suffix: digest(args.output / (args.label + suffix))
            for suffix in (".md", ".metrics.json", ".responses.json.gz")
        },
    }
    (args.output / (args.label + ".manifest.json")).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    print("FIXED TREE", args.label, len(responses), flush=True)


if __name__ == "__main__":
    main()
