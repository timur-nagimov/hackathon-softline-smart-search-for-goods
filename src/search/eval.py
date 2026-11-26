"""Reproducible offline quality evaluation; latency is a separate measurement.

Run ``python -m search.eval --split test`` with a built full index and source
feed. Repeat --baseline-cache ROOT for manual-import and acquisition roots.
Reports never acquire website data or tune against held-out queries.
"""

import argparse
import csv
import hashlib
import json
import platform
import shlex
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from search import project_path
from search.baseline import LiteralBaseline, WebsiteBaseline, sha256
from search.build import load_products
from search.metrics import METRICS, QUALITY, evaluate, percentile95

THRESHOLDS = {
    "hit_at_1": 0.80,
    "recall_at_4": 0.90,
    "empty_rate": 0,
    "four_card_rate": 1,
    "intent_accuracy": 0.90,
}
PHENOMENA = (
    "alias",
    "former_name",
    "version",
    "year",
    "term",
    "users",
    "devices",
    "slang",
    "typo",
    "layout",
    "translit",
    "no_answer",
)
LIMITATIONS = [
    "Frozen query sets are curated/synthetic variants, not observed customer search logs.",
    "V1 raw intent labels are unchanged; label_audit.json documents MTS/Webinar inconsistencies.",
    "Challenge is frozen supplemental held-out evidence, never used here for tuning; "
    "not v1 headline.",
    "Product/group year relevance does not certify selected-SKU version/year/term/seat compliance. "
    "See the separate selected-SKU audit (T-1035).",
    "Missing website evidence is unavailable, never an empty or zero-quality observation. "
    "Unknown website names retain positions and count as nonmatches: conservative mapped quality.",
    "Explicit relevant:false fallback cards count for display cardinality, not retrieval quality.",
]


