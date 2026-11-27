"""Write this audit's requirement ledger without changing the frozen requirement inventory."""

import json
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
old = subprocess.check_output(["git", "show", "56b558fe:docs/STATUS.md"], cwd=ROOT, text=True)
inventory = []
for line in old.splitlines():
    if any(f" | {status} | " in line for status in ("working", "broken", "missing")):
        cells = line.split(" | ")
        inventory.append((cells[0][2:], cells[1]))
assert len(inventory) == 114

build = json.loads((HERE / "build-full.log").read_text())
build_note = (
    f"B: fresh full feed/index: {build['products']:,} products, "
    f"{build['variants']:,} SKUs; {build['elapsed_seconds']:.3f}s, "
    f"peak RSS {build['peak_rss_bytes'] / 1e9:.3f}GB."
)
evidence = {
    "F1": build_note,
    "F2": "W/A/P: actual rules/agent query understanding and existing parser replay tests; "
    "remaining spelling/version/composition limitations are covered by "
    "T-1558/T-1578/T-1579/T-1684/T-1677.",
    "F3": "W/A: actual result sections, explanations, chosen SKU, price/stock and variant "
    "change. Family diversity T-1617, version T-1578, buyer eligibility "
    "T-1681/T-1688 and default base licence T-1682 remain open.",
    "F4": "W/A/C: real sourced recommendation/bundle cards and badge/knowledge checks. "
    "Selected-SKU proof and source binding still have open owners "
    "T-1253/T-1397/T-1435/T-1697; no live-market superiority claim.",
    "F5": "W/L: real grouped suggestions, keyboard, category click, first-letter, mobile "
    "and wrong-input flows; category selection T-1620, category coherence T-1600 "
    "and internal-name suggestions T-1683 remain open.",
    "F6": "R/L: fresh five-section analytics plus four business roles, from the full feed "
    "and explicitly mock-labelled events; models are labelled assumptions. "
    "Published report refresh T-1156, language/None T-1685, actual-event logging T-1221.",
    "F7": "W: actual scripts/demo.sh, no frontend build; cards, explanations, badges, "
    "suggestions, SKU changes, mobile and error/recovery screens. Category scope "
    "T-1620 and raw visible labels T-1583/T-1233 remain open.",
    "F8": "L/C: frozen eval CLI emits Markdown/JSON, separate quality and measured latency, "
    "phenomenon tables, honest unavailable website observations and naive baseline. "
    "Published README remains pinned to its own older generated report (T-1155/T-1157).",
    "§0": "W/A/R/L: live rules and agent flows plus fresh measured reports; correct SKU, "
    "family diversity and final pitch evidence still have open owners.",
    "§1": "B/W/C: scripted genuine feed, source/date and independent SHA verification; "
    "dated knowledge/capture provenance; no new external site acquisition in this audit.",
    "§4": "I/B/C: locked Python/uv install, deterministic <=5MB fixture, documented commands "
    "and existing checks; no DB service or frontend build.",
    "§5": "A/L/P: served schema/tools/parse/verify/trace/task/profile/bundle/business/economics "
    "features and agent evaluation now exist. Final replay/pitch and suitability "
    "requirements are still incomplete (T-1647/T-1699/T-1697).",
    "§6": "SPEC §6 retains all seven questions and links the supplied answer/status table; "
    "no unreceived logs, orders, keys or numeric judging weights are assumed.",
    "§7": "W/A/R/L/C: sourced explanations, labelled assumptions and frozen evaluation; "
    "raw data/labels/published reports unchanged. Known final-report and suitability "
    "gaps remain explicitly recorded.",
}

