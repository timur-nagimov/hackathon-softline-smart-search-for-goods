"""Refresh the complete previous requirement inventory with this audit's observations."""

import json
import re
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(name):
    return json.loads((HERE / name).read_text())


def main():
    old = subprocess.check_output(["git", "show", "49c03e6:docs/STATUS.md"], cwd=ROOT, text=True)
    table = old.split("## Every normative requirement\n", 1)[1].split(
        "\n## Merged interactions", 1
    )[0]
    fixture, full = read("fixture-observations.json"), read("full-observations.json")
    bench = read("full-bench.json")
    metrics = read("full-metrics.json")
    build = read("build-full.log")
    v1 = metrics["quality"]["datasets"]["v1"]["splits"]["test"]
    challenge = metrics["quality"]["datasets"]["challenge"]["splits"]["test"]
    # Keep all 114 previously enumerated obligations; update individual claims below.
    updates = {}

    def update(prefix, status, evidence):
        matches = [line for line in table.splitlines() if line.startswith("| " + prefix + " |")]
        assert len(matches) == 1, prefix
        updates[prefix] = f"| {prefix} | {status} | {evidence} |"

    quality = v1["systems"]["engine"]["aggregate"]
    challenge_quality = challenge["systems"]["engine"]["aggregate"]
    suggest_ms = bench["suggest"]["p95_ms"]
    search_ms = bench["search"]["p95_ms"]
    wider_search_ms = metrics["latency"]["engine_search"]["p95_ms"]
    http_search_ms = metrics["latency"]["route_search"]["p95_ms"]
    wider_suggest_ms = metrics["latency"]["engine_suggest"]["p95_ms"]
    build_ok = build["elapsed_seconds"] < 600 and build["peak_rss_bytes"] < 2_000_000_000
    build_evidence = (
        f"E4: {build['products']:,} products/{build['variants']:,} SKUs, "
        f"{build['elapsed_seconds']:.3f}s, peak RSS {build['peak_rss_bytes'] / 1e9:.3f}GB."
    )
    update("F1 index", "working" if build_ok else "broken", build_evidence)
    update(
        "F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes",
        "working" if build_ok else "broken",
        build_evidence,
    )
    update(
        "AC-14",
        "working" if quality["hit_at_1"] >= 0.95 and quality["recall_at_4"] >= 0.95 else "broken",
        f"E5: full v1/test Hit@1={quality['hit_at_1']:.6f}, Recall@4={quality['recall_at_4']:.6f}.",
    )
    update(
        "AC-15",
        "working" if challenge_quality["intent_accuracy"] >= 0.9 else "broken",
        f"E5: challenge intent={challenge_quality['intent_accuracy']:.6f}; target 0.90. "
        "Existing improvement task T-1626.",
    )
    update(
        "AC-9",
        "missing",
        f"E5: full v1/test Hit@1={quality['hit_at_1']:.6f}, "
        f"Recall@4={quality['recall_at_4']:.6f}, intent={quality['intent_accuracy']:.6f}, "
        f"empty={quality['empty_rate']:.6f}, four-card={quality['four_card_rate']:.6f}. "
        "Naive beaten; current default has no website cache, so superiority is unavailable. "
        "Historical restored comparison is also gated by unmapped rows. T-1155/T-1157/T-1595.",
    )
    update(
        "AC-17",
        "broken" if max(search_ms, wider_search_ms, http_search_ms) >= 1000 else "missing",
        f"E6: warmed rules search p95={search_ms:.3f}ms on shared loaded host. "
        f"Broader evaluator={wider_search_ms:.3f}ms, HTTP={http_search_ms:.3f}ms. "
        "Served agent path remains unavailable (/agent404): T-1458/T-1459. "
        "GC performance is T-1603.",
    )
    update(
        "F5 in-process full-index p95 <50ms",
        "working" if max(suggest_ms, wider_suggest_ms) < 50 else "broken",
        f"E5/E6: named warm workload p95={suggest_ms:.3f}ms; broader evaluator "
        f"p95={wider_suggest_ms:.3f}ms. Imports/loading/first call excluded; shared loaded "
        "runner. Full-index follow-up T-1564.",
    )
    update(
        "AC-8",
        "broken",
        f"E2/E3/E6: six mandatory prefixes return products/categories; warm workload "
        f"p95={suggest_ms:.3f}ms, broader evaluator p95={wider_suggest_ms:.3f}ms. "
        "Category scope/selection remain T-1600/T-1620; latency T-1564.",
    )

    update(
        "§1.3 optional explicitly synthetic category/segment/procurement context",
        "working",
        "E2/E3: context=smallwindowsbusiness/linuxprocurement/manageddevices reorders the "
        "same query and is labelled synthetic. Explicit query constraints override preferences; "
        "empty/unknown IDs return 404. Page selector remains T-1598; profile unification T-1586.",
    )
    update(
        "§1.3 cached snapshot provenance remains verifiable before replay",
        "working",
        "E9: merged adapter validates committed source snippets and their hashes offline. "
        "Complete archive restoration/replay was verified in historical T-1587, not rerun here.",
    )
    update(
        "F2 novel compound queries, typos, transliteration and negation robustness",
        "broken",
        "E2/E3: disjunction, negation and spellings still fail (T-1579/T-1436/T-1558). "
        "Own inputs include 'резервное копирование без облака' (T-1581), "
        "'сервер с двумя процессорами' (hardware intent padded with software, T-1559), "
        "and a seven-user company office request with an academic-only licence first "
        "(new uncovered DEFECT; E14).",
    )
    update(
        "F9.7 synthetic B2B profiles, profile switcher, different results per profile",
        "missing",
        "E2/E3/E8: API procurement profiles work, agent gov/smb/enterprise profiles are separate "
        "libraries. No page selector; T-1586/T-1598/T-1458 remain open.",
    )
    update(
        "F9.8 business agents on the analytics page",
        "working",
        "E7: generated analytics and standalone report show all four business roles from "
        "explicitly mock events; no customer demand claim. T-1509 input diagnostics and "
        "T-1584 money formatting merged. Route helper is merged but /agent/business is "
        "still 404 in the actual demo (T-1458/T-1613); alias proposals T-1585, precision T-1615.",
    )
    update(
        "F9.5 upsell agent: task bundles with «почему вместе» and promo badges",
        "missing",
        "E8/E10: sourced bundle library and optional-role negation exist (T-1588 merged); "
        "no task-bundle UI/API is served (T-1458).",
    )
    update(
        "F9.3 tool loop of at most 3 rounds over search_catalog/get_product/select_sku/"
        "find_analogs/cross_sell; strategy by intent",
        "missing",
        "E2/E3/E8: /agent is 404; T-1457 loop and T-1458 page integration remain open. "
        "T-1576 filtered-tool changes merged; standalone tools do not establish a served loop.",
    )
    update(
        "§0 four distinct families; correct edition/platform and compatible upsell",
        "broken",
        "E2/E3: served hardware duplicates and ignored Windows version persist "
        "(T-1244/T-1578). Historical verifier unknown-platform finding is now T-1625; "
        "selected-SKU proof remains T-1397/T-1253.",
    )
    update(
        "Auxiliary product licence evidence HTML remains readable on a narrow screen",
        "working",
        "Historical T-1522 inspector evidence: qa/2026-11-27-1025/inspector-observations.json. "
        "No inspector code changed since that observation; this is not a fresh screenshot claim.",
    )
    update(
        "F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket "
        "proxy and model caveats",
        "working",
        "E7: scenario assumptions, feed-derived basket proxy and model caveats render. "
        "Money formatting T-1584 merged; broader numeric consistency remains T-1615.",
    )
    update(
        "F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures",
        "broken",
        "E5/E7: current default eval reports naive/ours and failures, but discovers no "
        "website cache. Historical restored-cache comparison exists in T-1587. "
        "Committed adapter is not wired into CLI/API defaults (T-1595/T-1155/T-1156).",
    )
    update(
        "F8 naive substring baseline; ≥100 cached frozen-test website responses mapped "
        "conservatively by name",
        "broken",
        "E5/E9: current default evaluation sees zero website observations; the committed "
        "155-response adapter works separately. Historical restored-cache evaluation "
        "has 24 unmapped rows. No complete-mapping superiority claim (T-1155/T-1595).",
    )
    update(
        "F8 evaluation",
        "working",
        "E5: frozen corpus, quality, latency and naive baseline measured through the actual "
        "CLI. Missing website cache is reported unavailable; comparisons remain incomplete.",
    )
    update(
        "F6 analytics",
        "missing",
        "E5/E7: fresh generated analytics has all five sections; its current website "
        "comparison has no observations under the default cache path. The checked-in "
        "report is older; final refresh remains T-1155/T-1156.",
    )
    update(
        "AC-11",
        "working",
        "E1/E2/E3/E15: scripts/demo.sh serves the page, search, suggestions and the "
        "same-query toggle. Default site cache is absent (T-1595). Historical restored-cache "
        "toggle evidence remains explicitly historical in E9.",
    )
    update(
        "AC-3",
        "working",
        "E2/E3: all fourteen mandatory forms put the expected product in top4 and name "
        "the alias/layout/transliteration mechanism. The novel spelling 'kasperski' still "
        "fails (T-1558); that does not change the fourteen mandatory-case result.",
    )
    update(
        "F2 thresholded fuzzy dictionary candidates over names/vendors/aliases",
        "broken",
        "E3: the novel one-letter brand spelling 'kasperski' finds no relevant product "
        "(T-1558). Fuzzy mechanisms operate on the mandatory cases but miss this case.",
    )
    update(
        "F2 product, vendor, hardware/software category and task intents from source type/tree",
        "broken",
        "E3: 'антивирус, не касперский' excludes nothing (T-1436/T-1558); "
        "'сервер с двумя процессорами' has hardware intent but software padding (T-1559). "
        "'схд' and 'laptop' are not category intents. Broader B2B vocabulary is T-1581.",
    )
    update(
        "F7 same-query cached site/our-search toggle",
        "broken",
        "E2/E3: default launch reports unavailable_missing. E9 validates the committed "
        "adapter separately; the restored-cache toggle belongs to historical T-1587, "
        "not this launch. Current API wiring remains T-1595.",
    )
    update(
        "F7 demo",
        "broken",
        "E1/E2/E3: page/API, cards, reasons, stock labels and toggle operate. Selected "
        "category still loses scope (T-1620), site default remains unavailable (T-1595). "
        "E16 rechecks the later merged wrapping/paste fixes; earlier overflow screenshots "
        "remain labelled historical to their checked revisions.",
    )
    update(
        "F4 recommendations",
        "broken",
        "E3/E15: sourced complements and alternatives operate. T-1582 is merged and "
        "post-merge Office paraphrases no longer offer Project/Visio; caveats render. "
        "Recommendation exclusions and selected-source certificate binding remain T-1233/T-1253. "
        "Academic eligibility is the new E14 defect.",
    )
    update(
        "F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 "
        "categories with reason/source/date",
        "working",
        "E3/E15: Astra has sourced cross-category complements; post-merge Office "
        "paraphrases offer functional suites with suitability caveats (T-1582 merged). "
        "Buyer eligibility and source-SKU proof are separate broken obligations.",
    )
    update(
        "F5 suggestions",
        "broken",
        "E2/E3/E6: groups, prefix/layout/typo and keyboard/mobile flows operate. "
        "Category selection loses its scope (T-1620); category coherence/latency "
        "remain T-1600/T-1564. T-1565 prefix precedence merged.",
    )
    update(
        "F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, "
        "reasons and upsell",
        "working",
        "E2/E3/E16: all components render. T-1621 now wraps accepted long tokens on "
        "desktop/mobile; T-1575 preserves surrounding text on paste. Remaining result-family "
        "and scope failures are recorded separately in F3/F5.",
    )
    update(
        "AC-19",
        "missing",
        "E2/E3: /agent is 404; no trace/economics, task mode or bundles served. "
        "Synthetic profiles work through /search only; no selector. Without a key "
        "the rules path works. T-1457 loop library is merged; T-1458/T-1586/T-1598 "
        "cover served integration.",
    )
    update(
        "F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback",
        "missing",
        "E8/E10: parse/provider/fallback and the newly merged loop work as libraries. "
        "The actual demo still exposes no agent route (T-1458).",
    )
    update(
        "F9.3 tool loop of at most 3 rounds over search_catalog/get_product/select_sku/"
        "find_analogs/cross_sell; strategy by intent",
        "missing",
        "E16: T-1457 loop library is merged and its focused tests pass; the demo still "
        "does not register /agent. Served integration remains T-1458.",
    )
    update(
        "§5 27.11 schema/tool API/replay provider/B2B set/SPEC; 28.11 parse, tool loop, "
        "verifier, trace UI; 29.11 bundles, profiles, «Опишите задачу»; 30.11 business agents, "
        "economics, full eval, site snapshots; 01.12 freeze and pitch with agent trace",
        "missing",
        "E8/E10/E16: parser, loop, verifier, bundles, profiles and business agents exist "
        "as libraries; trace/task/profile UI remains T-1458, agent eval T-1459 and replay "
        "pitch T-1468. Complete delivery is not claimed.",
    )

    for prefix, replacement in updates.items():
        table = re.sub(
            r"^\| " + re.escape(prefix) + r" \|.*$",
            lambda _, value=replacement: value,
            table,
            flags=re.M,
        )
    # Wording that referred to the old audit's discovery, now covered by open tasks.
    table = table.replace("(new DEFECTs)", "(T-1620/T-1621)")
    table = table.replace("(new DEFECT)", "(T-1620)")
    table = table.replace("T-1577/T-1595", "T-1595")
    table = table.replace("no switcher or API (T-1217/T-1458)", "API present; no switcher (T-1598)")
    counts = Counter(re.findall(r"\| (working|broken|missing) \|", table))
    assert sum(counts.values()) == 114
    head = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    preamble = f"""# Requirement evidence ledger

Demo check **T-1622**, 2026-11-27. Started from clean main **49c03e6** and merged
origin/main before validation. Final checked main revision: **{head[:12]}**.
Normative scope: [SPEC §§0–7](../SPEC.md); appended source research is reference material.
The complete fixture/full walks and metrics were taken before the final main merge;
E15 rechecks the merged Office/suggestion changes through the actual demo. E10
preserves the unfiltered check on main 5788f9c. No earlier measurement is relabelled
as a run of the later code revision.
S-1568 was refused only for the hub's 600-second timeout near 96%, with no assertion
failure. For the one permitted retry, main 7f5f435 is merged; E16 contains focused
tests and real-demo checks of its loop/paste/wrapping additions. The earlier green
full check is preserved; standing rules #5996/#5975 prohibit repeating it here.

**working** means observed within the stated scope; **broken** means observed behavior
contradicts the requirement; **missing** means unavailable through the product (including
unserved libraries and explicitly optional omissions). Inventory: **114 rows;
{counts["working"]} working, {counts["broken"]} broken, {counts["missing"]} missing**.
No production fix, added test, skipped test, weakened assertion or shared wiring.
Historical evidence is labelled; it is not a claim of fresh measurement.

## Evidence

All current artifacts below are under [this audit](qa/2026-11-27-1326/README.md).

| ID | Observation and reproducible artifact |
| --- | --- |
| E1 | [Install](qa/2026-11-27-1326/install.log), [fixture \
build](qa/2026-11-27-1326/build-fixture.log), [fixture smoke](qa/2026-11-27-1326/smoke.log), \
[full smoke](qa/2026-11-27-1326/smoke-full.log). |
| E2 | [Real fixture walk](qa/2026-11-27-1326/fixture-observations.json): \
{len(fixture["screenshots"])} screens, {len(fixture["flows"])} flows; ten official queries, \
AC-2/3/5/18 cases, task/own/empty/wrong inputs, licence change, suggestions, keyboard, mobile, \
site toggle, network failure/recovery, synthetic context and HTTP edges. No page exceptions. \
Child reaped and port refused. |
| E3 | [Real full walk](qa/2026-11-27-1326/full-observations.json): {len(full["screenshots"])} \
screens, {len(full["flows"])} flows, same real demo entry point. External images blocked; no \
browser page exceptions. Synthetic context responses and HTTP edges are retained. Child reaped \
and port refused. |
| E4 | [Fetch](qa/2026-11-27-1326/fetch.log), [independent SHA \
verification](qa/2026-11-27-1326/feed-verification.json), [full \
build](qa/2026-11-27-1326/build-full.log): ordinary local feed SHA 27eaec9e…cb148 matches \
docs/data-handoff.md; {build["products"]} products/{build["variants"]} SKUs, \
{build["elapsed_seconds"]:.3f}s, peak RSS {build["peak_rss_bytes"] / 1e9:.3f}GB. \
Raw/index/browser files ignored. |
| E5 | [Current full evaluation](qa/2026-11-27-1326/full-metrics.md), \
[JSON](qa/2026-11-27-1326/full-metrics.json), [CLI](qa/2026-11-27-1326/eval-full.log). Frozen \
inputs unchanged; default website cache absent. Historical T-1587 restored-cache report remains \
[separate evidence](qa/2026-11-27-1215/full-metrics.md), not the current default launch. |
| E6 | [Current warmed benchmark](qa/2026-11-27-1326/full-bench.json), actual complete \
in-process calls with imports/loading/first call/warmup excluded. Shared loaded runner; no \
isolated-capacity claim. |
| E7 | [Real report CLIs](qa/2026-11-27-1326/reports.sh), [five-section \
analytics](qa/2026-11-27-1326/analytics-full.html), [explicitly mock-event \
analytics](qa/2026-11-27-1326/analytics-full-events.html), missing/bad input diagnostics, \
[business report](qa/2026-11-27-1326/business/business_agents.html), [report screen \
records](qa/2026-11-27-1326/report-observations.json). |
| E8 | [Fresh fixture library probes](qa/2026-11-27-1326/fixture-agent-modules.json): \
none/replay/fake, schema/error/timeout fallback, tools, clarify, bundles, separate synthetic \
profiles and telemetry. Historical full-library edge/verifier evidence remains explicitly \
historical in [T-1522](qa/2026-11-27-1025/agent-verify.json). Served /agent still 404. |
| E9 | [Merged committed-capture adapter probe](qa/2026-11-27-1326/baseline-adapter.json) \
versus the actual site toggle in E2/E3. The adapter works offline but is not registered in the \
current API. Historical T-1587 archive restoration/replay remains \
[here](qa/2026-11-27-1215/site-restore.log); no restoration or acquisition is claimed for this \
audit. |
| E10 | [Initial canonical unfiltered check](qa/2026-11-27-1326/check.log): Ruff and \
8394 passed in 751.38s. [Final main-merged check](qa/2026-11-27-1326/check-final.log): \
Ruff clean, 8478 passed, 3 upstream deprecation warnings in 617.30s, exit 0. |
| E11 | [Merged history since prior audit](qa/2026-11-27-1326/merged-history.txt), \
[final main additions](qa/2026-11-27-1326/merged-after-audit.txt), [open tasks \
including working](qa/2026-11-27-1326/task-board.txt), \
[final board](qa/2026-11-27-1326/task-board-final.txt). |
| E12 | Read SPEC, AGENTS, architecture and contracts; inspected actual API registration, \
app.js, profile integration, business router, adapter and pitch. Library existence does not \
establish a served user flow. |
| E13 | E2/E3 contain category-selection request/response, accepted long-token desktop/mobile \
captures and cleanup evidence. Existing owners T-1620/T-1621 cover those defects. Historical \
auxiliary inspector evidence is separately labelled below. |
| E14 | [New buyer-eligibility finding](qa/2026-11-27-1326/audience-finding.md), \
[real HTTP selected-SKU projections](qa/2026-11-27-1326/audience-probes.json), \
and fixture/full own-04 screenshots: a company office task ranks an academic-only \
Р7 licence first; an eligible legal-entity family exists. No open task covers this. |
| E15 | [Post-merge real demo walk](qa/2026-11-27-1326/post-merge-observations.json) \
and post-merge-*.jpg recheck Office alternatives, suitability caveats, exact suggestion \
price labels and explicit commercial-buyer inputs after merging main 5788f9c. |
| E16 | [Timeout-retry focused checks](qa/2026-11-27-1326/check-retry-focused.log), \
[actual retry demo walk](qa/2026-11-27-1326/retry-observations.json) and retry-*.jpg \
cover current main 7f5f435. The library loop is now merged; /agent remains unserved. \
Long tokens wrap and long paste preserves the existing prefix/suffix. 234 focused \
tests pass; 36 screens have no overflow or page exceptions. The \
[retry task board](qa/2026-11-27-1326/task-board-retry.txt) has no eligibility owner. |

## Every normative requirement
"""
    appendix = """
## Merged interactions and defect deduplication

- T-1217 integrates the older procurement-context engine with `/search?context=…`.
  It works with synthetic notices and explicit-query override, but remains separate
  from agent gov/smb/enterprise profiles; no page selector (T-1586/T-1598).
- T-1577 supplies an offline adapter over the committed genuine site snippets.
  Actual default site mode still reads data/baseline; T-1595 owns API wiring.
- T-1510 supplies a composable business router; the demo does not register it.
  Reports work as generated files; route/event integration remains T-1458/T-1613.
- T-1563 improves loading and T-1576 changes filtered catalogue tools. The page
  still serves the rules engine; GC performance is separately owned by T-1603.
- T-1565 adjusts suggestion precedence; clicking a category still loses its scope
  (T-1620). The later T-1621/T-1575 merge fixes wrapping and paste; E16 rechecks it.
- T-1589 shows one stock status for the selected SKU; T-1584 improves money text.
  Broader precision and exact selected-price display remain T-1615/T-1614.
- T-1588 excludes optional bundle roles the buyer already owns or does not want.
  This remains library behavior until T-1457/T-1458 expose the agent flow.
- Final merge 5788f9c includes T-1582 Office-suite alternative filtering, T-1419
  exact ordinary suggestion prices, T-1420 decimal savings, and T-1602 bounded
  warmed catalogue tests. E15 rechecks changed served flows; E10 validates all tests.
- Retry merge 7f5f435 adds T-1457's loop library and T-1621/T-1575 wrapping/paste
  changes. E16 rechecks those changes after the timeout-only hub refusal, without
  another full local run. A second timeout must block on T-1530 per standing rule.

Open-task coverage: parser/negation T-1436; version T-1578; disjunction T-1579;
category vocabulary T-1581; spelling T-1558; replacements T-1549; hardware model
families T-1244/T-1617/T-1618 and vendor hardware T-1559; base SKU T-1515;
licence evidence T-1350/T-1357/T-1397/T-1408/T-1415/T-1417/T-1434/T-1435;
recommendation exclusions T-1233 and source binding T-1253; raw labels T-1583;
event logging T-1221; baseline T-1595/T-1398;
catalogue label T-1291; content proposals T-1585; suggestions T-1564/T-1600;
category selection T-1620; unknown-platform
verifier T-1625; challenge intent T-1626; final reports/pitch T-1155/T-1156/T-1157;
agent UI/evaluation/replay T-1458/T-1459/T-1468.

These remain recorded as broken/missing where appropriate, but are excluded from
new DEFECT lines because they already have open owners.

DEFECT: Business office requests rank an academic-only licence as suitable. Start
the documented demo, search «офис для коммерческой организации на 7 пользователей»;
first result is group:222293, selected SKU267744, relevant:true, source parameter
«Тип организации: Академическая». A legal-entity family exists below it.
Also reproduces for «офис на 10 человек на линуксе»; see E14. Buyer eligibility
is neither retained nor checked. No open task covers this condition.
"""
    (ROOT / "docs/STATUS.md").write_text(preamble + table + appendix)
    print(counts)
    print("v1 keys", v1.keys(), "challenge keys", challenge.keys(), "bench", bench.keys())


if __name__ == "__main__":
    main()
