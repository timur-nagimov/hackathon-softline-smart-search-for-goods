# Demo audit T-1193, 2026-11-26

[Publication retry note](submission-retry.md): S-1209 timed out;the three
historical findings are now owned by T1235/T1236/T1237. They are not duplicated
in the retry summary. Original observations remain dated and unchanged.

Normative scope: SPEC §§0–7. Started with clean main `8803f7f`, installed with
`bash scripts/install.sh`, and exercised the product through its real
`bash scripts/demo.sh` entry. This task changes documentation and QA tools only;
no application, knowledge, fixture, evaluation label or test was authored.
The [previous requirement ledger](STATUS-before-T1193.txt) is explicitly historical.

The [current ledger](../../STATUS.md) derives all 86 requirement rows from the
observations below. Its generator rejects incomplete CLI/browser runs, a failing
check, mutated frozen inputs and empty semantic controls. It never carries
forward the previous audit's success text.

## Actual demo observations

| One-shot replay | Screens | Evidence scope |
| --- | ---: | --- |
| [Clean checkout](clean/live-observations.json) | 81 | Genuine348-product fixture;60nonempty smart searches |
| [Owned full catalogue](live-observations.json) | 93 | Genuine12538products/136040variants;72nonempty smart searches |
| [SKU/vendor controls](version-refresh.json) | 20 | Version/year/term/users/OS/renewal;5hardware vendors |
| [Composition](ime-observations.json) | 2 | Synthetic DOM composition events;not physical keyboard coverage |
| [Standalone analytics](report-observations.json) | 14 | Published/current five sections,expanded evidence,mobile |
| [Measured identity regression](identity-regression/version-refresh.json) | 5 | Recovered/no-edition/exact/unavailable controls and fresh brand typo |
| [Late-main frontend refresh](late-main/version-refresh.json) | 5 | Actual rendered understanding and all three defect controls after T1184 |

All220screens have query/mode/dimensions in [the screen manifest](screens.md)
and SHA256 in [the structural summary](observation-summary.json). The162recorded
nonempty smart-search responses each contain at least four distinct real cards
with sections and explanations. This proves cardinality, not relevance or SKU
suitability. [Semantic controls](semantic-observations.json) independently check
all ten organiser targets on fixture and full data; empty observations fail.
The structural summary includes empty,truncated and emptied-card controls.

The walkthrough covers all organiser queries and fourteen AC3 forms, complete
server versus software intents, notebook/switch/task queries, unknown editions,
version/year/term/users/device/OS/renewal constraints, nonsense/empty/whitespace,
HTML-like and quote/operator input, licence changes,same-query site/smart
toggle,six required prefixes,one character,keyboard selection,mobile/Escape,
forced transport failure and recovery. Twelve fresh interaction inputs add
numeric/year spans before corrected edition markers,a product-name preposition
before a separate sourced OS clause,licence-qualified Office/AnyDesk/FineReader
families and additional hardware/task values. No HTML execution occurred.

All completed browser runs report zero JavaScript errors/horizontal overflow.
Each bounded script closes Chromium,terminates/reaps the actual demo server,
and verifies that its port refuses connections(errno61). No server remains.
Chromium requires macOS Mach-port access denied in the sandbox, so browser runs
used approved execution. Initial failed launches saved no screenshots and are
not product failures. The browser uses existing host Playwright rather than
changing the project lock. External image/page requests are blocked to exercise
offline placeholders; external image loading and store landing pages remain
unverified. No website search acquisition or bypass is performed.

The primary UI capture transparently records a compact copy of JSON parsed by
the real UI and returns the original object unchanged. It preserves the actual
selected original variant; it substitutes neither responses nor a second search.

## Source fidelity and CLI evidence

[Copy verification](data-verification.json) records independently expected
hashes from lead2095 before use. Lead2085's predecessor workspace disappeared;
the lead recovered and independently verified a new ordinary flat backup at
`lead-e2-a1009/.review/full-data`. The audit then copied four dereferenced files
into owned ignored `data/feed.xml` and `data/index/`, checked all expected hashes,
SQLite integrity and12538FTS rows. It no longer depends on the producer's lifetime.
Producer provenance:T1012 completed build81.159s,136040variants;original feed
2026-11-25. This is a supplied snapshot,not a new catalogue download.

