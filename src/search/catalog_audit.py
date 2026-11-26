"""Deterministic diagnostics of inspected products, independent of query evaluation."""

import argparse
import json
from collections import defaultdict
from collections.abc import Sequence
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from pathlib import Path

from search import project_path
from search.models import Product

POPULATIONS = {
    "unspecified": "Inspected products; source coverage unspecified",
    "stratified_fixture": "Stratified fixture; not full-catalogue prevalence",
    "full_catalog": "Full catalogue as declared by source metadata or caller",
    "synthetic": "Synthetic test population; not catalogue observations",
}


def _identity(product):
    return {
        "product_key": product.product_key,
        "name": product.name,
        "category_ids": list(product.category_ids),
        "category_path": list(product.category_path),
    }


def _zero_in_source(variant):
    for value in variant.raw_fields.get("fields", {}).get("price", []):
        try:
            if Decimal(str(value).strip()) == 0:
                return True
        except InvalidOperation:
            pass
    return False


def _anomaly(product):
    reasons = []
    path = [part.casefold() for part in product.category_path]
    names = [product.name.casefold()] + [v.name.casefold() for v in product.variants]
    if product.product_type == "электроника":
        if "rack-серверы" in path and any(
            n.startswith(("рабочая станция", "workstation")) for n in names
        ):
            reasons.append(
                "Workstation identity in raw Rack-server category; review placement, "
                "do not treat category membership as server identity"
            )
        if "портативные компьютеры" in path and any(
            n.startswith(("повербанк", "внешний аккумулятор", "powerbank", "power bank"))
            for n in names
        ):
            reasons.append(
                "Powerbank identity in portable-computer branch; "
                "do not interpret ancestry as laptop identity"
            )
    types = {
        param["value"]
        for v in product.variants
        for param in v.params
        if param["name"] == "Тип продукта"
    }
    if types and types != {product.product_type}:
        reasons.append("Raw product-type parameters contradict grouped product type")
    if reasons:
        return {
            **_identity(product),
            "reasons": reasons,
            "product_type": product.product_type,
            "raw_fields": deepcopy(product.raw_fields),
            "variants": [v.to_dict() for v in product.variants],
        }
    return None


