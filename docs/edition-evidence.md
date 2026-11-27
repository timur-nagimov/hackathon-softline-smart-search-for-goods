# Selected-SKU edition evidence

`search.edition_evidence.edition_status(requested, fields, identity_title="")`
returns `match`, `conflict` or `unknown`. The caller supplies an already interpreted
edition label and an ordered sequence of **original selected-SKU edition parameter
strings**, including repeated values. The optional title is the selected SKU's
identity title, with compatibility targets removed by the caller. No inputs are
mutated. This helper does not interpret queries or select a SKU.

An unambiguous positive label can confirm the requirement. Comparison uses the
existing normalizer, so case, whitespace and Unicode normalization are handled
consistently. The requested label is generic; it need not be Special/Common or a
known vendor's edition. Other `<word> Edition` labels preserve the existing
bounded vocabulary and can supply conflicting evidence. No label translation,
abbreviation expansion or vendor knowledge is invented.

The helper inspects original punctuation before normalizing clauses. Bounded
RU/EN negatives such as `not`, `не`, `excluded` and `unsupported` never establish
positive evidence. Repeated positive/negative assertions and multiple positive
edition labels remain unknown. Quoted mentions, `not only` / `не только`, and
explicit upgrade/transition language also remain unknown. This is deliberately
bounded evidence parsing, not universal natural-language understanding.
Semicolons, sentence punctuation, newlines and contrast words bound clauses;
periods between digits stay inside dotted versions, including `v1.8` and `12.4.1`.
Commas, colons and brackets retain attached qualifiers such as
`Special Edition (unsupported)`. A negative belonging to an independently
separated clause without an edition label does not negate a later label.
However, a trailing negative or uncertainty clause after observed edition
evidence makes the outcome unknown: `Special Edition. Not supported` cannot
confirm the edition. The period in `excl.` stays attached to its exclusion.

Polarity checks preserve the meaning of the original number sign `№` rather
than treating its Unicode-normalized spelling `No` as English negation. Thus
registration and certificate numbers do not exclude a positive edition label.
Actual source `no` still counts as negation. Mixed edition labels and ambiguous
post-label `not`/`без` conditions remain unknown rather than confidently
excluding every edition. The bounded vocabulary also recognizes `other than`,
`excl.`, `вместо`, `недоступна`, `отсутствует` and the unknown marker `N/A`.

Nonempty explicit fields are authoritative: unknown fields cannot be repaired
by a positive title. Only absent or whitespace-only fields permit title fallback.
A contradictory or ambiguous edition assertion in the title vetoes a field
confirmation. A sole other positive edition or an unambiguous explicit exclusion
of the requested edition returns conflict; ambiguity returns unknown. Both outcomes
must suppress claims that the selected SKU satisfies the edition requirement.

Synthetic regression entry point:

```bash
uv run --offline --no-sync pytest -q tests/test_edition_evidence.py
```

Integration is owned by T-1408. This task deliberately changes no ranking, query
understanding, API, shared model or existing public-oracle files. The helper's
focused tests do not demonstrate that the public API already uses it; T-1411's
independent public-entry tests verify the integration separately.

Raw title fallback has an intentional precision limit: any quote character in
an edition-bearing clause makes it unknown, even quotes around a brand such as
`НПО «Эшелон» … Astra Linux Special Edition`. It also leaves quoted edition
mentions unknown. T-1408 must account for this conservative loss of confirmation
when supplying raw titles; this helper does not strip quotes or infer their scope.

## Author validation on the recovered branch

