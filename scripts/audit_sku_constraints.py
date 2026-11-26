#!/usr/bin/env python3
"""Independent selected-SKU audit; never contributes to product relevance metrics.

Run: uv run python scripts/audit_sku_constraints.py --feed <original-feed.xml>
The frozen manifest holds source names/parameters and acceptable IDs, not rank output.
Only explicit SKU evidence certifies a field; product names are never consulted.
"""

import argparse
import csv
import hashlib
import importlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from lxml import etree

from search import project_path
from search.build import load_products
from search.feed import parse_feed

CASES = project_path("data/eval/sku_constraints.csv")
MANIFEST = project_path("data/eval/sku_constraints_manifest.json")
FROZEN_PATHS = (
    "data/eval/queries.csv",
    "data/eval/manifest.json",
    "data/eval/challenge.csv",
    "data/eval/challenge_manifest.json",
    "data/eval/label_audit.json",
)


def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sku_fields(variant):
    """Conservative evidence reader, independent of query understanding and ranking.

    Counts mean the exact advertised licence configuration, not capacity >= demand.
    Repeated conflicting values, placeholders, ESD and upgrade/support status stay unknown.
    Version/year in compatibility text never proves the primary product version/year.
    """
    name = variant.name.casefold().replace("ё", "е")
    candidates = {}

    def add(key, value, evidence):
        if value is not None:
            candidates.setdefault(key, []).append((value, evidence))

    for index, param in enumerate(variant.params):
        key, value = param["name"].casefold(), param["value"].casefold().strip()
        evidence = {"field": f"params[{index}]", **param}
        if key == "версия" and re.fullmatch(r"\d+(?:\.\d+)+", value):
            add("version", value, evidence)
        if key == "срок действия":
            match = re.fullmatch(r"(\d+)\s*мес\.?", value)
            if match:
                add("duration_months", int(match[1]), evidence)
            elif value == "бессрочная":
                add("duration_months", "perpetual", evidence)
        if key in {"к-во пользователей до", "к-во узлов"} and value.isdecimal():
            add("users" if "пользователей" in key else "devices", int(value), evidence)
        if key == "тип лицензии":
            status = {"полная версия": "new", "full": "new", "продление": "renewal"}
            # Preserve incompatible support/upgrade values to avoid certifying a bundle.
            add("license_type", status.get(value, f"other:{value}"), evidence)
        if key in {"операционная система", "поддерживаемые ос", "операционные системы"}:
            if value in {"windows", "linux", "macos"}:
                add("os", value, evidence)

    def named(key, value, match):
        add(key, value, {"field": "name", "text": variant.name, "matched": match[0]})

    # Primary CryptoPro identity only: OCSP Server/support mentions do not set CSP version.
    match = re.match(r"криптопро csp (?:версии )?(\d+\.\d+)\b", name)
    if not match:
        match = re.match(r"криптопро csp \(бессрочная лицензия скзи криптопро csp (\d+\.\d+)", name)
    if not match and name.startswith("криптопро csp для astra linux se, лицензия"):
        match = re.search(r"скзи криптопро csp версии (\d+\.\d+)\b", name)
    if match:
        named("version", match[1], match)
    # Ignore all years after the opening parenthesis (SA, compatibility, dates).
    primary = name.split("(")[0]
    if primary.startswith("microsoft office "):
        years = re.findall(r"\b20\d{2}\b", primary)
        if len(set(years)) == 1:
            match = re.search(r"\b20\d{2}\b", primary)
            named("year", int(match[0]), match)
    for key, pattern in (
        ("users", r"\b(\d+) пользователей\b"),
        ("devices", r"\bна (\d+) (?:пк|компьютер(?:а|ов)?|устройств)\b"),
    ):
        if match := re.search(pattern, name):
            named(key, int(match[1]), match)
    # This exact slash-separated KSOS configuration explicitly covers both counts.
    if match := re.search(r"на (\d+) пк/мобильных устройств/пользователей", name):
        named("users", int(match[1]), match)
        named("devices", int(match[1]), match)
    if match := re.search(r"для рабочей станции (windows|linux)\b", name):
        named("os", match[1], match)
    if primary.startswith("microsoft office ") and "for mac" in primary:
        match = re.search("for mac", primary)
        named("os", "macos", match)
    result = {}
    for key, items in candidates.items():
        values = {canonical(value) for value, _ in items}
        value = items[0][0] if len(values) == 1 else None
        if key == "license_type" and str(value).startswith("other:"):
            value = None
        result[key] = {"value": value, "evidence": [e for _, e in items]}
    return result