def audit_catalog(
    products: Sequence[Product],
    *,
    source_population: str = "unspecified",
    source_metadata: dict | None = None,
) -> dict:
    """JSON schema v1; no mutation, I/O, clock or search-quality inference.

    Duplicate counts are rows participating in exact nonempty groups of size >=2,
    not excess rows or group counts. Examples are capped at ten; counts are not.
    Raw variant names are used for the 119-character truncation proxy.
    """
    if source_population not in POPULATIONS:
        raise ValueError(f"Unknown source population: {source_population}")
    products = sorted(products, key=lambda p: p.product_key)
    rows = [
        (p, v) for p in products for v in sorted(p.variants, key=lambda v: (v.sku, v.name, v.url))
    ]
    nproducts, nrows = len(products), len(rows)
    diagnostics = {}

    def metric(key, examples, denominator, unit, definition):
        diagnostics[key] = {
            "count": len(examples),
            "denominator": denominator,
            "unit": unit,
            "definition": definition,
            "examples": examples[:10],
        }

    def variant_example(p, v):
        return {**_identity(p), "sku": v.sku, "raw_name": v.name, "url": v.url}

    metric(
        "large_families",
        [
            {**_identity(p), "variant_rows": len(p.variants)}
            for p in products
            if len(p.variants) >= 1000
        ],
        nproducts,
        "products",
        "Products with at least 1000 variant rows",
    )
    metric(
        "unknown_price_variants",
        [variant_example(p, v) for p, v in rows if v.price is None],
        nrows,
        "variant_rows",
        "Normalized price is null; includes raw zero and absent prices",
    )
    metric(
        "raw_zero_price_variants",
        [
            {**variant_example(p, v), "raw_price": deepcopy(v.raw_fields["fields"]["price"])}
            for p, v in rows
            if _zero_in_source(v)
        ],
        nrows,
        "variant_rows",
        "Explicit raw price equals zero; absent raw price is not zero",
    )
    metric(
        "all_unknown_price_products",
        [_identity(p) for p in products if p.variants and all(v.price is None for v in p.variants)],
        nproducts,
        "products",
        "Nonempty families with no known positive variant price",
    )
    metric(
        "truncated_name_proxy",
        [variant_example(p, v) for p, v in rows if len(v.name) == 119],
        nrows,
        "variant_rows",
        "Raw name length exactly 119; proxy, not proven truncation",
    )
    for key, entries, field, denominator, unit in (
        (
            "duplicate_raw_names",
            [(v.name, variant_example(p, v)) for p, v in rows],
            "raw_name",
            nrows,
            "variant_rows",
        ),
        (
            "duplicate_display_names",
            [(p.name, _identity(p)) for p in products],
            "name",
            nproducts,
            "products",
        ),
        (
            "repeated_skus",
            [(v.sku, variant_example(p, v)) for p, v in rows],
            "sku",
            nrows,
            "variant_rows",
        ),
    ):
        groups = defaultdict(list)
        for value, example in entries:
            if value:
                groups[value].append(example)
        duplicates = [
            {**example, "group_rows": len(group)}
            for value, group in sorted(groups.items())
            if len(group) > 1
            for example in group
        ]
        metric(
            key,
            duplicates,
            denominator,
            unit,
            f"Rows participating in exact nonempty {field} groups of size >= 2; "
            "review candidates, not necessarily redundant products",
        )
    metric(
        "category_anomalies",
        [example for p in products if (example := _anomaly(p))],
        nproducts,
        "products",
        "Explicit identity/category or typed-parameter contradictions; "
        "rule-based candidates, not exhaustive category validation",
    )
    metric(
        "missing_descriptions",
        [_identity(p) for p in products if not p.description.strip()],
        nproducts,
        "products",
        "Empty description; no claim about search discoverability",
    )

    def breakdown(attribute):
        groups = defaultdict(lambda: {"products": 0, "variant_rows": 0})
        for p in products:
            name = (
                (p.category_path[0] if p.category_path else "(missing)")
                if attribute == "root"
                else p.product_type
            )
            groups[name]["products"] += 1
            groups[name]["variant_rows"] += len(p.variants)
        return [{"name": name, **counts} for name, counts in sorted(groups.items())]

    actions = {
        "large_families": "Expose licence/version filters; retain original SKUs.",
        "unknown_price_variants": "Show price on request; review completeness with supplier.",
        "raw_zero_price_variants": "Keep raw zero evidence; display price on request, never free.",
        "all_unknown_price_products": "Provide a quote-request route for these families.",
        "truncated_name_proxy": "Review source names; use full family names and parameters.",
        "duplicate_raw_names": "Review names with licence parameters before merging anything.",
        "duplicate_display_names": "Disambiguate with model/configuration or licence details.",
        "repeated_skus": "Review repeated SKU identities and import grouping before deduplication.",
        "category_anomalies": "Review placement; keep raw ancestry separate from semantic type.",
        "missing_descriptions": "Add sourced purpose and feature descriptions for these products.",
    }
    unique_skus = len({v.sku for _, v in rows})
    return {
        "schema_version": 1,
        "population": {
            "kind": source_population,
            "label": POPULATIONS[source_population],
            "products": nproducts,
            "variant_rows": nrows,
            "unique_skus": unique_skus,
            "source_metadata": deepcopy(source_metadata or {}),
            "limitations": [
                "Denominators refer only to supplied products; no population extrapolation.",
                "No customer frequency, traffic, orders, revenue or search-quality measurements.",
                "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
                "Root counts use retained paths; alternate variant ancestry is not reconstructed.",
            ],
        },
        "counts": {
            "products": nproducts,
            "variant_rows": nrows,
            "unique_skus": unique_skus,
            "by_type": breakdown("type"),
            "by_root": breakdown("root"),
        },
        "diagnostics": diagnostics,
        "recommendations": [
            {"diagnostic": key, "action": actions[key], **value}
            for key, value in diagnostics.items()
            if value["count"]
        ],
        "not_measured": {
            "orphan_categories": "not_measured: products.json has no complete category tree; "
            "missing paths do not prove orphan categories",
            "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
            "undiscoverable_products": "not_measured: requires natural-query evaluation",
        },
    }


