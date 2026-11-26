"""Optional source audit using the historical Git commits and original catalogue files."""

import argparse
import gzip
import hashlib
import json
import subprocess
from pathlib import Path

from verify import MANIFEST_SHA256, file_digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--inputs", required=True, type=Path, help="feed.xml and index/ parent")
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    manifest = directory / "manifest.json"
    if file_digest(manifest) != MANIFEST_SHA256:
        parser.error("historical manifest SHA mismatch")
    evidence = json.loads(manifest.read_bytes())
    source_files = [(evidence["candidate_revision"], name, digest)
                    for name, digest in evidence["runtime_inputs"].items()]
    source_files.append((evidence["baseline_revision"], "src/search/understand.py",
                         evidence["baseline_understand_sha256"]))
    for revision, name, digest in source_files:
        ref = f"{revision}:{name}"
        content = subprocess.check_output(["git", "-C", str(args.repo), "show", ref])
        if hashlib.sha256(content).hexdigest() != digest:
            parser.error(f"source digest differs: {revision}:{name}")
    for name, digest in evidence["expected_and_observed"].items():
        if file_digest(args.inputs / name) != digest:
            parser.error(f"catalogue input digest differs: {name}")
    witness = directory / "category-evidence.json.gz"
    if file_digest(witness) != evidence["files"][witness.name]["sha256"]:
        parser.error("category evidence digest differs")
    with gzip.open(witness, "rt", encoding="utf-8") as stream:
        categories = json.load(stream)
    with (args.inputs / "index/products.json").open(encoding="utf-8") as stream:
        products = json.load(stream)
    projection = {
        p["product_key"]: {k: p[k] for k in ("category_ids", "category_path")} for p in products
    }
    if categories != projection or len(projection) != len(products):
        parser.error("category evidence differs from the complete products index")
    print(f"Verified {len(source_files) - 1} runtime inputs, the baseline interpreter, "
          f"{len(evidence['expected_and_observed'])} catalogue files "
          f"and {len(categories)} products.")


if __name__ == "__main__":
    main()
