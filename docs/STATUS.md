# Requirement evidence ledger

Initial snapshot: **2026-11-26 12:03 UTC**, refreshed after the required main merge
on the same date. Requirement authority: [SPEC §§0–7](../SPEC.md).
Initial checked main: `0a07f1b3aac31db1bc9db4884454aa8c0f5f54c4` (T-1001 skeleton).
Latest checked main: `9bad5ea` (T-1003 vocabulary and T-1017 ownership curation merged).
This is a dated snapshot, not a live board. T-1019 owns updates to this ledger and
[organiser Q&A](qa.md); later changes require this owner or a follow-up task.
T-1015 owns final README, pitch and their documentation consistency test.

## Reading the evidence

- **Verified** means observed locally on the checked revision, with the command and
  result below. It does not mean an entire acceptance criterion is complete.
- **Pending** means required behavior has no verified implementation in this revision.
  A task assigned, submitted or reported passing elsewhere is not working evidence here.
- **Blocked** identifies a dependency or unavailable external evidence. Task board
  dependency status is distinct from an impossible requirement.

Sources for ownership/status: agflow `get_goal`, `list_tasks`, `get_task T-1002` and
`get_task T-1016`, read on the snapshot date, fetched `origin/main`, and lead update
#1095 received during drafting. That update reports T-1002/T-1004 submitted and
T-1003/T-1005 under review; these reports do not change locally verified evidence.
No full product AC is verified yet. Foundation and vocabulary data checks are verified;
query interpretation and ranking remain unbuilt.

## Observed foundation

| Evidence | Command run from repository root | Observed result and limit |
| --- | --- | --- |
| E1 | `bash scripts/check.sh` | Ruff passed; **25 passed in 9.19s**, Python 3.15.0, offline/no-sync. These are skeleton tests, using explicitly synthetic catalogue objects. They cover model round trips, repeated parameters, price validation, paths, scripts, FTS5 availability and one-shot landing HTTP. No real-feed search quality or latency measured. |
| E2 | `bash scripts/demo.sh --smoke` | Exit 0; `HTTP/1.0 200 OK`, Russian landing page and scenario printed once, no server left running. Page explicitly says search/catalogue come next. This is not the F7 search UI or AC-11 endpoint evidence. |
| E3 | `git rev-parse HEAD origin/main` | Both equal the checked main revision above before these documentation changes. Only T-1001 is merged on the board at this snapshot. |
| E4 | After `git fetch origin main` and `git merge origin/main`: `bash scripts/check.sh` | Ruff passed; **71 passed in 0.96s** (25 skeleton + 46 vocabulary data-contract cases). T-1003 files and T-1017 curation now merged. Offline checks validate typed/directed provenance, evidence-status distinctions and vocabulary integrity; they do not reverify live sources or prove query/ranking behavior. |

The installed dependency/model contracts and planned interfaces are in
[architecture.md](architecture.md). `products.json` and SQLite FTS5 are contracts,
not an index already built. Runtime needs no LLM credentials; this is a design
requirement, not evidence of an implemented query engine.

## Acceptance criteria: observable contract and ownership

Owners below are **task IDs**, stable even if the assigned worker changes. Test names
from SPEC are required/planned checks, not claims those files currently exist.