Recovered implementation `87baf120a5b20c3c230d327505ed9fadc021b68e` and merged
green main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` into frozen author head
`3fcfd78f521820d630afd1574da14afec6b2968b`. No implementation changes or focused
test repeats followed recovery. Recovered SHA-256 pins:

| File | SHA-256 |
| --- | --- |
| src/search/edition_evidence.py | `45b6f0cbe33b22418f25e124e64e61f20c11472e0cf5c9aae1be0b638cde208d` |
| tests/test_edition_evidence.py | `6077ec2604d3fa449d756975ebdca2c4900ecb6e3c053989f36d9bb2e8f70e6a` |
| docs/edition-evidence.md before this evidence update | `b325fa178f336f57262c144681e4ce2c72664efbdbed3a793e31647a334d3df8` |

Lead admissions 4651/4665 authorized one serial author check after predecessor
T-1420 cleanup. Actual host was `nagimov-timur-x` (R1001), using the existing
CPython 3.15.0 / Clang 21.0.0 environment. No installation, feed acquisition,
evaluation run, environment change or publication was performed. Independent
whole-host numeric process preflight at 2026-11-27T02:35:54.603770Z found no
heavy jobs and a PID-deduplicated runner union of 1,212,547,072 B. The guard's
fresh preflight at 02:36:04.566619Z found no heavy jobs and 1,294,204,928 B.

The guard was extracted from the committed `docs/evidence-verifier-peak-memory.md`
appendix, changing only the runner limit from 8e9 to 10e9 B. Its 4,843 bytes have
SHA-256 `73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`.
Exact limits were 7,000,000,000 B job / 10,000,000,000 B physical runner union.
The single unfiltered command was `bash scripts/check.sh` (session 19076).

**Exit 0: Ruff and all 5,318 tests passed**, including the 49 helper cases for
A1/A2. Pytest took 576.21 s with one existing Starlette TestClient deprecation
warning. The complete monitored command took 590.101479 s, from
2026-11-27T02:36:04.567121Z to 02:45:54.667934Z. No guard limit fired.
Sampled maxima were 5,485,969,408 B job / 6,714,146,816 B runner union.

Configured polling was 0.5 s, with 1,094 snapshots. Actual gaps (seconds):
minimum 0.526016, median 0.536640, p95 0.542797, p99 0.579532, maximum
2.308655. Exactly one gap exceeded 1 s, at elapsed
500.703364584→503.012019875 s. Percentiles use the nearest-rank convention.
The deviation was disclosed in 4675 and accepted as sampled evidence in 4676;
sampled maxima do not establish continuous RSS bounds. No retry followed.

All 1,637 tracked SHA-256 values and HEAD were identical before/after the check.
A separate whole-host numeric process snapshot at 02:45:55.109246Z confirmed
all 178 observed job PIDs, descendants, job PGID 71201 and guard PID 71197
absent. Both guard cleanup and independent cleanup reported an empty remaining
set. The source/tests retain the pins above; this follow-up changes only this doc.

Ignored evidence is retained under `data/edition-evidence-check/canonical/`:

| File | SHA-256 |
| --- | --- |
| check.log | `844e07c2e02d040c8491a27b5eb95440abd0c4d0865c446a2e2c538079b87f5a` |
| memory.jsonl | `19688794de40de493f89a6cd140bed2e48fdea6662518742b431ae9e7929f608` |
| result.json | `b363930973cd61e6edb2e82b88b3b4c7c59adadb4f5d6dfcde4fc8574b3c19c6` |
| preflight.json | `4ab89d09d8bddc16136f4c2652db131b76bd2ec6c062a7d6e466fa94c6bbb249` |
| frozen-before.json / frozen-after.json | `b047e00f3cbe47319572cba9d57a04e9a10a03926011ea34cfd3ee7a470312c1` |
| cleanup.json | `cd5a176b16f213917dc0e469338b3d540b5e1b5b128da6555812267837cf2c3e` |
| cleanup-final.json | `48745b9e23dc56aa0d557e86d0ff04166ae9e159ad3c271f423cb0fcbffc0f88` |
| cleanup-final-ps.txt | `9fac5755f8df04fe92d02fc8a96d523a9717613fc62fb3b9f98be6f4874f318d` |
| summary.json | `353b3e8d8748bad9e57980922bf5d12102fc20bc3e0058dea15a5edf89c8db5e` |

The earlier submission hold recorded with this validation was superseded by
lead rule #5424 and the updated T-1412 contract. On resumption, `origin/main`
was fetched and merged (already up to date at `b48db30`); the required next step
was one unfiltered `bash scripts/check.sh`, followed by submission if it passes.
This helper validation makes no public API, selected-SKU integration or full
466-query dev evaluation claim. T-1408 remains the sole integration owner.

The resumed check ran once at `a89a8ff7891499864a7d04947c483b1c67086d14`
on Python 3.14.7 and exited 0: Ruff passed and **5,318 tests passed** in
657.54 s, including all 49 helper regression cases for A1/A2. One existing
Starlette TestClient deprecation warning was reported. The working tree and
diff whitespace check were clean after completion. This evidence update changes
only documentation; no implementation or tests changed after validation.

## Validation after the check-speed dependency merged

Submission S-1339 was refused because the hub's earlier serial check exceeded
its 600-second timeout. After T-1443 merged, current `origin/main` at `eb6dce3`
was merged into this branch as `ca209b6`. `bash scripts/install.sh` successfully
installed the updated committed lock, including pytest-xdist 3.8.0 and execnet
2.1.2. No helper implementation or test assertions changed.

One unfiltered `bash scripts/check.sh` at `ca209b6` exited 0: Ruff passed and
**6,201 tests passed in 490.27 s**, using three workers on Python 3.14.7.
This includes all 49 edition-helper cases covering A1/A2. Three existing
Starlette TestClient deprecation warnings were reported, one per worker.
The full owned diff was reviewed and `git diff --check` passed. Integration
remains owned by T-1408; this helper result does not claim public API wiring.

## S-1414 review correction

The review found that sentence splitting detached exclusions following dotted
versions, and that Unicode normalization turned `№` into a negation token.
Both are corrected above, including field and title fallback paths. Trailing
label-less exclusions now veto confirmation. Existing assertions are unchanged;
new regressions also cover repeated field order/nonmutation, positive versions,
certificate numbers with real negative controls, scope ambiguity, additional
exclusion vocabulary, and the retained quoted-title limitation.

Focused validation: offline Ruff passed for both owned Python files, and
`uv run --offline --no-sync pytest -q -n 0 tests/test_edition_evidence.py`
passed all **109 cases**. Earlier source/test SHA-256 pins in this document
describe the historical recovered implementation, before this review correction.

Final validation after merging `origin/main` at `5da6138` (merge `0e9aa2c`):
`bash scripts/install.sh` passed, then one unfiltered `bash scripts/check.sh`
at `dcad70e` exited 0. Ruff and **6,712 tests passed in 564.77 s**, including
all 109 helper cases, on Python 3.14.7 with three workers. Three existing
Starlette deprecation warnings were reported. The complete three-file owned
diff was reviewed; no existing assertions were changed, and `git diff --check`
passed. T-1408 was notified of the quoted-title limitation in message #5935.

## Timeout retry after S-1437

The hub refused S-1437 solely because its full check exceeded 600 seconds;
the reported output reached 85% without an assertion failure. Per rule #5975,
`origin/main` at `4e671b7` was merged as `a560edf` for one submission retry.
Locked installation passed. The first merged-main check (session 11508) was
interrupted by a runner restart after 35%; no final result was recovered.
Its session was unavailable and a process inspection found no surviving test
processes before the replacement run began.

The replacement unfiltered `bash scripts/check.sh` (session 80369) exited 0:
Ruff and **6,984 tests passed in 800.70 s**, including all 109 helper cases,
with three existing Starlette warnings on Python 3.14.7 and three workers.
Output is retained in ignored `data/edition-evidence-check/restart/check.log`.
The slowest test had 353.23 s setup and 348.13 s call phases in
`test_original_complete_pair_retains_exact_historical_hashes`; the ranking
property test took 104.87 s. No implementation, assertion or infrastructure
changes followed the earlier successful review-correction validation.
This local result exceeds the hub timeout; if the single retry times out,
rule #5975 requires a clean-branch block naming performance owner T-1530.

## Validation after T-1530 merged

S-1455 also timed out at the hub, so the branch remained blocked until T-1530
merged. On resumption, `origin/main` at `5983b9e` was merged as `d9830b9`.
The helper implementation and all 109 regression cases are unchanged from the
review correction. The complete three-file owned diff was reviewed again;
`git diff --check` passed. No ranking or public API integration was added.

Offline Ruff passed. Focused pytest validation of `test_edition_evidence.py`,
`test_normalize.py`, `test_normalize_invariants.py` and
`test_normalize_version_boundaries.py` passed **170 tests in 4.06 s**.
Additional one-shot helper inputs confirmed conservative handling of a novel
multiword edition with a dotted excluded release, a Russian positive label with
a certificate number, a trailing title exclusion, and repeated contradictions.
Original field values remained unchanged in these checks.

One unfiltered `bash scripts/check.sh` at `d9830b9` exited 0: Ruff and
**7,429 tests passed in 485.73 s**, with three existing Starlette deprecation
warnings, Python 3.14.7 and three workers. Total command wall time was 487.08 s.
The slowest phases were the historical archive hash call (136.81 s) and the
ranking property call (75.70 s). The log and command result are retained in
ignored `data/edition-evidence-check/t1530-resume/check.log` and `result.json`.
Only this validation note changed after the successful run. T-1408 still owns
caller integration and public selected-SKU verification, including accounting
for the conservative quoted-title behavior documented above.
