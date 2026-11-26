# T-1181 demo audit, 2026-11-26

Scope: SPEC.md §§0–7, audit contract `.agflow/run/task.md`. Only STATUS and
this QA directory are authored; product source, tests, frozen inputs and shared
reports are preserved. The preceding ledger is explicitly historical in
[STATUS-before-T1181.txt](STATUS-before-T1181.txt).

Started from clean main `e72694f`. [Locked install](install.log) succeeded.
The first [real demo replay](clean/live-observations.json) used the genuine
348-product fixture before any ignored index was installed: 81 screenshots,
60 nonempty UI searches, at least four distinct explained cards each, zero
JavaScript errors or horizontal overflow. This is a structural walkthrough,
not a claim that every card satisfies every query constraint.

Playwright uses existing host tooling, outside the project dependency lock.
macOS sandbox denied Chromium's Mach-port registration; approved browser
execution was used. The bounded script starts actual `scripts/demo.sh`, captures
screens, closes Chromium, terminates/reaps its server and verifies the port is
closed (errno 61). External image requests are blocked by QA to exercise the
offline placeholder; successful external loading or linked store pages are not
claimed. No store search acquisition or robots/captcha bypass is performed.

The clean walkthrough covers all ten organiser queries, fourteen AC-3 forms,
hardware/software server intents, laptop/switch/task inputs, novel explicit
identities and constraints, wrong/empty/whitespace/HTML-like input, licence
changes, same-query site-unavailable/smart restoration, six required prefixes,
first character, keyboard selection, mobile/Escape, forced transport error and
recovery. Merged promotion badges now render readable text with source/date.

Full-data measurements use the independent manifest supplied by lead message
1967; `copy_data.py` records its four expected hashes before any use. The source
is the active lead's ordinary durable full-data backup; owned dereferenced
copies remove dependence on that workspace's lifetime. The original feed is
dated 2026-11-25. Raw files/index remain ignored under data/.

Audit scripts are one-shot observation tools, not project tests. `run_cli.py`
directs new evaluator/analytics/benchmark outputs here instead of overwriting
shared reports. Historical published report provenance remains distinct from
new runtime observations.

## Completed observations

Committed the clean checkpoint as `72fe480`, then full observations as `04cd937`.
Merged `origin/main d2a8c39` as `87e88a2`: only upstream pitch wording and its
documentation regression changed. The measured runtime, knowledge, lock and
frozen evaluation files remain unchanged by that merge. T-1180 now explicitly
distinguishes extracted requirements from unverified SKU suitability.
Main then merged T-1182 during validation. Integrated36a2919 asf56126e, refreshed
the full81-screen walkthrough and2composition screens, and repeated the entire
check. All32 evaluator artifacts/backend measurements are unchanged by that
frontend-only fix. Earlier captures are explicitly historical.

| Replay | Screens | Scope |
| --- | ---: | --- |
| [Clean fixture](clean/live-observations.json) | 81 | 348products;60nonempty searches |
| [Owned full catalogue](live-observations.json) | 81 | 12538products/136040SKUs;60nonempty searches |
| [SKU/vendor controls](version-refresh.json) | 20 | Literal/major versions, years, term/users/OS/renewal, five hardware vendors |
| [Analytics](report-observations.json) | 14 | Published/current five sections, expanded source detail, mobile |
| [Composition](ime-observations.json) | 2 | Synthetic DOM events through actual demo, not physical keyboard coverage |

All **198 completed screenshots** have [query/mode/file/dimension mappings](screens.md)
and SHA256 in [the current summary](observation-summary.json). Normal search,
SKU and report replays have no JavaScript errors or horizontal overflow. Every
completed nonempty search has at least four distinct explained catalogue cards.
All bounded demo processes were terminated/reaped and every port check refused
connection (errno61); every browser was closed. No server remains running.

The first two full captures hit Chromium's inspector-body cache limit on a
large genuine antivirus response. Their [120 archived screens](preliminary-screens.md),
logs and partial JSON remain explicitly preliminary, with cleanup verified.
Increasing the inspector buffer did not solve it. The completed replay uses a
transparent `Response.json` observer: it records a compact copy of the actual
UI-parsed response, preserving the selected original variant, and returns the
original object unchanged. It neither substitutes results nor makes a second
search request. The failures belong to observation tooling, not a product
failure or acceptance claim. Empty, truncated and emptied-card controls in the
summary cannot pass; both partial replays are classified incomplete.
An additional83 completed pre-IME-merge screens are [archived separately](historical-screens.md),
including the original negative composition case. All401 saved PNGs have hashes.
The final IME capture blocks external images like the primary walkthrough. The
initial archived IME run did not restrict image fetches and makes no external
image-availability or website-baseline acquisition claim.

## Current CLI and measurements

[Exact commands/exits/artifact hashes](cli-observations.json),
[evaluator report](current-metrics.md), [JSON](current-metrics.json),
[new standalone analytics](current-analytics.html), [benchmark](full-bench.json).
Shared reports/README were read and checked, never overwritten.

Fresh full build: **33.23s**, **1598324736 peak RSS bytes**,12538products/136040SKUs,
below SPEC's ten-minute/two-GB limits. Fixture build, smoke/custom port,
catalogue/effect, evaluator, analyst generator and README `--check` all exit0.
Bad port exits2; empty custom evaluation exits1; invalid split and mismatched
analytics index each exit2, without success outputs. Frozen labels are unchanged.

| Measured population | Hit@1 | Recall@4 | Intent accuracy | Empty | ≥4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| v1/test169 (167answerable), engine | .964072 | .964072 | .946746 | 0 | 1 |
| Same rows, raw-offer substring | .119760 | .143713 | unavailable | .852071 | .029586 |
| Supplemental challenge70 (62answerable), engine | .903226 | .903226 | .871429 | 0 | 1 |
| Genuine website | unavailable | unavailable | unavailable | unavailable | unavailable |

