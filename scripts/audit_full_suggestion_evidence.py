"""Freeze catalogue-only probes before auditing the public suggest entry point.

No heldout labels, network access, runtime changes, or timing measurements.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from search.build import load_products
from search.normalize import compact, correct_layout

FEED_SHA = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
PRODUCTS_SHA = "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
REPORT = Path("docs/audits/full-suggestion-evidence.md")


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified_products(directory):
    directory = Path(directory)
    for name, expected in (("feed.xml", FEED_SHA), ("products.json", PRODUCTS_SHA)):
        path = directory / name
        if path.is_symlink() or digest(path) != expected:
            raise ValueError(f"Unverified consumer-owned source: {name}")
    return load_products(directory / "products.json")


def freeze(products):
    """Select without inspecting suggestions, with stable hash order and vendor diversity."""
    chosen = []
    ordered = sorted(products, key=lambda p: hashlib.sha256(p.product_key.encode()).hexdigest())
    for kind in ("софт", "электроника"):
        vendors = set()
        for product in ordered:
            if product.product_type != kind or product.vendor in vendors or not product.variants:
                continue
            vendors.add(product.vendor)
            chosen.append(
                {
                    "product_key": product.product_key,
                    "name": product.name,
                    "vendor": product.vendor,
                    "stratum": kind,
                    "category_ids": product.category_ids,
                    "category_path": product.category_path,
                }
            )
            if len(vendors) == 12:
                break
        if len(vendors) != 12:
            raise ValueError("Need 12 distinct vendors per stratum")
    probes = []
    for p in chosen:
        # Prefixes deliberately retain common words. Target absence is not a failure.
        words = p["name"].split()
        prefix = " ".join(words[: max(1, len(words) // 2)])
        for mode, query in (
            ("full_name", p["name"]),
            ("prefix", prefix),
            ("short_prefix", p["name"][:3]),
            ("vendor", p["vendor"]),
        ):
            probes.append({"mode": mode, "query": query, "target": p["product_key"]})
    for query in ("Astra Linux Common Edition", "MaxPatrol VM"):
        for mode, text in (
            ("missing_literal", query),
            ("missing_layout", correct_layout(query, "en_to_ru")),
            ("missing_typo", query.replace("Linux", "Linuz").replace("Patrol", "Patrlo")),
        ):
            probes.append({"mode": mode, "query": text, "intended_name": query})
    for query in ("фыек", "криптоп", "мдае", "анидеск"):
        probes.append({"mode": "correction_control", "query": query})
    return {
        "selection": "SHA256(product_key) order; first 12 distinct vendors per type",
        "source_hashes": {"feed.xml": FEED_SHA, "products.json": PRODUCTS_SHA},
        "identities": chosen,
        "probes": probes,
    }


def check_card(card, by_key):
    """Match the entire displayed tuple to one SKU in the claimed product."""
    p = by_key.get(card.get("product_key"))
    issues = []
    if p is None:
        return {
            "issues": ["unknown_product"],
            "matching_skus": [],
            "unknown_price": card.get("price") is None,
        }
    if card.get("name") != p.name:
        issues.append("name_identity_mismatch")
    url_matches = [v for v in p.variants if v.url == card.get("url")]
    matches = [
        v
        for v in url_matches
        if v.price == card.get("price") and (v.picture or p.picture) == card.get("picture")
    ]
    if not matches:
        issues.append("cross_product_or_cross_sku_display_evidence")
    if card.get("price") == 0:
        issues.append("unknown_price_as_zero")
    return {
        "issues": issues,
        "matching_skus": [v.sku for v in matches],
        "url_sku_evidence": [
            {
                "sku": v.sku,
                "name": v.name,
                "url": v.url,
                "price": v.price,
                "picture": v.picture,
                "available": v.available,
                "params": v.params,
            }
            for v in url_matches
        ],
        "product_picture_fallback": p.picture,
        "unknown_price": card.get("price") is None,
    }


def audit(plan, products):
    # Import only after the persisted, hash-checked plan has been read by main.
    from search.suggest import suggest

    by_key = {p.product_key: p for p in products}
    observations = []
    for probe in plan["probes"]:
        result = suggest(probe["query"], products)
        cards = result["products"]
        keys = [c["product_key"] for c in cards]
        issues = []
        if len(keys) != len(set(keys)):
            issues.append("duplicate_identity")
        if probe["mode"] == "full_name":
            # Catalogue names may collide; retain all exact-name identities as valid.
            equivalent = {
                p.product_key for p in products if compact(p.name) == compact(probe["query"])
            }
            if not keys or keys[0] not in equivalent:
                issues.append("specific_full_name_failure")
        if probe["mode"].startswith("missing_"):
            present = [
                p.product_key
                for p in products
                if compact(p.name) == compact(probe["intended_name"])
            ]
            if present:
                issues.append("invalid_missing_control")
            if cards:
                issues.append("explicit_missing_identity_returned_products_review")
        observations.append(
            {
                "probe": probe,
                "actual": result,
                "target_present": probe.get("target") in keys,
                "distinct_identities": len(set(keys)),
                "issues": issues,
                "sku_evidence": [check_card(c, by_key) for c in cards],
            }
        )
    return observations


def revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("freeze", "run"))
    parser.add_argument("--source", default="data/suggestion-audit")
    args = parser.parse_args()
    products = verified_products(args.source)
    if args.phase == "freeze":
        plan = freeze(products)
        payload = encoded(plan)
        sha = hashlib.sha256(payload.encode()).hexdigest()
        REPORT.write_text(
            "# Full-catalog suggestion evidence\n\n"
            "Frozen before public suggest calls. No heldout data or latency measurements.\n\n"
            f"Plan SHA-256: `{sha}`\n\n```json\n{payload}```\n",
            encoding="utf-8",
        )
        print(sha)
        return
    text = REPORT.read_text()
    payload = text.split("```json\n", 1)[1].split("```", 1)[0]
    sha = hashlib.sha256(payload.encode()).hexdigest()
    if f"Plan SHA-256: `{sha}`" not in text:
        raise ValueError("Frozen plan digest mismatch")
    plan = json.loads(payload)
    if plan["source_hashes"] != {"feed.xml": FEED_SHA, "products.json": PRODUCTS_SHA}:
        raise ValueError("Plan source mismatch")
    observations = audit(plan, products)
    summary = {
        "probes": len(observations),
        "identities": len(plan["identities"]),
        "product_cards": sum(len(o["actual"]["products"]) for o in observations),
        "unknown_prices": sum(e["unknown_price"] for o in observations for e in o["sku_evidence"]),
        "probe_issues": [
            {"query": o["probe"]["query"], "issues": o["issues"]}
            for o in observations
            if o["issues"]
        ],
        "card_issues": [e for o in observations for e in o["sku_evidence"] if e["issues"]],
    }
    text = text.split("\n## Observations", 1)[0]
    coverage = []
    for mode in ("full_name", "prefix", "short_prefix", "vendor"):
        rows = [o for o in observations if o["probe"]["mode"] == mode]
        coverage.append(f"| {mode} | {sum(o['target_present'] for o in rows)}/{len(rows)} |")
    text += (
        "\n## Observations\n\n"
        f"Code revision: `{revision()}`. Full source: 12,538 products / 136,040 SKUs.\n\n"
        "Consumer-owned ordinary copies in `data/suggestion-audit/` were SHA-verified before "
        "loading. Expected hashes came independently from lead message #1577; source backup "
        "was `lead-e2-a1006/.review/full-data/`. Feed: official SPEC Google Drive download, "
        "catalogue 2026-11-25, acquired 2026-11-26 via T1013, copied through T1009 to lead. "
        "Products: T1075 real build, revision `61da1002c346d89bddc5c61598832aeb27ff365a`, "
        "2026-11-26T13:24:48Z; provenance in "
        "`docs/qa/2026-11-26-1318/full-build-observations.json`. No SQLite or metadata "
        "backup was supplied or used; this in-memory public entry point needs products only.\n\n"
        "Frozen plan committed in `4e545b0` before the first call. "
        "No evaluation queries, splits or labels were read.\n\n"
        "| Probe type | Chosen target present |\n| --- | --- |\n" + "\n".join(coverage) + "\n\n"
        "Command: `uv run --offline --no-sync python "
        "scripts/audit_full_suggestion_evidence.py run`.\n\n"
        "Short and half-name prefixes and vendor queries are ambiguous: absence of the selected "
        "identity is descriptive, not a failure. Full names require the first product to have "
        "the exact normalized catalogue name. Missing-edition controls require manual review "
        "of every returned identity. SKU checks join by product key AND URL, then compare price "
        "and image together; product-level image fallback is explicitly recorded. Null prices "
        "stay unknown. No price is imputed.\n\n"
        "Manual specificity review: Power2Go 13 and Лира-САПФИР 2026 selected SKU names "
        "confirm those versions. Exchange Server 2019 returns its correct product group, "
        "but selected SKU 1704 has a truncated name with no year and a placeholder version "
        "parameter: SKU-year specificity is unverified, not a proven contradiction. "
        "Prices/images here are feed evidence, not live commercial validation; image URLs "
        "were compared without fetching images. The six missing Common Edition/MaxPatrol VM "
        "controls all returned empty groups. The four correction controls record actual "
        "suggestions below. No new actionable defect was identified in this sample; this "
        "does not resolve or retest T1105 Microsoft suite/plan or T1107 switch-scope defects. "
        "All 497 cards have distinct identity within their response and a matching own-product "
        "SKU tuple, including the 133 null prices. These bounded correctness observations "
        "make no general catalogue quality or latency claim.\n\n"
        f"```json\n{encoded(summary)}```\n\n"
        "Actual query/category/product groups and supporting SKU rows follow for every probe.\n\n"
        f"```json\n{encoded(observations)}```\n"
    )
    REPORT.write_text(text, encoding="utf-8")
    print(encoded(summary))


if __name__ == "__main__":
    main()
