"""Derive current semantic observations from the actual browser response captures."""

import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TARGETS = {
    "astra linux": "group:121231",
    "Microsoft Office для дома и бизнеса": "group:391338",
    "kaspersky small office security": "group:3761",
    "крипто про csp 5.0": "group:22268",
    "anydesk": "group:306539",
    "сканер-вс": "group:46421",
    "max patrol": "group:437421",
    "365": "group:165034",
}


def official(data):
    flows = {f["query"]: f for f in data.get("flows", [])}
    checks = {q: flows.get(q, {}).get("results", [{}])[0].get("product_key") == target
              for q, target in TARGETS.items()}
    checks["кибер бэкап"] = {c["product_key"] for c in flows.get(
        "кибер бэкап", {}).get("results", [])[:4]} == {
            "group:444870", "group:442025", "group:173615", "group:173614"}
    checks["мтс"] = {c["product_key"] for c in flows.get("мтс", {}).get(
        "results", [])[:3]} == {"group:414326", "group:447242", "group:447243"}
    return {"checks": checks, "all_ten_pass": all(checks.values())}


def main():
    report = {}
    for name in ("clean/live-observations.json", "live-observations.json"):
        data = json.loads((HERE / name).read_text())
        report[name] = official(data)
        assert report[name]["all_ten_pass"]
    report["empty_control"] = official({})
    assert not report["empty_control"]["all_ten_pass"]
    refresh = json.loads((HERE / "version-refresh.json").read_text())
    with sqlite3.connect(ROOT / "data/index/search.sqlite3") as db:
        vendors = dict(db.execute("SELECT product_key,vendor FROM products_fts"))
        report["dell_source_control"] = {
            "matching_vendor_rows": db.execute(
                "SELECT count(*) FROM products_fts WHERE vendor LIKE ?", ("%dell%",)
            ).fetchone()[0],
            "examples": db.execute(
                "SELECT name,vendor FROM products_fts WHERE vendor LIKE ? LIMIT 5", ("%dell%",)
            ).fetchall(),
        }
    report["hardware_vendor_queries"] = []
    for flow in refresh["flows"]:
        if flow["query"] in ("сервер Dell", "сервер DEPO", "сервер INFERIT",
                             "ноутбук Lenovo", "коммутатор D-Link"):
            report["hardware_vendor_queries"].append({
                "query": flow["query"], "understanding": flow["understanding"],
                "relevant_count": flow["relevant_count"],
                "top4": [{k: c.get(k) for k in ("product_key", "name", "relevant", "section")}
                         | {"catalog_vendor": vendors[c["product_key"]]}
                         for c in flow["cards"][:4]],
            })
    report["major_version"] = [f for f in refresh["flows"]
                                if f["query"] == "КриптоПро CSP версии 5"]
    report["novel_absent_edition"] = [f for f in refresh["flows"]
                                      if f["query"] == "Microsoft Office 2021 для дома и бизнеса"]
    (HERE / "semantic-observations.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("All ten organiser checks pass in clean/full; empty control fails honestly")
    for item in report["hardware_vendor_queries"]:
        print(item["query"], [(c["catalog_vendor"], c["relevant"]) for c in item["top4"]])


if __name__ == "__main__":
    main()
