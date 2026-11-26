import gzip
import hashlib
import json
from pathlib import Path


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def paths_changed(before, after, path=""):
    if before == after:
        return []
    if type(before) is not type(after):
        return [path]
    if isinstance(before, dict):
        changes = []
        for key in sorted(before.keys() | after.keys()):
            child = path + "/" + key
            if key not in before or key not in after:
                changes.append(child)
            else:
                changes += paths_changed(before[key], after[key], child)
        return changes
    if isinstance(before, list):
        if len(before) != len(after):
            return [path]
        return [
            change
            for i, (left, right) in enumerate(zip(before, after, strict=True))
            for change in paths_changed(left, right, path + "/" + str(i))
        ]
    return [path]


root = Path("data/t1204")
manifests = [
    json.loads((root / (label + ".manifest.json")).read_text())
    for label in ("api-before", "api-after")
]
assert all(m["fixed_tree"] and m["responses"] == 466 for m in manifests)
assert manifests[0]["capture_script_sha256"] == manifests[1]["capture_script_sha256"]
changed_tree = [
    p for p in manifests[0]["tree"] if manifests[0]["tree"][p] != manifests[1]["tree"][p]
]
assert changed_tree == ["src/search/recommend.py"], changed_tree
payloads = []
for label, manifest in zip(("api-before", "api-after"), manifests, strict=True):
    for name, expected in manifest["artifacts"].items():
        assert digest(root / name) == expected, name
    with gzip.open(root / (label + ".responses.json.gz"), "rt") as stream:
        payloads.append(json.load(stream))
metrics = [
    json.loads((root / (label + ".metrics.json")).read_text())
    for label in ("api-before", "api-after")
]
metric_summary = {}
for name, data in metrics[0]["quality"]["datasets"].items():
    if "dev" not in data["splits"]:
        continue
    left = data["splits"]["dev"]["systems"]["engine"]
    right = metrics[1]["quality"]["datasets"][name]["splits"]["dev"]["systems"]["engine"]
    assert left == right, name
    metric_summary[name] = {
        "before": left["aggregate"],
        "after": right["aggregate"],
        "entire_engine_metric_object_equal": True,
    }
changed = []
sku_changes = []
assert all(len(responses) == 466 for responses in payloads)
for left, right in zip(*payloads, strict=True):
    assert left["query"] == right["query"]
    for card in right["recommendations"]:
        variant = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        assert (card["price"], card["url"]) == (variant["price"], variant["url"])
        observations = card["provenance"].get("catalog_observations")
        if observations:
            assert observations["target"]["sku"] == card["selected_sku"]
            assert observations["target"]["url"] == card["url"]
    changes = paths_changed(left, right)
    if changes:
        changed.append({"query": left["query"], "paths": changes})
    for old, new in zip(left["recommendations"], right["recommendations"], strict=True):
        assert old["product_key"] == new["product_key"]
        if old["selected_sku"] != new["selected_sku"]:
            sku_changes.append(
                {
                    "query": left["query"],
                    "product_key": old["product_key"],
                    "before": old["selected_sku"],
                    "after": new["selected_sku"],
                    "constraint_status": new.get("constraint_status"),
                }
            )
summary = {
    "queries": 466,
    "entry_point": "Actual full-index FastAPI /search via TestClient; official search.eval metrics",
    "scope": "T1204 change alone on d54396f merged base; excludes later T1249 shared validator",
    "timing_comparison": "Not performed: PYTHONHASHSEED was uncontrolled; latency fields unused",
    "fixed_tree_during_each_run": True,
    "changed_tree_paths": changed_tree,
    "changed_complete_responses": len(changed),
    "changed_queries": changed,
    "selected_sku_changes": sku_changes,
    "official_metrics": metric_summary,
    "raw_artifacts": {name: sha for m in manifests for name, sha in m["artifacts"].items()},
    "manifest_sha256": {
        label + ".manifest.json": digest(root / (label + ".manifest.json"))
        for label in ("api-before", "api-after")
    },
    "capture_script_sha256": manifests[0]["capture_script_sha256"],
    "revisions": [m["revision"] for m in manifests],
    "source_hashes": {
        p: sha for p, sha in manifests[0]["tree"].items() if p.startswith("data/full-handoff/")
    },
    "preliminary_runs": ["before", "final-before"],
}
(root / "comparison.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
print(
    json.dumps(
        {
            k: v
            for k, v in summary.items()
            if k not in {"changed_queries", "raw_artifacts", "source_hashes"}
        },
        indent=2,
    )
)