| Criterion | Planned owner tasks | Required observable input → output | Current evidence / next verification |
| --- | --- | --- | --- |
| AC-1 | T-1009; T-1004 labels, T-1007/T-1008 dependencies | All ten §1.2 organiser queries → specified product first, keyed by product identity rather than canonical URL. `кибер бэкап` → first four from category 1033, vendor Киберпротект; `мтс` → МТС Линк products first. | **Pending**, ranking dependency-blocked. Run planned `tests/test_official_queries.py` after implementation; no search outputs observed. |
| AC-2 | T-1008 + T-1009 | `сервер`, `серверы`, `купить сервер` → top four complete servers, excluding chassis/software. `ПО для сервера`, `windows server`, `серверная лицензия`, `альт сервер` → software. | **Pending**, query/rank dependencies blocked. Future intent/rank tests must inspect product types and full-server categories, not word matches alone. |
| AC-3 | T-1003 + T-1008 + T-1009; T-1004 labels | `антивирь`, `винда`, `офис`, `мдаемон`, `астра линукс`, `фыекф дштгч`, `каспер`, `крипто про`, `макс патрол`, `кибербэкап`, `анидеск`, `офис 365`, `р7 офис`, `мой офис` → expected product in top four and an explanation naming alias/layout/transliteration/typo mechanism. | **Pending** runtime behavior. T-1003 vocabulary merged and data-contract tests verified (E4); this does not prove top-four retrieval. Future acceptance-tagged corpus tests must check both identity and mechanism. |
| AC-4 | T-1009 | Every nonempty corpus query and random string → ≥4 distinct real product keys, every card with section and explanation; gibberish → honest «Популярное» section, no exact-match claim. | **Pending**, rank blocked. Future property tests also try novel `жжж-91827?!` and verify deduplication. A catalogue with fewer than four products cannot justify invented rows (shared contract). |
| AC-5 | T-1008 + T-1009 | `крипто про csp 5.0` → 5.0 variants above 4.0; requested term/device count → matching SKU selected in card, with its price. | **Pending**. Future tests include novel `антивирус на 17 устройств на 2 года` and verify preserved constraints before ranking. Model serialization of constraints alone (E1) does not prove extraction or SKU selection. |
| AC-6 | T-1006 + T-1010 | `astra linux` → ≥3 related products from ≥2 categories, each source/date; `microsoft office` → МойОфис and Р7-Офис alternatives with reason. All knowledge links resolve to real catalogue products. | **Pending**, recommendation dependencies blocked. Future integrity and recommendation tests must distinguish certified compatibility from task complements. |
| AC-7 | T-1006 + T-1010 | Valid oldprice > price > 0 or active dated promo → «Акция»; expired/unsupported → hidden. Competitor badge only with equal article/term/device conditions, comparable terms and ≤24h age at demo. | **Pending**. Future gating tests include expired dates, unknown/zero prices and mismatched licence terms; at most six sourced competitor observations. |
| AC-8 | T-1011 | `аст`, `фыек`, `каспер`, `криптоп`, `мдае`, `серв` → meaningful grouped product/category suggestions with price (unknown price represented honestly); full-index p95 <50ms. | **Pending**, suggestion dependencies blocked. Planned tests plus `uv run python -m search.bench`; fixture timings cannot establish full-index latency. |
| AC-9 | T-1004 + T-1005 + T-1012; T-1016 acquisition; T-1015 README | Frozen test split → Hit@1 ≥0.80, Recall@4 ≥0.90, empty 0%, ≥4 compliance 100%, intent accuracy ≥0.90; better Hit@1/Recall@4 than both naive and website baselines. README numbers equal generated metrics. | **Blocked** by unbuilt evaluation and missing genuine website evidence. No metrics measured. Planned eval command below; ≥100 genuine test-query website captures are still required, not synthetic/empty responses. |
| AC-10 | T-1013 | `uv run python -m search.analytics` → `reports/analytics.html` with all five F6 sections, backed by data and explicit financial assumptions. | **Pending**, analytics dependencies blocked. Future section test plus human inspection; no report generated here. |
| AC-11 | T-1014 | Demo entry point → API/page; `/`, `/search`, `/suggest` respond; page provides site/our-search toggle for same query. | **Pending**, API dependencies blocked. E2 verifies only landing smoke. Future TestClient checks must exercise real endpoints and missing-baseline state. |
| AC-12 | T-1015; T-1005/T-1016 screenshot | `docs/pitch.md` → genuine «сервер» before screenshot, one solution diagram, five-minute scenario (ten official + five hard queries), before/after metrics, three analytics insights, financial model and next steps. | **Blocked** for screenshot/metrics; pitch pending. Human review required; SPEC's narrative failure example is not a screenshot capture. |
| AC-13 | T-1001 + T-1002 + T-1003 + T-1005 + T-1006 + T-1015; T-1016 evidence | README → launch in ≤3 commands; fetch script downloads real ignored feed; external snapshots/promos/prices/knowledge carry source/date; robots honored. | **Pending**, foundation partially verified E1/E2. Fetch/provenance tools and final README not merged here. Future source-presence tests and human reproduction/robots review required. |

## Feature coverage and task state

