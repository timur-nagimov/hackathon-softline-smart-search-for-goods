# Supplied source platform evidence

`search.platform_evidence.platform_status(requested, fields, fallback_text='', *, selected_title='')`
returns the string `match`, `conflict` or `unknown`. It is a pure helper: no I/O,
catalogue lookup, query interpretation, certificate lookup or entitlement inference.
T-1397 owns integration into ranking, context and API consumers.

Pass canonical requested names as a list, and original selected-SKU OS/platform
parameter values as an ordered list of strings. Preserve repeated parameters;
do not join values or convert parameters to a dictionary. The helper reads these
sequences without changing their order, content or strings. Reordering fields or
requested names produces the same result; no last-field-wins rule applies.
Pass the original selected description in `fallback_text` and the original
selected SKU name in the optional `selected_title` keyword. Do not concatenate
them, use the product's aggregated description, or borrow another SKU's title.
The three positional arguments remain supported unchanged.

Canonical names are `Windows`, `Linux`, `Astra Linux`, `macOS`, `Android`, `РЕД ОС`.
Names are case insensitive in source strings, with Unicode NFKC, whitespace and
ё/е normalization. Recognized spellings include Windows/винд…, Linux/линукс…,
Astra Linux/Астра Линукс/Astra/Астра/Астре/Астру, macOS/mac OS,
Android/андроид… and РЕД ОС. Matches have word boundaries. Astra Linux is one
name; neither generic Linux nor a named distribution proves support for the other.
Unknown requested names, noncanonical request spelling and empty requests return
`unknown`. There is no vendor or query whitelist.

## Result and precedence

- `conflict`: at least one requested OS has an explicit negative assertion,
  even if another field or fallback asserts support. Contradictory positive and
  negative repeated fields therefore return `conflict`.
- `match`: every requested OS has positive evidence, without an unresolved mention
  of that OS or a detached unresolved source clause. Duplicated positives are fine.
- `unknown`: otherwise, including absent metadata, architecture alone, unsupported
  syntax, incomplete requests and an OS list that does not mention the requested OS.
  A different OS does not prove exclusion of an unmentioned OS.

Fields take priority over fallback positives. Fallback positives are considered
only when fields are absent, empty or contain only recognized architecture tokens.
An unknown platform or unresolved field blocks fallback confirmation. Fallback
negatives are always retained and can veto positive fields. A fallback bare name or
incidental title mention is not positive evidence: `Linux utility` is unknown;
`for Linux` and `Supported: Linux` are positive complete fallback clauses.
Use the original selected SKU's text, never aggregate sibling SKU evidence.

## Bounded syntax

The parser accepts complete clauses, rather than extracting a name from arbitrary
prose. Semicolons, bullets, newlines, periods, exclamation marks and `but`/`но`/`однако` separate
clauses. Dots inside numeric versions stay intact. A predicate applies to the
whole comma/slash/plus/ampersand/and/or/и/или list in its clause. Use a semicolon
for independently polarized lists. Optional numeric versions and x86, x86-64,
x64, 32-bit, 64-bit architecture tokens may follow names; they do not assert any
version or architecture suitability.

Accepted forms (OS means a recognized name or list):

| Form | Examples |
| --- | --- |
| Bare OS field, optional label | `Windows; Linux`, `ОС: Android / macOS` |
| Explicit platform label, also in descriptions | `Платформа Astra Linux`, `Платформа:Linux`, `Platform: macOS` |
| Positive prefix | `Supports Linux`, `Supported platforms: Android`, `Compatible with Astra Linux`, `Works on Linux`, `Поддерживает РЕД ОС`, `Совместимо с Астра Линукс`, `Работает на Windows` |
| Positive suffix | `Windows supported`, `Linux is supported`, `Linux, macOS поддерживаются` |
| Platform preposition | `for Linux`, `on Windows`, `для Android`, `под РЕД ОС`, `на macOS` |
| Negative prefix | `Does not support Linux`, `Not supported: macOS`, `Unsupported Linux`, `Not compatible with Linux`, `Excluded Android`, `Except Linux`, `Не поддерживает Linux`, `Несовместимо с РЕД ОС`, `Кроме Linux` |
| Negative suffix | `Linux not supported`, `Linux is not supported`, `Android unsupported`, `Android excluded`, `Linux не поддерживается`, `Linux, macOS не поддерживаются` |
| Complete additive pair | `Supports not only Linux but also Windows`, `Не только Linux, но и Windows` |