overrides = {
    "AC-1": (
        "working",
        "W: all ten organiser targets by product_key; Cyberprotect top4 "
        "and MTS vendor scope checked. SKU eligibility is separately broken.",
    ),
    "AC-2": (
        "working",
        "W: server/server-plural/buy-server return complete hardware; "
        "server software variants return software. Family diversity tracked separately.",
    ),
    "AC-3": (
        "working",
        "W: all fourteen mandatory forms and their alias/layout/translit "
        "explanations; additional misspellings remain T-1558.",
    ),
    "AC-4": (
        "broken",
        "W/A: rules keep >=4 keys and honest nonsense padding; multiple "
        "INFERIT configurations still represent one model (T-1617). Agent nonsense "
        "can return zero cards (T-1686/T-1696), while full-feed recipe becomes a "
        "culinary-software task with questions (new DEFECT).",
    ),
    "AC-5": (
        "broken",
        "W: CSP 5.0, term and devices shown, but Windows 10 Pro still "
        "loses version priority (T-1578); hard guards T-1697.",
    ),
    "AC-6": (
        "working",
        "W: Astra complements span >=3 products and >=2 categories with "
        "source/date; Office alternatives include MyOffice and R7 with caveats.",
    ),
    "AC-7": (
        "working",
        "W/A/C: dated feed discount evidence only, selected-variant badge "
        "refresh; incomplete/stale competitor observations produce no badge.",
    ),
    "AC-8": ("broken", evidence["F5"]),
    "AC-9": (
        "missing",
        "L: fresh full test metrics are in full-metrics.md/json; website "
        "superiority remains unproven by the default evaluator (T-1155/T-1398).",
    ),
    "AC-10": (
        "working",
        "R: actual analytics CLI generates all five F6 sections; each "
        "section and narrow-screen view captured.",
    ),
    "AC-11": (
        "working",
        "I/W/A: demo serves /, /search, /suggest, /agent; same-query "
        "site toggle now serves genuine committed captures on the default launch.",
    ),
    "AC-12": (
        "missing",
        "docs/pitch.md still says server-before screenshot and site "
        "captures are absent; final published pitch refresh is T-1157.",
    ),
    "AC-13": (
        "working",
        "I/B/W/P: README <=3-command launch, scripted verified feed, "
        "dated sources and offline no-key operation. Final check status is separate.",
    ),
    "AC-14": (
        "working",
        "L: fresh full test Hit@1 and Recall@4; see full-metrics.md. "
        "The published older report is not relabelled as this measurement.",
    ),
    "AC-15": (
        "broken",
        "L: challenge intent result in full-metrics.md; target 0.90, "
        "remaining category/composition improvement is T-1626.",
    ),
    "AC-16": (
        "broken",
        "L/A: 60 frozen B2B rows, dev/test; actual offline agent versus "
        "rules measurement is agent-metrics.md/json. Zero unsuitable and consistent "
        "agent superiority are not established (T-1696/T-1697).",
    ),
    "AC-17": (
        "broken",
        "L/A: warm full benchmark plus actual agent trace latencies; "
        "shared loaded runner, no isolated-capacity claim. Targets not all met "
        "(T-1698/T-1631).",
    ),
    "AC-18": (
        "broken",
        "W/A: Office 2019, satra, MaxPatrol EPP, AnyDesk base licence "
        "and Latin vendor exclusion exercised. INFERIT model repeats remain "
        "T-1617; no claim of four proven distinct hardware families.",
    ),
    "AC-19": (
        "broken",
        "A/R/P: actual served trace/economics/profiles, <=2 questions, "
        "answer/skip and bundles work offline. Suitability gaps T-1675/T-1697 and "
        "default business-log integration T-1613/T-1660 remain.",
    ),
}

