# Demo check: 2026-11-26

Task T-1027. Started from a clean checkout of main product revision
`f4e5df38fe84da95470e3c95e1cf1777084bf7a2`, on its assigned branch.
After merging main `2a4955c0392727b27a6c226552f69116c77e8800`, final checked HEAD is
`06a3546d7d7425a99b5719aea6a99ca29fec4327`, **2026-11-26 12:19 UTC**.
The browser/CLI probes were repeated at this revision; exact capture timestamps
are in [demo-observations.json](demo-observations.json).
[STATUS.md](../../STATUS.md) classifies every SPEC §§0–7 requirement.

## Entry points and results

`bash scripts/install.sh` succeeds using the committed uv lock (31 packages
already installed). `bash scripts/check.sh` passes ruff and all **149 tests
in 9.32s** initially, then **173 passed in 4.96s** after the required main merge,
Python 3.15.0. `bash scripts/demo.sh --smoke` prints HTTP/1.0 200 OK
and the landing HTML once and exits. The smoke result is not a search API check.
Invalid `--port not-a-port` exits 2 with a clear argparse explanation.

Started the actual script with `--host 127.0.0.1 --port 0`, read its reported
ephemeral URL, and used Playwright Chromium to navigate. The process group was
terminated and reaped in a finally block; no server remains running. The initial
headless-browser attempt failed because the sandbox denied macOS Mach registration.
The authorized escalation then captured the real local pages successfully.
No website search URL was requested; all browser traffic was loopback.

## Screen inventory

| Capture | Navigation / viewport | Observed screen |
| --- | --- | --- |
| [01 landing](01-landing-desktop.png) | `/`, 1280×900 | Russian project landing with future scenario; no search box, buttons, cards or toggle. |
| [02 root query](02-root-query-ignored.png) | `/?q=сервер`, desktop | Same landing; query ignored. |
| [03 search](03-search-server-404.png) | `/search?q=сервер`, desktop | Actual HTTP 404 error page. |
| [04 suggestions](04-suggest-prefix-404.png) | `/suggest?q=аст`, desktop | Actual HTTP 404 error page. |
| [05 empty search](05-search-empty-404.png) | `/search?q=`, desktop | Same 404 for empty input. |
| [06 invalid search](06-search-invalid-404.png) | `/search?q=жжж-91827?!`, desktop | Same 404 for novel gibberish. |
| [07 unknown path](07-unknown-route-404.png) | `/not-a-real-route`, desktop | Expected 404 for a nonexistent route. |
| [08 mobile landing](08-landing-mobile.png) | `/`, 390×844 viewport, full-page capture | Landing text wraps and remains readable; still no search controls. |

These are browser screenshots of this checkout, not mockups and not the missing
genuine Softline server-before evidence. Only the landing and shared error screen
exist. There is no result/detail/variant/recommendation/analytics screen to capture.
The desktop landing, error state and mobile capture were visually inspected.

## Flow and input coverage

The UI cannot accept a query. To make the missing routes independently observable,
the browser request client sent **55 probes**, retaining status/content/body in
[demo-observations.json](demo-observations.json). Every search/suggest probe returned
404, including:

- All ten organiser queries from SPEC §1.2, all fourteen AC-3 phenomenon cases,
  and all seven AC-2 hardware/software distinctions.
- Category and task inputs: ноутбук, коммутатор, офис на 10 человек на линуксе.
- Novel licence cases: renewal of CSP 5.0 on 17 devices for two years, and Office
  2024 for three users. No SKU/price/constraint behavior could be inspected.
- Novel keyboard product, mixed-script `мicrosoft office`, `жжж-91827?!`, recipe,
  empty/whitespace, HTML-like text; no results or fallback products exist.
- All six AC-8 prefixes, one character, empty and symbol-only prefixes; no grouped
  suggestions, prices or images exist.
- Missing q on both routes and repeated q parameters; 404 rather than API validation.

Exact-match/licence selection, four-card fallback, Astra upsell, Office alternatives,
safe promo/comparison badges and same-query baseline toggle all stop at the missing
search controls/routes. They are missing flows, not successful checks. No genuine
website baseline, promo or competitor claim was manufactured to fill the screens.

