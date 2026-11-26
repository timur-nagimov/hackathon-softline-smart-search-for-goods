"""Independently reread raw responses and rebuild category judgments from source XML."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from lxml import etree
from replay import ROOT, encoded, read_dev, sha256, validate_rows, verify_source

from search.metrics import evaluate


def source_catalog(feed):
    """Thin complete catalogue, plus first raw offer witnesses; no ranking heuristics."""
    categories, catalog, witnesses = {}, {}, {}
    offer_count = 0
    for _, element in etree.iterparse(
        str(feed), events=("end",), tag=("category", "offer"),
        resolve_entities=False, no_network=True, load_dtd=False,
    ):
        if element.tag == "category":
            categories[element.get("id")] = (element.text or "", element.get("parentId"))
        else:
            offer_count += 1
            kind = next(p.text for p in element.findall("param")
                        if p.get("name") == "Тип продукта")
            group = element.get("group_id")
            url = element.findtext("url")
            key = f"group:{group}" if kind == "софт" else f"url:{url}"
            category = element.findtext("categoryId")
            if kind == "софт" and category == group:
                category = categories[group][1]
            if key not in catalog:
                ancestry, current = [], category
                while current:
                    title, current = categories[current]
                    ancestry.append(title)
                catalog[key] = {"product_key": key, "category_ids": [],
                                "category_path": list(reversed(ancestry))}
                witnesses[key] = {
                    "product_key": key,
                    "name": categories[group][0] if kind == "софт"
                    else element.findtext("name"),
                    "vendor": element.findtext("vendor"), "product_type": kind,
                    "raw_offer": {"sku": element.get("id"), "group_id": group,
                                  "name": element.findtext("name"), "url": url,
                                  "category_id": element.findtext("categoryId")},
                }
            if category not in catalog[key]["category_ids"]:
                catalog[key]["category_ids"].append(category)
        element.clear()
        while element.getprevious() is not None:
            del element.getparent()[0]
    if offer_count != 136040 or len(catalog) != 12538:
        raise ValueError("Incomplete original XML catalogue")
    return catalog, witnesses


def verify(report_path, full):
    report = json.loads(report_path.read_text())
    provenance = report["provenance"]
    expected = json.loads((full / "expected.json").read_text())
    if verify_source(full, expected) != provenance["catalog_hashes"]:
        raise ValueError("Report source hashes differ")
    raw = ROOT / provenance["raw_path"]
    if sha256(raw) != provenance["raw_sha256"]:
        raise ValueError("Raw gzip digest mismatch")
    rows = read_dev(ROOT / "data/eval/queries.csv")
    validate_rows(rows, 466)
    if hashlib.sha256(encoded(rows)).hexdigest() != provenance["dev_rows_sha256"]:
        raise ValueError("DEV population digest mismatch")
    responses, digests = {}, []
    with gzip.open(raw, "rt", encoding="utf-8") as stream:
        for line in stream:
            observed = json.loads(line)
            response = observed["response"]
            digest = hashlib.sha256(encoded(response)).hexdigest()
            if observed["response_sha256"] != digest:
                raise ValueError("Raw response digest mismatch")
            key = observed["query_id"]
            digests.append([key, digest])
            # Metrics consume no variant/price/explanation fields. Release those
            # after checking their whole-response commitment to bound memory.
            responses[key] = {"understanding": {"intent": response["understanding"]["intent"]},
                              "results": [{"product_key": c["product_key"],
                                           "relevant": c["relevant"]}
                                          for c in response["results"]]}
    if [key for key, _ in digests] != [r["query_id"] for r in rows]:
        raise ValueError("Raw observations missing, duplicated or reordered")
    if hashlib.sha256(encoded(digests)).hexdigest() != provenance["response_digests_sha256"]:
        raise ValueError("Response commitment mismatch")
    catalog, witnesses = source_catalog(full / "feed.xml")
    metrics = evaluate(rows, responses, products=catalog)
    if metrics != report["metrics"]:
        raise ValueError("Official metrics differ on independent XML/raw reread")
    failures = []
    for outcome in report["outcomes"]:
        values = outcome["metrics"]
        if not any(values[k] == 0 for k in ("intent_accuracy", "hit_at_1", "recall_at_4")):
            continue
        targets = outcome["expected_product_keys"].split("|")
        if not outcome["expected_product_keys"]:
            targets = [key for key, p in catalog.items()
                       if outcome["expected_category"] in p["category_ids"]][:1]
        failures.append({"query_id": outcome["query_id"], "query": outcome["query"],
                         "expected_source_witnesses": [
                             {**witnesses[key], **catalog[key]} for key in targets if key
                         ]})
    result = {"verified_raw_observations": len(digests), "source_products": len(catalog),
              "official_metrics_equal": True, "aggregate": metrics["aggregate"],
              "failure_witnesses": failures}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--full", type=Path, required=True)
    args = parser.parse_args()
    verify(args.report, args.full)
