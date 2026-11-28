"""Independent original-XML family audit through the real HTTP entry point.

This is an evidence tool, not a production family-key implementation. Run from
the checkout with uv run --offline --no-sync python <this file> --output <path>.
"""

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path

from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"
PROVENANCE = ROOT / "tests/fixtures/feed_provenance.json"
QUERIES = (
    "сервер", "ноутбук", "система хранения данных", "коммутатор",
    "антивирус", "офис", "операционная система", "резервное копирование",
    "удаленный доступ", "astra linux", "anydesk", "мтс", "крипто про csp 5.0",
    "офис на 10 человек на линуксе", "сервер Depo", "ноутбук Lenovo",
)
# Individually reviewed complete source titles, not a prefix heuristic or global key.
# Storm/Stream alone are insufficient: these explicit model numbers matter.
REVIEWED_SERVERS = {
    "531625": ("Микросервер DEPO Stream 1040C2X", "Stream", "1040C2X"),
    "467607": ("Rack-сервер DEPO Storm 3470E2A", "Storm", "3470E2A"),
    "467608": ("Rack-сервер DEPO Storm 3470E2A", "Storm", "3470E2A"),
    "467609": ("Rack-сервер DEPO Storm 3470E2A", "Storm", "3470E2A"),
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def original_rows(path=FIXTURE):
    """Read XML independently of search.feed; preserve repeated fields/params."""
    root = ET.parse(path).getroot()
    categories = {
        e.get("id"): {"name": e.text, "parent_id": e.get("parentId")}
        for e in root.findall("shop/categories/category")
    }
    rows = {}
    for offer in root.findall("shop/offers/offer"):
        fields = {}
        params = []
        for e in offer:
            if e.tag == "param":
                params.append({"name": e.get("name"), "value": e.text, "unit": e.get("unit")})
            else:
                fields.setdefault(e.tag, []).append(e.text)
        group = offer.get("group_id")
        row = {
            "attributes": dict(offer.attrib), "fields": fields, "params": params,
            "group_leaf_category": categories.get(group),
            "category": categories[fields["categoryId"][0]],
        }
        row["extracted_row_sha256"] = hashlib.sha256(
            json.dumps(row, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()
        rows[offer.get("id")] = row
    return rows


def values(row, name):
    return [p["value"] for p in row["params"] if p["name"] == name]


def field(row, name):
    return row["fields"].get(name, [None])[0]


def server_model(row):
    review = REVIEWED_SERVERS.get(row["attributes"]["id"])
    if review is None:
        return None
    title, series, model = review
    if (field(row, "name") == title and values(row, "Серия сервера") == [series]
            and field(row, "vendor") == "DEPO"
            and field(row, "categoryId") in {"86563", "87268"}):
        return model
    return None


def family_pair(left, right):
    """Pairwise source verdict; URL, SKU and CPU uniqueness never prove family."""
    lt, rt = values(left, "Тип продукта"), values(right, "Тип продукта")
    if lt == rt == ["софт"]:
        lg, rg = left["attributes"].get("group_id"), right["attributes"].get("group_id")
        if lg and rg and left["group_leaf_category"] and right["group_leaf_category"]:
            verdict = "source-proven-duplicate" if lg == rg else "supported-distinct"
            return verdict, "Original software group_id and named leaf categories"
    if {tuple(lt), tuple(rt)} == {("софт",), ("электроника",)}:
        return "supported-distinct", "Original product types distinguish software and hardware"
    if lt == rt == ["электроника"]:
        lm, rm = server_model(left), server_model(right)
        if lm and rm:
            verdict = "source-proven-duplicate" if lm == rm else "supported-distinct"
            return verdict, "Individually reviewed full DEPO model titles plus server series"
        for parameter in ("Серия ноутбука", "Модель"):
            lv, rv = values(left, parameter), values(right, parameter)
            if len(lv) == len(rv) == 1 and lv[0] and rv[0]:
                if lv != rv:
                    return "supported-distinct", f"Different explicit source {parameter} values"
                if field(left, "vendor") == field(right, "vendor"):
                    return "source-proven-duplicate", f"Same source vendor and {parameter}"
    return "ambiguous", "No sufficient original group/model evidence; URLs do not prove families"


def hard_positive_review(query, cards, rows):
    """Establish the stated positive controls before considering card diversity."""
    selected = [rows[c["selected_sku"]] for c in cards]
    groups = [r["attributes"].get("group_id") for r in selected]
    if query in {"сервер", "сервер Depo"}:
        ok = all(field(r, "categoryId") in {"86563", "87268"}
                 and server_model(r) for r in selected)
        return {"verdict": "supported" if ok else "ambiguous",
                "reason": "Reviewed complete server models; DEPO vendor in original rows"}
    if query == "ноутбук Lenovo":
        ok = all("lenovo" in (field(r, "vendor") or "").casefold() for r in selected)
        return {"verdict": "supported" if ok else "source-proven-failure",
                "reason": "Explicit Lenovo request checked against original vendor fields"}
    if query in {"astra linux", "anydesk", "крипто про csp 5.0"}:
        expected = {"astra linux": "121231", "anydesk": "306539",
                    "крипто про csp 5.0": "22268"}[query]
        ok = groups[0] == expected
        if query == "крипто про csp 5.0":
            ok &= bool(re.search(
                r"\b(?:CSP|версии)\s+5\.0(?![\w.])", field(selected[0], "name"), re.I
            ))
        return {"verdict": "supported" if ok else "source-proven-failure",
                "reason": "Original first-card software group; CSP source title version 5.0",
                "exact_family_count": 1,
                "other_cards": "Other sourced families are padding, not extra exact families"}
    if query == "мтс":
        ok = groups[:3] == ["414326", "447242", "447243"] and all(
            field(r, "vendorUrl").rstrip("/") == "https://store.softline.ru/webinar"
            for r in selected[:3]
        )
        return {"verdict": "supported" if ok else "source-proven-failure",
                "reason": "Three original MTS groups first; fourth card is other-family fallback",
                "exact_family_count": 3}
    if query == "офис на 10 человек на линуксе":
        return {"verdict": "ambiguous",
                "reason": "Family diversity does not establish Linux or ten-user suitability; "
                          "inspect recorded original params and constraint_status"}
    return {"verdict": "not-independently-established",
            "reason": "This audit establishes source family identity, not category/task relevance"}


def classify_response(query, response, rows):
    cards = response["results"][:4]
    # Deliberately evaluate positive identity/constraints ahead of family classification.
    positive = hard_positive_review(query, cards, rows)
    pairs = []
    for i, j in combinations(range(len(cards)), 2):
        verdict, reason = family_pair(
            rows[cards[i]["selected_sku"]], rows[cards[j]["selected_sku"]]
        )
        pairs.append({"positions": [i + 1, j + 1], "verdict": verdict, "reason": reason})
    verdicts = {p["verdict"] for p in pairs}
    verdict = ("source-proven-duplicate" if "source-proven-duplicate" in verdicts
               else "ambiguous" if "ambiguous" in verdicts or len(cards) < 4
               else "supported-distinct")
    return {
        "query": query, "hard_positive_review": positive,
        "understanding": response["understanding"], "family_verdict": verdict,
        "pairs": pairs,
        "top4": [
            {"card": {k: v for k, v in c.items() if k != "variants"},
             "variant_count": len(c["variants"]),
             "original": rows[c["selected_sku"]]}
            for c in cards
        ],
    }


def run_audit():
    provenance = json.loads(PROVENANCE.read_text())
    assert sha256(FIXTURE) == provenance["fixture_sha256"]
    rows = original_rows()
    with TestClient(create_app(products=parse_feed(FIXTURE))) as client:
        responses = []
        for query in QUERIES:
            response = client.get("/search", params={"q": query})
            response.raise_for_status()
            responses.append(classify_response(query, response.json(), rows))
    paths = [FIXTURE, PROVENANCE, Path(__file__), ROOT / "src/search/rank.py",
             ROOT / "src/search/feed.py", ROOT / "src/search/api.py", ROOT / "web/app.js"]
    paths += sorted((ROOT / "knowledge").glob("*.yaml"))
    return {
        "population": "Genuine committed stratified fixture; not full-catalogue measurement",
        "entry_point": "FastAPI TestClient GET /search?q=; actual results[:4] in API order",
        "card_projection": "All top4 card fields except the full variants list; "
                           "variant_count retained. Original selected offer fields are complete.",
        "ui_scope": "web/app.js renders these same result cards grouped by section; "
                    "no browser execution claimed",
        "source_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in paths},
        "full_feed_sha256_declared_not_reverified": provenance["source_sha256"],
        "catalog_date": provenance["source_date"],
        "row_hash_definition": "SHA256 of UTF-8 json.dumps(original row, "
                               "ensure_ascii=False, sort_keys=True), before hash insertion",
        "responses": responses,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_audit()
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for response in report["responses"]:
        print(response["query"], response["family_verdict"],
              response["hard_positive_review"]["verdict"], sep=" | ")