metrics = json.loads((HERE / "full-metrics.json").read_text())
datasets = metrics["quality"]["datasets"]
test = datasets["v1"]["splits"]["test"]["systems"]["engine"]["aggregate"]
challenge = datasets["challenge"]["splits"]["test"]["systems"]["engine"]["aggregate"]
quality_note = (
    f"L: fresh full v1/test Hit@1={test['hit_at_1']:.6f}, "
    f"Recall@4={test['recall_at_4']:.6f}, intent={test['intent_accuracy']:.6f}, "
    f"empty={test['empty_rate']:.6f}, >=4={test['four_card_rate']:.6f}."
)
overrides["AC-9"] = (
    "missing",
    quality_note + " Website superiority remains unproven in the default evaluator "
    "(T-1155/T-1398), despite the API site toggle now being wired.",
)
overrides["AC-14"] = (
    "working" if min(test["hit_at_1"], test["recall_at_4"]) >= 0.95 else "broken",
    quality_note,
)
overrides["AC-15"] = (
    "working" if challenge["intent_accuracy"] >= 0.9 else "broken",
    f"L: fresh challenge/test intent={challenge['intent_accuracy']:.6f}; target 0.90. "
    "Frozen challenge data unchanged; remaining improvements are T-1626.",
)
bench = json.loads((HERE / "full-bench.json").read_text())
suggest_p95 = bench["suggest"]["p95_ms"]
agent_metrics = json.loads((HERE / "agent-metrics.json").read_text())
targets = agent_metrics["target_status"]
agent_test = agent_metrics["datasets"]["main"]["splits"]["test"]["systems"]["agent"]["quality"]
agent_challenge = agent_metrics["datasets"]["challenge"]["splits"]["test"]["systems"]
agent_challenge_intent = agent_challenge["agent"]["quality"]["intent_accuracy"]
overrides["AC-14"] = (
    "working"
    if all(
        targets[name]["status"] == "pass"
        for name in (
            "main_test_agent_hit_at_1",
            "main_test_agent_recall_at_4",
            "main_test_rules_hit_at_1",
            "main_test_rules_recall_at_4",
        )
    )
    else "broken",
    quality_note + f" Agent/offline Hit@1={agent_test['hit_at_1']:.6f}, "
    f"Recall@4={agent_test['recall_at_4']:.6f}; both paths are now served. T-1696 owns the gap.",
)
overrides["AC-15"] = (
    "working" if min(challenge["intent_accuracy"], agent_challenge_intent) >= 0.9 else "broken",
    f"L: challenge intent rules={challenge['intent_accuracy']:.6f}, "
    f"agent/offline={agent_challenge_intent:.6f}; target 0.90. T-1626/T-1691.",
)
unsuitable = targets["b2b_test_agent_unsuitable_zero"]["value"]
overrides["AC-16"] = (
    "broken",
    f"L: 60 frozen B2B queries; test agent unsuitable cards={unsuitable}, target 0. "
    "Agent-versus-rules comparison and label-coverage bounds are in agent-metrics.md/json; "
    "no superiority claim where indeterminate (T-1696/T-1697).",
)
fast = targets["agent_fast_path_max_ms"]["value"]
agent_p95 = targets["agent_agent_path_p95_ms"]["value"]
overrides["AC-17"] = (
    "working"
    if fast is not None and agent_p95 is not None and fast < 1000 and agent_p95 < 4000
    else "broken",
    f"L: agent fast-path max={fast}ms (<1000), agent-path p95={agent_p95}ms (<4000). "
    "Warm measured values on a loaded shared runner; T-1698/T-1631.",
)

