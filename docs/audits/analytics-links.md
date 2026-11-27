# Standalone analytics links and text audit

Date: 2026-11-26. Task: T-1344. Observed production revision:
`b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`.
Runner: `nagimov-timur-x` (R1001), workspace:
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1344-e2-a1`.

## Inputs and independent expectations

`tests/test_independent_analytics_links.py` builds a synthetic one-product index,
metadata and one hand-authored evaluation case in pytest's temporary directory.
These are document fixtures, not measured retrieval results or customer traffic.
The public CLI runs from that directory, without a server or network acquisition:

```text
<sys.executable> -m search.analytics --index <tmp>/products.json \
  --metrics <tmp>/metrics.json --output <tmp>/standalone.html \
  --source-population synthetic
```

The labels include a nonbreaking space, fullwidth digit, Japanese characters,
Arabic and Devanagari, an emoji, and both decomposed `Café` and composed `Café`.
Evidence IDs are `снимок:東京/№７`, `preuve:Café`, and `دليل:🧭`.
The query ID is `audit:東京/№７:Café:🧭`. Original code points must survive;
normalizing distinct spellings would violate the literal-text expectation.
Source objects have explicit synthetic `example.invalid` URLs and date
`2026-11-26`; their URL fragments are evidence text, not document links.

The hand-derived evaluation case has an answerable target `group:unicode-audit`:
naive returns zero cards and has Hit@1/Recall@4 of zero, while engine returns the
target and has both values one. This forces the case's complete evidence to be
published in the failure section. No evaluator helper supplies the oracle.

For A1, an independent stdlib `HTMLParser` collects all IDs, section IDs, local
href fragments and HTML ID references. Each ID must be nonempty and unique;
each reference must resolve. The expected five destinations are `catalog`,
`queries`, `failures`, `recommendations`, and `financial`, preventing an empty
navigation from passing. Decoded visible text must contain every Unicode label
and evidence identifier. JSON decoded from the HTML's `pre` elements must contain
the complete original case and source objects, including ordering of source
lists. The emitted product/metrics SHA-256 values must match the original input
bytes, and the metrics path must identify the supplied file.

The same CLI invocation runs twice per test. IDs, references and source mappings
must agree across generations. All three input files must remain byte-identical
after each invocation. These checks complement existing section-count and
whole-output-repeat tests with independent link resolution and structured source
fidelity. Script injection/escaping is outside this audit (T-1320).

## Results and scope

For A1 and A2, the reproducible focused invocation was:

```text
uv run --offline --no-sync pytest -q tests/test_independent_analytics_links.py
```

Exit 0: **2 passed in 2.24s**. Four public CLI subprocesses completed successfully;
both parsed generations in each test satisfied the link and fidelity checks.
No production defect was found in these inputs. No tests were weakened or skipped.

```text
uv run --offline --no-sync ruff check tests/test_independent_analytics_links.py
```

Exit 0: `All checks passed!`.

A2 is supported by this dated revision-pinned report and the committed synthetic
fixture/oracle. This bounded audit does not establish full-catalogue quality,
browser rendering, real traffic behavior or every possible Unicode input.

At the original checkpoint, canonical validation was pending lead admission.
The historical focused results above have not been repeated separately.

## Admitted author validation — 2026-11-27

ROOT release #4880 admitted one author check on actual R1002
`10.211.59.139-vpn.dhcp.yndx.net`, workspace
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1344-e2-a2`.
Normal merge of green main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`
produced clean tested HEAD `b3f4606296c85c622f84c23f69ea808f50bc9c99`.
The existing virtualenv used Python 3.14.7; no install or oracle changes occurred.
Historical setup failure (heredoc temporary-file creation) remains distinct from
this attempt's heredoc and sandbox `ps` permission failures. The latter was
resolved using approved process reads before starting any check.

Unchanged source/test/document SHA-256 pins at the tested HEAD:

| Input | SHA-256 |
| --- | --- |
| `src/search/analytics.py` | `a333a5180d406d7ee68b684f8db7de18feadf2e4230cb7b55f829c5203b0d11a` |
| `tests/test_independent_analytics_links.py` | `be7a066b69c7735a85bb3d9e68240d10f55c7bd18e521b588f70c7fe026bd4a8` |
| This document before this evidence update | `12991027961d0a876b8940c388a4cf40efae3db154a455aee2419f4f1dcf0c8e` |

Ignored evidence is retained under `data/analytics-links-check/`.
The exact 4,842-byte guard extracted from the committed T-1427 appendix has SHA
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Independent complete host numeric process readback at 04:49:31.131293Z found
no heavy job and PID-deduplicated runner RSS 548,438,016 B. Guard preflight at
04:49:43.354850Z independently found no heavy job and 630,538,240 B.

The single unfiltered `bash scripts/check.sh` passed: **Ruff and 5,271 tests,
exit 0**, with one existing Starlette deprecation warning. Pytest took 612.08 s;
guard wall time was 625.741175 s, 04:49:43.355255Z–05:00:09.097399Z.
This includes both A1 public-CLI tests; A2 retains the dated synthetic oracle
and historical results above. No production defect was discovered.

Configured polling was 0.5 s, with 1,139 snapshots. Actual gaps: minimum
0.537485 s, median 0.547293 s, p95 0.551226 s, p99 0.567397 s, maximum
3.591914 s; one gap exceeded 1 s. This deviation was reported to the lead.
Sampled maxima were 4,876,943,360 B for the job and 5,316,083,712 B for the
runner union. The 7e9/8e9 guards did not fire; samples establish no continuous
RSS bound. No automatic rerun occurred.

All 1,636 tracked file hashes and HEAD remained equal. Guard PID 42505,
job PGID 42510, uv 42517 and pytest 42518 exited. Independent complete host
numeric readback at 05:00:27.120858Z checked every sampled job PID,
descendant, job group and guard PID/group: remaining set `{}`.

| Canonical evidence | SHA-256 |
| --- | --- |
| `check.log` | `971349d56fe144aa6b47ab4f58bb6ebe5042acbe6517646053059f8063cfb803` |
| `memory.jsonl` | `75e91c38e9557bc4f45da6e9fdd59a4b85060c9cc92b3b1359377995f1bb43d9` |
| `result.json` | `235b4126cae57a3adf78d37b010f7f5386977c7476b36e5906163b3ef14f4870` |
| `frozen-before.json` / `frozen-after.json` | `bcb50b911ecc929767a058573cda13f64e0a11d0e348ed4b4fb282575480b54e` |
| `cleanup-final.json` | `ddcd8ba009a4fa3d134bfe51f6a1972c79551de9bcc3e857b87101d1bf4372d4` |

The final change is documentation only. Submission/native publication remains
blocked pending actual Claude T-1429/account review, this task's verified
other-vendor review, and new native placement, as required by the current
contract. This author check grants no publication admission.