An additive pair without an explicit support predicate is accepted only in a
platform field. Incomplete `not only Linux`/`не только Linux` is unknown, never
negative evidence. In OS fields and descriptions, quoted strings (straight, curly, guillemet or backtick quotes)
make all platform mentions in that supplied string unresolved, including quoted
lists crossing clause separators. Quotation is not treated as a support assertion.

Question marks remain in their clause: `Linux?`, `Linux is supported?` and
`Linux не поддерживается?` are unresolved questions, not positive or negative
assertions. Unicode NFKC also makes fullwidth `？` unresolved. A repeated field
asking about a requested OS prevents confirmation even alongside an assertive
positive field. An independent assertive negative still returns `conflict`.
Independent clauses about other platforms retain their own polarity.

Unrecognized words and constructions stay unknown: future/planned/conditional
support, double negatives, nested parentheses, mixed predicates within a comma
list, architecture aliases, unknown OS names and arbitrary prose. A detached
clause such as `Linux; support unknown` or `Linux. Not supported` cannot silently
confirm Linux. Negation separated into a different field is also unresolved.
This is intentionally a small assertion grammar, not a universal natural-language
parser. Unsupported grammar may lose recall; it must not create confirmation.

## Selected title syntax (T-1499)

Only `selected_title` enables title parsing. A title may contain an optional
identity prefix of one to eight word/version tokens, followed by an optional
`for`/`on`/`для`/`под`/`на` preposition and a platform list. Prefixes containing
assertions, conditionals, negation, exclusion, substitution, competition, topic,
reference or migration wording are unresolved in both Russian and English.
The lexical categories use general word stems, independently of product names.
Internal word hyphens are allowed; dangling hyphens such as `non-` cannot be an
identity word. A platform at the beginning can itself be the selected identity.
The whole remainder must match these bounded SKU attributes:

- Numeric versions/architectures and an optional Special/Common/Professional/
  Enterprise/Standard/Home/Business Edition with numeric version.
- Optional numeric Russian user/device/computer/term clauses and renewal marker.
- Optional comma-separated architecture, quoted edition label, workstation/server
  role, licence type, or numeric purchase clause (optionally marked `для МСП`).

This recognizes `Synthetic Nimbus на Linux`, `Platform Tool Linux` and
`MaxPatrol VM 2.0 Linux на 15 пользователей на 2 года продление`, as well as unseen
identities/platforms such as `Orion Studio for macOS`. It does not recognize
`Linux utility`, `Guide to Linux`, conditional support, or arbitrary surrounding
prose. Whole unquoted negative assertions after a title identity still veto.
Question marks, including fullwidth marks, keep title evidence unresolved.

Quotes around metadata such as `macOS 14, «Premium»` do not quote the platform;
`"macOS" 14` and `Orion Studio Linux, «Windows»` remain unresolved. Only the
original selected title is interpreted this way. The same identity/platform text
passed as description remains unknown unless it is an explicit platform clause.
Quoted attributes and licence-type values with uncertainty wording also remain
unresolved: `Linux, «не поддерживается»`, `Linux, "not supported"` and
`Linux, тип неподдерживаемый` cannot confirm the platform.

When a selected title is supplied, unrelated non-platform description clauses
(for example interface language and delivery terms) are ignored. Platform
mentions retain their own positive/negative/unknown status; detached support
assertions and negation/substitution/topic wording remain unresolved, including
`Не совместим`, `Работа не гарантируется` and `Без поддержки`. Bullets separate actual feed attributes, so
`Платформа: Linux` is read independently of language, term and client fields.
Informative OS fields still block all title/description positives; architecture
alone does not. Explicit requested negatives from any source always veto.

The exact fixture title for SKU `517991` starts `Astra Linux Special Edition 1.8`
and has the unrelated quoted edition `«Орел»`: it confirms Astra Linux. SKU
`531861` starts `ALSE` and confirms no Astra identity. Both have architecture
`x86-64` and a bullet description `Платформа: Linux`; generic Linux never proves
Astra Linux, and the sibling title never supplies evidence. These IDs appear only
in fixture tests/documentation, never as parser conditions.