[Frozen inputs](frozen-inputs.json) cover runtime,frontend,knowledge,evaluation,
fixture,lock and published reports. [The summary](observation-summary.json)
rechecks the four raw/index hashes after observations. Frozen labels were not
tuned or edited. A new build writes to a separate ignored output directory.

[Exact CLI commands,exits,timing and artifact hashes](cli-observations.json):
fixture/full builds,demo smoke/custom port,evaluator,analytics,catalogue audit,
financial model,README consistency and full benchmark. Invalid port returns2,
empty evaluation1,invalid split2,and mismatched analytics2 with no success
outputs. Shared `reports/` and README are unchanged.
The real full build takes33.39s with1612169216peakRSSbytes,below10min/2GB.

[Current measured quality](current-metrics.md),[JSON](current-metrics.json) and
[component benchmark](full-bench.json) are separate dated outputs. Website
observations remain unavailable; no website superiority is claimed. Primary
test and supplemental challenge populations,answerable denominators,fallback
exclusion and measured intent are explicit. Timing is from a shared runner:
component timings are in-process,and TestClient timings include routing/JSON
but no physical network. Other workers and this audit's checks can contend for
resources; these timings are not a controlled hardware comparison.

| Current measured population | Hit@1 | Recall@4 | Intent accuracy | Empty | At least4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Primary v1/test169,167answerable | .958084 | .958084 | .946746 | 0 | 1 |
| Same rows,raw-offer substring | .119760 | .143713 | unavailable | .852071 | .029586 |
| Supplemental challenge70,62answerable | .903226 | .903226 | .871429 | 0 | 1 |
| Genuine website | unavailable | unavailable | unavailable | unavailable | unavailable |

Primary relevance is lower than the previous dated audit's .964072:
[one changed typo case](quality-comparison.json). The query and split-manifest
hashes are unchanged. Supplemental challenge intent remains below the primary
.90target and is reported separately. Current quality SHA256 is
`a14c918cec0d0f551af6216928412f972fa61b50c388d95e6511bf9ec00404be`;
different code/provenance paths mean this is not the published report's hash.
Full component suggest p95=17.668ms,cold21774.349ms;searchp95=1548.519ms.
Ten actual TestClient samples per route give searchp95=4462.605ms,
suggestp95=15.528ms;no physical-network p95 is claimed.

[Current analytics](current-analytics.html) uses the new measured artifact and
current generator. [Published analytics](../../../reports/analytics.html) is an
older pinned artifact awaiting final T1156 regeneration. Both were viewed with
their provenance intact. New intent accuracy/coverage/intent-only failure rows
come from T1191. Distributions describe the labelled corpus,not customer demand.
Financial figures are explicit scenarios based on catalogue price proxies,
500searches/day,40%failures and5–10%conversion; no observed revenue uplift.

## Merged interactions and defect deduplication

[New first-parent history](merged-history.txt) and [changed paths](merged-stat.txt)
were reviewed since the previous T1181 audit. T1188 reuses parsed purchase-clause
handling for existing sourced absent-family alternatives. T1191 extends the
single analytics generator with measured intent failures/coverage. T1153 adds
one unavailable-identity gate before lexical/FTS selection and preserves
edition context across numeric/year spans and separate platform clauses.
The T1185 badge-date/freshness fix was already present in the audit baseline
but stale in the older ledger; [fresh API observations](known-owned-gaps.json)
confirm source date2026-11-25. No duplicate route,search widget,renderer or
variant selector was found.

The merged identity guard passes corrected CommonEdition and unavailable
Office-year controls: no contradictory strict product. Three new interactions
remain,with reproduction/source witnesses:

1. [Existing edition typo](identity-finding.md): the missing-identity gate
   falsely blocks recovery of a mistyped brand,with measured relevance loss.
2. [Router category](router-finding.md): `маршрутизатор` marks expansion modules
   as relevant near the top despite available complete routers.
3. [Absent Office edition alternatives](alternative-finding.md): the correct
   unavailable-identity guard also drops the sourced Office family alternatives.

