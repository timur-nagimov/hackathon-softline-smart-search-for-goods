# T-1430: unknown versus excluded platform evidence

Research finding, 2026-11-27. **No acceptance or merge verdict.** Original
T-1387 regression acceptance remains open pending a recorded lead disposition.
Only this report is changed; helper, rank, oracle, source and historical evidence
are unchanged. No canonical/full-suite/feed/DEV/install/native/publication run.

## Decision for the lead

The disputed original fields assert a listed OS, not exclusivity. Exact `Windows`
and `macOS` values contain no `only`, `только`, exclusion or Linux-negative
statement. A Linux request therefore has **unknown** support, not proven conflict
and not proven suitability. Corrected T-1396 agrees. Do not coerce helper unknown
to conflict in rank/context to satisfy the old oracle.

SPEC F2 preserves requested OS constraints before ranking. F3 says unsuitable
platforms cannot be presented as satisfying the request. F4 explicitly prohibits
claiming a match from unknown or contradictory values and permits an explicit
unverified condition or suppression. It does not state that listing one OS
excludes every unmentioned OS. AC-5/6 do not add that closed-list assumption.
Thus both unknown and conflict must prevent positive confirmation; they describe
different evidence. Bare Windows does support a Windows request in this bounded
field contract; it does not settle Linux.

Smallest next change: lead records this semantic decision; T-1397 preserves the
helper's three values and the existing unverified-condition explanation. Give
T-1387 separate authority to add a successor audit with unknown expectations for
these exact bare fields, preserving the original test/capture byte-for-byte.
Keep explicit negative/contradictory fixtures strict. For a genuine equal-conflict
tie fixture use explicit Linux-negative fields, in a new test, rather than
retroactively changing the original source. Do not edit frozen labels or silently
replace the original audit. No such change is authorized or made by this report.

## Exact pins inspected

All hashes below are SHA-256 of the complete Git blob, not working-tree summaries.

| Commit | Path | SHA-256 |
| --- | --- | --- |
| `2f373ee6af47b3d2b3c43efbdd553d0faa05c5fb` | `src/search/platform_evidence.py` (6,133 bytes) | `10a0d1f66a022d3977b95d899c0197831b90dd142901bf2cf42749c4fd99f61a` |
| same | `docs/platform-evidence.md` | `6a9bc76ada2916d04f728fb865ab76d90dba7b445a0da2f85029612de2cf1419` |
| `6c04c039995b9a67a605b88e624e71be235d4dd1` | `tests/test_context_profile_conflicts.py` (10,748 bytes) | `d95e7626fcdf817facd4e5ec06e5615a7f807a10ecca70d64b78a5aa3488c95d` |
| `e1e5a7c9b6b6e7d8a2089f52ef3bb5285d348ee0` | `docs/qa/context_profile_conflicts/observations.json` (485,792 bytes) | `eb396ec7101d6a182de3717cad5d301e43779ed346a426dc22a3413d3ded370e` |
| `ab5141a4559901e5c89a83eb837e9988637c30d8` | `src/search/rank.py` (original audit application) | `f42fc2de5c704fbc2ad6fe90efbe56f1a7a83a282af64e774b6b715f1080d778` |
| same | `src/search/context.py` | `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc` |
| `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` | `src/search/rank.py` (this checkout baseline) | `6cdafbdcf64661b0564009413ecb8df34b7a5db723e3db3dc844171290b672e3` |
| same | `src/search/context.py` | `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc` |
| same | `SPEC.md` | `16c24874f51c6968a455a3c735298d58dd3c0ed474e0452d66d0f42dd81f996b` |

## A1: original inputs and exact disagreement

All rows are explicitly synthetic. Original `product()` sets variant name to
`Synthetic licence`, description to empty, URL to `https://example.test/{key}`,
and params, in order, to `К-во пользователей=13`, `К-во узлов={devices}`,
`Тип лицензии={license_type}`, `Операционная система={platform}`; every unit
is null. No title or fallback text adds platform evidence. Keys are
`synthetic:{key}`, SKUs `synthetic-sku-{key}`. Other model fields take their
original dataclass defaults; price is null. The exact oracle blob above is the
complete runnable input definition.

`explicit_observation` uses these three exact queries:

```text
антивирус на Linux на 13 пользователей новая лицензия
новая лицензия антивирус на 13 пользователей на Linux
антивирус на Linux на 13 пользователей продление
```

Products a/b/c/d respectively have `(platform, license_type, devices)`:
`(Windows, продление, 7)`, `(Linux, новая, 7)`, `(Linux, продление, 7)`,
`(Windows, новая, 7)`. The profile requests Windows, 99 users and 7 devices.
Explicit query Linux/13 users/new-or-renewal override the first two preferences;
only devices=7 applies as context. Original lines 156–158 require a/d
`constraint_status.os=conflict` and warning section. With the exact selected
field strings, helper calls for a/d are
`platform_status(['Linux'], ['Windows'], 'Synthetic licence\n') == 'unknown'`.
Independently expected OS status is unknown; b/c remain match. The applied
device context remains match on all four; the profile must not substitute
Windows for the explicit Linux query.

`tied_observation` uses query `антивирус`, profile Linux + 7 devices, all licences
new, and products `(a, Windows, 7)`, `(b, Linux, 8)`, `(c, macOS, 7)`,
`(d, Linux, 8)`. Original lines 185–199 expect:

