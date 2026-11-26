import csv
import gzip
import hashlib
import importlib.util
import json
import os
import runpy
from pathlib import Path

from fastapi.testclient import TestClient

from search.api import create_app
from search.build import load_products
from search.metrics import evaluate
from search.rank import search


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


assert os.environ.get("PYTHONHASHSEED") == "0"
root = Path("data/optical/verified")
output = Path("data/optical/evidence")
output.mkdir(parents=True, exist_ok=True)
expected = json.loads((root / "expected.json").read_text())
assert {name: digest(root / name) for name in expected} == expected
inputs = {str(p): digest(p) for p in sorted([
    *Path("src/search").glob("*.py"), *Path("knowledge").glob("*.*"),
    *Path("data/eval").glob("*.*"),
]) if p.is_file()}
before_rank = module("optical_before_rank", root / "before_rank.py")
before_understand = module("optical_before_understand", root / "before_understand.py")
before_rank.understand = before_understand.understand
products = load_products(root / "index")
assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
oracle = runpy.run_path("tests/test_hardware_optical_measurement_identity.py")
controls = []
for sqlite in (False, True):
    index = root / "index" if sqlite else None
    for camera in oracle["CAMERAS"]:
        query = camera.findtext("name")
        old = before_rank.search(query, products, index)
        assert old["understanding"]["constraints"]["version"] == "2.8"
        new = search(query, products, index)
        oracle["assert_camera"](new, camera)
        controls.append({"backend": "sqlite" if sqlite else "memory",
                         "entry": "search", "before": old, "after": new})
    app = create_app(index_dir=index) if sqlite else create_app(products=products)
    with TestClient(app) as client:
        for camera in oracle["CAMERAS"]:
            response = client.get("/search", params={"q": camera.findtext("name")})
            assert response.status_code == 200
            oracle["assert_camera"](response.json(), camera)
            controls.append({"backend": "sqlite" if sqlite else "memory",
                             "entry": "http", "response": response.json()})
with gzip.open(output / "controls.json.gz", "wt") as stream:
    json.dump(controls, stream, ensure_ascii=False, allow_nan=False)
with Path("data/eval/queries.csv").open() as stream:
    rows = [r for r in csv.DictReader(stream) if r["split"] == "dev"]
assert len(rows) == 466
responses = {"before": {}, "after": {}}
changes = []
hashes = []
with gzip.open(output / "before-dev.jsonl.gz", "wt") as left, \
        gzip.open(output / "after-dev.jsonl.gz", "wt") as right:
    for i, row in enumerate(rows):
        pair = {"before": before_rank.search(row["query"], products, root / "index"),
                "after": search(row["query"], products, root / "index")}
        record = {"query_id": row["query_id"]}
        for arm, stream in (("before", left), ("after", right)):
            body = pair[arm]
            responses[arm][row["query_id"]] = body
            encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False)
            record[arm] = hashlib.sha256(encoded.encode()).hexdigest()
            stream.write(json.dumps({"query_id": row["query_id"], "response": body},
                                    ensure_ascii=False, allow_nan=False) + "\n")
        hashes.append(record)
        if pair["before"] != pair["after"]:
            changes.append({"query_id": row["query_id"], **pair})
        if (i + 1) % 25 == 0:
            print(f"Captured {i + 1}/466 complete pairs", flush=True)
metadata = {p.product_key: p.to_dict() for p in products}
metrics = {arm: evaluate(rows, bodies, products=metadata)["aggregate"]
           for arm, bodies in responses.items()}
assert {name: digest(root / name) for name in expected} == expected
assert {name: digest(name) for name in inputs} == inputs
report = {"expected_and_observed": expected, "runtime_inputs": inputs,
          "baseline_understand_sha256": digest(root / "before_understand.py"),
          "seed": 0, "dev_pairs": 466, "changes": changes,
          "response_sha256": hashes, "metrics": metrics,
          "files": {p.name: {"bytes": p.stat().st_size, "sha256": digest(p)}
                    for p in output.iterdir() if p.suffix == ".gz"}}
(output / "comparison.json").write_text(json.dumps(report, ensure_ascii=False,
                                                   indent=2, allow_nan=False))
print(json.dumps({"changed_ids": [c["query_id"] for c in changes], "metrics": metrics},
                 ensure_ascii=False), flush=True)
assert metrics["before"] == metrics["after"]