Focused validation: `uv run --offline --no-sync pytest -q
tests/test_platform_evidence.py` passed **224 tests** (the original 98 controls
unchanged plus 126 new cases); owned-path ruff passed. Tests cover every
canonical platform, exact source strings via the real feed parser, explicit
negation vetoes, field precedence, source separation, quoted/questioned/
conditional titles, detached assertions, scope, ordering and input preservation.
Literal internal-marker syntax in titles is unresolved, including fullwidth
spellings after normalization, and cannot be mistaken for parsed platform IDs.
T-1397 owns caller wiring and complete integration validation.

### T-1499 merged-main validation

This is the first submission's validation, not evidence that the later review
blockers were absent. S-1419 was returned by T-1523 despite this passing suite.

Implementation `7b56000` and the title-marker guard `3eb886f` were checked after
merging `origin/main` `e44e020` via `b461270`. One unfiltered
`bash scripts/check.sh` on `3eb886f` exited **0**: Ruff passed and **6,332 tests
passed** with three existing Starlette deprecation warnings in **500.11s**.
The focused helper check passed **157 tests in 0.65s**. The complete diff against
main was reviewed; only the helper, its tests and this document changed, with
all original helper tests preserved. No shared wiring or frozen inputs changed.
The full-check log is retained locally at `.pytest_cache/T-1499-check.log`.
T-1397 must separately wire the new keyword and check rank/context/API behavior.

### T-1523 review repair

The original title prefix accepted negation and unrelated-topic words as product
identity. Exact review cases such as `non-Linux`, `no Linux`, `нет Linux`,
`excluding Linux`, `вместо Windows`, `instead of Windows`, `Конкурент Astra Linux`,
`Rival of Astra Linux`, `Гайд Linux`, `Учебник Linux`, `Альтернатива для Windows`,
`Replacement for Windows` and `Эмулятор Android` now return `unknown`. These
phrases do not establish source incompatibility, so they are not upgraded to
`conflict`; a separate explicit negative still wins. No product/title whitelist
or new interface argument was introduced.

Shared RU/EN semantic categories now guard title identities, comma attributes
and detached description clauses. New tests cover all review reproductions,
fresh exclusion/substitution/reference/competition/emulation word forms,
positive hyphenated identities and six-platform compositions. The original
157 tests remain unchanged. The first 51 review regressions reproduced **46
failures and 5 passes** before the repair; the repaired suite passes **224 tests
in 1.31s**, with owned-path Ruff and `git diff --check` passing.

Conservative recall remains intentional: titles outside the bounded grammar
(including `(лицензия)` or `Astra Linux SE` suffixes) remain unresolved, and an
unresolved mention can block a same-platform description positive. Comma-list
negation still applies to the entire list, including in titles; for example
`Orion Studio Linux, Windows не поддерживается` conflicts for both platforms.
The negative-title scan is designed for short feed SKU names and can grow
quadratically on long synthetic inputs. T-1397 was informed of these retained
nonblocking limitations; no caller or catalogue changes were made here.

After repair commit `445b615`, `origin/main` `4933de8` was merged via `4fdf60d`.
One unfiltered `bash scripts/check.sh` on `4fdf60d` exited **0**: Ruff passed and
**6,872 tests passed**, with three existing Starlette deprecation warnings, in
**657.95s**. This is the actual measured pytest duration; it does not promise
completion within the hub's separate 600-second limit. The local log is
`.pytest_cache/T-1499-review-check.log`. The whole final three-file diff was read,
`git diff --check` passed, and no original test or shared wiring was changed.

### Recovery after runner restart

S-1443 was refused after the hub check received SIGKILL at 41% of 7,001 tests;
Ruff had passed and no assertion failure was reported. Lead message #6002
confirmed the R-1002 restart caused the kill and directed a main merge, focused
acceptance check and resubmission, without another local full run. This restart
does not count as the single retry allowed for an ordinary timeout-only refusal.

After merging `origin/main` `91f651d`, the focused public-helper suite passed
**224 tests in 0.45s**; owned-path Ruff and `git diff --check` passed. The helper
and tests remain unchanged from repair `445b615`; only main merges and validation
documentation changed since the green 6,872-test full run recorded above.