rows = []
for requirement, previous_status in inventory:
    group = next((key for key in evidence if requirement.startswith(key)), None)
    status = previous_status
    detail = evidence.get(group, "W/C: existing behaviour and current source reviewed.")
    if requirement in overrides:
        status, detail = overrides[requirement]
    elif requirement.startswith("F1 optional hardware"):
        status = "broken"
        detail = (
            "W/A: model grouping exists, but repeated INFERIT RS108 configurations "
            "still occupy separate top4 slots; T-1617/T-1618 own complete grouping/display."
        )
    elif requirement.startswith("F2 optional JSON"):
        status = "working"
        detail = (
            "A/P: real served no-key fallback; existing JSON-schema/cache/error/timeout "
            "and committed parser replays exercised offline."
        )
    elif requirement.startswith("F7 same-query"):
        status = "working"
        detail = (
            "W: site toggle now returns the committed genuine server/astra captures "
            "through the actual default demo (T-1595 merged); no live-site claim."
        )
    elif requirement.startswith("F9.1 parse"):
        status = "working"
        detail = (
            "A/P: strict task record in served trace, existing schema/cache/error/timeout "
            "tests and 38 committed parse replay tests. Final 15-query pitch replay "
            "is still absent (T-1647/T-1699)."
        )
    elif requirement.startswith("F9.2"):
        status = "broken"
        detail = (
            "A/P: fast path and error/no-key/replay-miss fallback work. L: the served "
            "agent's main-test quality still loses to core rules, covered by T-1696."
        )
    elif requirement.startswith("F9.3"):
        status = "broken"
        detail = (
            "A: actual bounded tool trace now served. Absent-product deployment scope "
            "is wrong (known T-1702); composite requests T-1676/T-1684."
        )
    elif requirement.startswith("F9.4"):
        status = "broken"
        detail = (
            "A/L: unsuitable and unknown selected SKUs persist, no zero-unsuitable "
            "claim; buyer eligibility T-1688, all hard guards T-1697."
        )
    elif requirement.startswith("F9.5"):
        status = "broken"
        detail = (
            "A: served sourced kits, reasons and feed promo badges; protection task "
            "currently produces OS/signature/remote kit, covered by T-1675."
        )
    elif requirement.startswith("F9.6"):
        status = "working"
        detail = (
            "A: task mode asks <=2 questions; option answers, skip and invalid answers "
            "exercised through UI/API. Wrong office-protection interpretation T-1641."
        )
    elif requirement.startswith("F9.7"):
        status = "working"
        detail = (
            "A: synthetic gov/smb/enterprise selector changes the same antivirus query; "
            "marked synthetic. Separate procurement context remains T-1586/T-1598."
        )
    elif requirement.startswith("F9.8"):
        status = "broken"
        detail = (
            "A/R: actual configured mock-event business page and generated four-role "
            "report work. Default no-log launch is 503 with English guidance "
            "(T-1660/T-1613); raw None/English report text T-1685."
        )
    elif requirement.startswith("F9.9"):
        status = "working"
        detail = (
            "A: real served understood record, tools/timing/rejections/reasons, token/cost/"
            "fast-path/cache/p95 panels; screenshots include expanded trace."
        )
    elif requirement.startswith("F9.10"):
        status = "working"
        detail = (
            "P/A: none/replay/fake provider and failure modes exercised without live key; "
            "38 committed recording tests pass. Final pitch replay absent, T-1647."
        )
    elif requirement.startswith("F9 scheme") or requirement.startswith("F9.11"):
        status = "working"
        detail = (
            "Current SPEC and docs/agent-architecture.md reviewed; existing checks cover "
            "module contracts. This assigned audit adds no production feature or test."
        )
    elif requirement.startswith("Auxiliary"):
        detail = (
            "Historical auxiliary inspector remains outside SPEC user flows; prior "
            "T-1522 narrow-screen evidence is retained, not a new screenshot claim."
        )
    elif requirement.startswith("§4 optional LLM"):
        detail = (
            "Optional catalogue enrichment is absent; parser recordings are not "
            "catalogue enrichment."
        )
    elif requirement.startswith("§4 optional downloaded"):
        detail = "Optional embeddings remain absent; no model download is required by checks."
    elif requirement.startswith("§5 freeze"):
        status = "working"
        detail = (
            "SPEC keeps freeze 2026-12-01 18:00 UTC and pitch 2026-12-02; no freeze "
            "or final-delivery claim is made on 2026-11-27."
        )
    elif requirement.startswith("F6 real demo"):
        status = "missing"
        detail = (
            "A/R: in-memory agent economics works, but persistent demo-event input for "
            "business agents is not wired by default (T-1221/T-1613). Audit logs are mock."
        )
    elif requirement.startswith("F5 in-process"):
        status = "working" if suggest_p95 < 50 else "broken"
        detail = (
            f"L: warm full-index suggestion p95={suggest_p95:.3f}ms; target <50ms. "
            "Cold loading/import/first call excluded. T-1564 owns category-inclusive timing."
        )
    elif requirement.startswith("§4 required offline canonical"):
        status = "broken"
        detail = (
            "C: Ruff passed; 9670 passed / 4 failed / 3 warnings, 626.60s. "
            "All four unchanged Notion deployment tests are owned by T-1702. "
            "Task now depends on T-1702; final green check must follow its merge."
        )
    rows.append((requirement, status, detail))

