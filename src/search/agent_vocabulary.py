"""Build deterministic catalogue vocabulary without depending on the parse agent.

Run python -m search.agent_vocabulary --index data/index
--out knowledge/agent_vocabulary.json. Counts describe the catalogue, never demand.
"""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import yaml

from search import project_path
from search.build import load_products
from search.feed import normalize_vendor
from search.knowledge import load_knowledge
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
    vendors = defaultdict(
        lambda: {"product_count": 0, "raw_spellings": set(), "kinds": Counter()}
    )
    categories = Counter()
    families = defaultdict(lambda: {"product_count": 0, "variant_count": 0})
    family_kinds = defaultdict(Counter)
    licenses, operating_systems = Counter(), Counter()
    for product in products:
        cleaned_vendor = normalize_vendor(product.vendor)
        vendor = VENDOR_BRANDS.get(cleaned_vendor, cleaned_vendor)
        vendors[vendor]["product_count"] += 1
        vendors[vendor]["raw_spellings"].add(product.raw_fields.get("vendor", product.vendor))
        kind = KINDS[product.product_type]
        vendors[vendor]["kinds"][kind] += 1
        family_kinds[(vendor, product.name)][kind] += 1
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
             "raw_spellings": sorted(row["raw_spellings"]),
             "kinds": dict(sorted(row["kinds"].items()))}
            for name, row in sorted(
                vendors.items(), key=lambda item: (-item[1]["product_count"], item[0])
            )
        ],
        "families": [
            {"vendor": vendor, "name": name, **counts,
             "kind": max(sorted(family_kinds[(vendor, name)].items()),
                         key=lambda item: item[1])[0]}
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

    Input row order is ignored. Typed software counts share space with vendor
    labels named in sourced knowledge, so catalogue size cannot hide those labels.
    Older snapshots retain their spelling-based fallback.
    """
    categories = sorted(
        data["categories"], key=lambda row: (-row["product_count"], row["name"], row["path"])
    )
    family_rows = sorted(
        data["families"],
        key=lambda row: (-row["variant_count"], -row["product_count"], row["vendor"], row["name"]),
    )
    typed = any("kinds" in row for row in data["vendors"])
    if typed:
        vendor_groups, family_groups = _typed_groups(data, family_rows)
    else:
        vendor_groups, family_groups = _legacy_groups(data, family_rows)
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
    groups.extend(vendor_groups)
    groups.extend(family_groups)
    groups.extend([
        ("license_types", 0.6, [row["value"] for row in sorted(
            data["license_types"], key=lambda row: (-row["variant_count"], row["value"]))]),
        ("os_values", 0.4, [row["value"] for row in sorted(
            data["os_values"], key=lambda row: (-row["variant_count"], row["value"]))]),
    ])
    return [group for group in groups if group[2]]


def _alternate(*tiers: list) -> list:
    """Interleave tiers position by position so no tier crowds out another."""
    merged = []
    for position in range(max((len(tier) for tier in tiers), default=0)):
        merged.extend(tier[position] for tier in tiers if position < len(tier))
    return merged


def _spread(rows: list[dict]) -> list[str]:
    """Family labels with each vendor's best family first, then the next ones."""
    rank, spread = Counter(), []
    for row in rows:
        spread.append((rank[row["vendor"]], len(spread), row))
        rank[row["vendor"]] += 1
    return [f'{row["vendor"]}: {row["name"]}' for _, _, row in sorted(
        spread, key=lambda item: item[:2])]


def _typed_groups(data: dict, family_rows: list[dict]) -> tuple[list, list]:
    """Vendor/family groups from typed per-vendor kind counts (software first)."""
    software, others = {}, {"hardware": {}, "service": {}}
    for row in data["vendors"]:
        if not row["name"]:
            continue
        kinds = row.get("kinds", {})
        if kinds.get("software", 0) > 0:
            software[row["name"]] = (-kinds["software"], -row["product_count"])
        else:
            primary = max(("hardware", "service"), key=lambda k: (kinds.get(k, 0), k == "hardware"))
            others[primary][row["name"]] = -row["product_count"]
    software_vendors = {r["vendor"] for r in family_rows if r.get("kind") == "software"}
    for name in software_vendors:
        if name and name not in software:
            software[name] = (0, 0)
            for tier in others.values():
                tier.pop(name, None)
    sw_names = sorted(software, key=lambda name: (software[name], name))
    evidence = _knowledge_vendor_counts(data)
    named = sorted((name for name in sw_names if evidence[name]),
                   key=lambda name: (-evidence[name], software[name], name))
    # Alternate disjoint tiers: both sourced labels and catalogue volume get room.
    sw_names = _alternate(named, [name for name in sw_names if not evidence[name]])
    other_tiers = [sorted(tier, key=lambda name: (tier[name], name)) for tier in others.values()]
    sw_families = [r for r in family_rows if r.get("kind") == "software"]
    rest = [r for r in family_rows if r.get("kind") != "software"]
    by_kind = [[r for r in rest if r.get("kind") == kind] for kind in ("hardware", "service")]
    leftover = [r for r in rest if r.get("kind") not in ("hardware", "service")]
    other_families = _alternate(*(_spread(rows) for rows in by_kind), _spread(leftover))
    return (
        [("vendors", 5.0, sw_names),
         ("vendors (hardware/service)", 1.0, _alternate(*other_tiers))],
        [("families", 2.6, _spread(sw_families)),
         ("families (hardware/service)", 0.8, other_families)],
    )


def _knowledge_vendor_counts(data: dict) -> Counter:
    """Count distinct sourced relation/identity references to catalogue vendor labels.

    Exact normalized spellings only: a family label can also name a vendor, but
    this salience signal never asserts family membership or compatibility. Group
    IDs are not guessed into vendor names. Sourced recommendation reasons may
    name an exact vendor label too. Proposed knowledge is excluded; repeating
    aliases for the same relation/identity adds no weight.
    """
    labels = defaultdict(set)
    for row in data["vendors"]:
        for spelling in (row["name"], *row.get("raw_spellings", [])):
            labels[normalize_vendor(spelling).casefold()].add(row["name"])
    references = defaultdict(set)
    directory = project_path("knowledge")
    for row in load_knowledge(directory) if directory.is_dir() else []:
        if row["evidence_status"] == "proposed":
            continue
        namespace, _, identity = row["target"].partition(":")
        values = [row["source"]]
        if namespace in {"vendor", "family"}:
            values.append(identity)
        for value in values:
            for name in labels.get(normalize_vendor(value).casefold(), ()):
                references[name].add((row["type"], row["target"]))
    relations = directory / "relations.yaml"
    if relations.is_file():
        document = yaml.safe_load(relations.read_text(encoding="utf-8"))
        rows = document.get("entries", []) if isinstance(document, dict) else []
        # Match whole labels in the deliberately authored recommendation reason,
        # never infer a vendor from a URL, group ID or an unverified caveat.
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(
            re.escape(label) for label in sorted(labels, key=lambda s: (-len(s), s)) if label
        ) + r")(?!\w)")
        for row in rows:
            if (not isinstance(row, dict) or row.get("evidence_status") == "proposed"
                    or row.get("direction") != "source_to_target"
                    or row.get("type") not in {"alternative", "complements", "compatible_with"}
                    or not all(isinstance(row.get(key), str) and row[key].strip()
                               for key in ("source_url", "verified_on", "verified_by",
                                           "reason", "target"))
                    or not row["source_url"].startswith(("https://", "http://"))):
                continue
            try:
                date.fromisoformat(row["verified_on"])
            except ValueError:
                continue
            for match in pattern.finditer(row["reason"].casefold()):
                for name in labels[match.group()]:
                    references[name].add((row["type"], row["target"]))
    return Counter({name: len(rows) for name, rows in references.items()})


def _legacy_groups(data: dict, family_rows: list[dict]) -> tuple[list, list]:
    """Older snapshots carry no kinds: treat family owners and Cyrillic-named vendors as software.

    This is conservative inference from spelling, used only when no typed kind exists.
    """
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
    return (
        [("vendors", 7.5, _alternate(software_vendors, domestic)),
         ("vendors (hardware/other)", 0.8, other)],
        [("families", 2.6, _spread(family_rows))],
    )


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
