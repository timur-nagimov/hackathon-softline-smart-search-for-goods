"""Build deterministic catalogue vocabulary without depending on the parse agent.

Run python -m search.agent_vocabulary --index data/index
--out knowledge/agent_vocabulary.json. Counts describe the catalogue, never demand.
"""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from search import project_path
from search.build import load_products
from search.feed import normalize_vendor
from search.models import Product

KINDS = {"софт": "software", "электроника": "hardware", "услуга": "service"}
OS_PARAMS = frozenset({"ос", "операционная система", "поддерживаемые ос", "платформа"})
# Current catalogue brands; retain the original company spellings in each row.
VENDOR_BRANDS = {"Лаборатория Касперского": "Kaspersky", "Группа Астра": "Astra"}


def _ordered_counts(counts: Counter) -> list[dict]:
    return [
        {"value": value, "variant_count": count}
        for value, count in sorted(counts.items(), key=lambda row: (-row[1], row[0]))
    ]


def build_vocabulary(products: list[Product], *, source: dict) -> dict:
    """Count each product once per vendor/category and observed values once per SKU.

    Families retain (normalized vendor, exact product name), including editions
    and versions. Rank by SKU count, product count, then lexical ties; cap at 300.
    Missing vendors remain an empty bucket so every product is accounted for.
    """
    vendors = defaultdict(lambda: {"product_count": 0, "raw_spellings": set()})
    categories = Counter()
    families = defaultdict(lambda: {"product_count": 0, "variant_count": 0})
    licenses, operating_systems = Counter(), Counter()
    for product in products:
        cleaned_vendor = normalize_vendor(product.vendor)
        vendor = VENDOR_BRANDS.get(cleaned_vendor, cleaned_vendor)
        vendors[vendor]["product_count"] += 1
        vendors[vendor]["raw_spellings"].add(product.raw_fields.get("vendor", product.vendor))
        kind = KINDS[product.product_type]
        path = tuple(product.category_path)
        if path:
            categories[(kind, "top", path[:1])] += 1
            categories[(kind, "leaf", path)] += 1
        family = families[(vendor, product.name)]
        family["product_count"] += 1
        family["variant_count"] += len(product.variants)
        for variant in product.variants:
            license_values, os_values = set(), set()
            for param in variant.params:
                label = " ".join(param["name"].casefold().split())
                value = param["value"].strip()
                if not value:
                    continue
                if label == "тип лицензии":
                    license_values.add(value)
                if label in OS_PARAMS:
                    os_values.add(value)
            licenses.update(license_values)
            operating_systems.update(os_values)
    return {
        "schema_version": 1,
        "source": dict(source),
        "product_count": len(products),
        "variant_count": sum(len(p.variants) for p in products),
        "categories": [
            {"kind": kind, "level": level, "name": path[-1], "path": list(path),
             "product_count": count}
            for (kind, level, path), count in sorted(
                categories.items(), key=lambda row: (-row[1], row[0])
            )
        ],
        "vendors": [
            {"name": name, "product_count": row["product_count"],
             "raw_spellings": sorted(row["raw_spellings"])}
            for name, row in sorted(
                vendors.items(), key=lambda item: (-item[1]["product_count"], item[0])
            )
        ],
        "families": [
            {"vendor": vendor, "name": name, **counts}
            for (vendor, name), counts in sorted(
                families.items(),
                key=lambda row: (-row[1]["variant_count"], -row[1]["product_count"], row[0]),
            )[:300]
        ],
        "license_types": _ordered_counts(licenses),
        "os_values": _ordered_counts(operating_systems),
    }


def load_vocabulary(path: str | Path | None = None) -> dict:
    """Load the snapshot, resolving the default independently of cwd."""
    path = Path(path) if path is not None else project_path("knowledge/agent_vocabulary.json")
    return json.loads(path.read_text(encoding="utf-8"))


def prompt_text(max_chars: int = 4000, *, vocabulary: dict | None = None) -> str:
    """Render a bounded sample of whole JSON values with balanced section budgets.

    An omitted name does not imply absence: callers can inspect the full snapshot.
    """
    if max_chars < 0:
        raise ValueError("max_chars must be nonnegative")
    if max_chars == 0:
        return ""
    data = load_vocabulary() if vocabulary is None else vocabulary
    groups = []
    for kind in KINDS.values():
        for level in ("top", "leaf"):
            groups.append((f"categories {kind} {level}", [
                row["name"] for row in data["categories"]
                if row["kind"] == kind and row["level"] == level
            ]))
    groups.extend([
        ("vendors", [row["name"] for row in data["vendors"] if row["name"]]),
        ("families", [f'{row["vendor"]}: {row["name"]}' for row in data["families"]]),
        ("license_types", [row["value"] for row in data["license_types"]]),
        ("os_values", [row["value"] for row in data["os_values"]]),
    ])
    groups = [(label, values) for label, values in groups if values]
    lines = ["Catalogue vocabulary sample (not exhaustive); counts are not demand."]
    if len(lines[0]) > max_chars:
        return ""
    budget = max(0, (max_chars - len(lines[0]) - 1) // max(1, len(groups)))
    for label, values in groups:
        line, used = label + ": ", False
        for value in values:
            token = json.dumps(value, ensure_ascii=False) + "; "
            if len(line) + len(token) <= budget:
                line += token
                used = True
        if used:
            lines.append(line.rstrip("; "))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    # Pin one completed generation before reading either canonical file.
    index = args.index.resolve()
    if (index / ".current").is_symlink():
        index = (index / ".current").resolve(strict=True)
    metadata = json.loads((index / "metadata.json").read_text(encoding="utf-8"))
    with (index / "products.json").open("rb") as stream:
        products_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    source = {
        "feed_sha256": metadata["source_sha256"],
        "catalog_date": metadata["catalog_date"],
        "products_sha256": products_hash,
    }
    vocabulary = build_vocabulary(load_products(index), source=source)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(vocabulary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