def match_fields(fields, constraints):
    verdicts = {}
    for key, wanted in constraints.items():
        actual = fields.get(key, {}).get("value")
        verdicts[key] = (
            "unverified" if actual is None else "satisfied" if actual == wanted else "violated"
        )
    return verdicts


def combined(verdicts):
    values = set(verdicts.values())
    return (
        "violated"
        if "violated" in values
        else "unverified"
        if "unverified" in values
        else "satisfied"
    )


def same_source(variant, witness):
    """Fixture projection omits exact documented placeholders, not meaningful fields."""
    placeholders = {
        "другое или отсутствует",
        "не определено",
        "не определен",
        "не определена",
        "не указано",
    }

    def meaningful(params):
        return [p for p in params if p["value"].strip().casefold() not in placeholders]

    return (
        variant.name == witness["name"]
        and variant.url == witness["url"]
        and meaningful(variant.params) == meaningful(witness["params"])
    )


def load_cases(path=CASES, manifest_path=MANIFEST):
    manifest = json.loads(Path(manifest_path).read_text())
    if digest(path) != manifest["csv_sha256"]:
        raise ValueError("Frozen SKU cases hash changed")
    for relative, expected in manifest["frozen_product_corpora"].items():
        if digest(project_path(relative)) != expected:
            raise ValueError(f"Frozen product corpus changed: {relative}")
    with Path(path).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        if (
            hashlib.sha256(canonical(row).encode()).hexdigest()
            != manifest["case_hashes"][row["id"]]
        ):
            raise ValueError(f"Frozen case changed: {row['id']}")
        row["constraints"] = json.loads(row["constraints"])
        row["acceptable_skus"] = json.loads(row["acceptable_skus"])
    return rows, manifest


