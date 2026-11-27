# Saved site parser repair, 2026-11-26

`scripts.capture_baseline.parse_results(raw)` retains its `(status, results)` interface.
Successful results contain at most ten ordered visible names, same-site HTTP(S) URLs,
and an initially null `product_key`. Name mapping and cache validation remain separate.

The genuine server response collected by agent A1355 at
`2026-11-26T20:55:21.152804Z` from
`https://store.softline.ru/search/?query=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80`
was HTTP 200, 807390 bytes, SHA-256
`55bcefd9687d846b642508f98d9d8001e49a92540f5b5eb4fd4f7d7e26f4e8f5`.
T1036 supplied these original-byte identifiers independently of this repair.
The lead independently verified and retained the full source on R1002;
the repair workspace is on R1001 and cannot read that runner's paths.

`tests/fixtures/site_parser_20261126/server-fragments.json` retains exact fragments
supplied by the lead in agflow #3338, with character offsets into that source.
`server-first-eleven-anchors.html` contains the first eleven exact anchor spans
supplied by T1036 in #3343 (source revision `0189071`), joined with newlines.
The new tests supply explicitly synthetic container closing tags, verify the first
ten decoded names and complete URLs, and check the genuine privacy fragment.
These fragments are not represented as a complete unchanged response.

The original adapter rejected global SmartCaptcha resource and privacy references
before parsing, and omitted the actual result selector. The repair accepts
`a.b-product-item__description` inside `.b-search__result`. Existing legacy
selectors remain supported. Hidden, template, script, navigation and widget
contexts cannot supply products. HTML entities are decoded and visible whitespace
is normalized without sorting or deduplicating the observed ranking.

Visible challenge markup, challenge iframes/forms, a standalone CAPTCHA marker or
the visible instruction to confirm the visitor is not a robot takes precedence
over unrelated product cards. Script/link metadata and privacy prose alone do not
prove a challenge. Unknown markup, invalid text encoding and incomplete result
containers stay unavailable. This saved-HTML adapter does not evaluate external
CSS or execute JavaScript.

Existing explicit empty-result selectors and their tests are preserved. No genuine
empty response has been supplied: T1036's `qzxvplm123` probe actually returned five
AI result cards. That observation must not be represented as an empty result.
Synthetic visibility controls in `tests/test_genuine_baseline_parser.py` are
explicitly labelled and are not website evidence.

This repair makes no requests and changes no acquisition authorization, robots
policy, cache provenance validation, importer, frozen labels or evaluation metrics.

Validation on 2026-11-27 at frozen revision
`09fae348294188a3bb85e170628ed4358bba7118`, after merging `origin/main` at
`78b4dbb`, used `/usr/bin/time -p bash scripts/check.sh` on R1001
(`nagimov-timur-x`, `/Users/nagimov-timur`). Ruff passed and all 4911 tests
passed, including the new genuine-fragment regressions and unchanged baseline,
capture, provenance and rate-control tests. Pytest took 440.69 seconds;
the whole command exited 0 in 455.53 seconds with one dependency deprecation
warning. Runtime code, tests and fixture bytes stayed frozen throughout the check;
this validation paragraph was added afterward as a documentation-only change.
Execution on the retained complete original response remains an independent
lead review step; the source fragments passing here do not establish that result.

