"""Build deterministic catalogue vocabulary without depending on the parse agent.

Run python -m search.agent_vocabulary --index data/index
--out knowledge/agent_vocabulary.json. Counts describe the catalogue, never demand.
"""

import argparse
import hashlib
import json
import re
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
    header = "Catalogue vocabulary sample (not exhaustive); counts are not demand."
    if len(header) > max_chars:
        return ""
    groups = _prompt_groups(data)
    total_weight = sum(weight for _, weight, _ in groups)
    room = max_chars - len(header) - len(groups)  # one newline per group line
    # Pass 1: proportional shares. Pass 2: unspent budget tops up unfilled groups in priority order.
    lines = [_pack(label, values, int(room * weight / total_weight))
             for label, weight, values in groups]
    spare = room - sum(len(line) for line, _ in lines)
    for index, (label, _, values) in enumerate(groups):
        line, full = lines[index]
        if full or spare <= 0:
            continue
        grown, grown_full = _pack(label, values, len(line) + spare)
        spare -= len(grown) - len(line)
        lines[index] = (grown, grown_full)
    return "\n".join([header] + [line for line, _ in lines if line])


def _pack(label: str, values: list[str], budget: int) -> tuple[str, bool]:
    """Greedily add whole JSON-quoted values; return the line and whether it holds all of them."""
    line, count = label + ": ", 0
    for value in values:
        token = json.dumps(value, ensure_ascii=False)
        extra = len(token) + (2 if count else 0)
        if len(line) + extra <= budget:
            line += ("; " if count else "") + token
            count += 1
    return (line if count else ""), count == len(values)


def _prompt_groups(data: dict) -> list[tuple[str, float, list[str]]]:
    """Ordered (label, weight, values) groups; software evidence outranks hardware volume.

    Input row order is ignored: every list is sorted here by typed counts then value.
    Software vendors are those owning a ranked family (summed SKU variants);
    domestic (Cyrillic-named) vendors by product count alternate with them, since
    the snapshot gives vendors no kind. Remaining vendors get a separate line.
    """
    categories = sorted(
        data["categories"], key=lambda row: (-row["product_count"], row["name"], row["path"])
    )
    family_rows = sorted(
        data["families"],
        key=lambda row: (-row["variant_count"], -row["product_count"], row["vendor"], row["name"]),
    )
    family_sku = Counter()
    for row in family_rows:
        if row["vendor"]:
            family_sku[row["vendor"]] += row["variant_count"]
    software_vendors = sorted(family_sku, key=lambda name: (-family_sku[name], name))
    taken = set(software_vendors)
    vendor_rows = sorted(
        (row for row in data["vendors"] if row["name"] and row["name"] not in taken),
        key=lambda row: (-row["product_count"], row["name"]),
    )
    domestic = [r["name"] for r in vendor_rows if re.search("[А-Яа-яЁё]", r["name"])]
    seen = set(domestic)
    other = [r["name"] for r in vendor_rows if r["name"] not in seen]
    # Alternate the two software-evidence tiers so neither crowds out the other.
    b2b_vendors = []
    for position in range(max(len(software_vendors), len(domestic))):
        b2b_vendors.extend(tier[position] for tier in (software_vendors, domestic)
                           if position < len(tier))
    # Spread families over vendors: each vendor's best family first, then the next ones.
    rank, spread = Counter(), []
    for row in family_rows:
        spread.append((rank[row["vendor"]], len(spread), row))
        rank[row["vendor"]] += 1
    families = [f'{row["vendor"]}: {row["name"]}' for _, _, row in sorted(
        spread, key=lambda item: item[:2])]
    groups = []
    category_weights = {
        ("software", "top"): 1.2, ("software", "leaf"): 1.0, ("hardware", "top"): 0.9,
        ("hardware", "leaf"): 0.6, ("service", "top"): 0.6, ("service", "leaf"): 0.4,
    }
    for (kind, level), weight in category_weights.items():
        names = []
        for row in categories:
            if row["kind"] == kind and row["level"] == level and row["name"] not in names:
                names.append(row["name"])
        groups.append((f"categories {kind} {level}", weight, names))
    groups.extend([
        ("vendors", 7.5, b2b_vendors),
        ("vendors (hardware/other)", 0.8, other),
        ("families", 2.6, families),
        ("license_types", 0.6, [row["value"] for row in sorted(
            data["license_types"], key=lambda row: (-row["variant_count"], row["value"]))]),
        ("os_values", 0.4, [row["value"] for row in sorted(
            data["os_values"], key=lambda row: (-row["variant_count"], row["value"]))]),
    ])
    return [group for group in groups if group[2]]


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