def audit_case(case, response, products, inspection=None):
    """Audit the requested product's first returned card; record relevance separately."""
    cards = response.get("results", [])
    target = next((p for p in products if p.product_key == case["product_key"]), None)
    position, card = next(
        ((i, c) for i, c in enumerate(cards, 1) if c["product_key"] == case["product_key"]),
        (None, None),
    )
    result = {
        "id": case["id"],
        "query": case["query"],
        "constraints": case["constraints"],
        "query_understanding": response.get("understanding"),
        "expected_configuration": case["expectation"],
        "acceptable_skus": case["acceptable_skus"],
        "product_key": case["product_key"],
        "product_hit_at_1": bool(cards and cards[0]["product_key"] == case["product_key"]),
        "target_card_rank": position,
        "selected_sku": card.get("selected_sku") if card else None,
        "top_result": {k: cards[0].get(k) for k in ("product_key", "selected_sku")}
        if cards
        else None,
    }
    if card is None or target is None:
        return {
            **result,
            "status": "violated",
            "reason": "Requested product card missing",
            "field_verdicts": {},
            "evidence": {},
        }
    sku = card.get("selected_sku")
    listed = any(v.get("sku") == sku for v in card.get("variants", []))
    variant = next((v for v in target.variants if v.sku == sku), None)
    if not listed or variant is None:
        return {
            **result,
            "status": "violated",
            "reason": "selected_sku absent from card/catalogue",
            "field_verdicts": {},
            "evidence": {},
            "selected_sku_in_card": listed,
        }
    fields = sku_fields(variant)
    verdicts = match_fields(fields, case["constraints"])
    frozen = inspection.get(case["product_key"], {}) if inspection else {}
    witnesses = frozen.get("variants", [])
    witness = next((v for v in witnesses if v["sku"] == sku), None)
    result.update(
        {
            "selected_sku_in_card": True,
            "field_verdicts": verdicts,
            "evidence": {
                key: fields.get(key, {"value": None, "evidence": []}) for key in case["constraints"]
            },
            "source_sku": {
                "sku": sku,
                "name": variant.name,
                "url": variant.url,
                "params": variant.params,
                "description_context_only": variant.description,
            },
            "card_explanation": card.get("explanation"),
            "card_constraint_status": card.get("constraint_status"),
            "frozen_source_evidence_verified": bool(witness and same_source(variant, witness)),
        }
    )
    status = combined(verdicts)
    result["sku_match_status"] = status
    if case["expectation"] == "unavailable":
        current = {v.sku: v for v in target.variants}
        complete = (
            frozen.get("complete_group", False)
            and set(current) == {v["sku"] for v in witnesses}
            and all(same_source(current[v["sku"]], v) for v in witnesses)
            and all(
                combined(match_fields(sku_fields(v), case["constraints"])) == "violated"
                for v in target.variants
            )
        )
        result["complete_unavailable_scope_verified"] = bool(complete)
        if not complete:
            result.update(status="unverified", reason="Complete unavailable scope not verified")
            return result
        # A mismatch is honest only when explicitly acknowledged for this configuration.
        marker = card.get("constraint_status", {})
        marked = any(
            isinstance(marker.get(key), str)
            and marker[key] in {"conflict", "mismatch", "violated", "unavailable"}
            for key in case["constraints"]
        )
        explanation = str(card.get("explanation", "")).casefold()
        explained = any(
            term in explanation
            for term in (
                "не найден",
                "не соответств",
                "нет подходящ",
                "ограничен",
                "недоступ",
                "не выполн",
            )
        )
        result["unavailable_explicitly_marked"] = bool(marked and explained)
        result["status"] = "satisfied" if marked and explained else "violated"
        result["reason"] = (
            "Unavailable configuration handling; no selected SKU is certified as matching"
        )
    else:
        result["status"] = status
        result["reason"] = "Exact SKU field comparison; unknown evidence cannot certify a match"
        if status == "satisfied" and sku not in case["acceptable_skus"]:
            result.update(status="unverified", reason="Matching SKU outside frozen acceptable IDs")
        elif status == "satisfied" and inspection and not result["frozen_source_evidence_verified"]:
            result.update(
                status="unverified", reason="Selected SKU differs from frozen source evidence"
            )
        result["sku_match_status"] = result["status"]
    return result


def run_audit(cases, products, manifest, search_fn, index_dir=None):
    rows = [
        audit_case(
            c,
            search_fn(c["query"], products, index_dir=index_dir, limit=10),
            products,
            manifest.get("inspection"),
        )
        for c in cases
    ]
    counts = {
        status: sum(r["status"] == status for r in rows)
        for status in ("satisfied", "violated", "unverified")
    }
    sku_counts = {
        status: sum(r.get("sku_match_status", "violated") == status for r in rows)
        for status in counts
    }
    answerable = [r for r in rows if r["expected_configuration"] == "satisfiable"]
    return {
        "schema_version": 1,
        "case_version": manifest["version"],
        "frozen_at": manifest["frozen_at"],
        "csv_sha256": manifest["csv_sha256"],
        "case_source": manifest["source"],
        "frozen_product_corpora": manifest["frozen_product_corpora"],
        "case_count": len(rows),
        "counts": counts,
        "rates": {k: v / len(rows) if rows else 0 for k, v in counts.items()},
        "policy": "Target product card within top10; product Hit@1 separately descriptive. "
        "Satisfied includes honest unavailable handling, never a licence match. "
        "Exact advertised counts; unknown fields unverified. No product-metric changes. "
        "Only SKU names/parameters certify fields under the frozen evidence policy. "
        "Descriptions are recorded as context: an unverified OS verdict does not disprove "
        "a runtime match supported by a platform description (e.g. Linux/Windows).",
        "configuration_counts": dict(Counter(c["expectation"] for c in cases)),
        "selected_sku_counts": sku_counts,
        "selected_sku_rates": {k: v / len(rows) if rows else 0 for k, v in sku_counts.items()},
        "satisfiable_configuration_counts": {
            status: sum(r["status"] == status for r in answerable) for status in counts
        },
        "cases": rows,
    }


