"""Verify durable complete bodies, or capture full-source organiser/intent controls."""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    for name, record in manifest["files"].items():
        path = directory / name
        assert path.stat().st_size == record["bytes"], name
        assert digest(path) == record["sha256"], name
    with Path("data/eval/queries.csv").open() as stream:
        queries = [row for row in csv.DictReader(stream) if row["split"] == "dev"]
    responses = {}
    for arm in ("before", "after"):
        with gzip.open(directory / f"{arm}-dev.jsonl.gz", "rt") as stream:
            responses[arm] = [json.loads(line) for line in stream]
        assert len(responses[arm]) == len(queries) == 466
        for row, captured, expected in zip(queries, responses[arm], manifest["responses"],
                                           strict=True):
            assert row["query_id"] == captured["query_id"] == expected["query_id"]
            assert row["query"] == captured["response"]["query"]
            encoded = json.dumps(captured["response"], ensure_ascii=False, sort_keys=True,
                                 allow_nan=False).encode()
            assert hashlib.sha256(encoded).hexdigest() == expected[arm]
    changed = [left["query_id"] for left, right in
               zip(responses["before"], responses["after"], strict=True) if left != right]
    report = json.loads((directory / "comparison.json").read_text())
    assert changed == [row["query_id"] for row in report["changes"]]
    with gzip.open(directory / "controls.json.gz", "rb") as stream:
        raw_controls = stream.read()
    assert hashlib.sha256(raw_controls).hexdigest() == report["artifacts"]["controls.json"]
    controls = json.loads(raw_controls)
    assert len(controls) == 48 and {r["backend"] for r in controls} == {"memory", "sqlite"}
    for row in controls:
        response = row["response"]
        assert {c["product_key"] for c in response["results"] if c["relevant"]} == set(
            row["expected_keys"])
        assert response["relevant_count"] == len(row["expected_keys"])
        assert len({c["product_key"] for c in response["results"]}) >= 4
        assert all(c["section"] == "Популярное в категории" for c in response["results"]
                   if not c["relevant"])
    with gzip.open(directory / "official.json.gz", "rt") as stream:
        official_controls = json.load(stream)
    assert len(official_controls) == 34
    assert all(row["before"] == row["after"] for row in official_controls)
    assert sum(record["bytes"] for record in manifest["files"].values()) < 50 * 1024**2
    print(json.dumps({"complete_dev_pairs": 466, "changed_query_ids": changed,
                      "metrics": report["metrics"]}, ensure_ascii=False))


def official(root, output):
    from search.build import load_products
    from search.rank import search

    assert os.environ.get("PYTHONHASHSEED") == "0"
    expected = json.loads((root / "expected.json").read_text())
    assert {name: digest(root / name) for name in expected} == expected
    products = load_products(root / "index")
    spec = importlib.util.spec_from_file_location("before_rank", root / "before_rank.py")
    baseline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(baseline)
    spec = importlib.util.spec_from_file_location(
        "before_understand", root / "before_understand.py")
    understanding = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(understanding)
    baseline.understand = understanding.understand
    cases = [
        ("astra linux", "group:121231"),
        ("Microsoft Office для дома и бизнеса", "group:391338"),
        ("kaspersky small office security", "group:3761"),
        ("крипто про csp 5.0", "group:22268"),
        ("anydesk", "group:306539"),
        ("сканер-вс", "group:46421"),
        ("max patrol", "group:437421"),
        ("365", "group:165034"),
        ("кибер бэкап", None), ("мтс", None),
        *((q, None) for q in ("сервер", "серверы", "купить сервер", "ПО для сервера",
                              "windows server", "серверная лицензия", "альт сервер")),
    ]
    records = []
    for query, key in cases:
        for index in (None, root / "index"):
            pair = {"before": baseline.search(query, products, index),
                    "after": search(query, products, index)}
            assert pair["before"] == pair["after"], query
            for response in pair.values():
                cards = response["results"]
                assert len({c["product_key"] for c in cards}) >= 4
                if key:
                    assert cards[0]["product_key"] == key and cards[0]["relevant"], query
                elif query == "кибер бэкап":
                    assert {c["product_key"] for c in cards[:4]} == {
                        "group:173614", "group:173615", "group:442025", "group:444870"}
                    assert all(c["relevant"] and c["vendor"] == "Киберпротект"
                               and "1033" in c["category_ids"] for c in cards[:4])
                elif query == "мтс":
                    assert {c["product_key"] for c in cards[:3]} == {
                        "group:414326", "group:447242", "group:447243"}
                    assert all(c["relevant"] and c["vendor"] == "МТС Линк" for c in cards[:3])
                elif query in {"сервер", "серверы", "купить сервер"}:
                    assert all(c["relevant"] and c["product_type"] == "электроника"
                               and "сервер" in c["name"].casefold() for c in cards[:4])
                elif query == "альт сервер":
                    # The actual full source has one family, unlike the fixture's
                    # historical names. Preserve that single match and honest padding.
                    assert response["relevant_count"] == 1
                    assert cards[0]["product_key"] == "group:408335" and cards[0]["relevant"]
                    assert all(c["product_type"] == "софт" for c in cards[:4])
                    assert all(not c["relevant"] and c["section"] == "Популярное в категории"
                               for c in cards[1:])
                else:
                    assert all(c["relevant"] and c["product_type"] == "софт" for c in cards[:4])
                if query == "крипто про csp 5.0":
                    assert cards[0]["constraint_status"]["version"] == "match"
            records.append({"query": query, "backend": "sqlite" if index else "memory", **pair})
        print(f"full-source organiser/intent control: {query}", flush=True)
    assert {name: digest(root / name) for name in expected} == expected
    with gzip.open(output, "wt") as stream:
        json.dump(records, stream, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official-root", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.official_root:
        official(args.official_root, args.output)
    else:
        verify(Path(__file__).parent)
