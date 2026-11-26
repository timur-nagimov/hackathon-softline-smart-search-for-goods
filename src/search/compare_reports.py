"""Compare serialized evaluator reports without running search or changing inputs."""

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from search.metrics import METRICS

COHORT_FIELDS = (
    "csv_sha256", "manifest_sha256", "population", "freeze", "split_counts", "metrics_contract"
)
CASE_FIELDS = (
    "query_id", "query", "expected_product_keys", "expected_category", "intent",
    "phenomenon", "answerable", "family", "rationale",
)


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def _artifacts(quality):
    """Normalize checkout locations, retaining semantic paths and unique catalog roles."""
    result = {}
    for raw, data in quality["artifacts"].items():
        path = Path(raw).as_posix()
        if "/src/search/" in "/" + path:
            key = "src/search/" + path.split("src/search/", 1)[1]
        elif "/knowledge/" in "/" + path:
            key = "knowledge/" + path.split("knowledge/", 1)[1]
        else:
            key = Path(path).name
        if key in result:
            raise ValueError(f"Ambiguous artifact role: {key}")
        digest = data["sha256"]
        if not isinstance(digest, str) or len(digest) != 64:
            raise ValueError(f"Invalid artifact SHA256: {key}")
        int(digest, 16)
        result[key] = copy.deepcopy(data)
    return result


def _validate(report):
    if type(report["schema_version"]) is not int or report["schema_version"] != 1:
        raise ValueError("Expected evaluator schema_version 1")
    quality = report["quality"]
    if _digest(quality) != report["quality_sha256"]:
        raise ValueError("Serialized quality_sha256 mismatch")
    artifacts = _artifacts(quality)
    for field in ("products", "variants", "scope", "source_sha256"):
        if field not in quality["catalogue"]:
            raise ValueError(f"Missing catalogue provenance: {field}")
    for role in ("products.json", "src/search/metrics.py"):
        if role not in artifacts:
            raise ValueError(f"Missing provenance artifact: {role}")
    for name, dataset in quality["datasets"].items():
        for field in COHORT_FIELDS:
            if field not in dataset:
                raise ValueError(f"Missing {name} cohort field: {field}")
        if dataset["population"] != sum(dataset["split_counts"].values()):
            raise ValueError(f"Dataset population mismatch: {name}")
        for split, block in dataset["splits"].items():
            if split not in {"dev", "test"}:
                raise ValueError(f"Unknown split: {name}/{split}")
            cases = block["cases"]
            ids = [case["query_id"] for case in cases]
            if len(set(ids)) != len(ids) or len(ids) != block["population"]:
                raise ValueError(f"Invalid query cohort: {name}/{split}")
            if block["population"] != dataset["split_counts"][split]:
                raise ValueError(f"Split population mismatch: {name}/{split}")
            for case in cases:
                for field in CASE_FIELDS:
                    if field not in case:
                        raise ValueError(f"Missing query/label field: {field}")
            cases_by_id = {case["query_id"]: case for case in cases}
            for system in ("engine", "naive", "website"):
                measured = block["systems"][system]
                records = measured["per_query"]
                aggregate = measured["aggregate"]
                if set(records) != set(ids) or aggregate["counts"]["queries"] != len(ids):
                    raise ValueError(f"Observation cohort mismatch: {name}/{split}/{system}")
                for query_id, record in records.items():
                    observed = record["observed"]
                    if type(observed) is not bool:
                        raise ValueError("Observation flag must be a boolean")
                    if not observed and any(record[metric] is not None for metric in METRICS):
                        raise ValueError(
                            "Unobserved record supplies metrics: "
                            f"{name}/{split}/{system}/{query_id}"
                        )
                    results = cases_by_id[query_id]["systems"][system]["results"]
                    if observed != (results is not None):
                        raise ValueError("Observation flag contradicts case results evidence")
                if aggregate["counts"]["observed"] != sum(r["observed"] for r in records.values()):
                    raise ValueError("Observed count contradicts per-query evidence")
                for metric in METRICS:
                    values = [r[metric] for r in records.values() if r[metric] is not None]
                    if any(
                        isinstance(v, bool) or not isinstance(v, (int, float))
                        or not math.isfinite(v) or not 0 <= v <= 1 for v in values
                    ):
                        raise ValueError(f"Invalid metric: {metric}")
                    n = aggregate["denominators"][metric]
                    value = aggregate[metric]
                    if type(n) is not int or n != len(values):
                        raise ValueError(f"Denominator contradicts per-query evidence: {metric}")
                    expected = math.fsum(values) / n if n else None
                    if (expected is None and value is not None) or (
                        expected is not None and (
                            isinstance(value, bool) or not isinstance(value, (int, float))
                            or not math.isclose(value, expected, rel_tol=1e-12, abs_tol=1e-12)
                        )
                    ):
                        raise ValueError(f"Aggregate contradicts per-query evidence: {metric}")
    return artifacts