| Feature | Planned owners / board state at snapshot | Required observable behavior and pending evidence |
| --- | --- | --- |
| F1 index | T-1002 submitted; T-1007 blocked on T-1002 | Streaming full feed → software grouped by group_id, hardware by URL; product/variant fidelity, normalized vendors, category paths, known minimum price/availability. `search.build` writes products.json + search.sqlite3; full-feed build <10min, memory <2GB. Fixture coverage/size and full-feed measurements pending. |
| F2 understanding | T-1003 merged, data checks verified E4; T-1008 pending implementation | Normalization (case, ё, punctuation, spacing, split/join), morphology, layout/translit, sourced typed relations, thresholded typos with exact-match priority; intent and version/year/term/users/devices/OS/licence constraints. Rules work without optional LLM keys; optional LLM uses schema/timeout/fallback. AC-2/3/5 pending. |
| F3 ranking | T-1009 blocked on T-1002/1003/1007/1008/1004 | Entity + weighted FTS5 BM25 + fuzzy candidates, explainable exact > alias > typo > FTS > optional semantic scores; products rather than SKUs, honest sections and explanations, ≥4 distinct cards, licence-aware selection. AC-1–5 pending. Embeddings optional and only after measured improvement. |
| F4 recommendations | T-1006 working; T-1010 blocked on T-1002/1006/1007 | Sourced compatibility; reasoned OS/office/AV/backup, CSP/token, remote-access, backup/storage and scanner/endpoint task bundles; caveated domestic alternatives, safe promos/comparisons. No order-frequency claims without orders. AC-6/7 pending. |
| F5 suggestions | T-1011 blocked on T-1003/1007/1008 | `/suggest?q=` from first character, corrected layout/typos; separate queries/categories/products, prices/images; full-index p95 <50ms. AC-8 pending. |
| F6 analytics | T-1013 blocked on T-1007/1012 | Five sections: catalogue defects; query phenomenon/intent distribution; before/after failures with ten case studies; catalogue improvements/unfindable products; financial model using explicit ranges (500 searches/day, 40% failures, 5–10% conversion, feed-based basket assumptions). A model is not measured revenue uplift. AC-10 pending. |
| F7 demo | T-1014 blocked on T-1007/1009/1010/1011/1005 | FastAPI + unbuilt single page, live suggestions, ≥4 cards, badges/reasons/upsell, genuine cached site toggle; script prints address/scenario. Only landing entry point works (E2); AC-11 pending. |
| F8 evaluation | T-1004 submitted; T-1005 under review; T-1012 blocked on T-1004/1005/1007/1009/1011; T-1016 blocked | ≥400 labeled queries, ten official + stress/catalogue/generated/slang/category/task/no-answer cases; deterministic generators and frozen hash split before tuning. Hit@1, Recall@4, nDCG@10, MRR, empty/≥4/intent, search/suggest p95 and phenomenon breakdown vs naive + ≥100-test-query site baseline. No generated report or score yet; AC-9 blocked. |

## Data decisions and external evidence gaps

**Fixture projection (T-1002, goal interpretation note, 2026-11-26).** Required
1,930 organiser SKUs plus 122 hardware SKU XML fragments alone measured 5,079,397
bytes after formatting compaction, exceeding the 5,000,000-byte cap before metadata.
The amended task documents a projection: retain every required SKU and meaningful
original value/attribute, repeated parameter order/units, licence/version/term/seats/OS,
type/category/price/stock/URL/image/description. Omit only empty leaves and parameter
values whose stripped casefold is empty or exactly `другое или отсутствует`,
`не определено`, `не определен`, `не определена`, `не указано`. Record precise
omission counts, source URL/date/SHA and selection policy in provenance. No DTD/entity
compression; keep complete original feed unchanged and ignored for production indexing.

Owner progress and lead update #1095 report 2,263 projected offers / 4,213,999 bytes, all required scopes,
and nine tool tests passing. **Reported, not verified/merged in this ledger**; repeat
generation and provenance review remain pending. Lead reports 204 empty leaves
and 12,589 placeholder parameters omitted, fixture SHA256
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
These reported counts/hash were not independently recomputed here. This decision does not permit
dropping required SKUs or meaningful data to meet the size cap.