S-1449 subsequently hit the hub's 600-second timeout at 49% of 7,058 tests,
without reported assertion failures. For the single ordinary retry allowed by
standing rules #5975/#5996, `origin/main` `ecc52b0` was merged via `d892f1c`.
The unchanged helper passed **224 focused tests in 1.18s**; owned-path Ruff and
`git diff --check` passed. No additional local full run was made. If this retry
also times out, the task must block on check-performance task T-1530 with a clean
branch; the earlier restart kill remains excluded from this retry count.

### Resumed validation after T-1530

T-1530 merged and the task resumed under lead message #6033. Current
`origin/main` was merged without conflicts at `e32d564`. The helper and tests
remain byte-identical to review repair `445b615`; the original 98 controls and
the complete pre-review 157-test source remain unchanged. The complete diff
against main was read and contains only the three owned files.

`uv run --offline --no-sync pytest -q tests/test_platform_evidence.py` passed
**224 tests in 0.93s**. Owned-path Ruff and `git diff --check` passed. Six fresh
one-shot public-helper probes also passed: an unseen Cyrillic product title on
РЕД ОС and an explicit macOS description label matched; an explicit РЕД ОС
exclusion conflicted; reference wording, a fullwidth platform question and
Windows-only evidence for a Linux request stayed unknown.

One unfiltered `bash scripts/check.sh` at `e32d564` exited **0**: Ruff passed and
**7,343 tests passed in 407.13s**, with three existing Starlette deprecation
warnings. The local log is `.pytest_cache/T-1499-resumed-check.log`. No server
was started. The following commit records validation only; T-1397 still owns
selected-SKU rank/context/API wiring and complete integration validation.

## Examples and checks

| Requested | Fields | Result |
| --- | --- | --- |
| Linux | `Windows; Linux не поддерживается` | conflict |
| Windows | `Windows supported; Linux not supported` | match |
| Linux | `Linux`, `Linux not supported` | conflict |
| Linux | `Linux`, `Linux support planned` | unknown |
| Linux | `x86-64` | unknown |
| Android, macOS | `Supported: Android / macOS` | match |

`tests/test_platform_evidence.py` exercises the public helper directly with small
synthetic records, covering A1 and A2 without changing frozen catalogue labels or
the independent T-1387 oracle. Run with existing dependencies:

```sh
.venv/bin/python -m pytest -q tests/test_platform_evidence.py
.venv/bin/ruff check src/search/platform_evidence.py tests/test_platform_evidence.py
```

These verdicts assess supplied platform assertions only. They do not certify
compatibility, selected product relevance, licence rights, price or stock.

## Historical canonical validation, 2026-11-27 UTC

This evidence describes the implementation before the question-punctuation
repair below. S-1330 was rejected by T-1426 despite the passing suite; this is
not full-check evidence for the corrected implementation.

Implementation commit `4dd30cbdabdae3ea589a576f4b3481961535b88d` was retained
unchanged and merged with `origin/main` at
`0cc3553` (including T-1232 and T-1345), producing checked commit
`4816300fbf0268c2c44322b17515801e0621db66`. The existing environment was usable;
no installation, feed acquisition or standalone focused-test repeat was needed.
The earlier direct public-helper run passed all 63 synthetic cases in 0.04s.