def _cohort(block):
    return sorted(
        ({field: case[field] for field in CASE_FIELDS} for case in block["cases"]),
        key=lambda case: case["query_id"],
    )


def _metric(before, after, metric):
    left, right = before["aggregate"], after["aggregate"]
    ids_before = {q for q, r in before["per_query"].items()
                  if r["observed"] is True and r[metric] is not None}
    ids_after = {q for q, r in after["per_query"].items()
                 if r["observed"] is True and r[metric] is not None}
    status = "measured"
    if not ids_before or not ids_after:
        status = "unavailable"
    elif ids_before != ids_after:
        status = "different observations"
    return {
        "before": left[metric], "after": right[metric],
        "denominator_before": left["denominators"][metric],
        "denominator_after": right["denominators"][metric],
        "coverage_before": left["metric_coverage"][metric],
        "coverage_after": right["metric_coverage"][metric],
        "status": status,
        "delta": right[metric] - left[metric] if status == "measured" else None,
    }


def compare_reports(before, after):
    """Return schema 1 comparison; incompatible inputs have reasons and no deltas.

    Arguments are parsed evaluator report dictionaries. Digest verification checks
    integrity, not authenticity: a recomputed digest cannot prove a source genuine.
    No caller-owned containers are returned or modified.
    """
    result = {
        "schema_version": 1, "status": "incomparable", "reasons": [],
        "headline": "v1/test", "datasets": {},
    }
    try:
        artifacts = [_validate(report) for report in (before, after)]
        qualities = [r["quality"] for r in (before, after)]
        left, right = qualities
        reasons = result["reasons"]
        if left["catalogue"] != right["catalogue"]:
            reasons.append("Catalogue source/population/scope differs")
        for role in ("products.json", "src/search/metrics.py", "label_audit.json"):
            if artifacts[0].get(role) != artifacts[1].get(role):
                reasons.append(f"Catalogue or measurement provenance differs: {role}")
        if set(left["datasets"]) != set(right["datasets"]):
            reasons.append("Dataset cohorts differ; challenge cannot replace v1/test")
        for name in sorted(set(left["datasets"]) & set(right["datasets"])):
            a, b = (q["datasets"][name] for q in qualities)
            for field in COHORT_FIELDS:
                if a[field] != b[field]:
                    reasons.append(f"{name} query/cohort provenance differs: {field}")
            if set(a["splits"]) != set(b["splits"]):
                reasons.append(f"{name} evaluated split cohorts differ")
            for split in sorted(set(a["splits"]) & set(b["splits"])):
                ab, bb = a["splits"][split], b["splits"][split]
                if _cohort(ab) != _cohort(bb):
                    reasons.append(f"{name}/{split} query identities or labels differ")
                for system in ("engine", "naive", "website"):
                    if ab["systems"][system]["definitions"] != bb["systems"][system]["definitions"]:
                        reasons.append(f"{name}/{split}/{system} metric definitions differ")
        result["provenance"] = {
            side: {"quality_sha256": report["quality_sha256"], "artifacts": artifact,
                   "catalogue": copy.deepcopy(report["quality"]["catalogue"]),
                   "datasets": {
                       name: {field: copy.deepcopy(dataset[field]) for field in COHORT_FIELDS}
                       for name, dataset in report["quality"]["datasets"].items()
                   }}
            for side, report, artifact in zip(
                ("before", "after"), (before, after), artifacts, strict=True
            )
        }
        if reasons:
            return result
        for name, dataset in left["datasets"].items():
            result["datasets"][name] = {}
            for split, block in dataset["splits"].items():
                other = right["datasets"][name]["splits"][split]
                result["datasets"][name][split] = {
                    "population": block["population"],
                    "systems": {
                        system: {metric: _metric(block["systems"][system],
                                                 other["systems"][system], metric)
                                 for metric in METRICS}
                        for system in ("engine", "naive", "website")
                    },
                }
        result["status"] = "comparable"
        result["headline_available"] = "test" in result["datasets"].get("v1", {})
        result["latency"] = {
            "policy": "Separate descriptive samples; no causal speedup claim. "
                      "Environment, workload, warmup and sample counts may differ. "
                      "Latency is outside the quality digest and is not integrity verified.",
            "before": copy.deepcopy(before.get("latency")),
            "after": copy.deepcopy(after.get("latency")),
        }
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError) as error:
        result["reasons"].append(f"Invalid measured report: {error}")
        result["datasets"] = {}
        result["status"] = "incomparable"
    return result


