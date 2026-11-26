"""Read historical rejected S1304 (2405300) evidence; no corrected-final claim."""

import argparse
import gzip
import hashlib
import json
import runpy
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE_STATUS = (
    "historical rejected S1304 punctuation implementation 2405300; not corrected-final")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def artifact_path(directory, name):
    # Frozen historical programs are data, not current lintable application code.
    return directory / (name + ".txt" if name.endswith(".py") else name)


def verify(directory=HERE, consume_pair=None):
    directory = Path(directory)
    expected = json.loads((HERE / "original-expectations.json").read_bytes())
    allowed = {artifact_path(directory, name).relative_to(directory) for name in expected}
    allowed.update(Path(name) for name in ("README.md", "audit.py", "original-expectations.json"))
    require(all(p.relative_to(directory) in allowed
                for p in directory.rglob("*") if p.is_file()), "extra artifact")
    require(sum(p.stat().st_size for p in directory.rglob("*") if p.is_file()) <= 50 * 2**20,
            "evidence exceeds 50 MiB")
    for name, record in expected.items():
        path = artifact_path(directory, name)
        require(path.is_file() and not path.is_symlink(), f"missing ordinary artifact: {name}")
        require(path.stat().st_size == record["bytes"], f"size mismatch: {name}")
        require(file_digest(path) == record["sha256"], f"SHA mismatch: {name}")
    comparison = json.loads((directory / "comparison.json").read_bytes())
    require(comparison["seed"] == 0, "capture seed")
    require(comparison["application_revision"] == "68e830fa2dbeee8fa12361b780e533974e21f6b3"
            and comparison["baseline_revision"] == "4b88025", "historical capture revisions")
    require(comparison["expected_and_observed"]
            == json.loads((directory / "verified/expected.json").read_bytes()), "source identities")
    for arm, filename in (("understand", "before_understand.py"), ("rank", "before_rank.py")):
        require(comparison[f"baseline_{arm}_sha256"] == expected[filename]["sha256"],
                "baseline module identity")
    for name in ("before-dev.jsonl.gz", "after-dev.jsonl.gz", "controls.json.gz"):
        require(comparison["files"][name] == expected[name], "original compressed identity")
    count, changed = read_final_pairs(directory, comparison, consume_pair)
    require(count == comparison["dev_pairs"] == 466, "final DEV count")
    require(changed == ["q-de9f8547da2e624e"], "final changed inventory")
    require(comparison["metrics"]["before"] == comparison["metrics"]["after"],
            "official metric objects differ")
    with gzip.open(directory / "controls.json.gz", "rt", encoding="utf-8") as stream:
        controls = json.load(stream)
    require(len(controls) == comparison["controls_count"] == 24, "final control count")
    check_controls(controls)
    return {"rows": count, "changed_ids": changed, "controls": len(controls),
            "metrics": comparison["metrics"]}


def read_final_pairs(directory, comparison, consume_pair=None):
    reader = runpy.run_path(str(HERE.parent / "hardware-optical-measurement-evidence/verify.py"))
    # The original producer change inventory stores body digests, while the shared
    # optical reader accepts complete changed bodies. Adapt only an in-memory copy.
    adapted = deepcopy(comparison)
    for arm in ("before", "after"):
        wanted = {row["query_id"]: row for row in adapted["changes"]}
        with gzip.open(directory / f"{arm}-dev.jsonl.gz", "rt", encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                if row["query_id"] in wanted:
                    change = wanted.pop(row["query_id"])
                    require(reader["body_digest"](row["response"]) == change[arm],
                            "original changed-body SHA")
                    change[arm] = row["response"]
        require(not wanted, "missing original changed body")
    return reader["read_pairs"](directory, adapted, consume_pair)


def check_controls(controls):
    """Repeat source-independent assertions from the frozen producer harness."""
    from xml.etree import ElementTree as ET

    witnesses = json.loads((HERE.parent / "audits/catalogue-name-sample/witness-source.xml.json")
                          .read_bytes())
    expected_queries = {
        "сервер, не антивирус", "офис без Microsoft", "office without Microsoft",
        "AnyDesk without Kaspersky", "AnyDesk не Microsoft", "AnyDesk не антивирус",
        "фыекф дштгч без Microsoft", "КриптоПро CSP5.0 без Microsoft",
        "AnyDesk without office", "AnyDesk не office suites",
        *(ET.fromstring(witnesses[sku]).findtext("name") + " без Microsoft"
          for sku in ("451723", "453857")),
    }
    seen, camera_seen = set(), set()
    for row in controls:
        query, backend, body = row["query"], row["backend"], row["after"]
        require(backend in {"memory", "sqlite"}, "control backend")
        require((backend, query) not in seen, "duplicate control")
        seen.add((backend, query))
        require(body["query"] == row["before"]["query"] == query, "control query")
        constraints = body["understanding"]["constraints"]
        exclusions = constraints["excluded_entities"]
        require(bool(exclusions), "control exclusion missing")
        cards = body["results"]
        require(len(cards) >= 4, "control minimum cards")
        for card in cards:
            require("excluded_entities" not in card["constraint_status"], "metadata scored as SKU")
            for exclusion in exclusions:
                kind, target = exclusion["kind"], exclusion["target"]
                if kind == "product":
                    require(card["product_key"] != target, "excluded product returned")
                elif kind == "vendor":
                    require(card["vendor"] != target, "excluded vendor returned")
                elif kind == "category":
                    require(card["product_key"] not in target["product_keys"],
                            "excluded category returned")
                else:
                    raise ValueError("unknown exclusion kind")
        if query.startswith("сервер"):
            require(body["understanding"]["intent"] == "hardware_category", "server intent")
            require(all(c["relevant"] and c["product_type"] == "электроника" for c in cards[:4]),
                    "server cards")
        if query.startswith(("офис", "office")):
            require(body["understanding"]["intent"] == "software_category", "office intent")
            require(any(c["relevant"] for c in cards), "office relevance")
        if query.startswith("AnyDesk"):
            require(cards[0]["product_key"] == "group:306539", "AnyDesk identity")
        if "CSP5.0" in query:
            require(constraints["version"] == "5.0"
                    and cards[0]["constraint_status"]["version"] == "match", "CSP SKU version")
        for sku in ("451723", "453857"):
            camera = ET.fromstring(witnesses[sku])
            if query == camera.findtext("name") + " без Microsoft":
                camera_seen.add((backend, sku))
                card = cards[0]
                require("version" not in constraints, "false camera version")
                require(card["selected_sku"] == sku and card["url"] == camera.findtext("url")
                        and card["price"] == float(camera.findtext("price")), "source camera SKU")
    queries = {query for _, query in seen}
    require(queries == expected_queries and len(seen) == 2 * len(queries),
            "control backend matrix")
    require(camera_seen == {(backend, sku) for backend in ("memory", "sqlite")
                            for sku in ("451723", "453857")}, "source camera matrix")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=HERE)
    args = parser.parse_args()
    try:
        print(json.dumps({"evidence_status": EVIDENCE_STATUS, **verify(args.directory)},
                         ensure_ascii=False, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError, EOFError) as exc:
        parser.exit(1, f"Verification failed: {exc}\n")


if __name__ == "__main__":
    main()
