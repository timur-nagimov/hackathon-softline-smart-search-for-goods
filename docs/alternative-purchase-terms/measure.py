"""Capture official DEV metrics and complete responses on a fixed checkout tree.

Run before and after the recommendation change with the same canonical inputs.
Output belongs under ignored data/, not beside this script.
"""

import argparse
import gzip
import hashlib
import json
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from search import eval as evaluation
from search import rank
from search.api import create_app


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--inputs", type=Path, default=Path("data/full-handoff"))
    parser.add_argument("--output", type=Path, default=Path("data/t1204"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    paths = subprocess.check_output(["git", "ls-files"], text=True).splitlines()
    paths += [
        str(args.inputs / p)
        for p in ("feed.xml", "index/products.json", "index/search.sqlite3", "index/metadata.json")
    ]
    before = {p: digest(p) for p in paths}
    responses = []
    original = rank.search

    client = TestClient(create_app(index_dir=args.inputs / "index"))
    client.__enter__()

    def capture(query, *positional, **kwargs):
        response = client.get("/search", params={"q": query})
        response.raise_for_status()
        result = response.json()
        if len(responses) < 466:
            responses.append(result)
        return result

    rank.search = capture
    try:
        evaluation.main(
            [
                "--split",
                "dev",
                "--index",
                str(args.inputs / "index"),
                "--feed",
                str(args.inputs / "feed.xml"),
                "--latency-samples",
                "1",
                "--output",
                str(args.output / (args.label + ".md")),
                "--json-output",
                str(args.output / (args.label + ".metrics.json")),
            ]
        )
    finally:
        rank.search = original
        client.__exit__(None, None, None)
    assert len(responses) == 466, len(responses)
    raw = args.output / (args.label + ".responses.json.gz")
    with gzip.open(raw, "wt", encoding="utf-8") as stream:
        json.dump(responses, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
    after = {p: digest(p) for p in paths}
    assert before == after, "Inputs/check tree changed during evaluation"
    manifest = {
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "tree": before,
        "fixed_tree": True,
        "entry_point": "FastAPI /search TestClient with actual full index",
        "capture_script_sha256": digest(__file__),
        "responses": len(responses),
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