def validate_inspection(products, manifest):
    by_key = {p.product_key: p for p in products}
    result = {}
    for key, frozen in manifest["inspection"].items():
        product = by_key.get(key)
        actual = {v.sku: v for v in product.variants} if product else {}
        matched = sum(
            v["sku"] in actual and same_source(actual[v["sku"]], v) for v in frozen["variants"]
        )
        result[key] = {
            "frozen_skus": frozen["variant_count"],
            "provided_skus": len(actual),
            "exact_source_matches": matched,
            "complete_frozen_group_verified": matched == len(actual) == frozen["variant_count"],
        }
    return result


def verify_source(path, manifest):
    """Independently compare frozen witnesses to original XML, without the feed builder."""
    source_hash = digest(path)
    if source_hash != manifest["source"]["sha256"]:
        raise ValueError("Original source hash differs from frozen provenance")
    expected = {v["sku"]: v for g in manifest["inspection"].values() for v in g["variants"]}
    counts, seen, total = Counter(), set(), 0
    for _, offer in etree.iterparse(
        str(path),
        events=("end",),
        tag="offer",
        load_dtd=False,
        no_network=True,
        resolve_entities=False,
    ):
        total += 1
        key, sku = "group:" + str(offer.get("group_id")), offer.get("id")
        if key in manifest["inspection"]:
            counts[key] += 1
            params = [
                {"name": p.get("name"), "value": (p.text or "").strip(), "unit": p.get("unit")}
                for p in offer.findall("param")
            ]
            raw = {
                "sku": sku,
                "name": (offer.findtext("name") or "").strip(),
                "url": (offer.findtext("url") or "").strip(),
                "params": params,
            }
            witness = expected.get(sku)
            if witness is None or any(raw[k] != witness[k] for k in raw):
                raise ValueError(f"Raw source differs from frozen witness: {sku}")
            seen.add(sku)
        offer.clear()
        while offer.getprevious() is not None:
            del offer.getparent()[0]
    if (
        total != manifest["source"]["index_metadata"]["variants"]
        or seen != set(expected)
        or dict(counts) != {k: g["variant_count"] for k, g in manifest["inspection"].items()}
    ):
        raise ValueError("Incomplete raw source/group inspection")
    return {
        "source_sha256": source_hash,
        "raw_offers": total,
        "exact_frozen_witnesses": len(seen),
        "complete_group_counts": dict(counts),
    }


