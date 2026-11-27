"""Verify retained corrected punctuation evidence using only the Python standard library."""

import csv
import gzip
import hashlib
import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
helpers = runpy.run_path(str(HERE / "pairs.py"))
require = helpers["require"]


def metadata(path):
    with path.open("rb") as stream:
        return {"bytes": path.stat().st_size,
                "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def check_controls(rows):
    require(len(rows) == 32, "control population")
    seen = set()
    punctuation = 0
    for row in rows:
        backend, query = row["backend"], row["query"]
        require(backend in {"memory", "sqlite"}, "control backend")
        require((backend, query) not in seen, "duplicate control")
        seen.add((backend, query))
        before, after = row["before"], row["after"]
        require(before["query"] == after["query"] == query, "control query")
        cards = after["results"]
        require(len({c["product_key"] for c in cards}) >= 4, "control cardinality")
        exclusions = after["understanding"]["constraints"]["excluded_entities"]
        require(bool(exclusions), "missing exclusion")
        for card in cards:
            require("excluded_entities" not in card["constraint_status"], "false match")
            for exclusion in exclusions:
                kind, target = exclusion["kind"], exclusion["target"]
                require(kind in {"vendor", "product", "category"}, "exclusion kind")
                actual = card["vendor"] if kind == "vendor" else card["product_key"]
                forbidden = target["product_keys"] if kind == "category" else [target]
                require(actual not in forbidden, "excluded card")
        if query.startswith("AnyDesk"):
            require(cards[0]["product_key"] == "group:306539", "AnyDesk selection")
        if query.startswith("сервер"):
            require(after["understanding"]["intent"] == "hardware_category"
                    and all(c["relevant"] and c["product_type"] == "электроника"
                            for c in cards[:4]), "server intent")
        if "CSP5.0" in query:
            require(after["understanding"]["constraints"]["version"] == "5.0"
                    and cards[0]["constraint_status"]["version"] == "match", "CSP version")
        if "ПК IRU City 519 MT, 400899" in query:
            punctuation += 1
            target = "url:https://store.softline.ru/iru/400899-68844/"
            marker = query.split()[1]
            require(before["results"][0]["product_key"] == target
                    and not before["understanding"]["constraints"].get("excluded_entities"),
                    "rejected punctuation baseline")
            require(exclusions == [{"kind": "product", "target": target,
                                    "matched": f"{marker} ПК IRU City 519 MT, 400899"}],
                    "corrected punctuation exclusion")
            require({e.get("product_key") for e in after["understanding"]["entities"]}
                    == {"group:306539"}, "positive entity contamination")
    require(punctuation == 8 and len({q for _, q in seen}) == 16, "control matrix")
    require(all((b, q) in seen for _, q in seen for b in ("memory", "sqlite")),
            "missing control backend")
    return len(rows)


def verify(directory=HERE, consume_pair=None):
    directory = Path(directory)
    pin = (directory / "manifest.sha256").read_text().strip()
    require(metadata(directory / "manifest.json")["sha256"] == pin, "manifest SHA")
    manifest = json.loads((directory / "manifest.json").read_bytes())
    require(sum(p.stat().st_size for p in directory.rglob("*") if p.is_file()) <= 50 * 2**20,
            "package exceeds 50 MiB")
    for name, expected in manifest["files"].items():
        require(Path(name).name == name, "unsafe artifact path")
        path = directory / name
        require(not path.is_symlink() and metadata(path) == expected, f"artifact SHA: {name}")
    report = json.loads((directory / "comparison.json").read_bytes())
    require(report["application_revision"] == manifest["capture_revision"]
            == "b63759f52a5dcf0e739c11dd7df49e20fe2ec1fc"
            and report["baseline_revision"] == "2405300" and report["seed"] == 0,
            "revision/seed")
    for name, record in report["files"].items():
        require(record == manifest["files"][name], "original archive identity")
    for name, source in (("queries.csv", "data/eval/queries.csv"),
                         ("historical_metrics.py", "src/search/metrics.py")):
        require(manifest["files"][name]["sha256"] == report["runtime_inputs"][source],
                "frozen evaluator input")
    require(report["expected_and_observed"] == manifest["source_pins"], "source pins")
    require(report["historical_originals"] == manifest["historical_originals"], "history pins")
    with (directory / "queries.csv").open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["split"] == "dev"]
    with gzip.open(directory / "category-evidence.json.gz", "rt", encoding="utf-8") as stream:
        products = json.load(stream)
    require(len(products) == 12538, "category universe")
    evaluator = runpy.run_path(str(directory / "historical_metrics.py"))
    official = {"before": {}, "after": {}}

    def consume(qid, left, right):
        row = rows[len(official["before"])]
        require(qid == row["query_id"] and left["query"] == right["query"] == row["query"],
                "frozen DEV order/query")
        for arm, response in (("before", left), ("after", right)):
            value = evaluator["evaluate"]([row], {qid: response}, products=products)
            official[arm][qid] = value["per_query"][qid]
        if consume_pair:
            consume_pair(qid, left, right)

    count, changed = helpers["read_pairs"](directory, report, consume)
    require(count == len(rows) == report["dev_pairs"] == 466, "DEV population")
    for arm, per_query in official.items():
        groups = {}
        for record in per_query.values():
            for tag in record["phenomena"]:
                groups.setdefault(tag, []).append(record)
        observed = {"per_query": per_query, "aggregate": evaluator["_summary"](
            list(per_query.values())), "per_phenomenon": {
                tag: evaluator["_summary"](group) for tag, group in sorted(groups.items())},
            "definitions": evaluator["DEFINITIONS"]}
        require(observed == report["official_evaluation"][arm], f"{arm} official evaluation")
        require(observed["aggregate"] == report["metrics"][arm], f"{arm} aggregate")
    with gzip.open(directory / "controls.json.gz", "rt", encoding="utf-8") as stream:
        controls = check_controls(json.load(stream))
    return {"pairs": count, "controls": controls, "changed_ids": changed,
            "capture_revision": report["application_revision"], "baseline": "2405300",
            "production_revision": "a7d2510", "heldout_claim": False,
            "official_evaluations": "both complete objects replayed exactly"}


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, sort_keys=True))
