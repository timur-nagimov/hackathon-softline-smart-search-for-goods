# T-1442 demo audit, 2026-11-27

Started from clean main `b48db30`. No product changes, tests, frozen labels,
shared reports or knowledge were edited. The first checkpoint is `89b9d9e`.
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

Deduplication uses the live [open task board](task-board.txt). Observed failures
already covered there include compound duration (T-1350/1374), licence negation
(T-1357), query/vendor/product exclusions (T-1218/1436/1233), unknown/conflicting
SKU claims (T-1433/1435 and source-evidence tasks), four-family hardware diversity
(T-1244), absent-year functional Office alternatives (T-1237), source currency and
display precision (T-1205/1419), selected compatibility proof (T-1253/1246), genuine
site results and original server screenshot (T-1036), real event integration
(T-1221), context integration (T-1217), and final measured reports/docs
(T-1155/1156/1157/1275). They are intentionally excluded from new defect lines.

Examples independently reproduced through the real demo: `AnyDesk на 1 год
6 месяцев` extracts 12 months; `КриптоПро CSP 5.0 без продления` requests renewal;
`коммутатор кроме D-Link` still returns D-Link; `365 не Family` still promotes
Family; `Microsoft 365 Business Standard для macOS` can have unknown selected-SKU
OS while appearing as a match. Positive controls show fractional `1,5 года`
extracting 18 months, absent Common Edition retained as unavailable identity,
Office 2021 retained as absent, and Dell server absence using honest fallback.
Four distinct product keys do not establish four distinct hardware model families.

One uncovered low-severity display defect was found after the initial replay:
the standalone product evidence report is 603px wide in a390px viewport. Its
unwrapped catalogue hash extends off screen. The main search UI and other
standalone report pages did not overflow. [Focused observation](inspector-mobile.json)
and [viewport screenshot](inspector-mobile-viewport.png) retain the actual clipped
hash and paired desktop control (1280px document at1280px viewport). `search`
and the open task board contained no current task covering inspector layout;
Unicode, monetary and saved-session audits cover different behavior.

DEFECT: Low — standalone product evidence HTML overflows narrow screens: build the
fixture, run `uv run --offline --no-sync python -m search.inspect_product --index
data/index --product-key group:22268 --format html --limit 6 --output
data/csp-inspection.html`, then open that file at390px width. The unwrapped
products.json SHA256 is clipped and document width becomes603px. The1280px
desktop control fits. Evidence: inspector-mobile.json and inspector-mobile-viewport.png.

The canonical full check is deferred until T-1443 merges, as lead rule #5525
requires: current main's full suite exceeds the hub's 600-second timeout. No
filtered check, skipped test or check-script edit was used to bypass that blocker.
This audit is a reviewable checkpoint and is not yet submitted as complete.
