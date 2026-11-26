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

Canonical `bash scripts/check.sh` is pending explicit lead runner admission;
focused results do not substitute for that mandatory gate. The lead reports the
current canonical runner gate is unresolved. No heavy suite was started.
