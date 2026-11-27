# Selected-SKU release evidence

`search.release_evidence.release_status(requested, *, kind, fields,
identity_title='') -> str` is a pure source-evidence helper. It returns `match`,
`conflict` or `unknown`. It uses only the Python standard library and does not
select products, parse queries, establish compatibility or certify relevance.
T-1408 owns integration into the selected-SKU evaluator.

Pass `kind='version'` or `kind='year'`; another kind raises `ValueError`.
`fields` is a list or tuple of original version/year parameter strings belonging
to the selected SKU, including repeated fields in their original order. Do not
collapse parameters into a dictionary or normalize away punctuation. The helper
does not mutate, reorder or rewrite the caller's evidence. A string supplied as
the entire container, a mapping or another unsupported container returns
`unknown`. Non-string elements prevent a match rather than being stringified.

`identity_title` is optional, already isolated selected-SKU identity text.
The caller must remove unrelated OS/compatibility clauses before calling it.
Do not supply a group name, description, query, another SKU's title or a broad
compatibility statement. This helper does not construct or isolate a title.

## Numeric rules

Version requests are ASCII numeric strings: `5`, `5.0`, `5.2.7`. Dotted requests
require exact string equality: `5.0` does not match `5`, `5.00` or `5.0.1`.
A major-only request `5` accepts a sole purchased release `5`, `5.0` or `5.2`,
but not `15.0`. Two distinct positive releases, including `5.0` and `5.2`,
are contradictory even for a major-only request. Identical repetitions are fine.

Year requests are an integer (excluding booleans) or an ASCII string in
`2000`–`2099`, preserving the existing year scope. Matching is exact. A dotted
version `2024.1` cannot establish year `2024`. Float requests, numeric source
values, malformed numbers, signed/decimal-comma versions and attached arbitrary
letters do not establish a match. The helper never converts source numbers to
strings. Leading zeros retain exact dotted semantics; major-only comparison
uses the integer major, consistent with the existing evaluator.

Bare numeric values are accepted in version fields. In identity titles only
dotted versions or integers immediately introduced by `version`, `release`,
`версия`/`версии`/`версию`/`версий`, or `выпуск`/`выпуска` are version evidence.
An optional colon/equal sign and `not`/`не` may intervene. Bare title integers
such as `5 устройств` cannot establish a version. Exact four-digit years are
accepted from isolated identity titles independently of version evidence.

## Bounded source grammar

Matching ignores case and folds `ё` to `е`, while preserving number boundaries
and punctuation. Plain positive fields contain release numbers, optional
version/release/year labels, `supported`, `included`, Russian
`поддержива…`/`включ…` words, `and`/`or`/`и`/`или`, whitespace and the separators
`, : = / ( ) [ ] { } « » " ' &`. Unknown prose containing a release, uncertainty
words (`maybe`, `unknown`, `possibly`, `возможно`, `неизвест…`), question marks,
or comparison operators cannot establish a match. Malformed numeric fields
also prevent a matching title from rescuing them. Nonnumeric placeholders such
as `N/A`, `не указано` or `not specified` permit independent title evidence.

Explicit negative markers are `not`, `no`, `unsupported`, `excluded`,
`excluding`, `except`, `without`, `cannot`, common `isn't`/`aren't`/`doesn't`/
`don't`/`can't` contractions, `не`, `нет`, `кроме`, `без`, and Russian words
starting `исключ`, `неподдерж` or `недоступ`. Attached forms `not5.0`, `не5.0`,
`unsupported5.0`, `excluded5.0`, `except5.0`, `без5.0` and `кроме5.0` are
recognized explicitly. These are grammar rules, without product, source or
query allowlists.

Semicolons, newlines, `|`, `but`, `however`, `но` and `однако` separate clauses.
An explicit negative marker applies conservatively to **all releases in its
clause**, including comma/slash lists. Thus `not 4.0; version 5.0` can confirm
`5.0`, but `5.0, not 4.0` cannot. This deliberate limit avoids asserting positive
scope in ambiguous prose. Negation of the requested release is a conflict,
including when positive title evidence exists. A release present in both
positive and negative evidence is also a conflict. Different positive releases
conflict. Contradiction takes precedence over uncertainty. Negative evidence
about another release alone yields `unknown`.

This is not a general natural-language parser: it does not interpret ranges,
double negation, nested exception scope, arbitrary morphology, every contraction
or unsupported languages. A source statement outside this grammar needs review;
`match` only describes supplied release evidence, never overall SKU suitability.

## Focused verification

Run `uv run --offline --no-sync pytest tests/test_release_evidence.py -q` and
`uv run --offline --no-sync ruff check src/search/release_evidence.py
tests/test_release_evidence.py` (the latter is one shell command). Synthetic
tests exercise both acceptance criteria, original attached negatives, new RU/EN
clauses, major/dotted/year rules, title contradictions/fallback, malformed input,
order invariance and caller evidence preservation. Integration tests belong to
the integration owner; this helper's tests call its public entry point directly.

