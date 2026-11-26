"""Recompute compact observations from the complete CLI bodies and original XML."""

import gzip
import json
from collections import Counter

from lxml import etree
from measure import OFFSETS, ROOT, digest, write


def main():
    source = json.loads(gzip.decompress((ROOT / "selected-source.json.gz").read_bytes()))
    products = {p["product_key"]: p for p in source}
    categories, offers, witnesses = {}, {}, {}
    needed_groups = {k.split(":", 1)[1] for k in products if k.startswith("group:")}
    needed_skus = {v["sku"] for p in source for v in p["variants"]}
    for _, element in etree.iterparse("data/catalogue-name-sample/feed.xml", events=("end",)):
        if element.tag == "category" and element.get("id") in needed_groups:
            categories[element.get("id")] = etree.tostring(element, encoding="unicode")
        if element.tag == "offer":
            if element.get("id") in {"399989", "446202", "451723", "453857"}:
                witnesses[element.get("id")] = etree.tostring(element, encoding="unicode")
            if element.get("id") in needed_skus:
                offers[element.get("id")] = {
                    "id": element.get("id"), "group_id": element.get("group_id"),
                    "name": element.findtext("name"), "url": element.findtext("url"),
                }
            element.clear()
            while element.getprevious() is not None:
                del element.getparent()[0]
    write(ROOT / "original-names.json", {"categories": categories, "offers": offers})
    write(ROOT / "witness-source.xml.json", witnesses)
    observations, all_collisions = [], None
    for offset in OFFSETS:
        report = json.loads((ROOT / f"report-{offset}.json").read_text())
        raw = json.loads(gzip.decompress((ROOT / f"raw-{offset}.json.gz").read_bytes()))
        all_collisions = report["catalogue"]["name_collision_groups"]
        for row, record in zip(report["rows"], raw["records"], strict=True):
            response = record["response"]
            own = next((c for c in response["results"]
                        if c["product_key"] == row["product_key"]), None)
            selected = next((v for v in products[row["product_key"]]["variants"]
                             if own and v["sku"] == own["selected_sku"]), None)
            observations.append({
                **{k: row[k] for k in ("product_key", "query", "status", "self_hit1",
                                      "self_recall4", "name_collision_keys")},
                "intent": response["understanding"]["intent"],
                "constraints": response["understanding"]["constraints"],
                "relevant_top4_count": len(row["relevant_top4_keys"]),
                "selected_sku": own["selected_sku"] if own else None,
                "self_constraint_status": own["constraint_status"] if own else None,
                "selected_source": selected,
                "all_top4_constraint_status": [
                    {"product_key": c["product_key"], "selected_sku": c["selected_sku"],
                     "relevant": c["relevant"], "constraint_status": c["constraint_status"]}
                    for c in response["results"][:4]],
            })
    write(ROOT / "observations.json", observations)
    states = Counter(v for r in observations for v in (r["self_constraint_status"] or {}).values())
    all_states = Counter(v for r in observations for c in r["all_top4_constraint_status"]
                         for v in c["constraint_status"].values())
    summary = {
        "population": 12538, "selected": 70,
        "observed": sum(r["status"] == "observed" for r in observations),
        "self_hit1": sum(r["self_hit1"] is True for r in observations),
        "self_recall4": sum(r["self_recall4"] is True for r in observations),
        "selected_collision_rows": sum(bool(r["name_collision_keys"]) for r in observations),
        "catalogue_exact_name_collision_groups": len(all_collisions),
        "catalogue_exact_name_collision_products": sum(map(len, all_collisions.values())),
        "relevant_top4_card_count": sum(r["relevant_top4_count"] for r in observations),
        "relevant_top4_count_distribution": dict(Counter(r["relevant_top4_count"]
                                                        for r in observations)),
        "unknown_intent": sum(r["intent"] == "unknown" for r in observations),
        "self_requirement_status_counts": dict(states),
        "all_top4_requirement_status_counts": dict(all_states),
        "self_no_parsed_requirements": sum(r["self_constraint_status"] == {}
                                           for r in observations),
    }
    write(ROOT / "summary.json", summary)
    write(ROOT / "manifest.json", {p.name: digest(p) for p in sorted(ROOT.iterdir())
                                   if p.is_file() and p.name != "manifest.json"})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
