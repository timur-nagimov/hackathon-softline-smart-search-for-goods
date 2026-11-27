# Supplied identity candidates

`search.identity_candidates.candidate_identities(query, identities) -> list[dict]`
is a pure proposal helper for the query owners. It is not yet called by
`understand`, ranking or HTTP. T-1235/T-1243 own that integration and its selection,
exclusion and constraint behavior.

Each supplied mapping requires nonempty string `product_key` and `name` and may
include `aliases`, a list/tuple of explicitly sourced nonempty strings. The caller
is responsible for retaining and validating alias provenance. The helper never
loads knowledge, a catalogue, a cache or external sources. Other record fields
are ignored; caller records and their nested values remain unchanged. Invalid
input raises `TypeError` or `ValueError`, including when the query is empty.

Each result has:

| Field | Meaning |
| --- | --- |
| `product_key`, `name` | Original supplied identity and display name |
| `start`, `end`, `matched` | Half-open Python string offsets into the original query; `matched == query[start:end]` |
| `source_kind`, `source_name` | `name` or `alias`, and its original supplied string |
| `mechanism` | `exact`, `normalization`, `translit` or `typo` |
| `evidence` | Normalized matched text and source name, token/character specificity, transliteration direction and correction details |

Matching uses the existing `search.normalize.normalize` and `transliterate` in
both directions, without phonetic aliases, stemming, layout repair or a second
transform table. Complete token sequences must match the supplied full name or
alias. Separators follow the existing normalizer. For example, caller-supplied
`SCAD Кристалл` matches `scad kristall`. Cyrillic `скад` does not mechanically
match `SCAD`; that spelling requires an explicit supplied alias.

Only the first alphabetic token can receive one Damerau–Levenshtein edit. Its
source comparison spelling must have at least five characters; the query spelling
must have at least four (allowing a single deletion). Both are at most 64
characters. At least one subsequent token must match exactly after the same
mechanical transform. Numeric, version, edition and plan tokens after the brand
are never edited. A single-token identity receives no spelling repair.
Correction evidence records both original normalized tokens, their comparison
spellings, metric, distance and bound. There are no product/query allowlists.

Results with no edit precede edited results. Within each group, longer supplied
token sequences precede shorter ones, then longer character sequences, earlier
query spans, mechanism strength and stable source/key/name tie breakers. Thus a
longer transliterated full name survives an exact short prefix. Exact full names
precede corrected candidates. Input and alias order do not affect the result.
For a given product/span only the strongest explanation survives; separate
occurrences remain distinct for the caller's clause and polarity handling.

A candidate proves only that the named span matches a supplied identity under
these rules. It never proves that the whole query is satisfied. In
`atsra linux special edition 2099 unknown plan`, the Special Edition span can be
proposed, and the trailing text remains outside `end`. The caller must preserve
that text, parse constraints and reject unsupported qualifications. A year inside
a supplied identity must match; `2025` cannot become `2024`. The inherited
normalizer treats a sign as a separator: even a matched `-2024` is not a verdict
that the original numeric expression is valid. No entitlement, relevance,
compatibility, availability or constraint status is emitted.

Offset recovery normalizes successive query prefixes to preserve Unicode/NFKC
expansions, composed characters and joined word/version boundaries. Its worst-case
cost is quadratic in query length, appropriate for short search text. No new
mutable state or cache is retained; matching cost also scales with supplied
identities. Callers should supply their bounded identity set, not represent this
fixture check as a full-feed performance benchmark.

Run the focused synthetic controls with
`.venv/bin/python -m pytest -q tests/test_identity_candidates.py` and lint the two
owned Python paths with the existing ruff binary. The controls cover the required
Astra/SCAD cases, a separate Veeam family, exact precedence, unknown qualifiers,
versions/years, malformed input, raw offsets, aliases, ordering and mutation.

## Author validation, 2026-11-27

The single admitted unfiltered `bash scripts/check.sh` passed on actual R1002
(`10.211.59.139-vpn.dhcp.yndx.net`, Python 3.14.7, ruff 0.17.6): Ruff passed and
**5,317 tests passed**, with one Starlette/httpx deprecation warning, in 600.34 s.
This includes all 48 helper controls: A1 covers supplied Special Edition, longer
SCAD transliteration, the Veeam family and exact priority; A2 covers unsupported
qualifiers, years, versions, excess edits, raw offsets, provenance, ordering and
mutation isolation. The earlier focused 48-test/ruff results were preserved
without a separate repeat. Shared integration remains T-1235/T-1243 work.

