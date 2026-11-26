"""Refresh evidence stays separate from frozen labels and product relevance scores."""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import pytest
from lxml import etree

from search import project_path
from search.build import load_products
from search.feed import parse_feed
from search.models import Variant
from search.rank import search

spec = importlib.util.spec_from_file_location(
    "refresh_audit", project_path("scripts/audit_sku_constraints.py")
)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def report():
    return json.loads(project_path("reports/sku_constraints.json").read_text())


def test_a1_refresh_preserves_denominators_and_dated_baseline():
    current = report()
    cases, manifest = audit.load_cases()
    assert current["csv_sha256"] == manifest["csv_sha256"]
    assert current["manifest_sha256"] == audit.digest(audit.MANIFEST)
    assert [r["id"] for r in current["cases"]] == [c["id"] for c in cases]
    assert current["case_count"] == len(current["cases"]) == 30
    assert current["counts"] == dict(Counter(r["status"] for r in current["cases"]))
    assert current["selected_sku_counts"] == dict(
        Counter(r.get("sku_match_status", "violated") for r in current["cases"])
    )
    baseline = current["refresh"]["baseline"]
    assert baseline["revision"].startswith("2123025")
    assert baseline["selected_sku_counts"] == {"satisfied": 20, "violated": 6, "unverified": 4}
    assert baseline["counts"] == {"satisfied": 21, "violated": 5, "unverified": 4}
    assert baseline["json_sha256"] == (
        "1790198bdc28bbd9f75c8757fb293e112ae9a48e5829826f4d1f3e7a2a06cadc"
    )
    assert len(current["refresh"]["transitions"]) == 30
    handoff = current["refresh"]["handoff"]
    assert handoff["integrity"] == "ok" and handoff["fts_rows"] == 12538
    assert len(handoff["files"]) == 4
    assert all(f["expected"] == f["observed"] for f in handoff["files"].values())
    assert current["raw_source_verification"]["exact_frozen_witnesses"] == 319


@pytest.mark.parametrize("case_id", [2, 4, 6, 8, 10])
def test_a2_original_version_year_failures_through_real_rank(case_id):
    cases, manifest = audit.load_cases()
    case = cases[case_id - 1]
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    # The small feed omits the Office 2021 SKUs. Restore the complete genuine,
    # frozen source projection for this group; never invent a variant or year.
    product = next(p for p in products if p.product_key == case["product_key"])
    product.variants = [
        Variant(**{key: witness[key] for key in ("sku", "name", "url", "params")})
        for witness in manifest["inspection"][product.product_key]["variants"]
    ]
    response = search(case["query"], products)
    result = audit.audit_case(case, response, products, manifest["inspection"])
    assert result["status"] == "satisfied"
    assert result["selected_sku"] in case["acceptable_skus"]
    assert all(value == "satisfied" for value in result["field_verdicts"].values())
    recorded = report()["cases"][case_id - 1]
    assert recorded["status"] == "satisfied"
    for axis, evidence in recorded["evidence"].items():
        assert evidence["value"] == case["constraints"][axis]
        assert evidence["evidence"]


def test_a2_cyber_description_does_not_relabel_frozen_policy():
    current = report()
    cyber = current["cases"][26]
    assert cyber["selected_sku"] == "530623"
    assert cyber["field_verdicts"] == {"os": "unverified"}
    assert "Платформа: Linux/Windows" in cyber["source_sku"]["description_context_only"]
    assert cyber["card_constraint_status"]["os"] == "match"
    unavailable = current["cases"][29]
    assert unavailable["sku_match_status"] == "violated"
    assert unavailable["status"] == "satisfied"
    assert unavailable["complete_unavailable_scope_verified"]
    assert unavailable["unavailable_explicitly_marked"]