Under the task's conditional R1001 admission, the hub check processes actually
exited before this check started. Fresh preflight on `nagimov-timur-x`, in
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1396-e2-a2`,
found no heavy process and sampled runner union RSS of 1,217,396,736 bytes.
One unfiltered `bash scripts/check.sh` then exited **0**: ruff passed and
**5,263 pytest tests passed**, including the 63 helper cases, in 563.75s.
Pytest reported one Starlette test-client deprecation warning.
External guard session 6564 reaped job root PID 37591; measured command wall
time was 577.401507s. No guard stop or timeout occurred, and no observed job
PID remained afterward. No server was left running.

The external monitor used `ps` PID/parent/process-group/RSS snapshots, counting
the runner and job PID union once per PID. Its configured polling period was
**0.5s**, with 1,071 snapshots. Actual snapshot gaps in seconds were minimum
0.526357, median 0.536717, p95 0.544052, p99 0.579925 and maximum **2.339755**;
one gap exceeded 1s. This scheduling/collection deviation was reported during
the run and is retained here; the check was not rerun. These samples do not
establish a continuous memory bound. Sampled RSS maxima were 6,797,770,752 bytes
for the job and 8,026,177,536 bytes for runner plus job, below the exact
7,000,000,000-byte job and 10,000,000,000-byte union guard thresholds.
The configured timeout was 1,800s.

SHA-256 manifests of every tracked input before and after the command were
identical. Raw guard, logs, snapshots and manifests are retained in the owned,
ignored `data/platform-evidence-check/` directory. Their identities are:

| File | SHA-256 |
| --- | --- |
| `guard.py` | `976c72151c8e84d15d27897a2ab434babb1b27d89c48b1f73f16b3c7b0fb8409` |
| `check.log` | `9740ec857ee74ffabb968c4e1a2b69b7856a3f4428377c8169b0e88b2096ff24` |
| `snapshots.jsonl` | `d6f04233abd6284cb121afc08585e7bcf3d9eb13d91575982b66fe1f2f2aab17` |
| `preflight.json` | `a1b027b11df3f7796316f6b196d9c0072c5234d2dddd01eea882c2bd8d653dbc` |
| `inputs-before.json`, `inputs-after.json` | `79a64884268fd90d6298b5ca80f80d24f9dc813a796f8b156ab3f06a4f68be20` |
| `terminal.json` | `024c06e5b7423374fc6c93b68e178940a1b529b47e62c304bb878bf796c40113` |

A1 is covered by RU/EN negative fields returning `conflict`, supported Windows
controls returning `match`, and fallback positives failing to override negatives.
A2 covers repeated contradictions, six canonical platforms, mixed lists,
unknown/architecture/absent evidence, bounded additive and quote controls,
fallback precedence, permutations and caller-input preservation. The complete
check passed without weakening the independent oracle or changing frozen data.
The post-check commit adds only this validation record; T-1397 still owns
consumer integration. No shared imports or wiring were changed.

## Question-punctuation repair after S-1330 rejection

T-1426 found that treating `?` as a clause separator turned support questions
into positive assertions. The new regression first reproduced this defect:
`Linux?` returned `match` and the focused test failed. The repair retains `?`
inside the clause and explicitly marks question-bearing clauses unresolved
before evaluating either positive or negative support templates.

The focused suite now contains the original 63 controls and 35 new cases for
A3: RU/EN questions, repeated positive plus question fields, fallback questions,
negative questions, fullwidth punctuation, six platforms, mixed assertive
clauses, field/request permutations and caller byte preservation. Assertive
`Linux` still matches, and unambiguous `Linux not supported` still conflicts.
No existing test, independent oracle or frozen label was weakened or changed.
`.venv/bin/python -B -m pytest -q tests/test_platform_evidence.py` passed all
98 tests in 0.05s. Owned-path `ruff check` and `git diff --check` also passed.

The earlier full-check and native submission results remain historical. After
this source change, the amended objective revoked the previous admission.
Only bounded helper tests and owned-path lint ran during repair.

## Corrected author validation, 2026-11-27 UTC

The corrected commit `2f373ee6af47b3d2b3c43efbdd553d0faa05c5fb` was merged
with current `origin/main` at `84a10540`, producing checked commit
`d54cfdb91a0f92aabf917c6f84e325507f5c0424`. Helper and test bytes were
unchanged: SHA-256 `10a0d1f66a022d3977b95d899c0197831b90dd142901bf2cf42749c4fd99f61a`
and `0475814a0ffe791c26c1b453c7d07c599e5f805c3c41ff2ba8f2a1e068b0e650`,
respectively. Existing dependencies were usable; no install or standalone
focused-test repeat was performed.

Under the new author-check-only R1001 admission, fresh whole-host process
inspection found no heavy job on `nagimov-timur-x`. Runner root PID 28926 and
all descendants, counted once per PID, sampled 1,278,115,840 bytes at launch.
The checkout was
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1396-e2-a3`.
One unfiltered `bash scripts/check.sh` exited **0**: ruff passed and **5,354
tests passed**, including all 98 helper regressions for A1/A2/A3, in 565.75s.
The only warning was the existing Starlette test-client deprecation warning.
Session 2908 reaped check root PID 50756. Recorded UTC start/end were
`01:24:18.406113` / `01:33:57.431493`; monotonic command wall time was
578.955452s. No guard stop or timeout occurred. All tracked input hashes,
their listing and HEAD were identical before/after; no job PID remained and
cleanup inspection found no heavy job. No server was started.