def read_queries(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    required = {
        "query_id",
        "query",
        "expected_product_keys",
        "expected_category",
        "intent",
        "phenomenon",
        "split",
        "rationale",
        "answerable",
        "family",
    }
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Queries require the frozen ten-column CSV schema")
    ids = set()
    for row in rows:
        if any(not isinstance(row.get(field), str) for field in required) or None in row:
            raise ValueError("Malformed query CSV row")
        if not row["query_id"] or row["query_id"] in ids or not row["query"].strip():
            raise ValueError("Queries require unique nonempty IDs and nonempty query text")
        ids.add(row["query_id"])
        if row["split"] not in {"dev", "test"} or row["answerable"] not in {"true", "false"}:
            raise ValueError("Invalid split or answerable flag")
        if row["answerable"] == "true" and not (
            row["expected_product_keys"].strip() or row["expected_category"].strip()
        ):
            raise ValueError("Answerable queries need product/category targets")
    return rows


def corpus(path):
    path = Path(path)
    rows = read_queries(path)
    manifest_path = path.with_name(
        "challenge_manifest.json" if path.name == "challenge.csv" else "manifest.json"
    )
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
    digest = sha256(path)
    if manifest and manifest["csv_sha256"] != digest:
        raise ValueError(f"Frozen CSV hash mismatch: {path}")
    if manifest and manifest.get("row_count", len(rows)) != len(rows):
        raise ValueError(f"Frozen population mismatch: {path}")
    return rows, {
        "path": str(path),
        "csv_sha256": digest,
        "population": len(rows),
        "manifest_sha256": sha256(manifest_path) if manifest else None,
        "freeze": "verified" if manifest else "custom_unfrozen",
        "split_counts": {
            split: sum(r["split"] == split for r in rows) for split in ("dev", "test")
        },
        "metrics_contract": manifest.get("metrics_contract") if manifest else None,
    }


def thresholds(summary):
    return {
        metric: {
            "value": summary[metric],
            "target": target,
            "passed": None
            if summary[metric] is None or summary["metric_coverage"][metric] < 1
            else (
                summary[metric] <= target if metric == "empty_rate" else summary[metric] >= target
            ),
            "denominator": summary["denominators"][metric],
            "coverage": summary["metric_coverage"][metric],
        }
        for metric, target in THRESHOLDS.items()
    }


def _comparison(rows, responses, products, baseline):
    paired = [
        r
        for r in rows
        if responses[baseline].get(r["query_id"]) is not None
        and responses["engine"].get(r["query_id"]) is not None
    ]
    ours = evaluate(paired, responses["engine"], products=products)["aggregate"]
    theirs = evaluate(paired, responses[baseline], products=products)["aggregate"]
    deltas = {
        metric: (ours[metric] - theirs[metric])
        if (ours[metric] is not None and theirs[metric] is not None)
        else None
        for metric in QUALITY
    }
    return {
        "paired_queries": len(paired),
        "engine": ours,
        "baseline": theirs,
        "delta": deltas,
        "better_hit_and_recall": all(
            deltas[m] is not None and deltas[m] > 0 for m in ("hit_at_1", "recall_at_4")
        ),
    }


def evaluate_split(rows, engine_responses, naive, website, products):
    site, evidence = website.evaluate_queries(rows)
    responses = {
        "engine": engine_responses,
        "naive": {r["query_id"]: naive.search(r["query"]) for r in rows},
        "website": site,
    }
    systems = {
        name: evaluate(rows, response, products=products) for name, response in responses.items()
    }
    for system in systems.values():
        # Absence of a phenomenon is visible with zero denominators, never perfection.
        for tag in PHENOMENA:
            system["per_phenomenon"].setdefault(tag, evaluate([], {})["aggregate"])
    comparisons = {
        name: _comparison(rows, responses, products, name) for name in ("naive", "website")
    }
    comparisons["naive"].update(status="measured", reason="Same labelled query population")
    snapshots = {
        evidence["per_query"][r["query_id"]]["path"]
        for r in rows
        if site.get(r["query_id"]) is not None and engine_responses.get(r["query_id"]) is not None
    }
    enough = bool(rows) and all(r["split"] == "test" for r in rows) and len(snapshots) >= 100
    fully_mapped = evidence["mapped_results"] == evidence["raw_results"]
    comparisons["website"].update(
        observed_test_snapshots=len(snapshots) if all(r["split"] == "test" for r in rows) else 0,
        status="supported" if enough and fully_mapped else "blocked",
        superiority_established=bool(
            enough and fully_mapped and comparisons["website"]["better_hit_and_recall"]
        ),
        reason=(
            "At least 100 observed test snapshots, every result uniquely mapped"
            if enough and fully_mapped
            else "Superiority unsupported: need >=100 actual test snapshots and complete unique "
            "name mapping; unavailable records are excluded"
        ),
    )
    cases = []
    for row in rows:
        case = {
            key: row[key]
            for key in (
                "query_id",
                "query",
                "expected_product_keys",
                "expected_category",
                "intent",
                "phenomenon",
                "answerable",
                "family",
                "rationale",
            )
        }
        case["systems"] = {}
        for name, response in responses.items():
            observed = response.get(row["query_id"])
            metrics = systems[name]["per_query"][row["query_id"]]
            case["systems"][name] = {
                "results": None
                if observed is None
                else [
                    {
                        k: value
                        for k in ("product_key", "name", "relevant", "section", "selected_sku")
                        if (value := card.get(k, products.get(card["product_key"], {}).get(k)))
                        is not None
                    }
                    for card in observed["results"][:10]
                ],
                "predicted_intent": (observed or {}).get("understanding", {}).get("intent"),
                "relevant_count": (observed or {}).get("relevant_count"),
                "understanding": (observed or {}).get("understanding"),
                "failures": [
                    m
                    for m in METRICS
                    if metrics[m] is not None
                    and (metrics[m] > 0 if m == "empty_rate" else metrics[m] < 1)
                ],
            }
        cases.append(case)
    return {
        "population": len(rows),
        "systems": systems,
        "website_evidence": evidence,
        "thresholds": thresholds(systems["engine"]["aggregate"]),
        "comparisons": comparisons,
        "cases": cases,
    }


def sample_latency(action, queries, count, warmups=2):
    """One initial timed call, explicit warmups, then cyclic warmed samples.

    The initial call is not necessarily cold: earlier quality evaluation or API
    startup may have warmed process caches. No cold-start claim is made here.
    """
    if not queries or count < 1:
        raise ValueError("Latency needs nonempty queries and positive sample count")
    start = time.perf_counter_ns()
    action(queries[0])
    initial = (time.perf_counter_ns() - start) / 1e6
    for _ in range(warmups):
        for query in queries:
            action(query)
    samples = []
    for i in range(count):
        start = time.perf_counter_ns()
        action(queries[i % len(queries)])
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return {
        "status": "measured",
        "samples_ms": samples,
        "p95_ms": percentile95(samples),
        "max_ms": max(samples),
        "initial_call_ms": initial,
        "warmup_passes": warmups,
        "sample_count": count,
        "queries": queries,
    }


def measure_latency(products, index, knowledge, queries, count):
    from search.rank import search
    from search.suggest import suggest

    latency = {
        "measured_at": datetime.now(UTC).isoformat(),
        "machine": {
            "platform": platform.platform(),
            "python": sys.version,
            "processor": platform.processor(),
        },
        "policy": "perf_counter_ns; nearest-rank p95; startup excluded; "
        "initial calls separate; "
        "engine timings after quality evaluation; "
        "TestClient includes routing/JSON; initial calls may already be warm",
    }
    latency["engine_search"] = sample_latency(
        lambda q: search(q, products, index_dir=index, knowledge_dir=knowledge), queries, count
    )
    latency["engine_suggest"] = sample_latency(
        lambda q: suggest(q, products, knowledge_dir=knowledge), [q[:4] for q in queries], count
    )
    try:
        from fastapi.testclient import TestClient

        from search.api import create_app
    except ImportError as error:
        for name in ("route_search", "route_suggest"):
            latency[name] = {"status": "unavailable", "reason": str(error), "p95_ms": None}
        return latency
    # Use the deployed index-loading path. Injecting products makes the API's
    # in-memory test mode deliberately ignore index_dir (and therefore FTS).
    with TestClient(create_app(index_dir=index, knowledge_dir=knowledge)) as client:

        def request(route, query):
            response = client.get(route, params={"q": query})
            response.raise_for_status()
            response.json()

        latency["route_search"] = sample_latency(lambda q: request("/search", q), queries, count)
        latency["route_suggest"] = sample_latency(
            lambda q: request("/suggest", q), [q[:4] for q in queries], count
        )
    return latency


def artifact(path):
    path = Path(path)
    return {"sha256": sha256(path), "bytes": path.stat().st_size}


def validate_engine_response(response):
    """Reject an engine that dropped the agreed retrieval/fallback evidence."""
    cards = response.get("results", [])
    count = response.get("relevant_count")
    if (
        isinstance(count, bool)
        or not isinstance(count, int)
        or count < 0
        or any(type(card.get("relevant")) is not bool for card in cards)
    ):
        raise ValueError("Engine requires relevant_count and boolean card.relevant evidence")
    if count < sum(card["relevant"] for card in cards):
        raise ValueError("Engine relevant_count contradicts displayed retrieval cards")


def _number(value):
    return "unavailable" if value is None else f"{value:.6f}"


def render_markdown(report):
    lines = [
        "# Measured search evaluation",
        "",
        "Quality is deterministic for the recorded artifacts. Latency is measured separately.",
        "Recall@4 is acceptable-target success@4; no-answer rows have no relevance score.",
        "",
    ]
    catalogue = report["quality"].get("catalogue")
    if catalogue:
        lines += [
            f"Catalogue: {catalogue['products']} products / {catalogue['variants']} variants; "
            f"scope: {catalogue['scope']}.",
            "",
        ]
    datasets = report["quality"]["datasets"]
    for name in sorted(datasets, key=lambda name: (name != "v1", name)):
        dataset = datasets[name]
        lines += [
            f"## {name}",
            "",
            f"CSV SHA256: `{dataset['csv_sha256']}`; "
            f"manifest SHA256: `{dataset['manifest_sha256']}`; "
            f"population: {dataset['population']}; freeze: {dataset['freeze']}.",
            "",
        ]
        for split in sorted(dataset["splits"]):
            result = dataset["splits"][split]
            lines += [
                f"### {split} ({result['population']} queries)",
                "",
                "| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
            ]
            for system in ("engine", "naive", "website"):
                metrics = result["systems"][system]
                a = metrics["aggregate"]
                lines += [
                    f"| {system} | {a['counts']['observed']}/{a['counts']['queries']} | "
                    + " | ".join(_number(a[m]) for m in METRICS)
                    + " |"
                ]
            lines += ["", "Per-metric denominators (metric order follows the table):", ""]
            for system in ("engine", "naive", "website"):
                metrics = result["systems"][system]
                lines += [
                    f"- {system}: "
                    + ", ".join(f"{m}={metrics['aggregate']['denominators'][m]}" for m in METRICS)
                ]
            lines += ["", "Thresholds (engine, with eligible coverage):", ""]
            for metric in THRESHOLDS:
                check = result["thresholds"][metric]
                lines += [
                    f"- {metric}: {_number(check['value'])}; target {check['target']}; "
                    f"passed={check['passed']}; n={check['denominator']}; "
                    f"coverage={_number(check['coverage'])}"
                ]
            lines += ["", "Paired comparisons (engine minus baseline):", ""]
            for system in ("naive", "website"):
                comparison = result["comparisons"][system]
                lines += [
                    f"- {system}: {comparison['status']}; "
                    f"n={comparison['paired_queries']}; "
                    f"ΔHit@1={_number(comparison['delta']['hit_at_1'])}; "
                    f"ΔRecall@4={_number(comparison['delta']['recall_at_4'])}"
                ]
            lines += [
                "",
                result["comparisons"]["website"]["reason"],
                "",
                "Per-phenomenon engine quality (overlapping tags):",
                "",
                "| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |",
                "|---|---:|---:|---:|---:|---:|",
            ]
            for tag, a in sorted(result["systems"]["engine"]["per_phenomenon"].items()):
                lines += [
                    f"| {tag} | {a['counts']['queries']} | {a['denominators']['hit_at_1']} | "
                    f"{_number(a['hit_at_1'])} | {_number(a['recall_at_4'])} | "
                    f"{_number(a['intent_accuracy'])} |"
                ]
            lines += ["", "Engine failures (full per-query evidence in metrics.json):", ""]
            for case in result["cases"]:
                failures = case["systems"]["engine"]["failures"]
                if failures:
                    query = case["query"].replace("\n", " ").replace("`", "'")
                    lines += [f"- `{case['query_id']}` / `{query}`: {', '.join(failures)}"]
            lines.append("")
    lines += ["## Latency", "", report["latency"]["policy"], ""]
    if "machine" in report["latency"]:
        lines += [json.dumps(report["latency"]["machine"], ensure_ascii=False, sort_keys=True), ""]
    for name in ("engine_search", "engine_suggest", "route_search", "route_suggest"):
        block = report["latency"][name]
        lines += [
            f"- {name}: {block['status']}; p95_ms={_number(block['p95_ms'])}; "
            f"samples={block.get('sample_count', 0)}; "
            f"initial_call_ms={_number(block.get('initial_call_ms'))}"
        ]
    lines += ["", "## Limitations", ""] + ["- " + s for s in report["quality"]["limitations"]]
    lines += ["", "## Artifacts", ""]
    for name, data in sorted(report["quality"]["artifacts"].items()):
        lines += [f"- `{name}`: SHA256 `{data['sha256']}`, {data['bytes']} bytes"]
    lines += [
        "",
        "## Reproduce",
        "",
        "```sh",
        report["command"],
        "```",
        "",
        "Repeat `--baseline-cache PATH` to consume capture and genuine manual-import roots.",
        "No website acquisition is performed. Do not tune against test or challenge.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test", "all"), default="test")
    parser.add_argument("--index", type=Path, default=project_path("data/index"))
    parser.add_argument(
        "--feed",
        type=Path,
        default=project_path("data/feed.xml"),
        help="source XML; raw offer order defines the literal baseline",
    )
    parser.add_argument("--queries", type=Path, default=project_path("data/eval/queries.csv"))
    parser.add_argument("--challenge", type=Path, default=project_path("data/eval/challenge.csv"))
    parser.add_argument("--knowledge", type=Path, default=project_path("knowledge"))
    parser.add_argument("--baseline-cache", type=Path, action="append")
    parser.add_argument("--output", type=Path, default=project_path("reports/metrics.md"))
    parser.add_argument("--json-output", type=Path, default=project_path("reports/metrics.json"))
    parser.add_argument("--latency-samples", type=int, default=100)
    args = parser.parse_args(argv)
    if args.latency_samples < 1:
        parser.error("--latency-samples must be positive")
    from search.rank import search

    feed_hash = sha256(args.feed)
    index_metadata = args.index / "metadata.json"
    if index_metadata.exists() and json.loads(index_metadata.read_text())["source_sha256"] != (
        feed_hash
    ):
        raise ValueError("Source feed hash does not match the built index")
    products = load_products(args.index)
    metadata = {
        p.product_key: {
            "product_key": p.product_key,
            "name": p.name,
            "category_ids": p.category_ids,
            "category_path": p.category_path,
        }
        for p in products
    }
    naive = LiteralBaseline(args.feed, products)
    roots = args.baseline_cache or [project_path("data/baseline")]
    website = WebsiteBaseline(roots, products)
    datasets = {}
    latency_queries = []
    for name, path in (("v1", args.queries), ("challenge", args.challenge)):
        rows, info = corpus(path)
        selected = [row for row in rows if args.split == "all" or row["split"] == args.split]
        info["splits"] = {}
        for split in ("dev", "test"):
            population = [row for row in selected if row["split"] == split]
            if not population:
                continue
            responses = {}
            print(
                f"Evaluating {name}/{split}: {len(population)} queries", file=sys.stderr, flush=True
            )
            for number, row in enumerate(population, 1):
                responses[row["query_id"]] = search(
                    row["query"], products, index_dir=args.index, knowledge_dir=args.knowledge
                )
                validate_engine_response(responses[row["query_id"]])
                if number % 50 == 0:
                    print(f"  {number}/{len(population)}", file=sys.stderr, flush=True)
            info["splits"][split] = evaluate_split(population, responses, naive, website, metadata)
            if name == "v1":
                # Spread the deterministic workload over the complete split, not its first names.
                latency_queries += [
                    population[i * len(population) // min(10, len(population))]["query"]
                    for i in range(min(10, len(population)))
                ]
        datasets[name] = info
    artifacts = {}
    paths = [args.feed, args.index / "products.json", args.index / "search.sqlite3"]
    paths += sorted(args.knowledge.rglob("*.yaml")) + sorted(args.knowledge.rglob("*.json"))
    paths += sorted(project_path("src/search").glob("*.py"))
    paths += [
        project_path("data/eval/label_audit.json"),
        project_path("uv.lock"),
        project_path("pyproject.toml"),
    ]
    for path in paths:
        if path.is_file():
            artifacts[str(path)] = artifact(path)
    source_manifest = args.queries.with_name("manifest.json")
    expected_source = (
        json.loads(source_manifest.read_text()).get("catalog_source", {}).get("sha256")
        if source_manifest.exists()
        else None
    )
    report = {
        "schema_version": 1,
        "quality": {
            "artifacts": artifacts,
            "datasets": datasets,
            "catalogue": {
                "products": len(products),
                "variants": sum(len(p.variants) for p in products),
                "source_sha256": feed_hash,
                "scope": "frozen full feed"
                if feed_hash == expected_source
                else "other catalogue; not full-feed quality evidence",
            },
            "limitations": LIMITATIONS,
        },
        "latency": measure_latency(
            products, args.index, args.knowledge, latency_queries, args.latency_samples
        ),
    }
    # A quality-only digest deliberately excludes timing and the invocation's output locations.
    report["quality_sha256"] = hashlib.sha256(
        json.dumps(report["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()
    report["command"] = shlex.join(
        ["uv", "run", "python", "-m", "search.eval", *(argv if argv is not None else sys.argv[1:])]
    )
    markdown = render_markdown(report)
    for path, body in (
        (args.output, markdown),
        (
            args.json_output,
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            + "\n",
        ),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