The lead subsequently verified the complete original response against submitted
revision `7487a490bc14aa92c2a93ab1a400fc1bcf9622e7` (agflow #3543/#3544): the
807390-byte original matched its independently supplied SHA-256 before execution,
and `parse_results` returned `ok` with all ten expected ordered names, complete
URLs and null product keys. This is historical evidence for that exact revision.

Review S-1317 then exposed two visibility defects. Product-ineligible chrome
also excluded visible challenge text, while hidden token inputs and resource
elements with CAPTCHA IDs could falsely stop a capture. New synthetic tests
reproduced 42 failures before the repair, including the real `Capture.get` path.
Challenge text now uses all visible text regardless of product eligibility;
non-rendered head/resource elements and hidden inputs cannot signal a challenge.
Product exclusion from chrome stays unchanged. The offline capture regressions
verify durable stopping after a visible challenge, and two successful requests
without a stop marker when only invisible metadata accompanies valid results.
The corrected parser and unchanged baseline/capture/cache regressions pass 217
focused tests. Complete-body validation must be repeated on the corrected revision.

The corrected tree, frozen at `92db90c43317cf2055063c8529e2c9ddc365da77`
after integrating `origin/main` at `c69a82b`, passed one admitted unfiltered
`/usr/bin/time -p bash scripts/check.sh` on the same R1001 runner. Ruff passed;
pytest reported 4971 passed, one dependency deprecation warning and 424.70 seconds.
The process exited 0. The external timer emitted `real 281.43`, `user 378.10`,
`sys 25.47`; these differing timer readings are retained as emitted, without
claiming they agree. Code, tests and source fixtures stayed frozen throughout;
this result attribution was added afterward as a documentation-only change.

Later lead evidence in agflow #3702 supersedes the pending complete-body check:
agent A-1383 independently executed corrected revision
`92db90c43317cf2055063c8529e2c9ddc365da77` against the retained ordinary
807390-byte original, after verifying its SHA-256 above. It returned `ok`, with
all ten names and complete query-position URLs equal to independently expected
values. The lead also verified visible chrome challenges, invisible metadata and
the real offline `Capture.get` stop behavior. This is attributed independent
evidence, not a local complete-body replay. The same message corrects S-1321's
status to failed after its interrupted publication; it is no longer pending.

On continuation, current `origin/main` at `b48db30` merged without conflict in
`a0444ea`. The parser Git blob remains
`5994b41fd3ed0ce82ceaaeb68140286ebde2ac40`, identical to independently verified
`92db90c`; its tests and source fixtures are also unchanged from that revision.
The focused command
`uv run --offline --no-sync pytest -q tests/test_genuine_baseline_parser.py tests/test_baseline_capture.py tests/test_capture_cache_provenance.py tests/test_capture_cached_rows.py tests/test_baseline_cache_integrity.py`
passed all 179 tests in 0.75 seconds. Scoped Ruff and `git diff --check` passed,
and the complete task diff was reviewed. No live requests were made.

A new full project check remains required after integration. Standing rule #5525
requires waiting for T-1443's check-timeout repair before running it and submitting;
T-1443 was still active at this checkpoint. Historical full-suite passes above do
not establish a pass on the newly integrated main. Genuine-empty validation still
belongs to T-1036 because no genuine empty page has been observed.

After T-1443 merged, continuation A-1610 integrated `origin/main` at
`71407baa424a39de439587513b9861fa43a1a8d1` without conflict as
`bbc07dda3337929ee238de5762a2ca8c513d2552`, then installed the committed lock
with `bash scripts/install.sh`. One unfiltered
`/usr/bin/time -p bash scripts/check.sh` on that frozen revision exited 0:
Ruff passed and all 5322 tests passed in 368.17 seconds using three workers.
The command timer reported `real 369.89`, `user 852.20`, `sys 54.18`;
three dependency deprecation warnings came from FastAPI's TestClient import.
This resolves the T-1443 wait and current-main check requirement above.

The complete owned diff was reviewed and `git diff --check` passed. Parser,
test and fixture bytes remain identical to `92db90c`; the parser blob is still
`5994b41fd3ed0ce82ceaaeb68140286ebde2ac40`. The independently hash-verified
complete-response proof in #3702 therefore applies to this unchanged parser;
the local full suite also passed the genuine-fragment/top-ten and offline
`Capture.get` review regressions. Only this validation note was added after
the check. No live requests were made. Genuine-empty validation remains with
T-1036; no genuine empty response has been observed.
