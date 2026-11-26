"""Read-only direct XML versus products.json population audit (no search imports)."""

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
ABSENT = {"audit_value": "absent"}


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def same(expected, actual):
    """JSON type-sensitive comparison: False is not a price or integer zero."""
    if type(expected) is not type(actual):
        return False
    if isinstance(expected, dict):
        return expected.keys() == actual.keys() and all(
            same(value, actual[key]) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(expected) == len(actual) and all(
            same(left, right) for left, right in zip(expected, actual, strict=True)
        )
    return expected == actual


def first_difference(expected, actual, path):
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted(expected.keys() | actual.keys()):
            left, right = expected.get(key, ABSENT), actual.get(key, ABSENT)
            if not same(left, right):
                return first_difference(left, right, f"{path}.{key}")
    if isinstance(expected, list) and isinstance(actual, list):
        for index in range(max(len(expected), len(actual))):
            left = expected[index] if index < len(expected) else ABSENT
            right = actual[index] if index < len(actual) else ABSENT
            if not same(left, right):
                return first_difference(left, right, f"{path}[{index}]")
    return {"field": path, "expected": expected, "actual": actual}


class Checks:
    def __init__(self, max_diagnostics):
        self.counts = defaultdict(Counter)
        self.diagnostics = []
        self.max_diagnostics = max_diagnostics

    def compare(self, field, expected, actual, *, sku=None, product_key=None):
        equal = same(expected, actual)
        self.counts[field]["matching" if equal else "mismatching"] += 1
        if not equal and len(self.diagnostics) < self.max_diagnostics:
            self.diagnostics.append(
                {"sku": sku, "product_key": product_key,
                 **first_difference(expected, actual, field)}
            )

    def numeric(self, field, expected, actual, **identity):
        # Decimal text comparison permits JSON int/float spelling, without accepting bool.
        if expected is not None and type(actual) in (int, float) and math.isfinite(actual):
            self.compare(field, str(Decimal(str(expected)).normalize()),
                         str(Decimal(str(actual)).normalize()), **identity)
        else:
            self.compare(field, expected, actual, **identity)

    def result(self):
        return {
            key: {
                "compared": counts["matching"] + counts["mismatching"],
                "matching": counts["matching"],
                "mismatching": counts["mismatching"],
            }
            for key, counts in sorted(self.counts.items())
        }


def price_value(raw):
    if raw is None or not raw.strip():
        return None, "missing_or_blank"
    value = Decimal(raw)
    if not value.is_finite() or value < 0:
        raise ValueError(f"Invalid source price: {raw!r}")
    return (float(value), "positive") if value else (None, "zero_to_null")


def direct_offers(path, categories):
    """Stream source independently; keep only categories and one XML offer subtree."""
    context = etree.iterparse(
        str(path), events=("start", "end"), resolve_entities=False,
        no_network=True, load_dtd=False, huge_tree=False,
    )
    root = None
    for event, node in context:
        if root is None:
            root = node
            if root.tag != "yml_catalog":
                raise ValueError("Expected yml_catalog")
        info = root.getroottree().docinfo
        if info.doctype and (
            info.system_url != "shops.dtd" or info.public_id
            or (info.internalDTD is not None and list(info.internalDTD.iterentities()))
        ):
            raise ValueError("Unsupported DTD; only inert shops.dtd is accepted")
        if event != "end" or node.tag not in {"category", "offer"}:
            continue
        if node.tag == "category":
            key = node.get("id")
            if not key or key in categories:
                raise ValueError("Missing or duplicate source category id")
            categories[key] = (node.text or "", node.get("parentId"))
        else:
            fields = defaultdict(list)
            params, unrepresented = [], []
            for child in node:
                if not isinstance(child.tag, str):
                    raise ValueError("Unsupported XML entity/comment inside offer")
                if child.tag == "param":
                    params.append({"name": child.get("name", ""),
                                   "value": child.text or "", "unit": child.get("unit")})
                    extra = set(child.attrib) - {"name", "unit"}
                else:
                    fields[child.tag].append(child.text or "")
                    extra = set(child.attrib)
                if extra or len(child) or (child.tail or "").strip():
                    unrepresented.append(etree.tostring(child, encoding="unicode"))
            yield dict(node.attrib), dict(fields), params, root.get("date"), unrepresented
        node.clear()
        while node.getprevious() is not None:
            del node.getparent()[0]


def ancestry(category_id, categories):
    names, seen = [], set()
    while category_id:
        if category_id in seen:
            raise ValueError("Source category cycle")
        seen.add(category_id)
        name, category_id = categories[category_id]
        names.append(name)
    return names[::-1]


def audit(feed, products_path, expected_hashes, *, max_diagnostics=100,
          expected_offers=None, expected_products=None, index_build_revision="unspecified",
          source_url=None):
    feed, products_path = Path(feed).resolve(strict=True), Path(products_path).resolve(strict=True)
    paths = {"feed.xml": feed, "products.json": products_path}
    if set(expected_hashes) != set(paths):
        raise ValueError("Independent expected hashes must cover feed.xml and products.json")
    before = {name: sha256(path) for name, path in paths.items()}
    if before != expected_hashes:
        raise ValueError(f"SHA-256 mismatch before measurement: {before}")
    with products_path.open(encoding="utf-8") as stream:
        products = json.load(stream)
    checks = Checks(max_diagnostics)
    by_sku, product_counts, indexed_skus = {}, Counter(), Counter()
    for product in products:
        key = product["product_key"]
        product_counts[key] += 1
        for variant in product["variants"]:
            sku = variant["sku"]
            indexed_skus[sku] += 1
            by_sku.setdefault(sku, (product, variant))

    categories, groups, source_skus = {}, {}, Counter()
    # Check index emptiness before field diagnostics can exhaust the example limit.
    for field, count in (("index_products", len(products)),
                         ("index_variants", sum(indexed_skus.values()))):
        checks.compare("population.nonempty_" + field, True, count > 0)
    population, normalizations, source_tags = Counter(source_offers=0), Counter(), Counter()
    catalog_dates = set()
    for attrs, fields, params, date, unrepresented in direct_offers(feed, categories):
        def first(tag, default=None, fields=fields):
            return fields.get(tag, [default])[0]

        sku = attrs["id"]
        source_skus[sku] += 1
        population["source_offers"] += 1
        catalog_dates.add(date)
        kind = next((p["value"] for p in params if p["name"] == "Тип продукта"), "софт")
        group = attrs.get("group_id")
        key = "group:" + group if kind == "софт" else "url:" + first("url")
        identity = {"sku": sku, "product_key": key}
        population["source_offers_type:" + kind] += 1
        population["source_available_offers"] += attrs.get("available", "false").lower() == "true"
        population["source_parameters"] += len(params)
        population["source_parameters_with_unit"] += sum(p["unit"] is not None for p in params)
        if len({p["name"] for p in params}) != len(params):
            population["offers_with_repeated_parameter_names"] += 1
        source_tags.update({tag: len(values) for tag, values in fields.items()})
        checks.compare("xml.unrepresented_structure", [], unrepresented, **identity)
        product, variant = by_sku.get(sku, ({}, {}))
        checks.compare("variant.product_key", key, product.get("product_key", ABSENT), **identity)
        raw = variant.get("raw_fields", {})
        checks.compare("variant.raw_fields", {"attributes": attrs, "fields": fields},
                       variant.get("raw_fields", ABSENT), **identity)
        for section, expected in (("attributes", attrs), ("fields", fields)):
            actual = raw.get(section, {})
            for tag in sorted(expected.keys() | actual.keys()):
                checks.compare(f"variant.raw.{section}.{tag}", expected.get(tag, ABSENT),
                               actual.get(tag, ABSENT), **identity)
        expectations = {
            "sku": sku, "name": first("name"), "url": first("url"),
            "available": attrs.get("available", "false").lower() == "true",
            "currency": first("currencyId") or "RUR", "params": params,
            "picture": first("picture") or None, "vendor_code": first("vendorCode") or None,
            "description": first("description", ""),
        }
        for field, expected in expectations.items():
            checks.compare("variant." + field, expected, variant.get(field, ABSENT), **identity)
        indexed_params = variant.get("params", [])
        for index, param in enumerate(params):
            actual = indexed_params[index] if index < len(indexed_params) else {}
            for field, expected in param.items():
                checks.compare("parameter." + field, expected,
                               actual.get(field, ABSENT), **identity)
        prices = {}
        for field in ("price", "oldprice"):
            prices[field], state = price_value(first(field))
            normalizations[f"{field}.{state}"] += 1
            checks.numeric("variant." + field, prices[field],
                           variant.get(field, ABSENT), **identity)
        if not first("currencyId"):
            normalizations["currency.default_RUR"] += 1
        if "available" not in attrs:
            normalizations["availability.missing_to_false"] += 1
        category_id = first("categoryId")
        if kind == "софт" and category_id == group:
            category_id = categories[group][1]
            normalizations["category.group_to_parent"] += 1
        if key not in groups:
            population["source_products_type:" + kind] += 1
            vendor = first("vendor", "")
            cleaned_vendor = re.sub(r"^Программы и лицензии\s+", "",
                                    " ".join(vendor.split()).strip('«»" '), flags=re.I)
            if cleaned_vendor != vendor:
                normalizations["product.vendor_cleaned"] += 1
            groups[key] = {
                "sku": sku, "category_ids": [], "variant_skus": [], "prices": [],
                "available": False,
                "fields": {
                    "product_key": key,
                    "name": categories[group][0] if kind == "софт" else first("name"),
                    "vendor": cleaned_vendor, "vendor_url": first("vendorUrl") or None,
                    "category_path": ancestry(category_id, categories), "product_type": kind,
                    "picture": first("picture") or None, "description": first("description", ""),
                    "raw_fields": {
                        "vendor": vendor, "catalog_date": date, "group_id": group,
                        "complete_server": kind == "электроника"
                        and category_id in {"86563", "87268"},
                    },
                },
            }
        entry = groups[key]
        entry["variant_skus"].append(sku)
        if category_id not in entry["category_ids"]:
            entry["category_ids"].append(category_id)
        entry["available"] |= expectations["available"]
        if prices["price"] is not None:
            entry["prices"].append(prices["price"])

    for field, count in (("source_offers", population["source_offers"]),
                         ("source_products", len(groups))):
        checks.compare("population.nonempty_" + field, True, count > 0)
    indexed_products = {p["product_key"]: p for p in products}
    for key, entry in groups.items():
        actual = indexed_products.get(key, {})
        identity = {"sku": entry["sku"], "product_key": key}
        for field, expected in entry["fields"].items():
            checks.compare("product." + field, expected, actual.get(field, ABSENT), **identity)
        checks.compare("product.category_ids", entry["category_ids"],
                       actual.get("category_ids", ABSENT), **identity)
        checks.compare("product.variant_skus", entry["variant_skus"],
                       [v["sku"] for v in actual.get("variants", [])], **identity)
        checks.compare("product.available", entry["available"],
                       actual.get("available", ABSENT), **identity)
        checks.numeric("product.min_price", min(entry["prices"]) if entry["prices"] else None,
                       actual.get("min_price", ABSENT), **identity)
    # Per-identity multiplicities account for missing, extra and duplicate records.
    for sku in sorted(source_skus.keys() | indexed_skus.keys()):
        checks.compare("coverage.sku_multiplicity", source_skus[sku], indexed_skus[sku], sku=sku)
        checks.compare("coverage.source_sku_unique", 1, source_skus[sku], sku=sku)
        checks.compare("coverage.index_sku_unique", 1, indexed_skus[sku], sku=sku)
    for key in sorted(groups.keys() | product_counts.keys()):
        checks.compare("coverage.product_multiplicity", int(key in groups), product_counts[key],
                       product_key=key)
    population.update({
        "source_unique_skus": len(source_skus), "source_products": len(groups),
        "index_products": len(products), "index_variants": sum(indexed_skus.values()),
        "index_unique_skus": len(indexed_skus), "source_categories": len(categories),
        "missing_sku_occurrences": sum((source_skus - indexed_skus).values()),
        "extra_sku_occurrences": sum((indexed_skus - source_skus).values()),
    })
    if expected_offers is not None:
        checks.compare("population.expected_offers", expected_offers, population["source_offers"])
    if expected_products is not None:
        checks.compare("population.expected_products", expected_products, len(groups))
    after = {name: sha256(path) for name, path in paths.items()}
    for name in paths:
        checks.compare("immutability." + name, before[name], after[name])
    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unavailable"
    counts = checks.result()
    return {
        "schema_version": 1, "status": "pass" if all(
            row["mismatching"] == 0 for row in counts.values()) else "fail",
        "measured_at": datetime.now(UTC).isoformat(),
        "method": "independent lxml streaming extraction versus raw JSON; no search imports",
        "inputs": {name: {"path": str(path), "bytes": path.stat().st_size,
                          "expected_sha256": expected_hashes[name], "sha256_before": before[name],
                          "sha256_after": after[name]} for name, path in paths.items()},
        "code": {"audit_revision": revision, "index_build_revision": index_build_revision,
                 "sha256": {str(path.relative_to(ROOT)): sha256(path) for path in (
                     Path(__file__).resolve(), ROOT / "src/search/feed.py",
                     ROOT / "src/search/build.py", ROOT / "src/search/models.py",
                     ROOT / "knowledge/aliases.yaml")}},
        "source_url": source_url,
        "catalog_dates": sorted(catalog_dates), "population": dict(sorted(population.items())),
        "normalizations": dict(sorted(normalizations.items())),
        "source_field_occurrences": dict(sorted(source_tags.items())),
        "field_counts": counts,
        "mismatching_checks": sum(r["mismatching"] for r in counts.values()),
        "diagnostics": checks.diagnostics, "diagnostic_limit": max_diagnostics,
    }


def check_output_path(output, feed, products):
    if output is None:
        return
    for path in (feed, products):
        if output.resolve() == path.resolve() or (output.exists() and output.samefile(path)):
            raise ValueError("Output must not overwrite an audited input (path or file alias)")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed", type=Path)
    parser.add_argument("products", type=Path)
    parser.add_argument("--expected-feed-sha256", required=True)
    parser.add_argument("--expected-products-sha256", required=True)
    parser.add_argument("--expected-offers", type=int)
    parser.add_argument("--expected-products", type=int)
    parser.add_argument("--index-build-revision", default="unspecified")
    parser.add_argument("--source-url", help="Supplied acquisition provenance; no network request")
    parser.add_argument("--max-diagnostics", type=int, default=100)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.max_diagnostics < 1:
        parser.error("--max-diagnostics must be positive")
    try:
        check_output_path(args.output, args.feed, args.products)
        report = audit(
            args.feed, args.products,
            {"feed.xml": args.expected_feed_sha256, "products.json": args.expected_products_sha256},
            max_diagnostics=args.max_diagnostics, expected_offers=args.expected_offers,
            expected_products=args.expected_products,
            index_build_revision=args.index_build_revision,
            source_url=args.source_url,
        )
        text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            check_output_path(args.output, args.feed, args.products)
            args.output.write_text(text, encoding="utf-8")
    except (ValueError, OSError, KeyError, etree.XMLSyntaxError) as error:
        print(f"Audit refused: {error}", file=sys.stderr)
        return 2
    print(text, end="")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
