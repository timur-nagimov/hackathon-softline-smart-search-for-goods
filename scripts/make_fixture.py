#!/usr/bin/env python3
"""Extract genuine offers without changing fields, with deterministic provenance.

Formatting whitespace, empty offer leaves and exact documented placeholder
parameters are removed. Target groups and hardware scopes retain every SKU.
Other query/recommendation families retain the first SKU per product; each
populated root contributes its first offer in original feed order.
"""

import argparse
import hashlib
import json
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

SOURCE_URL = (
    "https://drive.usercontent.google.com/download?"
    "id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t"
)
MAX_BYTES = 5_000_000
PLACEHOLDERS = {
    "другое или отсутствует",
    "не определено",
    "не определен",
    "не определена",
    "не указано",
}
TARGET_GROUPS = {
    "121231",
    "391338",
    "3761",
    "22268",
    "306539",
    "173614",
    "173615",
    "442025",
    "444870",
    "46421",
    "414326",
    "447242",
    "447243",
    "437421",
    "165034",
}
HARDWARE_SCOPES = {"86563", "87268", "70824", "98189"}
RELATION_GROUPS = {
    "222227",
    "344604",
    "399616",
    "286676",
    "165644",
    "407730",
    "61968",
    "360667",
    "33846",
    "36",
    "433206",
    "37267",
    "412674",
}
FAMILIES = re.compile(
    r"windows|mdaemon|р7|мойофис|каспер|kaspersky|microsoft office|microsoft 365|"
    r"ред ос|альт |teamviewer|rudesktop|rms|finereader|contentreader|рутокен|rutoken|"
    r"dr\.web|veeam",
    re.I,
)


def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def records(path):
    """Yield complete categories/offers, releasing each subtree after use."""
    stack = []
    for event, element in ET.iterparse(path, events=("start", "end")):
        if event == "start":
            stack.append(element)
            if len(stack) == 1:
                if element.tag != "yml_catalog":
                    raise ValueError("Expected yml_catalog XML, not an HTML/download error")
                yield "catalog", dict(element.attrib)
        else:
            if element.tag in {"category", "offer"}:
                yield element.tag, element
                if len(stack) > 1:
                    stack[-2].remove(element)
                element.clear()
            elif (
                len(stack) == 3
                and stack[-2].tag == "shop"
                and element.tag not in {"categories", "offers"}
            ):
                yield "metadata", element
                stack[-2].remove(element)
                element.clear()
            stack.pop()


def validate(path):
    categories = offers = 0
    for kind, element in records(path):
        if kind == "category":
            categories += 1
        elif kind == "offer":
            if not element.get("id") or not element.findtext("name"):
                raise ValueError("Offer missing id or name")
            offers += 1
    if not categories or not offers:
        raise ValueError("Catalogue must contain categories and offers")
    return categories, offers


def compact(element):
    for node in element.iter():
        if node.text is not None and not node.text.strip():
            node.text = None
        node.tail = None
    return ET.tostring(element, encoding="utf-8", short_empty_elements=True)


