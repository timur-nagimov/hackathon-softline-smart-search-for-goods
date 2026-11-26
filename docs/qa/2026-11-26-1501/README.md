# T-1169 demo audit — 2026-11-26

Authority: SPEC §§0–7 and `.agflow/run/task.md`. Product changes are outside this
task; authored paths are docs/STATUS.md and this evidence directory. No test,
dependency, shared wiring or demo-script change was authored.

## What was run

Started clean at main `39daff6`; fetched/advanced to reviewed `e6be4dc` before
product replay (T-1148 term/seat evidence). Locked install succeeded. The ordinary
project check passed ruff + 2,076 tests in 162.20 seconds. A subsequent merge of
T-1165 changes audit tooling only; current final check and later main integration
are recorded separately rather than relabelling the earlier run. Final integration
merged origin/main `5dd931f` (T-1012 evaluator) as `fac1e4c` before the final check.
[Final check](check-final.log) passed ruff + 2,153 tests in 193.71 seconds,
with one existing upstream warning; [pre-evaluator check](check-before-eval-merge.log)
passed 2,119 tests in 166.97 seconds.

The [previous ledger](STATUS-before-T1169.txt) is historical. Current conclusions
come from current observations; [summary](observation-summary.json) includes
empty and emptied-card controls, both incomplete. These structural controls do
not certify semantic relevance, version compliance or final quality.

The actual `bash scripts/demo.sh --host 127.0.0.1 --port <reserved-port>` entry
was used in three bounded Chromium runs. Every server was stopped and reaped;
all listener checks refused connection (errno61). The browser was closed. No
server was left running. External requests were blocked by QA only, exercising
the product's missing-image placeholders. No successful external image loading,
physical-phone behavior or linked product-page availability is claimed.

| Run | Data | Actual observations |
| --- | --- | --- |
| [Clean checkout](clean/live-observations.json) | Default genuine fixture, 348 products; no ignored index at startup | 76 screens, 55 nonempty searches, zero JavaScript errors/overflow. |
| [Full catalogue](live-observations.json) | Owned verified 12,538-product SQLite index, 136,040 variants | 76 screens, 55 nonempty searches, zero JavaScript errors/overflow. Every successful nonempty search has ten distinct explained cards. |
| [SKU follow-up](version-refresh.json) | Same owned full catalogue | 15 screens/queries; literal/major versions, years, term/seat/OS/licence combinations; selected price/URL agree with actual variant. Zero JavaScript errors/overflow. |

[All 167 screens](screens.md) have an explicit query/mode/file mapping. PNG hashes
and dimensions are in the summary. This includes landing, ten organiser forms,
fourteen AC-3 phenomena, seven server intent forms, laptop/switch/task cases,
licence before/after, active feed discounts, Office alternatives, Astra task
complements, all six required prefixes/first letter, keyboard selection,
mobile results/suggestions/Escape, empty/whitespace/nonsense/HTML-like input,
same-query missing-site snapshot and smart restoration, induced transport error
and successful recovery. Additional direct HTTP wrong/missing/oversized/control
character inputs and missing report route are recorded in each browser JSON.

Novel cases include Microsoft365 BusinessStandard and Russian Personal,
absent Premium/Common/Office2021HomeBusiness, constrained KSOS/AnyDsek,
D-Link24-port/48-port switches, 19-device/four-year CSP renewal, a 23-device/
three-year/Linux CSP query, 7-user BusinessStandard and 2-year Personal.
Constrained/absent identity failures remain existing T-1153/T-1149/T-1107 owners.

## Data, CLI and benchmark scope

Before full measurement, copied dereferenced ordinary feed/index files from the
active lead's completed-generation backup into consumer-owned ignored data.
Expected hashes were separately supplied by lead messages1857/1866 (metadata
confirmed independently by producer1862). [Verification](data-verification.json)
records all four matches, SQLite integrity and source generation. Feed date is
2026-11-25. The files remain ordinary owned copies; no workspace lifetime or
symlink dependency. All four hashes were rechecked unchanged after observations.

[CLI observations](cli-observations.json) record exact commands, exit codes,
frozen input hashes and artifacts. A fresh genuine full build took 34.22 seconds
and 1,603,928,064 peak RSS bytes (below ten minutes/two GB), producing 12,538
products and 136,040 variants. Fixture build, full-catalogue diagnostics and
financial scenario CLI succeed. Bad port exits2. At the recorded initial
revision, eval/analytics exited1 because modules were absent; that historical
observation is retained. Any later evaluator integration is documented below.

The full-catalogue financial model uses 55,771 positive prices and 80,269 unknown
prices. Mean 404,346.84 RUB is a catalogue basket proxy, not observed average order
value. Assumed 500 searches/day, 40% failures, 5–10% conversion and recovery
scenarios remain assumptions; no causal uplift claimed.

[Benchmark](full-bench.json) measures complete in-process public calls on a shared
runner, five rounds after one warm-up. Suggest:60calls/p9516.181875ms,
cold21825.592917ms. Search:70calls/p951514.873667ms. These measurements are separate
from HTTP p95/frozen-test relevance. Existing search-latency owner T-1132 remains.

SKU follow-up verifies T-1148 fixes: Targetprocess329months/BotMek9856months now
report unknown rather than false matches; FormReturn1user and PRO32 21users now
select explicitly matching SKU. Decimal CSP5.0/4.0 and Office2024/2019 work;
major-only5 still selects explicit4.0 (T-1168). Missing Office2021HomeBusiness
selects2024 with yearconflict; suite identity remains T-1153. Unknown/conflict is
recorded separately from evidence that the actual purchase meets the request.