## Author canonical check, 2026-11-27

On actual R1001 (`nagimov-timur-x`), attempt T-1407-e2-a3 recovered clean
`55deee72bdf63d6c69c634324946702f56607453` and normally merged green
`origin/main` `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` into frozen check HEAD
`12e657ddc4e179a097030c96b0219f17894208c2`. Python was 3.15.0 on macOS 26.6.2
arm64. Source/test hashes remained respectively
`55fe21788d7c00824d26db5a55ef0afc15b070d6c3b0cb5cf1ac7ac3ba3d1054` and
`5113ea7b99760ad93e9347e617b9ba1861b484fbf82efd7a73744022605c2340`.

After lead-relayed predecessor cleanup, the independent 03:03:21.853911Z
physical-runner preflight found root 28926, no heavy jobs, and PID-deduplicated
idle RSS 1,234,583,552 B. The single unfiltered `bash scripts/check.sh` passed
Ruff and **5,408 tests in 577.90 s**, exit 0, with one dependency deprecation
warning. A1 evidence: the included public-helper tests reject attached RU/EN
negatives and retain sole-positive version/year controls. A2 evidence: those
tests cover contradictory repeats, exclusion over title, major/exact dotted/year
semantics, unknown text, order invariance and nonmutation. The prior 139-test
focused run was not repeated separately.

The exact 4,843-byte R1001 guard SHA-256 was
`73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`;
only the standard guard's runner-union threshold changed from 8e9 to 10e9 B.
The job threshold was 7e9 B. Start was 03:03:34.360978Z, terminal
03:13:26.673705Z, external elapsed 592.279023 s; no guard stop occurred.
With polling configured at 0.5 s, 1,098 snapshots had actual gaps min 0.526003,
median 0.536604, p95 0.553015, p99 0.580281, max **2.131728 s**. One gap exceeded
1 s, at elapsed 487.544924–489.676652 s. Sampled maxima were 5,982,961,664 B
for the job and 7,225,982,976 B for the runner union. These samples establish
no continuous memory bound; the delayed snapshot is retained without a retry.

All 1,637 tracked file hashes and HEAD were equal before/after. Guard cleanup
and an independent all-host numeric process snapshot at 03:13:33.558723Z found
all 171 seen job PIDs, their descendants, job PGID 81079, and guard PID/PGID
81075 absent. Full logs, snapshots, freezes, guard and cleanup records remain
under ignored `data/release-evidence-check/`; its `SHA256SUMS` hash is
`1f1303a54184b01821ee7c7f97a8d7e4ad9b29236a303e32efe443073698f334`.

| Retained artifact | SHA-256 |
| --- | --- |
| `canonical/check.log` | `e58db8da529274a91af783678225d9bdf495b03efbc96e181b1bb59d8efb69c4` |
| `canonical/memory.jsonl` | `67d127075a80298885f9da42fd4813ddf405a610ee404ed75af7ffbbd232c71b` |
| `canonical/result.json` | `e848d05fb1624bf76d733c2dd94a01d2c61e845cc4a2f30971a1c23177a2947e` |
| `canonical/frozen-before.json`, `canonical/frozen-after.json` | `df72ed17e4dd6c1355df7f33610e068ffdc87ff8c8df31d66db94f0aa846872d` |
| `canonical/cleanup.json` | `1f20291fb1852e0d7568f0d0b1d0a60f6fd380b6cccf8adf7cbecec615ed08e0` |
| `external-cleanup.json` | `be9d8a426458b9d6ded2f4df34ce2d3393c92c20c65a4e0ade5e8be39d841037` |

This author check covers the pure helper. T-1408 integration, T-1403's unchanged
strict public oracle and full-feed evaluation remain external. Publication is
held pending actual Claude T-1429/account-capacity review, this task's actual
other-vendor review and new explicit native-validation placement.

## Resumed validation, attempt T-1407-e2-a4

The updated contract and lead instructions #5424/#5439 superseded the historical
publication holds above. Fetching and merging `origin/main` was already up to
date at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`; the clean tested branch HEAD
was `a751de0f2e5848b2ff2ea34170362715624b9e39`. Source and test hashes still
matched the values recorded above.

The single unfiltered `bash scripts/check.sh` passed Ruff and **5,408 tests in
660.94 s**, exit 0, on Python 3.14.7. Its one warning was the Starlette/httpx
TestClient deprecation. All 139 public-helper tests passed, covering A1 and A2.
No source or test changes were required for this validation.

Submission S-1335 was refused because the hub's separate check timed out after
600 s. Its output had passed the release-evidence tests and reached approximately
75% of the suite without a reported assertion failure. This is a validation
timeout, not a completed hub pass. Lead message #5521 requests a longer hub
timeout or separately owned suite performance work. A subsequent fetch/merge
again found main unchanged. No tests were weakened, skipped or removed.