def project_offer(offer, dropped_empty, dropped_placeholders):
    """Omit unknown values only; retain meaningful repeated fields in source order."""
    for child in list(offer):
        value = (child.text or "").strip().casefold()
        if child.tag == "param" and value in PLACEHOLDERS:
            dropped_placeholders[value] += 1
            offer.remove(child)
        elif not len(child) and not value:
            dropped_empty[child.tag] += 1
            offer.remove(child)


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name, dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def generate(source, output, provenance, source_url=SOURCE_URL, source_date=None):
    categories = {}
    selected = []
    roots_seen = set()
    families_seen = set()
    reasons = Counter()
    groups = Counter()
    hardware = Counter()
    total = 0
    catalog = {}
    metadata = []
    needed_categories = set()
    dropped_empty = Counter()
    dropped_placeholders = Counter()

    def ancestry(identifier):
        result = []
        while identifier in categories:
            if identifier in result:
                raise ValueError("Category cycle")
            result.append(identifier)
            identifier = categories[identifier][0]
        return result

    for kind, element in records(source):
        if kind == "catalog":
            catalog = element
        elif kind == "metadata":
            metadata.append(compact(element))
        elif kind == "category":
            categories[element.get("id")] = (
                element.get("parentId"),
                element.text or "",
                compact(element),
            )
        elif kind == "offer":
            total += 1
            group = element.get("group_id", "")
            path = ancestry(element.findtext("categoryId"))
            root = path[-1] if path else "uncategorized"
            vendor_url = element.findtext("vendorUrl", "").rstrip("/")
            why = []
            if group in TARGET_GROUPS:
                why.append("organiser_group")
            if vendor_url.endswith("/webinar"):
                why.append("organiser_mts_vendor")
            if vendor_url.endswith("/cyberprotect") and "1033" in path:
                why.append("organiser_cyber_category")
            scopes = HARDWARE_SCOPES.intersection(path)
            if scopes:
                why.append("full_hardware_scope")
            name = categories.get(group, (None, "", b""))[1]
            if (FAMILIES.search(name) or group in RELATION_GROUPS) and group not in families_seen:
                why.append("query_or_relation_family")
                families_seen.add(group)
            if root not in roots_seen:
                why.append("root_stratum")
                roots_seen.add(root)
            if why:
                needed_categories.update(path)
                needed_categories.update(ancestry(group))
                project_offer(element, dropped_empty, dropped_placeholders)
                selected.append((element.get("id"), compact(element), why))
                reasons.update(why)
                if group:
                    groups[group] += 1
                hardware.update(scopes)

    if not categories or not total:
        raise ValueError("Catalogue must contain categories and offers")
    root_element = ET.Element("yml_catalog", catalog)
    prefix = ET.tostring(root_element, encoding="utf-8").replace(b" />", b">")
    xml = (
        b'<?xml version="1.0" encoding="utf-8"?>\n'
        + prefix
        + b"<shop>"
        + b"".join(metadata)
        + b"<categories>"
        + b"".join(value[2] for key, value in categories.items() if key in needed_categories)
        + b"</categories><offers>"
        + b"".join(item[1] for item in selected)
        + b"</offers></shop></yml_catalog>\n"
    )
    if len(xml) > MAX_BYTES:
        raise ValueError(
            f"Required coverage is {len(xml)} bytes after whitespace compaction; "
            f"limit is {MAX_BYTES}; {len(selected)} offers; no SKUs dropped"
        )
    report = {
        "source_url": source_url,
        "source_date": source_date or catalog.get("date", "unknown"),
        "source_sha256": digest(source),
        "source_bytes": Path(source).stat().st_size,
        "source_offers": total,
        "source_categories": len(categories),
        "fixture_categories": len(needed_categories),
        "fixture_sha256": hashlib.sha256(xml).hexdigest(),
        "fixture_bytes": len(xml),
        "fixture_offers": len(selected),
        "max_bytes": MAX_BYTES,
        "rules": {
            "organiser_groups_all_skus": sorted(TARGET_GROUPS),
            "organiser_scopes_all_skus": [
                "vendorUrl=/webinar/",
                "vendorUrl=/cyberprotect/ AND category subtree 1033",
            ],
            "hardware_subtrees_all_skus": sorted(HARDWARE_SCOPES),
            "family_first_sku_per_group_regex": FAMILIES.pattern,
            "relation_groups_first_sku": sorted(RELATION_GROUPS),
            "stratification": "first offer per populated root, source order",
            "serialization": (
                "source order; selected offers' categories, groups and ancestors; "
                "formatting whitespace removed only"
            ),
            "projection": (
                "selected offers only: omit empty leaf elements and param entries with "
                "stripped casefold value in placeholder_values; preserve all other values, "
                "attributes, repeated meaningful parameters, units and order; no DTD/entities"
            ),
            "placeholder_values": sorted(PLACEHOLDERS),
        },
        "projection_counts": {
            "dropped_empty_leaves": sum(dropped_empty.values()),
            "dropped_empty_by_tag": dict(sorted(dropped_empty.items())),
            "dropped_placeholder_params": sum(dropped_placeholders.values()),
            "dropped_placeholder_by_value": dict(sorted(dropped_placeholders.items())),
        },
        "selection_reason_counts": dict(sorted(reasons.items())),
        "selected_group_counts": dict(sorted(groups.items())),
        "hardware_scope_counts": dict(sorted(hardware.items())),
        "populated_roots": sorted(roots_seen),
        "offers": [{"id": item[0], "reasons": item[2]} for item in selected],
    }
    atomic_write(output, xml)
    atomic_write(provenance, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=Path("data/feed.xml"))
    parser.add_argument("--output", type=Path, default=Path("tests/fixtures/feed_sample.xml"))
    parser.add_argument(
        "--provenance", type=Path, default=Path("tests/fixtures/feed_provenance.json")
    )
    parser.add_argument("--source-url", default=SOURCE_URL)
    parser.add_argument("--source-date")
    parser.add_argument("--validate", type=Path)
    args = parser.parse_args()
    if args.validate:
        print(validate(args.validate))
    else:
        report = generate(
            args.source, args.output, args.provenance, args.source_url, args.source_date
        )
        print(f"Selected {report['fixture_offers']} offers; {report['fixture_bytes']} bytes")


if __name__ == "__main__":
    main()