**Evaluation corpus (T-1004).** Lead update #1095 reports a submitted frozen corpus
of 635 rows, dev 466 / test 169. It is not merged or independently checked here;
there are no ranking metrics. Corpus size alone does not establish AC-9 quality.

**Website baseline (T-1005, follow-up T-1016).** Standing rule #1025 and shared
architecture record live robots checked 2026-11-26 disallowing `/search/` automation.
This ledger did not independently refetch robots. Do not automate that path or bypass
captcha/login. Only genuine authorized manually saved responses may be imported with
source/date/query provenance and conservative product mapping; unmatched names stay
unmatched. Missing captures are **unavailable**, never zero-quality website results.
Need ≥100 distinct frozen test-query captures plus genuine dated server-before
screenshot inspected for content. None are verified in this revision. A screenshot
and a prose failure example cannot replace the test-query baseline. T-1016 owns the
acquisition audit; T-1005 owns importer/original screenshot; T-1012 owns evaluation.

Other external data: only ten example queries are supplied in SPEC; no search logs,
orders/carts or LLM credentials are confirmed received. Questions remain open in
[qa.md](qa.md). Catalogue statistics and research dates quoted from SPEC/reference
documents are source claims, not new measurements. Promo/price snapshots must be dated;
competitor observations >24h old at demo cannot support badges. No live comparison,
compatibility or commercial uplift is established by this ledger.

## Reviewer commands when modules land — planned, NOT executed evidence

Run from repository root after the corresponding owner's merge. These are SPEC's
entry points, not available commands promised by the current skeleton:

```bash
bash scripts/fetch_data.sh
uv run python -m search.build data/feed.xml
uv run python -m search.eval --split test
uv run python -m search.bench
uv run python -m search.analytics
```

Then `bash scripts/check.sh` must include the feature owners' acceptance tests, not
just the 25 foundation tests or 46 vocabulary data cases. Inspect `reports/metrics.md`,
`reports/analytics.html`, provenance and the pitch. Once API integration lands, use
TestClient tests for `/`, `/search?q=сервер`, `/suggest?q=аст` and the site toggle;
`bash scripts/demo.sh --smoke` must remain a one-shot entry check. A launch of a
persistent server is not completion evidence. Full-feed build/latency and human
pitch review remain separate from fixture tests.

## Documentation acceptance self-check (T-1019 A1/A2)

This executable test stays within the two owned documentation paths. It checks
coverage/owners/states and compares Q&A text directly with SPEC rather than inventing
another copy of the questions. It cannot prove future product behavior or organiser
answers. Run from repository root:

```bash
uv run --offline --no-sync python - <<'PY'
import re
from pathlib import Path

status = Path('docs/STATUS.md').read_text()
qa = Path('docs/qa.md').read_text()
spec = Path('SPEC.md').read_text()
for prefix, count in [('AC-', 13), ('F', 8)]:
    for number in range(1, count + 1):
        label = rf'{prefix}{number}' + (r' [^|]+' if prefix == 'F' else '')
        rows = re.findall(rf'^\| {label} \|.*$', status, re.M)
        assert len(rows) == 1, (prefix, number, rows)
        assert re.search(r'T-10\d{2}', rows[0]), rows[0]
        assert re.search(r'Pending|Blocked|pending|blocked', rows[0]), rows[0]
assert '25 passed in 9.19s' in status and 'HTTP/1.0 200 OK' in status
assert '71 passed in 0.96s' in status and '9bad5ea' in status
assert 'T-1016' in status and '5,079,397' in status and '4,213,999' in status
questions = spec.split('## 6. Вопросы организаторам', 1)[1].split('## 7.', 1)[0]
questions = re.findall(r'^\d+\. (.+)$', questions, re.M)
assert len(questions) == 7
for number, question in enumerate(questions, 1):
    assert f'{number}. {question}' in qa, question
assert qa.count('**Ответ: открыт; ответ организаторов не получен.**') == 7
assert 'не подтверждено' in qa and 'T-1016' in qa
print('A1: 13 AC + 8 features have owners/states; foundation and gaps recorded')
print('A2: all 7 SPEC questions preserved verbatim and explicitly unanswered')
PY
```
