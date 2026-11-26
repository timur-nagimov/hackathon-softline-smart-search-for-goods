"""Generate a current requirement ledger only from completed observations."""

# Markdown rows intentionally stay on one physical line.
# ruff: noqa: E501
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(name):
    return json.loads((HERE / name).read_text())


def main():
    check = (HERE / "check-retry.log").read_text()
    passed = re.search(r"(\d+) passed.*? in ([0-9.]+)s", check.splitlines()[-1])
    assert passed and "All checks passed!" in check
    assert not re.search(r"\b(failed|errors?)\b", check.splitlines()[-1])
    summary = read("observation-summary.json")
    for name in ("clean/live-observations.json", "live-observations.json", "version-refresh.json", "identity-regression/version-refresh.json", "late-main/version-refresh.json"):
        assert summary[name]["observed"]["shape_complete"], name
        assert not any(c["shape_complete"] for c in summary[name]["controls"].values())
    semantic = read("semantic-observations.json")
    assert semantic["clean/live-observations.json"]["all_ten_pass"]
    assert semantic["live-observations.json"]["all_ten_pass"]
    assert not semantic["empty_control"]["all_ten_pass"]
    integration = read("late-integration.json")
    assert integration["changed_frozen_inputs"] == ["web/app.js"]
    for name, digest in integration["current_hashes"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    late = read("late-main/version-refresh.json")
    assert all("unavailable_identity" not in f["rendered_understanding"] for f in late["flows"])
    assert all("edition:" not in f["rendered_understanding"] for f in late["flows"])
    cli = read("cli-observations.json")
    assert set(cli["commands"]) == {
        "bad-port", "smoke", "fixture-build", "full-build", "eval", "analytics",
        "catalog", "effect", "readme", "eval-empty", "eval-wrong-split",
        "analytics-mismatch", "bench",
    }, "Incomplete CLI run must not inherit prior report success"
    for name, observation in cli["commands"].items():
        assert observation["exit"] == {"bad-port": 2, "eval-empty": 1, "eval-wrong-split": 2, "analytics-mismatch": 2}.get(name, 0), name
    assert cli["negative_outputs_absent"]
    bench = read("full-bench.json")
    metrics = read("current-metrics.json")
    systems = metrics["quality"]["datasets"]["v1"]["splits"]["test"]["systems"]
    engine, naive = (systems[s]["aggregate"] for s in ("engine", "naive"))
    site = systems["website"]["aggregate"]["counts"]
    known = read("known-owned-gaps.json")
    full = read("live-observations.json")
    absent = next(f for f in full["flows"] if f["query"] == "astra linux common edtion")
    assert all(not c["relevant"] for c in absent["results"])
    badge = known["feed_badge"]
    assert badge["catalog_date"].startswith("2026-11-25") and all(b["date"] == "2026-11-25" for b in badge["badges"])
    ime = read("ime-observations.json")
    assert not ime["interim_requests"] and len(ime["requests"]) == 1
    original = (HERE / "STATUS-before-T1193.txt").read_text().splitlines()
    old = [line.split(" | ") for line in original if line.startswith("| ") and any(f" | {state} | " in line for state in ("working", "broken", "missing"))]
    assert len(old) == 86
    rows = {}

    def set_rows(indices, state, evidence):
        for index in indices:
            assert index not in rows
            rows[index] = (state, evidence)

    norm = "N1/N2/N5: fourteen AC-3 forms, sourced alias/slang/former-name/layout/translit/typo/morphology and independent input controls. Typed sources/date/checker retained; generated typos remain evaluation data."
    structure = "N1/N3/N4/N6: real grouping/serialization/build/API checks; ordered repeated params, original source ancestry, unknown price and exact keys retained. Selected price/URL equal actual selected SKU; suitability is separately constrained."
    identity = "N5/N6/N10: T1153 corrected unavailable editions now produce nonrelevant fallback, including numeric/year and multi-clause controls. Absent Dell server qualifier still admits other vendors (T1189); fractional query years still misparse (T1183); independent SKU suitability audit T1125 remains open. New router-category control admits expansion modules as relevant (N9 source witness/reproduction)."
    rec = "N1/N5: Astra supplies >=3 sourced complements across >=2 categories; Office/Windows/remote-access/OCR alternatives retain reasons, dates and suitability caveats. New licence-qualified family controls exercise T1188. No invented order frequencies/certification."
    missing_rec = "N6/N11: Office2024 and generic Office show sourced MyOffice/R7 alternatives, but absent Office2021HomeBusiness has zero recommendations and only unrelated fallback. Missing-identity guard is correct; sourced family alternative continuity is broken. New interaction finding in dated audit."
    typo_regression = "N4/N12: current primary Hit/Recall=.958084 versus prior dated .964072. One formerly recovered 'satra linux special edition' is now declared unavailable with zero relevant cards. Exact edition/unavailable Common controls remain separate; fresh typo controls use actual demo. Frozen labels untouched; no tuning."
    commercial = "N1/N5/N11: feed discount source date is now 2026-11-25, with readable conditions. Active interval/runtime freshness and SKU/price/comparison gates pass local tests. Genuine external promo/price captures remain absent; positive external controls are synthetic. T1190 still owns changing to another variant's own discount."
    prefix = f"N1/N2/N5/N7: six AC-8 prefixes, one character, empty/wrong inputs, groups and keyboard/mobile flows. Full-index warmed suggest p95={bench['suggest']['p95_ms']:.3f}ms; cold separately recorded. Translated-plan coverage T1149 remains open. Composition sends zero interim/one committed request."
    demo = "N2/N5/N11: actual scripts/demo.sh, landing/search/suggest, same-query site-unavailable/smart restore, licence selection, keyboard/mobile, empty/wrong input, transport error/recovery. Zero JS errors/overflow; all bounded servers reaped and ports closed. Physical IME/device and external image availability unverified."
    cards = "N2/N5/N6/N10/N12/N13:162 recorded nonempty smart-search responses each show >=4 distinct genuine explained catalogue cards; empty clears; nonsense uses honest fallback. Structural success is separate from relevance and SKU suitability."
    quality = f"N4 current169test: Hit@1={engine['hit_at_1']:.6f}, Recall@4={engine['recall_at_4']:.6f}, intent={engine['intent_accuracy']:.6f}; naive Hit/Recall={naive['hit_at_1']:.6f}/{naive['recall_at_4']:.6f}. Website observed={site['observed']}; >=100 genuine captures and superiority remain unavailable T1036. See JSON for all denominators, challenge and timing."
    analytics = "N4/N8: real current analytics CLI and published/current standalone HTML each render all five sections, navigation/detail/mobile. Current generator includes T1191 intent accuracy/coverage and intent-only failures; published HTML is explicitly pinned older output pending T1156. Missing website stays unavailable."
    corpus = "N1/N4: 635 frozen corpus rows, deterministic generators/hash-family splits and metric tests; frozen query/challenge/fixture hashes unchanged. Fallback excluded from relevance, unavailable observations have null metrics."
    robots = "N1/N9: robots/rate-limit/atomic captcha-stop/provenance/schema/isolation checks. Audit uses local loopback and owned files only, no denied acquisition or bypass; no fresh live-policy claim."
    build = f"N4 fresh full build: {cli['full_build_metadata']['elapsed_seconds']:.2f}s, peak RSS {cli['full_build_metadata']['peak_rss_bytes']}bytes,12538products/136040variants; compare with10min/2GB limits."
    optional = "Optional capability absent; no LLM, embedding or model-family uplift claimed."
    set_rows([0,70], "working", "N1/N2/N5/N10: all ten organiser product-key checks pass on clean fixture and full catalogue, including Cyberprotect first4/category1033 and MTS first3.")
    set_rows([1], "working", "N1/N2/N5: three hardware-server forms return complete servers; four software-server forms preserve software intent. Raw source identities exclude chassis/options.")
    set_rows([2,28,29,30,31], "working", norm)
    set_rows([32,37,82], "broken", typo_regression)
    set_rows([3,40], "working", cards)
    set_rows([4,14,15,33,34,35,38], "broken", identity)
    set_rows([5,41,42], "working", rec)
    set_rows([16,43,44], "broken", rec + " " + missing_rec)
    set_rows([6,45,46,47], "working", commercial)
    set_rows([7,17,48], "working", prefix)
    set_rows([49], "working" if bench["suggest"]["p95_ms"] < 50 else "broken", prefix)
    set_rows([8,20,65], "missing", quality)
    set_rows([9,51,53,55], "working", analytics)
    set_rows([10,19,56,57,58], "working", demo + " N13 late T1184 merge fixes identity metadata presentation; earlier dated captures retain original rendering.")
    set_rows([11], "missing", "N4/N9: pitch has solution diagram, five-minute ten-official/five-hard scenario, metrics, three insights, money assumptions and next steps. Genuine original server screenshot remains absent T1036; final synchronization T1157.")
    set_rows([12], "working", "N1/N4: locked install, README <=3 commands and generated metrics --check0; source/date/robots checks. Published numbers match their pinned report, not automatically the latest runtime.")
    set_rows([13,21], "working", build)
    set_rows([22,24,25,26,27,39], "working", structure)
    set_rows([23,36,77,78], "missing", optional)
    set_rows([18,52], "missing", analytics + " Complete three-system before/after lacks genuine website observations T1036.")
    set_rows([50], "working", "N4/N8: full-catalogue SKU explosion,80269unknown prices,truncation,duplicate names and misleading category branches with source denominators.")
    set_rows([54], "working", "N4/N8: financial scenario uses500searches/day,40%failures,5–10%conversion and55771positive/80269unknown prices. Mean404346.84/median63100RUB are catalogue basket proxies; no observed revenue-uplift claim.")
    set_rows([59,60,61,62,63,76], "working", corpus)
    set_rows([64], "working", "N4: current frozen-test/challenge CLI writes quality/phenomenon/timing; TestClient route timings include JSON/routing, no physical network. Shared runner/load limits timing comparisons.")
    set_rows([66], "working", "N1/N4: evaluator prints table and writes owned report overrides; published README/report generated block --check0. Current audit outputs remain separate; final shared report refresh T1155–57.")
    set_rows([67], "broken", "N4/N5/N11/N12: required server/slang/cardinality controls work, but existing-edition typo recovery regresses, router category admits modules and unavailable Office edition loses sourced alternatives. See the three dated reproduction notes; other known gaps remain assigned.")
    set_rows([84], "working", "N1/N2/N5: readable Python, rule tests and sourced YAML retained; no invented catalogue/stock/orders/external captures. Product behavior defects are separately marked.")
    set_rows([68,73,79], "missing", "N4/N8/N9: current implementation and dated reports exist; complete final evidence awaits genuine website cohort/screenshot T1036 and final search/evaluation/analytics/docs T1155–57. No complete-delivery or causal-uplift claim.")
    set_rows([69], "working", "N1/N3: genuine2026-11-25feed independently SHA-verified; fixture4213999bytes, raw/index/cache ignored. Fetch script/fixture checks pass; no new live download claimed.")
    set_rows([71,72,85], "working", robots)
    set_rows([74,75], "working", f"N1: locked Python3.15/uv/src/search/pytest/ruff with required dependencies and SQLite. Offline final check passes{passed.group(1)}tests; no DB service/Docker/frontend build.")
    set_rows([80], "working", "SPEC/docs retain freeze2026-12-01 18:00UTC/21:00MSK and pitch2026-12-02; no early completion claim.")
    set_rows([81], "working", "docs/qa.md retains all seven Q&A questions. Late organizer clarification2172 is separately dated in the audit, pending formal source curation. No real customer logs/orders or outbound communications supplied or fabricated by this audit.")
    set_rows([83], "broken", "N5/N11/N13: corrected missing-identity explanations are honest, feed dates fixed, late T1184 removes internal shopper-summary metadata. Selected discount/reason transitions T1190/T1206 and catalogue-relation observation dates T1202 remain owned gaps.")
    assert set(rows) == set(range(86))
    counts = Counter(state for state, _ in rows.values())
    header = f"""# Requirement evidence ledger

Demo check **T-1193**,2026-11-26, starting clean main **8803f7f**; normative [SPEC §§0–7](../SPEC.md). The appended source material is reference, not additional requirements.
Late main **969bf86** merged after the fixed audit run: only frontend/tests/docs changed. N13 separately verifies the frontend update; measured backend/data/knowledge/evaluation inputs are unchanged. Earlier captures and original hashes remain dated.
Current counts: **{counts['working']} working, {counts['broken']} broken, {counts['missing']} missing**,86 rows.
“working” means observed within the evidence scope; “broken” means observed contrary behavior; “missing” means absent capability/evidence, including explicitly optional features.
Previous ledger is [archived](qa/2026-11-26-1636/STATUS-before-T1193.txt). Full narrative, reproduction and limitations: [dated audit](qa/2026-11-26-1636/README.md).
No complete SPEC delivery, website superiority, guaranteed unknown SKU suitability or measured revenue uplift is claimed.

| ID | Current evidence |
| --- | --- |
| N1 | [Install](qa/2026-11-26-1636/install.log), [original fixed-tree check](qa/2026-11-26-1636/check-final.log):2919passed/287.73s; [late-main check](qa/2026-11-26-1636/check-late-main.log):2944passed/337.16s; [publication-retry check](qa/2026-11-26-1636/check-retry.log):ruff+{passed.group(1)}passed/{passed.group(2)}s. No application/test code authored. Initial check is preliminary because ignored data was installed during it. |
| N2 | [Clean actual demo](qa/2026-11-26-1636/clean/live-observations.json):81screens/60nonempty searches,genuine348-product fixture. |
| N3 | [Lead2095 independent handoff](qa/2026-11-26-1636/data-verification.json):four ordinary owned files, all expected=observed SHA,SQLite integrityok/12538rows; original feed2026-11-25. |
| N4 | [CLI commands/exits](qa/2026-11-26-1636/cli-observations.json), [current metrics](qa/2026-11-26-1636/current-metrics.md), [JSON](qa/2026-11-26-1636/current-metrics.json), [frozen inputs](qa/2026-11-26-1636/frozen-inputs.json). All success and failing controls verified; shared reports unchanged. |
| N5 | [Full actual demo](qa/2026-11-26-1636/live-observations.json):93screens/72nonempty searches,12538products/136040SKUs;12new interaction queries. Transparent JSON observer returns original response unchanged. |
| N6 | [SKU/vendor follow-up](qa/2026-11-26-1636/version-refresh.json):20screens,version/year/term/seats/OS/renewal/vendor controls; selected price/link match actual selected SKU. |
| N7 | [Full benchmark](qa/2026-11-26-1636/full-bench.json):suggest warmedp95={bench['suggest']['p95_ms']:.3f}ms,cold={bench['suggest']['cold_first_call_ms']:.3f}ms;searchp95={bench['search']['p95_ms']:.3f}ms. Shared runner,not physical network. |
| N8 | [Analytics browser observations](qa/2026-11-26-1636/report-observations.json):14screens,5sections each published/current HTML,expanded detail/mobile. [All220screens](qa/2026-11-26-1636/screens.md). |
| N9 | [Open board](qa/2026-11-26-1636/task-board-final.txt), [new merges](qa/2026-11-26-1636/merged-history.txt), [deduplication](qa/2026-11-26-1636/README.md). |
| N10 | [Semantic checks](qa/2026-11-26-1636/semantic-observations.json), [structural summary and empty/damaged/truncated controls](qa/2026-11-26-1636/observation-summary.json). Incomplete/empty runs cannot inherit success. All four data hashes remain unchanged. |
| N11 | [Public fixture API controls](qa/2026-11-26-1636/known-owned-gaps.json), [Office alternative interaction](qa/2026-11-26-1636/alternative-interaction.json), [composition](qa/2026-11-26-1636/ime-observations.json):two screens,zero interim/one committed suggestion; synthetic DOM events,not physical keyboard. |
| N12 | [Measured typo regression follow-up](qa/2026-11-26-1636/identity-regression/version-refresh.json):five actual-demo screens,including independently chosen typo,exact identity and unavailable-edition controls. [Reproduction](qa/2026-11-26-1636/identity-finding.md). |
| N13 | [Late-main UI update](qa/2026-11-26-1636/late-main/version-refresh.json):five actual-demo screens with rendered understanding text; T1184 metadata fix passes and the three unowned production defects remain. [Exact integration/input hashes](qa/2026-11-26-1636/late-integration.json). |

| Requirement | Status | Current evidence / limit |
| --- | --- | --- |
"""
    table = "\n".join(f"{old[i][0]} | {rows[i][0]} | {rows[i][1]} |" for i in range(86))
    footer = """

Submission update: S-1209 timed out during runner publication after15minutes, with no acceptance-criterion rejection. Its three previously unowned findings are now formally assigned: **T-1235** qualified brand typo, **T-1236** router/module intent, **T-1237** unavailable Office-year alternatives. They remain observed defects,not resolved behavior. The retry reports `DEFECTS: none` because there are no remaining unowned findings. Runner merge d139c7f adds only cache-audit docs/tests; application/SPEC/knowledge/evaluation inputs are unchanged. See the [retry note](qa/2026-11-26-1636/submission-retry.md).
"""
    (ROOT / "docs/STATUS.md").write_text(header + table + footer)
    print(dict(counts))


if __name__ == "__main__":
    main()