counts = Counter(status for _, status, _ in rows)
head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
header = f"""# Requirement evidence ledger

Demo check **T-1689**, 2026-11-27. Started from clean main **56b558fe**.
Final audit branch revision when this ledger was generated: `{head}`.
Normative scope: [SPEC §§0–7](../SPEC.md); appended research is reference material.
Every one of the prior 114 requirement rows is retained: {counts["working"]} working,
{counts["broken"]} broken, {counts["missing"]} missing. Working means observed within
the stated scope; broken means observed contradiction; missing means unavailable.
Optional omissions are identified explicitly. No production fix, added test or wiring.

All fresh artifacts and reproduction commands: [audit index](qa/2026-11-27-1801/README.md).
Screenshots use the real `bash scripts/demo.sh` entry point and full-page JPEGs.
No live key was used; external images were blocked. Every browser server is reaped
and its temporary port checked closed. Fixture results are labelled separately.

| Evidence | Scope |
| --- | --- |
| I | [Install](qa/2026-11-27-1801/install.log), [clean \
smoke](qa/2026-11-27-1801/smoke-clean.log). |
| B | [Feed hash](qa/2026-11-27-1801/feed-verification.json), [full \
build](qa/2026-11-27-1801/build-full.log): {build_note[3:]} |
| W | [Fixture walk](qa/2026-11-27-1801/fixture-observations.json), [full \
walk](qa/2026-11-27-1801/full-observations.json): organiser/intent/phenomena/constraints, new \
inputs, empty/wrong input, SKU change, site toggle, suggestions, keyboard/mobile and transport \
recovery. |
| A | [Fixture agent](qa/2026-11-27-1801/fixture-agent-observations.json), [full \
agent](qa/2026-11-27-1801/full-agent-observations.json), \
[replay](qa/2026-11-27-1801/replay-agent-observations.json), [configured mock \
events](qa/2026-11-27-1801/events-agent-observations.json). |
| L | [Full evaluation](qa/2026-11-27-1801/full-metrics.md), [warm \
benchmark](qa/2026-11-27-1801/full-bench.json), [agent/rules \
evaluation](qa/2026-11-27-1801/agent-metrics.md). Measured on a shared loaded runner, not \
isolated latency. |
| R | [Generated analytics](qa/2026-11-27-1801/analytics-full.html), [mock-event \
analytics](qa/2026-11-27-1801/analytics-full-events.html), [business \
report](qa/2026-11-27-1801/business/business_agents.html), [report \
screenshots](qa/2026-11-27-1801/report-observations.json). |
| P | [Offline module probes](qa/2026-11-27-1801/agent-modules.log), [38 committed replay \
tests](qa/2026-11-27-1801/replay-committed.log), [pitch replay \
diagnostic](qa/2026-11-27-1801/replay-missing.log). |
| C | [Canonical check](qa/2026-11-27-1801/check-main.log); exact outcome is recorded in the \
audit conclusion below. |

## Every normative requirement

| Requirement | Status | Current evidence / limit |
| --- | --- | --- |
"""
text = header + "\n".join(f"| {req} | {status} | {detail} |" for req, status, detail in rows)
text += "\n\n" + (HERE / "conclusion.md").read_text()
(ROOT / "docs/STATUS.md").write_text(text)
print(json.dumps(dict(counts) | {"rows": len(rows)}))