## Feature interactions and new defect

[History](merged-history.txt), [initial board](task-board-initial.txt) and
[final board](task-board-final.txt) document merged-feature review and defect
deduplication. T-1105 narrows plan/suite scopes within the existing interpreter;
T-1148 extends the existing variant evidence scorer, preserving decimals and
explicit seats. Knowledge/cache/isolation/empty-audit fixes extend their existing
boundaries. T-1165 changes audit validation/capture only. T-1012 adds a single
integrated evaluator over existing ranking and metrics interfaces. No duplicate product
route, competing search widget or new licence-selection path was found.

Omitted as already owned: final metrics T-1155/T-1167 (T-1012 now merged), analytics
T-1013/T-1156, README/pitch T-1015/T-1157, genuine website T-1036, switches T-1107,
qualified identity T-1153/T-1144, translated suggestions T-1149, independent SKU
audit T-1125, search latency T-1132, major-version precision T-1168. Genuine site
observations/screenshot remain unavailable; no denied `/search/` acquisition was
automated and missing website evidence is never scored as zero quality.

Known minor defect, assigned to **T-1177** by lead1901 during this audit:
promotion badge conditions render raw JSON. Run bash scripts/demo.sh from a clean
checkout, search “astra linux”, inspect the first Astra card: “Акция” contains
`{"sku":"517991","price":3100,"oldprice":4200}`. The same happens with the full
index. [Clean screenshot](clean/live-02-official-01.png),
[full screenshot](live-02-official-01.png). Exact reproduction supplied to lead1900;
the now-open fix is excluded from new-defect submission lines. After final
list_tasks deduplication, no additional unowned defect remains.

## Final evaluator follow-up

After T-1012 merged, ran its real entry point on the independently verified full
feed/index, preserving all frozen queries/splits/labels and directing outputs
only into owned QA paths:

```sh
uv run --offline --no-sync python -m search.eval --split test --index data/index --feed data/feed.xml --latency-samples 10 --output docs/qa/2026-11-26-1501/current-metrics.md --json-output docs/qa/2026-11-26-1501/current-metrics.json
```

Exit0; [report](current-metrics.md), [original JSON](current-metrics.json) and
[log](eval-current.log). Exact source/input hashes travel with the report;
quality SHA256 `32acf9b1f348c013f0d3188d8f14454d022cf9ab7df9ca71214bf5fce00490c3`.
This new observation supersedes the initial missing-evaluator conclusion only;
the old missing-module log stays explicitly historical. Analytics/README/pitch
remain absent at this checked revision; shared reports were not modified.

| Current measured population | Hit@1 | Recall@4 | Intent | Empty | ≥4 |
| --- | --- | --- | --- | --- | --- |
| v1 frozen test,169rows (167answerable) | .964072 | .964072 | .946746 | 0 | 1 |
| Same rows,naive raw-offer substring | .119760 | .143713 | unavailable | .852071 | .029586 |
| Supplemental frozen challenge,70rows (62answerable) | .903226 | .903226 | .871429 | 0 | 1 |
| Genuine website test observations | unavailable | unavailable | unavailable | unavailable | unavailable |

All five numerical v1 engine thresholds pass with full metric coverage. Website
coverage remains0/169; superiority is explicitly blocked. No claim of beating
the website or complete AC-9/README consistency follows. Supplemental challenge
intent is .871429, below the primary .90 target; it is reported separately rather
than hidden. Strict fallback exclusion and missing-site nulls remain in effect.

Ten timing samples per endpoint: TestClient search p95=2479.57325ms and suggest
p95=10.100084ms. This includes route/JSON handling but no actual network; small
sample count/shared-runner scope limits precision. Independent 60/70-call
component benchmark above remains separate.

[Negative controls](evaluation-negative-controls.json): invalid split/sample
count each exit2. Explicit synthetic header-only custom corpus on the genuine
fixture rejects exit1 before creating any report. No inherited prior success or
empty-population quality claim. The empty CSV is audit input, not an evaluation
label/split change or a new project test.

## Reproduce the evidence

The Python/uv project remains unchanged. Host Python has Playwright/Chromium;
that host tooling is not a project dependency. In an approved browser execution
environment run:

```sh
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1501/capture_live.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1501/capture_version_refresh.py
uv run --offline --no-sync python docs/qa/2026-11-26-1501/summarize.py
bash scripts/check.sh
```

Use a new evidence directory for reruns; preserve these dated artifacts. Clean
run preceded the full-data copy; reproducing it requires a fresh clean checkout.
`copy_data.py` documents this handoff's independently supplied expectations and
source paths; it is not a promise that another workspace remains available.

## A1 review correction

The explainable-scoring row is **broken**, rather than missing: required matching,
intent, constraint, availability and known-price components are implemented and
recorded in N6. At the audited `5dd931f` revision, the remaining T-1168/T-1153
constraint-order/identity defects prevent full compliance. Only embedding/semantic
scoring is optional and absent. Recomputed ledger totals are **59 working,
7 broken, 20 missing** across the same 86 requirement names. This correction
changes classification and derived totals only; dated observations, screenshots,
quality reports and the distinction from later analytics availability are retained.

Correction validation: the ordinary [project check](check-review-correction.log)
passes ruff and 2,440 tests in 187.17 seconds (one existing upstream warning).
This check validates the correction tree; it does not replace the dated `5dd931f`
browser or full-catalogue evaluation observations.