def _validate_cli_record(row, location, *, variant=False):
    """Check serialized field shapes that dataclass constructors do not enforce."""
    if not isinstance(row, dict):
        raise ValueError(f"{location} must be a JSON object")

    def field(name, expected, *, required=False, nullable=False):
        if name not in row and not required:
            return
        value = row.get(name)
        if nullable and value is None:
            return
        if not isinstance(value, expected):
            suffix = " or null" if nullable else ""
            raise ValueError(f"{location}.{name} must be {expected.__name__}{suffix}")

    for name in (("sku", "name", "url") if variant else ("product_key", "name")):
        field(name, str, required=True)
    text_fields = (
        ("currency", "description") if variant else ("vendor", "product_type", "description")
    )
    for name in text_fields:
        field(name, str)
    for name in (("picture", "vendor_code") if variant else ("picture", "vendor_url")):
        field(name, str, nullable=True)
    field("available", bool)
    field("raw_fields", dict)
    if variant:
        field("params", list)
        for i, param in enumerate(row.get("params", [])):
            label = f"{location}.params[{i}]"
            if not isinstance(param, dict):
                raise ValueError(f"{label} must be a JSON object")
            for name in ("name", "value"):
                if not isinstance(param.get(name), str):
                    raise ValueError(f"{label}.{name} must be str")
            if param.get("unit") is not None and not isinstance(param["unit"], str):
                raise ValueError(f"{label}.unit must be str or null")
        # These retained feed containers are read by the raw-price diagnostic.
        raw = row.get("raw_fields", {})
        if "fields" in raw:
            if not isinstance(raw["fields"], dict):
                raise ValueError(f"{location}.raw_fields.fields must be a JSON object")
            if "price" in raw["fields"] and not isinstance(raw["fields"]["price"], list):
                raise ValueError(f"{location}.raw_fields.fields.price must be a list")
    else:
        for name in ("category_ids", "category_path"):
            field(name, list)
            if any(not isinstance(value, str) for value in row.get(name, [])):
                raise ValueError(f"{location}.{name} must contain only strings")
        field("variants", list)
        for i, value in enumerate(row.get("variants", [])):
            _validate_cli_record(value, f"{location}.variants[{i}]", variant=True)


def _load_cli_index(parser, index):
    """Decode external input only; leave audit and measurement failures visible."""
    products_path = index / "products.json" if index.is_dir() else index
    try:
        rows = json.loads(products_path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError("expected a JSON array of product objects")
        for i, row in enumerate(rows):
            _validate_cli_record(row, f"products[{i}]")
        products = []
        for i, row in enumerate(rows):
            try:
                products.append(Product.from_dict(row))
            except OverflowError as exc:
                raise ValueError(
                    f"products[{i}] has an out-of-range min_price or variant price/oldprice"
                ) from exc
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        parser.error(
            f"invalid index {str(index)!r} (products: {products_path}): {exc}; "
            "use an index directory containing products.json or a Product JSON array file"
        )
    metadata_path = products_path.parent / "metadata.json"
    try:
        metadata = (
            json.loads(metadata_path.read_text(encoding="utf-8"))
            if metadata_path.exists()
            else {}
        )
        if not isinstance(metadata, dict):
            raise ValueError("expected a JSON object")
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(f"invalid index metadata {str(metadata_path)!r}: {exc}; repair metadata.json")
    return products, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=project_path("data/index"))
    parser.add_argument("--source-population", choices=POPULATIONS)
    args = parser.parse_args()
    products, metadata = _load_cli_index(parser, args.index)
    population = args.source_population or metadata.get("source_population", "unspecified")
    if not isinstance(population, str) or population not in POPULATIONS:
        parser.error(
            f"invalid source_population in index {str(args.index)!r}: {population!r}; "
            "repair metadata.json or specify --source-population"
        )
    provenance_path = project_path("tests/fixtures/feed_provenance.json")
    if not args.source_population and population == "unspecified" and provenance_path.exists():
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        if metadata.get("source_sha256") == provenance.get("fixture_sha256"):
            population = "stratified_fixture"
    report = audit_catalog(products, source_population=population, source_metadata=metadata)
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