Website0/169 remains unavailable; superiority is blocked. Challenge intent
fails the primary .90 target and is shown separately. Current quality SHA256:
`a3c114dd83e076cadec7551de5ecd93bbc4442ae6450d0b26253b31e736e2b0d`.
Absolute source paths/code hashes make this a distinct artifact from published
runtime `e2db485`; no cross-workspace hash-equality claim is made. README/report
consistency passes for its explicitly pinned published measurements, not an
automatic claim that later runtime fixes were measured there.

Full component benchmark:60suggestcalls/p95 **13.555ms**, cold18460.406ms;
70searchcalls/p951432.147ms. Ten TestClient samples/route from evaluator:
searchp958651.542ms,suggest13.074ms. Shared runner/load and different query
populations limit timing comparisons; TestClient includes routing/JSON but no
actual network. These do not establish physical-device performance.

All five analyst sections render in both reports. Current distributions refer
to the labelled corpus, not customer demand. Measured failure cases and natural
query coverage are scoped; unavailable website observations stay unavailable.
The financial model uses55771positive prices/80269unknown, mean404346.84RUB and
median63100RUB as catalogue basket proxies.500searches/day,40%failures,5–10%
conversion and recovery fractions are assumptions, not measured revenue uplift.

## Merged interactions and defect deduplication

[First-parent history](merged-history-final.txt) and [all-task board](task-board-final.txt).
T-1168 extends the existing variant comparator: major5 now matches5.0; literal
4.0/5.0 and year controls remain distinct. T-1177 improves the existing badge
renderer with readable conditions and retained source/date/SKU guards. T-1167
tightens the baseline adapter's collector validation. T-1013 consumes existing
catalogue/effect/evaluator contracts in one standalone report; T-1015 uses one
generated README metrics block. T-1180 corrects the pitch's unknown-suitability
cue. No duplicate router/search widget/renderer/selector was found.
T-1182 extends the existing input/debounce handlers with composition guards and
stale-response invalidation; ordinary input/licence/keyboard flows still pass
in the refreshed full replay.

Excluded as already owned: T-1036 genuine website/screenshot; T-1153 unresolved
identity; T-1107 vendor-prefixed *catalogue switch-name* coverage; T-1144 retrieval
audit; T-1149 translated suggestions; T-1125 selected-SKU audit; T-1132 latency;
T-1155–1157 final reports/docs. T-1182 composition is now merged and passes
its fresh control: zero interim requests, exactly one committed request.
Owners T-1183 fractional
query years, T-1184 future internal identity metadata display and T-1185 badge
source dates/promo freshness are also excluded. [Fresh real fixture API controls](known-owned-gaps.json)
reproduce1.5/0.5years→60months plus invented version and feed date2026-11-25→
request day2026-11-26. [Current synthetic composition events](ime-observations.json)
confirm the merged fix; the original interim-request failure is historical.

One new finding was assigned **T-1189** by the lead during final deduplication:
start `bash scripts/demo.sh`, search **сервер Dell**.
Full index returns INFERIT servers as relevant “По намерению”; clean fixture
returns DEPO. Dell is a genuine vendor (33 catalogue products), but no complete
Dell server is in the semantic scope. The query's unsupported vendor is silently
dropped instead of being explained with honest alternative/fallback labels.
[Actual screenshot](refresh-16.png), [source/vendor controls](semantic-observations.json).
Available DEPO/INFERIT server, Lenovo laptop and D-Link switch controls preserve
the requested vendor. This differs from T-1107's missing switch identities and
T-1153's sourced qualified software family/edition boundary.
[Direct independent XML enumeration](dell-source-witness.json) retains all33Dell
offers and all22 raw Rack/micro-server offers across vendors: no complete Dell
server appears in either set. This control does not reuse search/understanding
filters. T-1190 also now owns own-discount presentation after variant changes.
Both are excluded from new-defect submission lines; **no unowned defects remain**.

## Reproduce

Host Playwright/Chromium was already installed, not added to project dependencies.
For the same owned full-data inputs and an approved browser environment:

```sh
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1538/capture_live.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1538/capture_version_refresh.py
uv run --offline --no-sync python docs/qa/2026-11-26-1538/run_cli.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1538/capture_reports.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1538/capture_ime.py
uv run --offline --no-sync python docs/qa/2026-11-26-1538/inspect_observations.py
uv run --offline --no-sync python docs/qa/2026-11-26-1538/inspect_known_gaps.py
uv run --offline --no-sync python docs/qa/2026-11-26-1538/summarize.py
uv run --offline --no-sync python docs/qa/2026-11-26-1538/write_status.py
bash scripts/check.sh
```

Use a new evidence directory for later reruns, retaining this dated audit.
`QA_CLEAN=1` selects clean output only; reproducing clean data scope requires
a genuinely fresh checkout without ignored data. `copy_data.py` records the
independent lead1967 manifest and source used here; that path is not promised
permanent. Obtain a current durable handoff before another measurement.

## Final validation

The [pre-IME check](check-before-ime-merge.log) on7a0130e passed2458tests/196.50s.
The [final post-IME check](check-final.log) on the fixed f56126e integration
passes ruff and **2460 tests in216.03s**, with one existing upstream warning.
Backend/knowledge/data hashes remain unchanged. After that run, QA-only image
isolation was tightened for the final2IME screens and a direct XML inventory
witness was added; those audit tools ran successfully and ruff passed. No
application or test source was authored. [Earlier verification](review-verification.log)
covers its pre-IME snapshot; [final verification](review-verification-after-ime.log)
covers all32 evaluator artifacts,401PNG hashes,86requirement rows and ownership.
