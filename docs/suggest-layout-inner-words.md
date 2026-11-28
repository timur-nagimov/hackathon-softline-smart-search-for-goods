# Layout-corrected inner-word suggestions (T-1736)

`suggest` and `GET /suggest?q=` keep their interfaces and limit of eight per
group. After a plausible keyboard-layout correction, a query with no leading
vocabulary prefix now uses the existing precomputed inner-word index. It keeps
the minimum three-letter prefix, original-script/spelling precedence and the
punctuation guard. Leading matches retain precedence in both scripts. No new
vocabulary, aliases, ranking rules or live LLM calls are involved.

The built `tests/fixtures/feed_sample.xml` index is exercised through application
lifespan and FastAPI TestClient, including index loading and the actual HTTP
route. Corrected and ordinary inputs preserve every response field except the
honest `mechanism=layout` / `Исправлена раскладка` explanation. Product keys,
names, selected SKU URLs and prices are checked against the built source snapshot.

| Wrong-layout input | Corrected prefix | Products, default limit |
| --- | --- | --- |
| утвзщште | endpoint | Same five Endpoint products, including four Kaspersky families |
| утвзщ | endpo | Same five Endpoint products |
| зкщеус | protec | MaxPatrol Endpoint Protection Platform |
| ыусгк | secur | Same first eight Security products |

All four wrong-layout inputs returned completely empty groups in the unmodified
base. These newly reachable results come only from valid corrected prefixes of
later catalogue-name words.

The last two prefixes are new probes. Limits 1, 3 and 8 retain the corrected
spelling's ordering and identities. Ordinary `endpoint` remains exact;
`fynbdbhec` still completes `антивирус` with a layout explanation. `бэк` retains
four Кибер Бэкап families without a layout fix, and `Бэкэ` stays fully empty.
Separate guards assert that original-script matches precede any layout attempt.

## Retained comparison

The original source was saved from base commit
`e837558` before editing. In an independent module, it and the changed module
each processed all 2,395 input keys from
`tests/fixtures/suggest_pre_leaf.json.gz` using the same parsed fixture and
knowledge. **Zero full response payloads changed**, including categories,
evidence, ordering, prices and labels. Thus the complete changed-input list for
the retained set is empty; no exceptions or new allowances were added to existing
tests. The four HTTP probes above extend coverage beyond that retained set.

The new regression test pins the unmodified base's complete-output SHA-256:
`4a1239035d5b73351e8aff21fdadc4510af869b70b148fdac02be98ec3226c0c`.
Encoding is UTF-8 JSON, `ensure_ascii=False`, `sort_keys=True`, separators
`(',', ':')`, mapping each retained query to its entire response. This compares
the actual current implementation to the pre-change digest without needing Git
history at test time. The independent raw comparison stays in ignored
`data/suggest-layout/changes.json` (`{}`).

## Fixture latency protocol and scope

Command: `uv run --offline --no-sync pytest -n 0 -q -s
tests/test_suggest_layout_inner_words.py`. The initial successful run passed all
13 tests in 10.40 seconds. Fixture warmed median p95 was **0.455 ms**.

Timing uses `search.bench.measure`: nearest-rank wall-clock p95, three batches,
two warmup rounds and ten measured iterations per query, then median across
batches. It checks both overall and every per-query p95 below 50 ms. Inputs are
the twelve standard `SUGGEST_QUERIES`, the eight spellings in the table, `бэк`,
`Бэкэ`, and `fynbdbhec`. Parsing, building, vocabulary startup and HTTP transport
are excluded. Warmed resolutions are allowed. This is a repeat-call fixture
regression gate, not evidence of full-catalogue unseen typing latency or of cold
startup. Existing full-catalogue measurements are documented separately in
`docs/suggest-full-latency.md`; they were not rerun for this narrow change.

## Final validation

Implementation commit `931cd47b907c855922cd380301722e9188b552d1`:
affected suggestion/API suites passed 244 tests (three warnings) in 45.72 s.
After fetching and merging `origin/main` (already incorporated at `e837558`),
one full `bash scripts/check.sh` passed Ruff and all **10,131 tests**, three
warnings, in **667.54 s** on 2026-11-28 UTC. The full output is retained locally
in ignored `data/suggest-layout/check.log`. No tests were weakened or skipped.