The real one-shot commands for build/evaluation/benchmark/analytics all exit 1 with
“No module named …”. See [cli-observations.json](cli-observations.json), which also
records successful fixture XML validation and baseline CLI help. No report is
generated and no quality/timing/financial result can be inferred. Genuine manually
saved website HTML was unavailable, so its selector behavior cannot be verified.

## Data verification

Independently parsed and hashed the committed fixture: 2,263 offers, 337 categories,
4,213,999 bytes, SHA256
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`,
matching provenance. Parsed the frozen CSV: 635 rows, dev 466 / test 169, SHA256
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`.
The passing suite checks data contracts, generator freezing and baseline safety;
those are distinct from an implemented search engine or measured catalogue quality.

At **12:18 UTC**, `bash scripts/fetch_data.sh` successfully downloaded and validated
the original 291,988,701-byte source: **136,040 offers / 9,311 categories**, SHA256
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
The initial sandbox attempt failed its TLS connection; authorized outside-sandbox
retry succeeded. The real fixture CLI then regenerated into an ignored temporary
directory: fixture bytes and the complete provenance matched the committed versions,
including 204 empty leaves and 12,589 placeholder parameters removed. Temporary
outputs were cleaned; original downloaded feed remains ignored. This is reproducible
generator behavior, not an independent production-parser or scope-audit implementation.

The frozen corpus command also succeeded against the actual source:

```bash
uv run --offline --no-sync python scripts/generate_queries.py --check --catalog data/feed.xml
```

It verified 635 queries/dev 466/test 169 with the original frozen SHA unchanged.
See [full-feed observations](full-feed-observations.json) and
[one-shot replay helper](verify_feed.py). No full-feed index was built, because
the production build module is missing; no index memory/latency figure is implied.

Final main merge includes T-1026's independent actual-XML scope/ancestry/membership
and corruption audit, T-1016's unavailable-evidence inventory, and T-1024's supplemental
challenge/intent-label audit. All their tests pass in the 173-test check. Storage
scope is 43 equipment rows plus eight options. The challenge command verifies
70 frozen rows; raw v1 labels remain unchanged and supplemental/audited scores must
be separately named. Product/year relevance does not prove selected-SKU compliance.

## History and defect deduplication

Reviewed first-parent changes since ledger revision `9bad5ea`: merged T-1002,
T-1004, T-1005, T-1019 and T-1006. Fixture, corpus and recommendation IDs align under
their static checks. The baseline importer preserves unavailable/mapping evidence;
recommendation data distinguishes task templates from certified compatibility.
No second search UI or conflicting runtime feature exists yet. Also reviewed final
main merges T-1026 (`f1d416a`), T-1016 (`2b7f92e`) and T-1024 (`2a4955c`): these add
audits and frozen evidence, not a search engine. T-1016's explicit missing inventory
does not become website search results.

Called `list_tasks` and read T-1016/T-1024/T-1026 contracts during the check.
Missing build/interpretation/ranking/recommendation/suggestion/eval/analytics/API/
pitch/README are already covered by **T-1007 through T-1015**. Missing genuine
website responses/screenshot/selectors are covered by new **T-1036** (externally
blocked), following the merged T-1016 inventory. **T-1024** and **T-1026** now merge
and pass: supplemental held-out coverage/intent audit and independent XML fixture
audit. Final board also assigns commercial refresh **T-1029**, selected-SKU compliance
**T-1035**, UI **T-1037** and pure metrics **T-1038**. These pending tasks are excluded
from new-defect submission as required. T-1007/T-1008 are merging/submitted on the
board, but absent in the actual checked main `2a4955c`; no runtime success is inferred.

**DEFECTS: none** — no newly uncovered, unassigned defect; product remains incomplete.

## Reproduction

No product dependencies or tests were added for this audit. The capture helper
needs an independently installed Python Playwright plus its Chromium browser.
On this runner, the successful command was:

```bash
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1207/capture_demo.py
uv run --offline --no-sync python docs/qa/2026-11-26-1207/probe_cli.py
```

On another machine choose the Python/browser installation there. The helper starts
and stops the real script itself, uses a fresh port, and overwrites this dated
capture directory, so preserve original evidence before a later run. It accesses
only the local product and writes no genuine external baseline. Runtime feed/index
and dependency caches remain ignored. T-1027 changes only `docs/STATUS.md` and
`docs/qa/**`; `scripts/demo.sh` needed no change. No tests or shared wiring added.