| Product | Original context expectation | Derived/helper OS status; derived context |
| --- | --- | --- |
| a | OS conflict; devices match | unknown; OS unknown, devices match |
| b | OS match; devices conflict | match; unchanged |
| c | OS conflict; devices match | unknown; OS unknown, devices match |
| d | OS match; devices conflict | match; unchanged |

The original expects stable a,b,c,d ordering because every card has one
conflict. With unknown a/c OS evidence that premise disappears: existing
context sorting counts conflicts first, unknowns second, so a,c,b,d is the
derived order within these otherwise equal peers. This is a policy consequence,
not observed corrected-integration output. Stable ties still need testing on
genuinely equal evidence. The explicit case's warning-section assertion also
needs separate review when its only conflict disappears; an unknown condition
must remain visibly unverified regardless of section label.

Bounded public replay on this checkout executed the unchanged original
`explicit_observation` three times and `tied_observation` once, via real
`search` then `apply_context`. All four original functions passed under baseline
b48db30: a/d explicit OS conflict and a/c tied OS conflict; orders respectively
b,c,d,a (new), b,c,d,a (reordered new), c,a,b,d (renewal), a,b,c,d (tie).
The exact helper, separately called on those same selected variant fields,
returned unknown for disputed rows, match for Linux rows. Both results and
synthetic assembled recommendation paths are exercised by the original
functions. This is not recommendation-generator evidence. Historical capture
and source were inspected directly; original negative failures are preserved.

## A2: independent controls

Each row was a direct in-memory execution of the exact corrected helper blob.
Fallback is empty except the stated row. These are novel synthetic controls,
not catalogue observations. Expected status is derived from the evidence and
the documented bounded grammar, independently of the old oracle.

| Requested | Original field strings (separate list items) | Expected | Actual |
| --- | --- | --- | --- |
| Linux | `Windows` | unknown | unknown |
| Linux | `macOS` | unknown | unknown |
| Windows | `Windows` | match | match |
| Linux | `Windows; Linux не поддерживается` | conflict | conflict |
| macOS | `Windows; macOS not supported` | conflict | conflict |
| Linux | `Only Windows` | unknown, unsupported exclusive grammar | unknown |
| Linux | `Только Windows` | unknown, unsupported exclusive grammar | unknown |
| Windows | `Only Windows` | unknown, unsupported exclusive grammar | unknown |
| Android | `Supported platforms: macOS` | unknown | unknown |
| Linux | no fields | unknown | unknown |
| Linux | `x86-64` | unknown | unknown |
| Android | `Android`, `Android not supported` | conflict | conflict |
| Android | `Android`, `Android is supported?` | unknown | unknown |
| Linux | `Linux`; fallback `Linux not supported` | conflict | conflict |
| Windows + Linux | `Windows` | unknown | unknown |
| Android | `Android is supported` | match | match |

The explicit-only rows **do assert exclusivity in ordinary language**. A parser
that supports that grammar should derive conflict for requested Linux and match
for requested Windows. This helper does not support `only`/`только` clauses;
its unknown is a conservative unverified result, never permission to confirm
Linux. SPEC allows suppressing unsupported assertions. No helper fix is needed
to resolve the bare-field mismatch. If exclusivity recognition becomes required,
T-1396 needs a separately authorized bounded grammar/contract extension with
negative, same-OS, question, quote and additive `not only` controls. T-1397 must
not implement another parser or infer exclusion from every positive list.

Explicit negatives and contradictions with a recognized requested negative use
conflict; a question plus positive remains unknown. Neither may become match.
Unmentioned, absent and architecture-only evidence proves neither support nor
exclusion. Preserve all requested OS conjunctions and repeated original fields.

## Verification and remaining gates

Tiny commands used existing `.venv/bin/python -B -c` (public replay with
`PYTHONHASHSEED=0`), `subprocess.check_output(['git','show', pin+':'+path])`,
and `exec(compile(blob, pinned_filename, 'exec'), module.__dict__)`. No temporary
source copy or parser recreation. Helper run: **16 expected/actual assertions
passed**, with field reversal and caller-input preservation for every row.
Public replay: **4 unchanged original observation functions passed** in 5.77s
under the uncorrected baseline; helper disagreement remained observable.
SHA-256 of all **1,634 tracked files** was equal before/after the public probe;
helper/oracle Git bytes were also re-read and identical after it. Runtime was
Python 3.15.0, actual host `nagimov-timur-x`, cwd T-1430-e2-a1. No server.

Corrected assembled output was **not verified**: T-1397 reported new rank commit
`70604f4` and rank SHA-256
`0cbad3a164b48716b6cf947aab9acc7f0eaee5207af17dfb707bf1fcd6ca3b43`,
but `git show 70604f4:src/search/rank.py` failed with invalid object (exit 128).
Reading `git -C ../T-1397-e2-a1 show ...` also failed because that sibling
workspace was unavailable. Both attempts stopped before loading/replaying a
replacement rank; no source was fabricated. This report does not substitute
derived boundary behavior for integrated evidence.

A1: exact original source/query/profile/oracle and corrected helper mismatch
verified. A2: 16 bounded controls and preservation verified. Required final
original regression disposition, reviewed prerequisites, integrated public/API
and frozen DEV checks, canonical/native checks and independent review remain
with their owners and require their existing admissions. No full-suite claim.
