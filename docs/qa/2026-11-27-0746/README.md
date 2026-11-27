# T-1442 demo audit, 2026-11-27

Started from clean main `b48db30`. No product changes, tests, frozen labels,
shared reports or knowledge were edited. The first checkpoint is `89b9d9e`.
Current main was merged in three times, after T-1443, after T-1347 and after the
first agent-layer merges, and checked each time; see
[Post-merge replay and canonical check](#post-merge-replay-and-canonical-check).
The previous ledger is retained in [STATUS-before-T1442.txt](STATUS-before-T1442.txt).
Only SPEC sections 0–7 are normative; appended research is reference material.

The primary walkthrough uses the README's three commands: locked install,
build the genuine committed fixture, then `bash scripts/demo.sh`. A separate
`--smoke` run exits successfully without a listener. The fixture has 348 products
and 2,263 variants. Its metrics are explicitly fixture observations, not full-feed
quality evidence. Built-fixture scope labelling remains covered by T-1291.

The documented fetch script also succeeded. [Feed verification](feed-verification.json)
compares the downloaded ordinary file against independently supplied SHA256
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
The feed is the 2026-11-25 snapshot, downloaded 2026-11-27. The new consumer-owned
index was built into ignored `data/full-index`; it contains 12,538 products and
136,040 SKUs. Build elapsed 29.778 seconds, peak RSS 1,612,546,048 bytes. The
products hash is also the independently supplied
`f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`.
No measurement depends on another worker's workspace or symlink lifetime.

Each live walkthrough records 93 screenshots and 72 completed nonempty searches.
The cases include all ten organiser queries, fourteen AC-3 forms, server versus
software intent, versions/editions/term/capacity/OS/new-renewal, unfamiliar tasks,
unavailable identities, vendor exclusions, punctuation, nonsense, HTML-like text,
empty and whitespace-only input. Each reached result state is captured. Subsequent
flows change a licence, toggle site/smart for the same query, exercise all six
required prefixes plus one-character/empty/nonsense prefixes, select a suggestion
by keyboard, dismiss suggestions, resize to mobile, abort one search transport
deliberately and recover. Invalid HTTP inputs are recorded separately.

[capture_live.py](capture_live.py) starts the actual documented demo in a process
group and always reaps it in `finally`. Both completed reports record refused
connections after shutdown, no JS errors and no horizontal overflow. The full
run sets `SEARCH_INDEX_DIR=data/full-index` and `QA_FULL=1`; the fixture run uses
the default documented built index. QA blocks external image requests to exercise
offline placeholders; external image/product-page availability is unverified.
The browser's JSON observer records compact copies and returns the original parsed
objects unchanged. No search or website response was fabricated. Initial Chromium
launch inside the sandbox failed; the completed captures used approved execution.
That failed attempt was cleaned up and is not product-failure evidence.

Standalone flows use the actual evaluator/analytics, product evidence inspector,
directed knowledge browser and saved-session CLI. Outputs are under this owned
directory, leaving published reports unchanged. The session contains a constrained
CSP query, an absent vendor query and HTML-like input. CLI invalid-input runs
exercise unknown product, invalid relation type/split/iterations, empty saved query
and an analytics/catalogue mismatch. No invalid command's output is presented as
a valid report. Browser report captures cover all five analytics sections, expanded
source detail, mobile and the additional evidence pages. See [screens.md](screens.md)
and [summary.json](summary.json) for the screen inventory and SHA256 values.

The full component benchmark has 60 warmed suggestion calls (p95 14.384 ms) and
70 warmed searches (p95 953.707 ms). Cold calls are separate in [full-bench.json](full-bench.json).
This is shared-runner component timing, not a controlled production HTTP SLA.
The evaluator's three latency samples are diagnostic, not a robust HTTP p95 study.

Reviewed [first-parent history](merged-history.txt) since the previous audit,
including interactions between identity/vendor scope and exclusions, optical
measurements and versions, query terms and alternative selection, selected-SKU
explanations and discount refresh, quantity notes and saved export, and
catalogue/event/evaluation analytics. These extend existing public paths; no
competing search widget, route or duplicate product service was found. The new
context, events and compatibility helpers still await API assembly in open tasks;
their merged presence is not claimed as a working shopper flow.

Deduplication first used the [open task board](task-board.txt) at audit time and
was repeated against the [post-T-1443 board](task-board-after-T1443.txt). In between,
T-1218, T-1246, T-1275 and T-1433 were cancelled; every failure they covered still
has an open owner. Observed failures covered on the current board include compound
duration (T-1350/1374), licence negation (T-1357/1375), query/vendor/product
exclusions including `кроме` and unresolved negative qualifiers (T-1436 stack,
T-1233), unknown/conflicting SKU claims (T-1435 and source-evidence tasks),
four-family hardware diversity (T-1244), absent-year functional Office alternatives
(T-1237), source currency and display precision (T-1205/1419), selected
compatibility proof (T-1253), genuine site results and original server screenshot
(T-1036/1349), real event integration (T-1221), context integration (T-1217), and
final measured reports/docs (T-1155/1156/1157). They are intentionally excluded
from new defect lines.

Examples independently reproduced through the real demo: `AnyDesk на 1 год
6 месяцев` extracts 12 months; `КриптоПро CSP 5.0 без продления` requests renewal;
`коммутатор кроме D-Link` still returns D-Link; `365 не Family` still promotes
Family; `Microsoft 365 Business Standard для macOS` can have unknown selected-SKU
OS while appearing as a match. Positive controls show fractional `1,5 года`
extracting 18 months, absent Common Edition retained as unavailable identity,
Office 2021 retained as absent, and Dell server absence using honest fallback.
Four distinct product keys do not establish four distinct hardware model families.

One low-severity display defect was found after the initial replay: the
standalone product evidence report is 603px wide in a390px viewport. Its
unwrapped catalogue hash extends off screen. The main search UI and other
standalone report pages did not overflow. [Focused observation](inspector-mobile.json)
and [viewport screenshot](inspector-mobile-viewport.png) retain the actual clipped
hash and paired desktop control (1280px document at1280px viewport). Reproduce:
build the fixture, run `uv run --offline --no-sync python -m search.inspect_product
--index data/index --product-key group:22268 --format html --limit 6 --output
data/csp-inspection.html`, then open that file at390px width. The lead created
T-1445 from the blocked checkpoint report; it is open, so this defect is no longer
listed as a new DEFECT.

## Post-merge replay and canonical check

The second attempt ran on a different runner: 12 logical CPUs, 36 GiB, macOS
26.6.2 arm64, Python 3.15.0 (the replay above used Python 3.14.7). It merged
main after T-1443 (`1234d36`), after T-1347 (`12aa48a`) and after the first
agent-layer merges at `b4cad61` (`f503c8c`), and installed the updated lock
(pytest-xdist 3.8.0, execnet 2.1.2). [main-sync-after-T1443.log](main-sync-after-T1443.log)
lists all three merges with their runtime-hash comparisons against
[runtime-file-hashes.json](runtime-file-hashes.json). T-1443 and T-1347 changed
none of those 43 files. The third merge changed `src/search/api.py`, `baseline.py`,
`baseline_cache.py` (T-1367 public cache-error reason) and `web/index.html`
(T-1465 «Агентский подбор» link). It also added `src/search/agent/contracts.py`
(T-1447) and `src/search/platform_evidence.py` (T-1396), which nothing serves yet,
and SPEC F9/AC-14…AC-19 (T-1446). Only the screens those changes reach were walked
again; the earlier replay still describes every other screen.

The documented path was repeated: fixture build (348 products, 2,263 variants,
exit 0) then `bash scripts/demo.sh --smoke` (exit 0), after the first merge
([build](build-fixture-after-T1443.log), [smoke](smoke-after-T1443.log)) and on the
final HEAD ([build](build-fixture-after-T1465.log), [smoke](smoke-after-T1465.log)).
The `/search` and `/suggest` responses equal the recorded [smoke.log](smoke.log)
apart from checkout paths; the final landing page adds only the new link.
Without a built index the smoke ([output](smoke-no-build-after-T1443.log)) serves
the in-memory fixture under the label «Демонстрационная выборка фида (не полный
каталог)». `сервер` then leads with Микросервер DEPO Stream 1040C2X and three DEPO
Storm 3470E2A configurations instead of four INFERIT RS108 configurations. Both
paths are designed (`docs/architecture.md`), labelled honestly, and show the same
one-model top four that T-1244 owns.

[capture_post_merge.py](capture_post_merge.py) walked the real `scripts/demo.sh` on
the final HEAD and recorded [post-merge-observations.json](post-merge-observations.json)
and 14 screens (`post-*.png`, listed in [screens.md](screens.md)). The browser is
the runner's cached Chromium headless shell 1248, which the sandbox only lets run
single-process. Results:

- The landing page keeps the search form, live suggestions and the site/our
  toggle. It adds «Агентский подбор», reachable by keyboard (second Tab) and
  without overflow at 1280 px and 390 px.
- Following that link reaches the actual `/agent`, which returns HTTP 404 with
  `{"detail":"Not Found"}`, as does `/agent?q=сервер`. T-1465's submission named
  this gap; T-1458 owns the page.
- Site mode for `сервер` still says honestly that no saved snapshot exists
  (`unavailable_missing`). T-1367's change affects only invalid cached snapshots,
  which the fixture has none of.
- AC-18 known defects reproduce on the fixture:
  - `satra linux special edition` and `макс патрол epp` fall to unknown intent with
    only «Популярное» cards (T-1462).
  - `антивирус кроме Kaspersky`, and our own `антивирус, не касперский`, rank
    Kaspersky first with no exclusion understood (T-1436, T-1451/1453).
  - `сервер` repeats one server model (T-1244).
  - `Microsoft Office 2019` returns Office Standard 2019. AnyDesk and
    `anydesk лицензия на 1 год` select SKU 402265, a full one-year licence. So the
    Office false absence and the AnyDesk add-on were not reproduced with these
    wordings on the fixture; the full catalogue was not re-observed after the merge.
- Our own `агентский подбор` query gets only «Популярное» cards. Every smart
  search showed ≥4 distinct cards. There were no page errors, the server was reaped and the
  port refused afterwards.

`bash scripts/check.sh` ran unfiltered once per merge; [record_check.py](record_check.py)
summarises the logs:

| Run | HEAD | Exit | Tests passed | Pytest s | Wall s | Margin to 600 s | Archive test s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [after T-1443](check-after-T1443.json) | `1234d36` | 0 | 5271/5271 | 591.50 | 597.0 | 3.0 | 460.07 |
| [after T-1347](check-after-T1347.json) | `12aa48a` | 0 | 5322/5322 | 360.21 | 361.0 | 239.0 | 257.30 |
| [final HEAD](check-after-T1465.json) | `f503c8c` | 0 | 5496/5496 | 469.85 | 471.1 | 128.9 | 279.96 |

Ruff printed "All checks passed!" each time. Before the final run, one start
stopped after 0.3 s at Ruff E501 in this audit's own new capture script; the
docstring was wrapped and the check rerun from the start. Load averages sampled
right after the runs were 13.03/23.77/18.37, 10.50/25.25/26.41 and
42.75/33.70/27.29, with other agents working on the runner. T-1443 recorded
259.27 s wall and 162.74 s for the same archive test. That single test is the
critical path and its time varies widely, so the timeout margin is load-dependent.
T-1470, open at p0, owns check runtime (lead #5707), so this is not a new defect.

DEFECTS: none. Every failure observed in this audit is owned by an open task
listed in [the final board](task-board-final.txt) and in `docs/STATUS.md`.