def markdown(report):
    lines = [
        "# Selected-SKU constraint compliance (separate from product relevance)",
        "",
        f"Frozen cases: `{report['csv_sha256']}`; version {report['case_version']}.",
        f"Manifest: `{report['manifest_sha256']}`. Frozen at {report['frozen_at']}.",
        f"Original full source: `{report['case_source']['sha256']}` "
        f"({report['case_source']['date']}).",
        "",
        report["policy"],
        "",
        f"Scope: {report['catalogue']['scope']}",
        f"Measured catalogue: {report['catalogue']['products']} products / "
        f"{report['catalogue']['skus']} SKUs; SHA-256 `{report['catalogue']['sha256']}`.",
        f"Code revision: `{report['revision']}`; rank SHA-256 "
        f"`{report['rank_module_sha256']}`.",
        "",
        "Audit outcome (including honest handling of unavailable requests):",
        "",
        "| Audit outcome | Count | Rate |",
        "|---|---:|---:|",
    ]
    for status, count in report["counts"].items():
        lines.append(f"| {status} | {count} | {report['rates'][status]:.2%} |")
    lines += [
        "",
        "Selected-SKU field matching (unavailable configurations cannot match):",
        "",
        "| SKU match | Count | Rate |",
        "|---|---:|---:|",
    ]
    for status, count in report["selected_sku_counts"].items():
        lines.append(f"| {status} | {count} | {report['selected_sku_rates'][status]:.2%} |")
    if verification := report.get("raw_source_verification"):
        lines += [
            "",
            f"Independent raw XML verification: {verification['raw_offers']} offers, "
            f"{verification['exact_frozen_witnesses']} exact frozen SKU witnesses, "
            f"{len(verification['complete_group_counts'])} complete groups.",
        ]
    lines += [
        "",
        "| Case / actual query | Selected SKU | Configuration | SKU match | Audit outcome | "
        "Product Hit@1 | Fields |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["cases"]:
        query = row["query"].replace("|", "\\|")
        lines.append(
            f"| {row['id']}: {query} | {row['selected_sku']} | {row['expected_configuration']} | "
            f"{row.get('sku_match_status', 'violated')} | {row['status']} | "
            f"{row['product_hit_at_1']} | {canonical(row['field_verdicts'])} |"
        )
    lines += [
        "",
        "Exact names, parameter locations, requested/observed values, card explanations "
        "and unavailable handling are in the companion JSON. No baseline/product score "
        "is certified by this audit.",
        "",
        f"Reproduce: `{report['command']}`",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--feed", type=Path)
    source.add_argument("--index", type=Path)
    parser.add_argument(
        "--verify-source", type=Path, help="Verify frozen witnesses against raw XML"
    )
    parser.add_argument("--output", type=Path, default=project_path("reports/sku_constraints"))
    args = parser.parse_args(argv)
    cases, manifest = load_cases()
    try:
        rank = importlib.import_module("search.rank")
    except ModuleNotFoundError as exc:
        if exc.name != "search.rank":
            raise
        parser.exit(
            2, "Dependency unavailable: merged search.rank required; no compliance score.\n"
        )
    path = args.feed or args.index or project_path("tests/fixtures/feed_sample.xml")
    catalogue_hash = digest(path / "products.json" if path.is_dir() else path)
    # Reject unverified full-source inputs before invoking ranking or emitting metrics.
    verification = verify_source(args.verify_source, manifest) if args.verify_source else None
    if verification:
        expected = manifest["source"][
            "index_products_sha256" if args.index else "sha256"
        ]
        if catalogue_hash != expected:
            raise ValueError("Measured catalogue hash differs from frozen source provenance")
    products = parse_feed(path) if not args.index else load_products(path)
    report = run_audit(cases, products, manifest, rank.search, args.index)
    report["manifest_sha256"] = digest(MANIFEST)
    report["frozen_evidence_validation"] = validate_inspection(products, manifest)
    report["raw_source_verification"] = verification
    report["catalogue"] = {
        "scope": "Provided source only; no claim about other catalogue snapshots",
        "path": str(path),
        "sha256": catalogue_hash,
        "products": len(products),
        "skus": sum(len(p.variants) for p in products),
    }
    report["revision"] = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    report["audit_script_sha256"] = digest(__file__)
    report["rank_module_sha256"] = digest(rank.__file__)
    option = "--index" if args.index else "--feed"
    report["command"] = f"uv run python scripts/audit_sku_constraints.py {option} {path}"
    if args.verify_source:
        report["command"] += f" --verify-source {args.verify_source}"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(".json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    args.output.with_suffix(".md").write_text(markdown(report))
    print(
        canonical(
            {
                "case_count": report["case_count"],
                "counts": report["counts"],
                "rates": report["rates"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
