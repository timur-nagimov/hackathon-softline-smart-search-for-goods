"""Write the dated ledger from this audit's observations, refusing incomplete runs."""

# Markdown evidence rows intentionally remain on one physical line.
# ruff: noqa: E501

import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(name):
    return json.loads((HERE / name).read_text())


def main():
    check = (HERE / "check-final.log").read_text()
    final_line = check.strip().splitlines()[-1]
    passed = re.search(r"(\d+) passed.*? in ([0-9.]+)s", final_line)
    assert passed and " failed" not in final_line and " error" not in final_line
    assert "All checks passed!" in check
    observations = read("observation-summary.json")
    for name in ("clean/live-observations.json", "live-observations.json", "version-refresh.json"):
        assert observations[name]["observed"]["shape_complete"], name
        assert not any(c["shape_complete"] for c in observations[name]["controls"].values())
    semantic = read("semantic-observations.json")
    assert all(semantic[n]["all_ten_pass"] for n in (
        "clean/live-observations.json", "live-observations.json"))
    assert not semantic["empty_control"]["all_ten_pass"]
    cli = read("cli-observations.json")
    for name, result in cli["commands"].items():
        expected = {"bad-port": 2, "eval-empty": 1, "eval-wrong-split": 2,
                    "analytics-mismatch": 2}.get(name, 0)
        assert result["exit"] == expected, name
    assert cli["negative_outputs_absent"]
    metrics, bench = read("current-metrics.json"), read("full-bench.json")
    known = read("known-owned-gaps.json")
    ime = read("ime-observations.json")
    assert known["queries"][0]["understanding"]["constraints"]["duration_months"] == 60
    assert ime["server_reaped"] and len(ime["screenshots"]) == 2 and ime["requests"]
    ime_bad = bool(ime["interim_requests"])
    if not ime_bad:
        assert len(ime["requests"]) == 1
    split = metrics["quality"]["datasets"]["v1"]["splits"]["test"]
    engine = split["systems"]["engine"]["aggregate"]
    naive = split["systems"]["naive"]["aggregate"]
    site = split["systems"]["website"]["aggregate"]["counts"]
    assert engine["counts"]["queries"] == 169 and site["observed"] == 0
    full = read("live-observations.json")
    identity_bad = any(f["query"] == "astra linux common edtion"
                       and f["results"][0]["relevant"] for f in full["flows"])
    vendor_bad = any(c["relevant"] and "dell" not in c["catalog_vendor"].lower()
                     for c in semantic["hardware_vendor_queries"][0]["top4"])
    broken = "broken" if identity_bad or vendor_bad else "working"
    suggest = "working" if bench["suggest"]["p95_ms"] < 50 else "broken"
    optional = "Optional capability absent; no LLM, embedding or model-family uplift claimed."
    proofs = {}

    def rows(indices, state, evidence):
        for index in indices:
            assert index not in proofs
            proofs[index] = state, evidence

    org = "N1/N2/N5/N10: all ten current product-key checks pass; Cyberprotect first4/category1033 and MTS first3."
    ime_status = "broken" if ime_bad else "working"
    ime_proof = ("N11 synthetic composing input incorrectly sends interim suggestions before commit (T1182)." if ime_bad else "N11 after main36a2919: no interim composition request, exactly one committed suggestion. Original failure archived; synthetic DOM events only.")
    demo = "N2/N5: actual demo/search/licence/keyboard/mobile/error/toggle flows work. " + ime_proof
    structure = "N1 field/grouping/fidelity/serialization tests; N3 four verified ordinary copies/12538FTS rows; N4 real fixture/full CLI. Raw ancestry, repeated params and unknown prices retained."
    norm = "N1 normalization/layout/translit/morphology/knowledge tests; N2/N5 fourteen AC3 forms plus exact/typo/novel controls. Sources/date/checker retained; synthetic typos remain evaluation data."
    rec = "N1 relation/source/certificate/template/isolation tests; N2/N5 Astra4 complements across3 categories, Office MyOffice/R7 alternatives, reasons/source/date/caveats. No order-frequency or certified-installation claim."
    cards = "N1 properties; N2/N5/N6: 140 completed nonempty UI searches each show >=4 distinct real explained products. Empty clears; nonsense uses honest popular fallback. Relevance is separate."
    identity = "N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189."
    prefix = (f"N1/N2/N5 six required prefixes, first character/groups/keyboard. N7 full-index warmed suggest p95={bench['suggest']['p95_ms']:.3f}ms/60calls; cold separately recorded. Translated plan recall remains T1149.")
    build = (f"N4 fresh full build: {cli['full_build_metadata']['elapsed_seconds']:.2f}s, "
             f"{cli['full_build_metadata']['peak_rss_bytes']} peakRSSbytes,12538products/136040variants; below10min/2GB.")
    quality = (f"N4 actual169test: Hit/Recall={engine['hit_at_1']:.6f}/{engine['recall_at_4']:.6f}, "
               f"intent={engine['intent_accuracy']:.6f},empty0,>=4=100%; naive={naive['hit_at_1']:.6f}/{naive['recall_at_4']:.6f}. "
               "Website0/169 unavailable; >=100 genuine comparison and website superiority remain missing T1036.")
    analytics = "N4/N8: real analytics CLI0, published/current standalone HTML all five sections, navigation/expanded evidence/mobile; no JS error/overflow. Site evidence still unavailable."
    corpus = "N1 frozen635-row corpus/generator/split/metric tests; N4 unchanged query/challenge/fixture hashes. Labels preserved, no tuning; fallback excluded from relevance, unavailable website metrics null."
    commercial = "N1 eligibility/price/SKU gates; N2/N5 readable feed badges. N11 genuine SKU195981 feed2026-11-25 wrongly displays request-day2026-11-26; external active promo age check also absent (T1185). No genuine external captures."
    robots = "N1 robots/rate-limit/atomic captcha-stop/cache provenance/schema/isolation tests. This audit uses local data/loopback only; no denied website acquisition or bypass, no new live-policy claim."
    stack = "N1 locked install; offline ruff+2458tests initially. Python3.15/uv/src/search/pytest, required dependencies/SQLite; no DB service/Docker/frontend build. Final integrated check linked below."
    rows([0,70], "working", org)
    rows([1], "working", "N1/N2/N5: all three hardware-server and four software-server forms pass; complete-source identities exclude chassis/parts/software.")
    rows([2,28,29,30,31,32], "working", norm)
    rows([35], "broken", "N11 real fixture API: AnyDesk1,5years/0.5years becomes60months plus invented version1.5/0.5; CSP5.0+1,5years also60months,18-month control works. Existing T1183.")
    rows([3,40], "working", cards)
    rows([4,14,15,33,34,38,83], broken, identity)
    rows([5,41,42,43,44], "working", rec)
    rows([6,16,45], "broken", commercial)
    rows([46,47], "working", "N1 <=6 comparison observations,article/term/devices/conditions and <=24h freshness gates. Unknown/stale hidden; positive controls synthetic, genuine external prices absent.")
    rows([7,17,48], ime_status, prefix + " " + ime_proof)
    rows([49], suggest, prefix)
    rows([8,20,65], "missing", quality)
    rows([9,51,53,55], "working", analytics)
    rows([10,19,56], ime_status, demo)
    rows([57,58], "working", "N2/N5 same-query unavailable site/smart restore; host/port/scenario and smoke0 work; all servers reaped/ports refused.")
    rows([11], "missing", "Current pitch has scheme,5min10official+5hard,metrics,3insights,money/next steps. T1180 now clarifies unknown suitability. Genuine original server screenshot remains missing T1036; final sync T1157.")
    rows([12], "working", "N1/N4 README3commands, actual locked install/build/demo and generator --check0; source/date/robots checks. Published numbers match their pinned report, not a claim of current final quality.")
    rows([13,21], "working", build)
    rows([22,24,25,26,27,39], "working", structure + " N6 selected price/URL equals original selected variant; that alone does not prove suitability.")
    rows([23,36,77,78], "missing", optional)
    rows([37], "working", "N1 exact/weighted BM25/fuzzy tests; N6 numeric identity/fulltext/intent/constraints/stock/price components recorded. Optional semantics absent; ordering defects are separate.")
    rows([18,52], "missing", analytics + " Full three-system before/after evidence remains incomplete because no genuine website cohort T1036.")
    rows([50], "working", "N4/N8 current full diagnostics and HTML: SKU explosion,80269unknown prices,truncation,duplicate names,category anomalies; source denominators explicit.")
    rows([54], "working", "N4/N8 scenario only:500search/day,40%failures,5-10%conversion;55771positive prices/80269unknown,mean404346.84/median63100RUB. Basket proxy is not observed order value or revenue uplift.")
    rows([59,60,61,62,63,76], "working", corpus)
    rows([64], "working", "N4 current frozen test/challenge CLI writes phenomenon/quality/timing reports.10sample TestClient timings include routing/JSON, not real-network p95; shared-runner scope stated.")
    rows([66], "working", "N4 real evaluator CLI0 and owned output overrides; published report+README generated block --check0 and N1 consistency tests. Published runtime remains pinned; final refresh T1155/1157.")
    rows([67,84], "working", "N1/N2/N5 standard semantic/slang/upsell/>=4 examples and sourced knowledge work. Explicit identity/vendor failures are marked separately; no invented catalogue, stock, orders or external observations.")
    rows([68,73,79,82], "missing", "N4/N8 current reports/docs are implemented; genuine website cohort/screenshot remains missing T1036. Final runtime fixes/evaluation/analytics/docs refresh T1153/T1155-57 pending; no complete-delivery or causal-uplift claim.")
    rows([69], "working", "N1 fixture/acquisition tests; N3 original2026-11-25 feed independent SHA verified. Fixture4213999bytes; raw/index/cache ignored, frozen labels unchanged. No fresh download/policy verification claimed.")
    rows([71,72,85], "working", robots)
    rows([74,75], "working", stack)
    rows([80], "working", "SPEC/docs retain freeze2026-12-01 18:00UTC/21:00MSK and pitch2026-12-02; no early completion declaration.")
    rows([81], "working", "docs/qa.md retains all seven questions, explicitly unanswered. No logs/orders/permissions/answers or outbound messages fabricated.")
    old = (HERE / "STATUS-before-T1181.txt").read_text().splitlines()
    names = [line.split(" | ")[0][2:] for line in old if line.startswith("| ")
             and any(f" | {state} | " in line for state in ("working", "broken", "missing"))]
    assert len(names) == len(proofs) == 86 and set(proofs) == set(range(86))
    counts = Counter(state for state, _ in proofs.values())
    header = f"""# Requirement evidence ledger

Demo check **T-1181**, 2026-11-26; normative [SPEC §§0–7](../SPEC.md).
Started clean main e72694f. Evaluator/backend at72fe480 is unchanged by later main
d2a8c39 (pitch) and36a2919 (IME frontend). N5/N11 browser evidence was refreshed
after the IME merge; the initial negative captures are explicitly historical.
The [previous ledger](qa/2026-11-26-1538/STATUS-before-T1181.txt) is historical.
**working** is observed within stated scope; **broken** is implemented contrary behavior;
**missing** is absent evidence/capability. Optional omissions are labelled.
Current counts: **{counts['working']} working, {counts['broken']} broken, {counts['missing']} missing**,86 rows.
No current website superiority, complete SPEC delivery, confirmed unknown SKU suitability or revenue uplift is claimed.

## Current evidence

| ID | Evidence and scope |
| --- | --- |
| N1 | [Install](qa/2026-11-26-1538/install.log), [initial check](qa/2026-11-26-1538/check-initial.log), [final post-IME check](qa/2026-11-26-1538/check-final.log). Initial ruff+2458passed/202.90s; final ruff+{passed.group(1)}passed/{passed.group(2)}s on f56126e integration. One existing upstream warning. No audit test added/altered. |
| N2 | [Clean actual demo](qa/2026-11-26-1538/clean/live-observations.json):348 genuine fixture products,81screens/60nonempty searches;0JS errors/overflow;server reaped/port61. |
| N3 | [Independent lead1967 handoff verification](qa/2026-11-26-1538/data-verification.json):4ordinary owned files,expected=observed SHA,SQLite integrityok/12538rows; feed2026-11-25. |
| N4 | [CLI](qa/2026-11-26-1538/cli-observations.json), [current metrics](qa/2026-11-26-1538/current-metrics.md), [JSON](qa/2026-11-26-1538/current-metrics.json):full build/eval/analytics/catalog/effect/READMEcheck0;empty eval1,invalidsplit2,mismatchedanalytics2/no success outputs. Shared reports unchanged. |
| N5 | [Full actual demo](qa/2026-11-26-1538/live-observations.json):12538products/136040SKUs,81screens/60nonempty searches;0JS errors/overflow;reaped/port61. QA observes compact copies of real UI-parsed JSON and returns original objects unchanged. |
| N6 | [SKU/vendor follow-up](qa/2026-11-26-1538/version-refresh.json):20screens;version/year/term/seats/OS/renewal and five hardware-vendor controls. All selected price/URL equal actual SKU;0JS errors/overflow;reaped/port61. |
| N7 | [Full component benchmark](qa/2026-11-26-1538/full-bench.json):5rounds/1warmup,60suggest/70searchcalls. Suggestp95={bench['suggest']['p95_ms']:.3f}ms,cold={bench['suggest']['cold_first_call_ms']:.3f}ms;searchp95={bench['search']['p95_ms']:.3f}ms. Shared runner, not network p95. |
| N8 | [Report browser observations](qa/2026-11-26-1538/report-observations.json):14screens,5sections in each published/current HTML,expanded detail/mobile,0JS errors/overflow. [All198 completed screens](qa/2026-11-26-1538/screens.md). |
| N9 | [Board](qa/2026-11-26-1538/task-board-final.txt), [merged history](qa/2026-11-26-1538/merged-history-final.txt), [audit narrative](qa/2026-11-26-1538/README.md). New finding deduplicated against open scopes. |
| N10 | [Semantic checks](qa/2026-11-26-1538/semantic-observations.json), [structural summary](qa/2026-11-26-1538/observation-summary.json):10organiser checks pass clean/full;empty/truncated/emptied-card controls cannot pass;all4data hashes unchanged. Structural success does not certify every constraint. |
| N11 | [Known owned gaps through real fixture API](qa/2026-11-26-1538/known-owned-gaps.json):fractional query years and feed-badge date reproduced. [Actual-demo composition](qa/2026-11-26-1538/ime-observations.json):2screens,no interim request/exactly one committed suggestion after main36a2919,0JSerrors,server reaped/port61. Original failure archived; synthetic DOM events, not physical keyboard evidence. |

## Every normative requirement

| Requirement | Status | Current evidence / limit |
| --- | --- | --- |
"""
    table = "\n".join(f"| {name} | {proofs[i][0]} | {proofs[i][1]} |"
                      for i, name in enumerate(names))
    footer = """

## Merged interactions and deduplication

Reviewed first-parent merges since the prior5dd931f audit and their source/test changes.
T1168 extends the existing SKU version comparison: major5 now selects5.0; decimal4.0/5.0
and Office year controls remain separate from absent-qualified-identity failures.
T1177 changes the existing badge renderer into readable shopper language, preserving
source/date and variant eligibility. T1167 tightens collector validation in the existing
baseline adapter. T1013 adds one standalone report over existing catalogue/effect/evaluator
contracts; its unavailable website cells remain honest. T1015 adds one generated README
metrics block and a report-backed pitch; T1180 corrects unknown-suitability wording.
No competing route, renderer, search widget or selection path was found.

Existing exclusions: T1036 genuine website/screenshot; T1107 vendor-prefixed switch
catalogue identity coverage; T1153 unresolved/corrected qualified software identities;
T1144 retrieval audit; T1149 translated suggestions; T1125 independent SKU audit;
T1132 latency; T1155/1156/1157 final measured reports/docs. Those are not new defects.
T1182 IME composition is now merged and has a fresh positive N11 control. T1183 owns fractional query-year extraction, T1184 future
unavailable-identity metadata display, T1185 badge source dates/promo freshness.
N11 independently reproduces current T1183/1185 behavior; these are excluded.
During final deduplication lead assigned T1189 to the Dell-vendor absence case
below and T1190 to own-discount presentation after variant selection. These are
already owned; **no unowned defects remain** in this audit.

**Observed defect, assigned T1189 during this audit:** absent hardware-vendor qualifier is silently discarded. Run
`bash scripts/demo.sh`, search `сервер Dell`: full index shows four INFERIT servers
as relevant in “По намерению”; clean fixture shows DEPO. Dell is a genuine catalogue
vendor (33 source products) but has no complete server in the semantic scope.
[Direct XML witness](qa/2026-11-26-1538/dell-source-witness.json) independently
enumerates all33Dell offers and all22 raw server-category offers across vendors;
none is a Dell server. No rank/understand/top-result inference was used for this control.
`сервер DEPO`, `сервер INFERIT`, `ноутбук Lenovo`, `коммутатор D-Link` are positive
controls preserving the requested vendor. Unsupported Dell should be explained and
other vendors honestly offered as alternatives/fallback. See N10 and
[full screenshot](qa/2026-11-26-1538/refresh-16.png). T1107 covers recognition of
vendor-prefixed switch *catalogue names*, not this query-vendor absence case;
T1153 covers sourced qualified software family/edition identity.

Two partial full captures stopped on Chromium inspector-body eviction for a large AV
response. Both are explicitly preliminary archives, with servers reaped/ports refused;
they are not acceptance evidence or product-failure claims. The completed198-screen
replay uses a transparent JSON-observation hook. External images were QA-blocked;
offline placeholders are observed, external images/product-page availability unverified.
"""
    (ROOT / "docs/STATUS.md").write_text(header + table + footer)
    print(dict(counts))


if __name__ == "__main__":
    main()
