"""T1249 frozen DEV-only full-response comparison; no timings or held-out tuning.

Usage: python docs/repeated-capacity-evidence/pair.py before|after [data/t1249]
"""

import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import search as package
from search.build import load_products
from search.eval import corpus, validate_engine_response
from search.metrics import evaluate
from search.rank import search

root = Path(sys.argv[2] if len(sys.argv) > 2 else "data/t1249").resolve()
index = (root / "index/.current").resolve(strict=True)
label = sys.argv[1]
assert os.environ["PYTHONHASHSEED"] == "0"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def hashes():
    paths = [root / "feed.xml", *index.glob("*")]
    paths += list(Path("data/eval").rglob("*")) + list(Path("knowledge").rglob("*"))
    paths += [Path("uv.lock"), Path("pyproject.toml")]
    result = {str(p): digest(p) for p in sorted(paths) if p.is_file()}
    result.update(
        {"source/" + p.name: digest(p) for p in sorted(Path(package.__file__).parent.glob("*.py"))}
    )
    return result


initial = hashes()
assert digest(root / "feed.xml") == (
    "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
)
assert digest(index / "products.json") == (
    "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
)
products = load_products(index)
assert len(products) == 12538
assert sum(len(p.variants) for p in products) == 136040
rows, info = corpus("data/eval/queries.csv")
rows = [row for row in rows if row["split"] == "dev"]
assert len(rows) == 466
responses = {}
with gzip.open(root / f"{label}-responses.jsonl.gz", "wt", encoding="utf-8") as raw:
    for number, row in enumerate(rows, 1):
        response = search(row["query"], products, index_dir=index)
        validate_engine_response(response)
        responses[row["query_id"]] = response
        raw.write(json.dumps({"row": row, "response": response}, ensure_ascii=False) + "\n")
        if number % 50 == 0:
            print(label, number, flush=True)
metadata = {
    p.product_key: {
        "product_key": p.product_key,
        "name": p.name,
        "category_ids": p.category_ids,
        "category_path": p.category_path,
    }
    for p in products
}
metrics = evaluate(rows, responses, products=metadata)
assert hashes() == initial, "Input changed during measurement"
payload = {
    "label": label,
    "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    "hashes": initial,
    "corpus": info,
    "seed": 0,
    "rows": rows,
    "metrics": metrics,
    "raw_sha256": digest(root / f"{label}-responses.jsonl.gz"),
    "index": str(index),
}
(root / f"{label}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(metrics["aggregate"], sort_keys=True), flush=True)