def _number(value, signed=False):
    return "unavailable" if value is None else format(value, "+.6f" if signed else ".6f")


def render_comparison(result):
    """Render the comparison as reviewable Markdown, including guards and sample context."""
    lines = ["# Evaluation report comparison", "", f"Status: {result['status']}.", ""]
    for side, digest in result.get("input_sha256", {}).items():
        lines += [f"{side} report file SHA256: `{digest}`.", ""]
    if result["status"] != "comparable":
        return "\n".join(lines + ["No quality deltas: incompatible or invalid provenance.", ""]
                         + [f"- {reason}" for reason in result["reasons"]] + [""])
    lines += [
        "Deltas are after minus before; a negative empty rate change means fewer empty results.",
        "Headline: v1/test" + ("." if result["headline_available"] else " unavailable."),
        "Challenge is supplemental and never replaces the v1 test headline.",
        "Website deltas describe observed evidence only; no website superiority is inferred.", "",
    ]
    for name in sorted(result["datasets"], key=lambda n: (n != "v1", n)):
        for split, block in sorted(result["datasets"][name].items()):
            lines += [f"## {name}/{split} ({block['population']} queries)", "",
                      "| System / metric | Before | After | Δ | n before | n after | Status |",
                      "|---|---:|---:|---:|---:|---:|---|"]
            for system, metrics in block["systems"].items():
                for metric, value in metrics.items():
                    lines.append(
                        f"| {system} / {metric} | {_number(value['before'])} | "
                        f"{_number(value['after'])} | {_number(value['delta'], True)} | "
                        f"{value['denominator_before']} | {value['denominator_after']} | "
                        f"{value['status']} |"
                    )
            lines.append("")
    lines += ["## Provenance and implementation hashes", ""]
    for side, provenance in result["provenance"].items():
        lines += [f"### {side}", "", f"Quality SHA256: `{provenance['quality_sha256']}`.", ""]
        lines += ["Query/cohort provenance:", "", "```json",
                  json.dumps(provenance["datasets"], sort_keys=True, indent=2), "```", ""]
        for path, artifact in sorted(provenance["artifacts"].items()):
            lines.append(f"- `{path}`: `{artifact['sha256']}` ({artifact['bytes']} bytes)")
        lines.append("")
    lines += ["## Latency", "", result["latency"]["policy"], ""]
    for side in ("before", "after"):
        latency = result["latency"][side]
        lines += [f"### {side} sample", "", "```json",
                  json.dumps(latency, ensure_ascii=False, sort_keys=True, indent=2), "```", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    inputs = (args.before, args.after)
    try:
        overwrites_input = any(args.output.resolve() == path.resolve() or (
            args.output.exists() and path.exists() and args.output.samefile(path)
        ) for path in inputs)
    except OSError as error:
        parser.error(f"Cannot validate --output {str(args.output)!r}: {error}")
    if overwrites_input:
        parser.error("--output must not overwrite an input report")
    try:
        contents = [path.read_bytes() for path in inputs]
        reports = [json.loads(content) for content in contents]
        result = compare_reports(*reports)
        result["input_sha256"] = {
            side: hashlib.sha256(content).hexdigest()
            for side, content in zip(("before", "after"), contents, strict=True)
        }
    except (OSError, ValueError) as error:
        parser.error(str(error))
    rendered = render_comparison(result)
    try:
        args.output.write_text(rendered, encoding="utf-8")
    except OSError as error:
        parser.error(f"Cannot write --output {str(args.output)!r}: {error}")
    return 0 if result["status"] == "comparable" else 1


if __name__ == "__main__":
    raise SystemExit(main())