def test_a2_supplemental_source_is_outside_frozen_counts():
    current = report()
    supplemental = current["refresh"]["supplemental"]
    source = supplemental["source_product"]
    assert source["product_key"] == "group:12018"
    variant = source["variants"][0]
    assert variant["sku"] == "14532"
    assert supplemental["query"] == variant["name"]
    assert "версия 2011-2016" in variant["name"]
    assert variant["description"] == "Минимальная покупка: от 1 шт."
    assert [p["value"] for p in variant["params"] if p["name"] == "Версия"] == [
        "другое или отсутствует"
    ]
    assert supplemental["raw_xml_verified"]
    assert all(r["product_key"] != source["product_key"] for r in current["cases"])
    assert supplemental["diagnosis"] == "unsupported mixed/range source; no proven wrong SKU"
    assert (
        hashlib.sha256(supplemental["query"].encode()).hexdigest() == (supplemental["query_sha256"])
    )


def refresh(index, feed, verification):
    """One-shot report refresh using a previously verified consumer-owned handoff."""
    assert os.environ.get("PYTHONHASHSEED") == "0", "Run with PYTHONHASHSEED=0"
    handoff = json.loads(Path(verification).read_text())
    for name, evidence in handoff["files"].items():
        path = Path(feed) if name == "feed.xml" else Path(index) / Path(name).name
        assert not path.is_symlink()
        assert audit.digest(path) == evidence["expected"] == evidence["observed"]
    subprocess.run(
        [
            sys.executable,
            str(project_path("scripts/audit_sku_constraints.py")),
            "--index",
            index,
            "--verify-source",
            feed,
        ],
        check=True,
    )
    current = report()
    baseline_bytes = subprocess.check_output(
        ["git", "show", "2123025:reports/sku_constraints.json"]
    )
    baseline = json.loads(baseline_bytes)
    products = load_products(index)
    product = next(p for p in products if p.product_key == "group:12018")
    variant = next(v for v in product.variants if v.sku == "14532")
    raw_verified = False
    for _, offer in etree.iterparse(feed, events=("end",), tag="offer"):
        if offer.get("id") == variant.sku:
            assert offer.get("group_id") == "12018"
            assert offer.findtext("name") == variant.name
            assert offer.findtext("description") == variant.description
            assert [
                {"name": p.get("name"), "value": (p.text or "").strip(), "unit": p.get("unit")}
                for p in offer.findall("param")
            ] == variant.params
            raw_verified = True
            break
        offer.clear()
        while offer.getprevious() is not None:
            del offer.getparent()[0]
    assert raw_verified
    response = search(variant.name, products, index_dir=index)
    card = next(c for c in response["results"] if c["product_key"] == product.product_key)
    supplemental = {
        "query": variant.name,
        "query_sha256": hashlib.sha256(variant.name.encode()).hexdigest(),
        "source_product": product.to_dict(),
        "raw_xml_verified": raw_verified,
        "understanding": response["understanding"],
        "card": card,
        "product_hit_at_1": response["results"][0]["product_key"] == product.product_key,
        "target_card_rank": next(
            i
            for i, c in enumerate(response["results"], 1)
            if c["product_key"] == product.product_key
        ),
        "diagnosis": "unsupported mixed/range source; no proven wrong SKU",
        "controls": [],
    }
    for query in (
        "C360 Multi-Forms for Microsoft Dynamics CRM версия 2016",
        "C360 Multi-Forms for Microsoft Dynamics CRM",
    ):
        result = search(query, products, index_dir=index)
        supplemental["controls"].append(
            {
                "query": query,
                "understanding": result["understanding"],
                "target_card": next(
                    (c for c in result["results"] if c["product_key"] == product.product_key), None
                ),
            }
        )
    transitions = [
        {
            "id": old["id"],
            "before_sku": old["selected_sku"],
            "after_sku": new["selected_sku"],
            "before_sku_status": old.get("sku_match_status", "violated"),
            "after_sku_status": new.get("sku_match_status", "violated"),
            "before_handling": old["status"],
            "after_handling": new["status"],
        }
        for old, new in zip(baseline["cases"], current["cases"], strict=True)
    ]
    current["refresh"] = {
        "measured_at_utc": datetime.now(UTC).isoformat(),
        "pythonhashseed": "0",
        "command": "PYTHONHASHSEED=0 uv run --offline --no-sync python "
        f"tests/test_sku_constraint_refresh.py {index} {feed} {verification}",
        "handoff": handoff,
        "module_sha256": {
            name: audit.digest(project_path(f"src/search/{name}.py"))
            for name in ("rank", "understand", "normalize", "build")
        },
        "baseline": {
            "revision": "21230252e48c244516f7e4f596dd70c371b35096",
            "date": "2026-11-26T16:52:21+03:00",
            "measured_code_revision": baseline["revision"],
            "json_sha256": hashlib.sha256(baseline_bytes).hexdigest(),
            "markdown_sha256": hashlib.sha256(
                subprocess.check_output(["git", "show", "2123025:reports/sku_constraints.md"])
            ).hexdigest(),
            "selected_sku_counts": baseline["selected_sku_counts"],
            "counts": baseline["counts"],
        },
        "transitions": transitions,
        "supplemental": supplemental,
        "regressions": [
            {
                "case_id": current["cases"][number - 1]["id"],
                "product_key": current["cases"][number - 1]["product_key"],
                "baseline_source_witness": next(
                    v.to_dict()
                    for p in products
                    if p.product_key == current["cases"][number - 1]["product_key"]
                    for v in p.variants
                    if v.sku == sku
                ),
                "diagnosis": "false unavailable_identity before rank suppression",
                "production_task": "T-1270",
            }
            for number, sku in ((5, "1550"), (7, "1520"), (9, "1580"))
        ],
        "reporting_trail": {
            "2581": "Initial defect notification had wrong Word/Outlook group IDs",
            "2584": "Correction: Word162037, Outlook162110; Excel162090 unchanged",
            "2586": "Corrected source witness and parser/rank diagnosis sent to T-1270",
        },
    }
    project_path("reports/sku_constraints.json").write_text(
        json.dumps(current, ensure_ascii=False, indent=2) + "\n"
    )
    lines = [
        audit.markdown(current),
        "## Dated independent refresh",
        "",
        f"Measured {current['refresh']['measured_at_utc']} on `{current['revision']}`.",
        "Baseline report commit `2123025` (2026-11-26 16:52:21 +03:00), measured code "
        f"`{baseline['revision']}`. JSON SHA-256 "
        f"`{current['refresh']['baseline']['json_sha256']}`; Markdown SHA-256 "
        f"`{current['refresh']['baseline']['markdown_sha256']}`.",
        "",
        "| Dated measurement | SKU satisfied/violated/unverified | "
        "Handling satisfied/violated/unverified |",
        "|---|---|---|",
        "| Original T1035 baseline | 20/6/4 | 21/5/4 |",
        "| Current refresh | "
        + "/".join(
            str(current["selected_sku_counts"][s]) for s in ("satisfied", "violated", "unverified")
        )
        + " | "
        + "/".join(str(current["counts"][s]) for s in ("satisfied", "violated", "unverified"))
        + " |",
        "",
        "All 30 cases remain in both denominators. Missing target cards are violations "
        "with no selected SKU, not proof of a wrong selected year. The single unavailable "
        "MaxPatrol new-licence request remains SKU-violated but honestly handled. "
        "The four unverified cases are unchanged. No product relevance metric is revised.",
        "",
        "| Case | Before SKU / field status | Current SKU / field status |",
        "|---|---|---|",
    ]
    for transition in transitions:
        if transition["before_sku"] != transition["after_sku"]:
            lines.append(
                f"| {transition['id']} | {transition['before_sku']} / "
                f"{transition['before_sku_status']} | {transition['after_sku']} / "
                f"{transition['after_sku_status']} |"
            )
    lines += [
        "",
        "The five original failures are individually resolved by actual SKU evidence:",
        "",
    ]
    for number in (2, 4, 6, 8, 10):
        row = current["cases"][number - 1]
        lines += [
            f"- {row['id']} `{row['query']}`: SKU {row['selected_sku']}, "
            f"{json.dumps({k: e['value'] for k, e in row['evidence'].items()})}; "
            f"title: {row['source_sku']['name']}."
        ]
    lines += [
        "",
        "Three new missing-card failures (05 Excel 2019, 07 Word 2019, "
        "09 Outlook 2019) offset three of those five improvements. Each parsed "
        "`unavailable_identity` despite genuine frozen 2019 SKU witnesses. The requested "
        "groups are respectively group:162090, group:162037 and group:162110. "
        "Reproduce each original query through `search.rank.search(query, "
        "load_products(index), index_dir=index, limit=10)`; actual understanding and "
        "fallback top SKU are recorded in each JSON case. Reported to lead for production "
        "ownership as T-1270; no source or runtime edits in this audit. Initial message2581 "
        "had incorrect Word/Outlook group IDs; message2584 corrected them and2586 sent the "
        "corrected source witnesses to T-1270. The JSON retains this correction trail.",
        "",
        "CyberBackup SKU530623 explicitly says `Платформа: Linux/Windows` in its "
        "description. Runtime reports OS match. The frozen name/params-only policy "
        "still calls case27 OS unverified: this is an evidence-policy distinction, "
        "not a proven runtime OS contradiction or a claimed OS fix. Case28 remains satisfied.",
        "",
        "## Supplemental C360 source diagnosis (outside frozen30)",
        "",
        f"Original-name query: `{variant.name}`. Group12018 has one SKU14532. "
        f"Full description: `{variant.description}`. The `Версия` parameter exists "
        "with placeholder `другое или отсутствует`; there is no numeric version parameter. "
        "The full name, ordered parameters and description were independently compared "
        "with the SHA-verified raw XML; all agree.",
        "",
        f"Parsed constraints: `{json.dumps(response['understanding']['constraints'])}`. "
        f"Selected SKU14532 status: `{json.dumps(card.get('constraint_status'))}`; "
        f"target card rank: {supplemental['target_card_rank']}; "
        f"product Hit@1: {supplemental['product_hit_at_1']}. "
        "The parser takes the first year2011 and the explicit integer version2011. "
        "Rank reads both title years2011 and2016 and conservatively flags year conflict; "
        "its version reader sees the explicit integer after версия. This asymmetric "
        "interpretation exposes unsupported range/mixed source semantics. The title alone "
        "does not prove a continuous supported interval, and the description supplies "
        "no version/platform support. Do not certify 2012–2015 or declare the selected "
        "SKU technically wrong. It is also unavailable with price on request. "
        "Two novel controls (unqualified family and explicit2016) and complete runtime "
        "cards are retained in JSON; they do not change the frozen denominator.",
        "",
        "The consumer owns four ordinary copied files under data/refresh. Independent "
        "expected hashes came from lead2579/R1001 before measurement; observed hashes, "
        "byte lengths, SQLite integrity and FTS row count are in JSON refresh.handoff. "
        "The same flat copied index is used for retained products and FTS. Source date "
        "2026-11-25; this is a feed snapshot, not live availability.",
        "",
        f"Complete reproduction: `{current['refresh']['command']}`",
        "",
    ]
    lines += [
        "| Supplemental control | Parsed constraints | Target SKU / status |",
        "|---|---|---|",
    ]
    for control in supplemental["controls"]:
        selected = control["target_card"]
        lines.append(
            f"| {control['query']} | "
            f"{json.dumps(control['understanding']['constraints'])} | "
            f"{selected['selected_sku'] if selected else None} / "
            f"{json.dumps(selected.get('constraint_status')) if selected else None} |"
        )
    project_path("reports/sku_constraints.md").write_text("\n".join(lines))


if __name__ == "__main__":
    refresh(*sys.argv[1:])