[The final open board](task-board-final.txt) excludes already owned gaps:
T1036 genuine site/screenshot;T1107 vendor-prefixed switch identities;T1125
independent SKU suitability;T1132 latency;T1149
translated suggestions;T1183 fractional years;
T1189 absent hardware vendor;T1190 selected-variant own-discount;T1155–57 final
evaluation,analytics and pitch/README;T1199 benchmark provenance;T1202
catalogue-relation observation dates;T1204 transferable recommendation purchase
terms;T1205 selected suggestion currency;T1206 refreshed selected-SKU reasons.
New feature tools,encoding/concurrent HTTP and development-set audit tasks do
not own the three new production findings. The submission
lists only findings not already covered by an open task at submission.
The [last submission-time board check](task-board-submission.txt) confirms no
open task owns these three findings;new Q&A curation is formally T1213.

## Late-main integration, separately dated

After the completed snapshot,T1144 and T1184 merged as main969bf86. The task
branch merged that revision;[integration hashes](late-integration.json) prove
that only `web/app.js` changed among the original frozen runtime/input files.
The rest of the upstream diff is tests/docs. Backend,knowledge,full source,
frozen labels and reports are identical. Lead2166 explicitly requested keeping
the completed dated audit and measurements scoped,without a full QA rerun solely
for these merges. Original screenshots/hashes are preserved unchanged.

[Five fresh actual-demo screens](late-main/version-refresh.json) record the
rendered understanding text after integration. The T1184 metadata presentation
issue is now fixed. Existing-edition typo recovery,router-module relevance and
absent-Office-edition alternatives remain broken in this integrated UI.
All five calls have >=4 genuine cards,no JS errors/overflow and a reaped server.
The [integrated full check](check-late-main.log) passes Ruff+2944tests/337.16s
with one existing upstream warning. [Final validation](final-validation.json)
checks all86status rows,220PNG files,local links,JSON parsing,source hashes and
the owned-path delta against merged main.
The [earlier open board](task-board-before-late-main.txt) is preserved separately;
T1184/T1144 are now merged,not open defects. Quantitative outputs remain the
earlier fixed backend measurement,not a remeasured quality artifact under a new
head or an assertion of full frontend screenshot equality.

The late organizer clarification in standing2172 prioritizes functional search,
honest alternatives and source fidelity. Its broader family-level wording remains for the
lead's formal spec/contract curation;this ledger covers the named SPEC0–7
snapshot and preserves its existing tests/labels.

## Validation and reproduction

[Main merge](merge-main.log) reports already up to date. [Final check](check-final.log)
passes Ruff+2919tests/287.73s,with one existing Starlette/httpx warning,on fixed
runtime/data. Final broad Ruff and scope validation include the completed QA
tools/docs;the audit adds no application/test source. [Initial check](check-initial.log) passed
2919tests/261.22s,but is preliminary because ignored full data was installed
during it;the later fixed-input check supersedes it. Python source/data hashes
must remain unchanged before claiming current equality. No tests were added,
altered,skipped or removed under this audit's explicit contract exception.

Run audit harnesses from a new dated QA directory to preserve these observations:

```text
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1636/capture_live.py
uv run --offline --no-sync python docs/qa/2026-11-26-1636/run_cli.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1636/capture_version_refresh.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1636/capture_ime.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1636/capture_reports.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1636/capture_identity_regression.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1636/capture_late_main.py
uv run --offline --no-sync python docs/qa/2026-11-26-1636/inspect_known_gaps.py
uv run --offline --no-sync python docs/qa/2026-11-26-1636/inspect_alternative_interaction.py
uv run --offline --no-sync python docs/qa/2026-11-26-1636/inspect_observations.py
uv run --offline --no-sync python docs/qa/2026-11-26-1636/summarize.py
bash scripts/check.sh > docs/qa/2026-11-26-1636/check-retry.log 2>&1
uv run --offline --no-sync python docs/qa/2026-11-26-1636/write_status.py
```

Clean mode uses `QA_CLEAN=1` and requires a fresh checkout without an ignored
full index. Obtain a current independent handoff before any full rerun;the old
producer path is not promised permanent. Capture the source/knowledge/lock
hashes before measuring,and repeat after any runtime change.