The external guard used a configured **0.5s** polling period and 1,066
snapshots. Actual gaps in seconds: min 0.530134, median 0.540867, p95 0.550926,
p99 0.584920, max **2.083810**, with **one gap over 1s**. The deviation was
disclosed and accepted by the lead in message 4573; no check was repeated.
Sampled RSS maxima were **6,559,105,024 bytes** for the job and
**7,775,354,880 bytes** for the PID-deduplicated runner-plus-job union, below
the exact 7,000,000,000 / 10,000,000,000-byte guard thresholds. These samples
do not establish a continuous memory bound. Timeout remained 1,800s.

New raw evidence is retained in the owned ignored directory
`data/platform-evidence-check/author-d54cfdb/`. The earlier attempt's raw files
were absent from this resumed checkout; their historical identities above
remain preserved. New file identities were read back and verified:

| File | SHA-256 |
| --- | --- |
| `guard.py` | `4adf7004cbd29de66c1a12ee6ea84b63bbb5d866d7425d79decb7dc7dd2e4cb0` |
| `check.log` | `333baa98a1370680fa3feb418dd45e65ec274e435c901ba000bbb731113f438a` |
| `snapshots.jsonl` | `43b667ea5e7b4b39e419aaa950ed64f5be8e3bcf60f5063847cf98f511ad44d5` |
| `preflight.json` | `79daa3ebc765cb19c1ce35e17c03563db1ce0629ed884278e059165ae4ee4b35` |
| `inputs-before.json`, `inputs-after.json` | `a317ae35e9b8ae3a5657dd6c85e496de22bea4e429cb19ffb83f74b9a0a992e3` |
| `terminal.json` | `d4ca3f4b844e72312d608c139a688c367aa1abfa544f3374a68df05b4e065a91` |

The post-check change recorded documentation only. At that checkpoint,
publication/native submission required separate admission under the then-current
task contract. T-1397 continues to own consumer integration; no shared wiring,
oracle or frozen data changed.

## Resumed integration checkpoint, 2026-11-27

Standing rule 5424 and the current task objective lift the earlier publication
holds and require merging main, one `bash scripts/check.sh`, then submission.
Main `b48db30` was merged into this branch at
`43d3cc02fa71f8e18d3e06e7b8658cd40352dde5` without conflicts. The helper and
test hashes still match the corrected author validation above. The whole task
diff was reviewed and `git diff --check` passed.

The newer standing rule 5525 requires waiting for T-1443 to merge: the current
full suite exceeds the hub's 600-second check timeout. T-1443 was still claimed
when this checkpoint was recorded. No new full check or submission ran in this
attempt. After that dependency merges, merge current main, run the required
check once, and submit with fresh results for A1, A2 and A3.

## Current-main validation after T-1443, 2026-11-27

T-1443 merged in main `71407baa424a39de439587513b9861fa43a1a8d1`.
This branch merged that main without conflicts at
`ba6aeef51fd619523af58a50cdca8f1245cec966`. `bash scripts/install.sh`
successfully installed the updated committed lock, including pytest-xdist and
execnet. The whole owned diff was reviewed; only this document, the helper and
its tests differ from main. Helper and test SHA-256 values remain identical to
the corrected author validation above. No shared wiring or independent oracle
was changed.

One unfiltered `bash scripts/check.sh` exited **0** at that integrated commit:
Ruff passed and **5,369 tests passed in 600.90s**, using three workers. The three
warnings were the existing Starlette test-client deprecation, reported once per
worker. This is the observed duration on this checkout, not a guarantee that a
separate hub run will finish within its 600-second timeout. No check was retried
and no server was left running.

The full run includes all 98 public-helper regressions: A1 RU/EN exclusions and
Windows controls; A2 contradictory, absent, architecture, bounded syntax,
six-platform, fallback, ordering and input-preservation controls; A3 question,
NFKC punctuation, repeated positive/question, fallback and assertive controls.
The subsequent change records validation only. T-1397 still owns integration
into selected-SKU ranking, context and API consumers.