The frozen commit was `ef12db53b19e3958354ae909d40cda6a5cca24d5`, a normal merge
of authoritative main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. All 1,637
tracked file hashes and HEAD matched before and after. Source and test SHA-256
remained `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931`
and `4cbb061224471ae9e5ebee9bf45471a99e03f2f102857a5c9e2dce352f44922d`;
the pre-evidence document was
`29ba7c94dc5812e4b72aff8cd2564642e0d5190c819ec4aeec0dbf0882546400`.

The exact 4,842-byte committed guard had SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`,
7,000,000,000-byte job and 8,000,000,000-byte runner-union thresholds. Own complete
host numeric PID-deduplicated preflight at 05:05:16.009213 UTC found no heavy
jobs and 558,874,624 bytes of runner-tree RSS; guard preflight at
05:05:30.376312 UTC found no heavy jobs and 640,679,936 bytes. The guard exited
0 without a stop, from 05:05:30.376745 to 05:15:43.313656 UTC, wall 612.935881 s.

Configured polling was 0.5 s. There were 1,112 snapshots and 1,111 actual gaps:
minimum 0.536891 s, median 0.547377 s, nearest-rank p95 0.555410 s, p99 0.591641 s,
maximum 4.194664 s. Exactly one gap exceeded 1 s. Sampled RSS maxima were
5,539,020,800 bytes for the job and 5,969,526,784 bytes for the PID-deduplicated
runner union. These samples establish neither continuous RSS bounds nor a
performance improvement. The late sample is retained; the check was not rerun.

After terminal completion, an independent complete host numeric snapshot at
05:15:46.469624 UTC found none of all 174 observed job PIDs, their descendants,
job PGID 46899, guard PID/PGID 46893 remaining. Raw guard output, all gap samples,
freeze manifests and the independent snapshot remain in ignored
`data/identity-candidates-check/author-a1515/`. Key SHA-256 digests:

| Artifact | SHA-256 |
| --- | --- |
| `canonical/check.log` | `46e98e216b62356a430c7aaf94727a150b40d66b688ca83a2afbb1a516a98008` |
| `canonical/result.json` | `ed6eceffdcc4efb16e7337cbd598eebb429417f467223fee28d9dba2ae09be4e` |
| `canonical/memory.jsonl` | `d480754281a55f3a645ad124f7b7df9f978d39624acb0e47015e7bae332f588e` |
| Both frozen manifests | `a7f52723af51e60e6ed59254beb463863c9dcd2ceaf92f58999be197479eaacf` |
| `independent-cleanup.json` | `9b76c8010ccd026b50882821771cc15639aa869b8ebf6b4a4d7faff12f63c224` |

At that checkpoint, author validation was complete and publication was held for
additional review and placement. No submission, native push or main check was
triggered in that attempt. Lead reset #5424 and task message #5434 subsequently
waived those holds. The current task contract requires merging current
`origin/main`, running plain `bash scripts/check.sh` once, and submitting through
agflow; the hub performs review and merge.

## Submission validation, 2026-11-27

After runner recovery, `origin/main` was fetched and merged (already up to date
at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`). At commit `e6f2067`, one plain,
unfiltered `bash scripts/check.sh` passed: Ruff passed and all **5,317 tests
passed in 747.08 s**, including the 48 helper controls for A1 and A2. The runtime
was Python 3.15.0 with pytest 9.2.0; the sole warning was the existing
Starlette/httpx deprecation. Source and test files were unchanged from the earlier
validation. The complete owned diff was reviewed and `git diff --check` passed.
Parser integration remains outside this helper task.

## Resumed submission validation, 2026-11-27

After T-1443 merged, the committed lock installed successfully and plain
`bash scripts/check.sh` passed at `239b381`: Ruff and **5,774 tests**, in
551.74 s. New main commits then arrived. Main `07af805` was merged, and the lead
provided accepted T-1470 commit
`54e1af7df74a2dc8fe60f79dd978f62d21e002fa` because the runner's main ref lagged
that dependency. Its fetched hash was verified before merging. The intervening
5,908-test run was deliberately stopped at 32% to incorporate this dependency;
it is not counted as a pass. Its process group was confirmed empty before restart.

On the combined committed tree `57c5a96951935e0f0b09a44c60886ea3dc3ab277`,
one unfiltered `bash scripts/check.sh` exited 0: Ruff and **5,911 tests passed in
392.37 s**, including all 48 helper controls. Runtime was Python 3.14.7,
pytest 9.2.0 and three xdist workers. Three existing Starlette/httpx deprecation
warnings were reported. A1 covers qualified brand correction, longer sourced
transliterated names, a separate Veeam family and exact priority. A2 covers
unknown qualifications, years/versions, excess edits, raw offsets, deterministic
evidence and mutation isolation. Helper source and tests remain unchanged.
The complete owned diff was reviewed and `git diff --check` passed; no shared
parser/rank wiring was added.
