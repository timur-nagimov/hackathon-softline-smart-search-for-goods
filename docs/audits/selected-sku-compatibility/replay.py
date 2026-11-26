"""Offline T-1246 oracle; real API observations, never vendor certification.

Run from the checkout with the command recorded in README.md. Importing this
module does not run a server, acquire sources, or change the catalogue.
"""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
AXES = {
    "version": "Версия",
    "platform": "ОС",
    "edition": "Редакция",
    "architecture": "Архитектура",
}
QUERIES = (
    "astra linux",
    "windows 11",
    "крипто про csp 5.0",
    "крипто про csp 4.0",
    "RuDesktop",
    "Кибер Бэкап",
    "сканер-вс",
)
INPUTS = (
    "tests/fixtures/feed_sample.xml",
    "tests/fixtures/feed_provenance.json",
    "knowledge/relations.yaml",
    "knowledge/aliases.yaml",
    "knowledge/intents.yaml",
    "knowledge/promos.json",
    "knowledge/prices.json",
    "src/search/api.py",
    "src/search/recommend.py",
    "src/search/rank.py",
    "src/search/understand.py",
    "src/search/feed.py",
)
COMMAND = (
    "PYTHONHASHSEED=0 uv run --offline --no-sync python "
    "docs/audits/selected-sku-compatibility/replay.py "
    "--output docs/audits/selected-sku-compatibility/observations.json"
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def public_url(value):
    parsed = urlsplit(value or "")
    return parsed.scheme in {"http", "https"} and bool(parsed.hostname)


def selected(card):
    matches = [v for v in card.get("variants", []) if v["sku"] == card.get("selected_sku")]
    assert len(matches) == 1, "selected SKU must resolve uniquely"
    return {"product_key": card["product_key"], **matches[0]}


def assess(row, source, target, today):
    """Independent strict certificate verdict, separate from task usefulness.

    Scope is exact directed selected SKUs and single asserted values, not ranges
    manufactured from repeated parameters. No inferencing from names or URLs.
    """
    if source is None or target is None:
        return {"verdict": "unknown", "issues": ["selected endpoint unavailable"]}
    if (
        row.get("direction") != "source_to_target"
        or row.get("source") != source["product_key"]
        or row.get("target") != target["product_key"]
    ):
        return {"verdict": "unsuitable", "issues": ["directed endpoint mismatch"]}
    if row.get("type") != "compatible_with":
        return {
            "verdict": "unknown",
            "issues": ["functional complement is not a selected-SKU certificate"],
        }
    issues, contradictions = [], []
    supported_scope = {"sku", *AXES}
    for key in row:
        if key.startswith(("source_", "target_")) and key != "source_url":
            if key.split("_", 1)[1] not in supported_scope:
                issues.append(f"unsupported scope field {key}")
    if (
        row.get("evidence_status") != "verified_matrix"
        or row.get("compatibility_badge_eligible") is not True
        or not public_url(row.get("matrix_url"))
        or not public_url(row.get("source_url"))
        or not all(row.get(k) for k in ("reason", "caveat", "verified_by"))
    ):
        issues.append("matrix evidence unavailable")
    try:
        if not date.fromisoformat(row["verified_on"]) <= today <= date.fromisoformat(
            row["valid_until"]
        ):
            issues.append("matrix outside observed active interval")
    except (KeyError, TypeError, ValueError):
        issues.append("matrix dates unavailable")
    for prefix, variant in (("source", source), ("target", target)):
        sku = row.get(f"{prefix}_sku")
        if not sku:
            issues.append(f"{prefix} SKU scope unavailable")
        elif sku != variant["sku"]:
            contradictions.append(f"{prefix} selected SKU differs from matrix")
        for axis, parameter in AXES.items():
            expected = row.get(f"{prefix}_{axis}")
            actual = [p["value"] for p in variant["params"] if p["name"] == parameter]
            if not expected or not actual or any(not v.strip() for v in actual):
                issues.append(f"{prefix} {axis} unavailable")
            elif actual != [expected]:
                contradictions.append(f"{prefix} {axis} differs or is contradictory")
    return {
        "verdict": "unsuitable" if contradictions else "unknown" if issues else "verified",
        "issues": contradictions + issues,
    }


def assert_supported(case, today):
    """Reject a claimed success even if a saved ledger was mislabeled verified."""
    verdict = assess(case["relation_record"], case["source_sku"], case["target_sku"], today)
    assert verdict["verdict"] == "verified", verdict["issues"]
    assert case["verdict"] == "verified", "saved verdict disagrees with evidence"


def summarize(cases):
    # An empty case set provides no compatibility observation or success rate.
    return dict(Counter(c["verdict"] for c in cases)) if cases else None


def assert_honest_emission(card, row, source, today):
    target = selected(card)
    assert card["provenance"] == row, "emitted relation must match local source record"
    assert card["relation"] == row["type"]
    assert card["source"] == row["source_url"] and card["date"] == row["verified_on"]
    assert card["caveat"] == row["caveat"] and row["caveat"] in card["explanation"]
    verdict = assess(row, source, target, today)
    badges = [b for b in card["badges"] if "совместим" in b["label"].casefold()]
    if card["compatibility_badge_eligible"] or badges or card["relation"] == "compatible_with":
        assert verdict["verdict"] == "verified", verdict["issues"]
    return verdict


def observe():
    products = parse_feed(ROOT / INPUTS[0])
    provenance = json.loads((ROOT / INPUTS[1]).read_text())
    assert digest(ROOT / INPUTS[0]) == provenance["fixture_sha256"]
    data = yaml.safe_load((ROOT / "knowledge/relations.yaml").read_text())
    rows = {r["id"]: r for r in data["entries"]}
    now = datetime.now(UTC)
    cases, unavailable = [], []
    with TestClient(create_app(products=products)) as client:
        for query in QUERIES:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            payload = response.json()
            primary = {
                c["product_key"]: c for c in payload["results"] if c.get("relevant")
            }
            cards = [
                c for c in payload["recommendations"]
                if c["relation"] in {"complements", "compatible_with"}
            ]
            if not cards:
                unavailable.append({
                    "query": query,
                    "api_observation": "observed_no_recommendations",
                    "compatibility_observation": "unavailable",
                    "cases": None,
                })
            for card in cards:
                row = rows[card["provenance"]["id"]]
                source = selected(primary[row["source"]]) if row["source"] in primary else None
                verdict = assert_honest_emission(card, row, source, now.date())
                cases.append({
                    "query": query,
                    "constraints": payload["understanding"]["constraints"],
                    "relation_record": row,
                    "source_sku": source,
                    "target_sku": selected(card),
                    "emitted": {k: card[k] for k in (
                        "relation", "source", "date", "reason", "caveat", "explanation",
                        "compatibility_badge_eligible", "badges",
                    )},
                    **verdict,
                })
    hashes = {p: digest(ROOT / p) for p in INPUTS if (ROOT / p).is_file()}
    return {
        "task": "T-1246",
        "observed_at": now.isoformat(),
        "snapshot_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "command": COMMAND,
        "data_label": "genuine versioned feed fixture; local curated evidence; no live acquisition",
        "source_hashes": hashes,
        "full_feed_sha256_from_fixture_provenance": provenance["source_sha256"],
        "inventory": {
            "counts": dict(Counter(r["type"] for r in rows.values())),
            "records": [r for r in rows.values() if r["type"] in {
                "complements", "compatible_with",
            }],
        },
        "cases": cases,
        "unavailable_observations": unavailable,
        "summary": summarize(cases),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = observe()
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"cases": len(report["cases"]), "summary": report["summary"]}))


if __name__ == "__main__":
    main()
