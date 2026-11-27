# Source-faithful platform context regression (T-1431)

Bounded independent successor, 2026-11-27. **Staged diagnostics only; no final
integrated-main, canonical, native, publication or review clearance.** Lead
disposition #5011 accepts T-1430's semantic finding; #5031 makes this successor
the independent valid-source gate for T-1397 and prohibits native submission
during this phase. Original T-1387 evidence remains historical and unchanged.

## Interface and source decision

Run `tests/test_context_platform_source_faithful.py` through ordinary pytest
imports after reviewed T-1396/T-1397 integration. The test has no skip, xfail,
automatic overlay, helper-derived expected verdict or production replacement.
Only the new test and this report are changed. No shared wiring is required.

SPEC F2 preserves the requested OS before ranking; F3 retains selected-SKU
constraints and price/URL identity; F4 says unknown or contradictory values
cannot establish a match. AC-5/6 do not make positive platform lists exclusive.
Bare `Windows` and `macOS` assert no Linux exclusion. For requested Linux their
literal expected status is **unknown**; `Linux не поддерживается` proves
**conflict**; bare `Linux` in the OS field proves **match** in this bounded
source contract. None of these is a compatibility certificate.

This replaces the unsupported *expectations*, never the historical bytes.
Unknown must stay visibly unverified. It must not become conflict just to
satisfy the old oracle, nor become a positive confirmation. Contradictory
positive and negative assertions remain conflict. The helper's unsupported
`only/только` grammar remains outside this task; no parser extension is made.

## Pins and custody

Base/current local origin main: `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
Successor test commit: `455b5d7`. Exact read-only Git blobs, SHA-256:

| Commit / path | SHA-256 |
| --- | --- |
| `2f373ee6af47b3d2b3c43efbdd553d0faa05c5fb:src/search/platform_evidence.py` (6,133 bytes) | `10a0d1f66a022d3977b95d899c0197831b90dd142901bf2cf42749c4fd99f61a` |
| `70604f490077582fb1e97d11b2d064896ec58c1b:src/search/rank.py` (31,894 bytes) | `0cbad3a164b48716b6cf947aab9acc7f0eaee5207af17dfb707bf1fcd6ca3b43` |
| `fb3ea96a869a41fb4cd3717deff37305dfb84601:src/search/rank.py` | same rank hash |
| `6c04c039995b9a67a605b88e624e71be235d4dd1:tests/test_context_profile_conflicts.py` (10,748 bytes) | `d95e7626fcdf817facd4e5ec06e5615a7f807a10ecca70d64b78a5aa3488c95d` |
| `e1e5a7c9b6b6e7d8a2089f52ef3bb5285d348ee0:docs/qa/context_profile_conflicts/observations.json` (485,792 bytes) | `eb396ec7101d6a182de3717cad5d301e43779ed346a426dc22a3413d3ded370e` |
| same historical commit, `docs/qa/context_profile_conflicts/README.md` (6,446 bytes) | `6a998f03e3a606e7a6b74efe4b6e2919230d6bd554530ec48c769eddb0108366` |
| same historical commit, `docs/qa/context_profile_conflicts/capture.py` (2,532 bytes) | `2d77ce7dae8bd6f84e0cc138606259727d609291b1af35f5ce3e6b785197d4ec` |

All pins were available locally. No original audit commit was merged. The exact
oracle and capture were hash-verified before/after every staged pytest process;
all 1,634 tracked files retained their hashes. A subsequent independent tiny
fixture-custody replay after the test commit compared all 1,635 tracked files
before/after. It also executed just the original fixture constructors from the
unchanged oracle blob: all eight original explicit/tied Product dictionaries,
all three exact queries and the explicit profile equal the successor's inputs.
No original invalid expectation was executed or silently rewritten.

## A1: exact input and assembled response

Original `product()` fields are reproduced, including variant name
`Synthetic licence`, empty description, null price, SKU `synthetic-sku-{key}`,
URL `https://example.test/{key}`, ordered user/device/licence/OS params and nested
synthetic provenance. The explicit four rows are:

| Key | OS field | Licence | Users / devices |
| --- | --- | --- | --- |
| a | Windows | продление | 13 / 7 |
| b | Linux | новая | 13 / 7 |
| c | Linux | продление | 13 / 7 |
| d | Windows | новая | 13 / 7 |

The original profile requests Windows, 99 users, 7 devices. Exact queries:

1. `антивирус на Linux на 13 пользователей новая лицензия`
2. `новая лицензия антивирус на 13 пользователей на Linux`
3. `антивирус на Linux на 13 пользователей продление`

Expected and actual OS verdicts on every query are a/d **unknown**, b/c **match**.
Explicit Linux/13 users/new-or-renewal override the profile's OS/users;
only devices=7 applies, with context match for all four. The tested first
product is b for new and c for renewal. Observed orders are **b,d,c,a** for
both new queries and **c,a,b,d** for renewal. Context preserves the incoming
search order and every original card field.

Unknown OS adds `Ограничения требуют проверки: os (unknown)`.
A separate licence conflict retains `Требует проверки ограничений`; with no
licence conflict the category section remains `По намерению` with that explicit
unknown warning. This satisfies F4's unverified-condition policy without
misreporting unknown OS as exclusion.

The independent source controls below each run through real broad
`search → apply_context` and explicit Linux search, in memory and SQLite FTS.
Both results and explicitly synthetic assembled recommendation cards are checked.
Expected and actual verdicts agree in every row:

| Ordered OS field values | Description | Expected = actual |
| --- | --- | --- |
| Windows | empty | unknown |
| macOS | empty | unknown |
| absent | empty | unknown |
| x86-64 | empty | unknown |
| Linux? | empty | unknown |
| Linux | empty | match |
| Windows; Linux не поддерживается | empty | conflict |
| Windows supported; Linux not supported | empty | conflict |
| absent | Linux не поддерживается; Windows | conflict |
| Linux is not supported | empty | conflict |
| Linux / Linux not supported (separate repeated fields) | empty | conflict |
| Linux not supported / Linux (reversed repeated fields) | empty | conflict |
| Linux | Linux не поддерживается | conflict |

The four original negative strings remain present, now with strict conflict
expectations rather than the historical conflict-or-unknown allowance.

TestClient uses four tiny products. Product a has unknown, explicit-negative,
and positive siblings at **173.25 / 251.5 / 811.75**, with distinct original URLs.
Broad HTTP search selects the unknown SKU, and public context on that actual
HTTP response yields unknown without borrowing the positive sibling's evidence.
Direct `/variant-badges` requests give unknown/conflict/match for the respective
SKUs. Explicit Linux `/search` selects the positive sibling with its **811.75**
price and `https://example.test/positive` URL. Cross-product SKU selection is 404.
Both in-memory and FTS-backed API startup paths pass. The API has no profile
input; this does not claim a new HTTP context interface.

## A2: tie proof, noninterference and bindings

The exact original tied rows a/b/c/d are Windows/7, Linux/8, macOS/7, Linux/8;
all licences are new. Profile: Linux, devices=7. Expected and actual:

| Key | OS | Devices | Context ordering implication |
| --- | --- | --- | --- |
| a | unknown | match | zero conflicts, one unknown |
| b | match | conflict | one conflict, zero unknowns |
| c | unknown | match | zero conflicts, one unknown |
| d | match | conflict | one conflict, zero unknowns |

The original assumed equal severity; it is not equal. Observed and asserted
order is **a,c,b,d**, independently in results and synthetic recommendations.

The new true tie changes only a's OS to `Windows; Linux не поддерживается`
and c's OS to `macOS; Linux not supported`. They now have explicit OS conflict
and matching device count, while b/d have OS match and explicit device conflict.
Every card therefore has **exactly one conflict and zero unknowns**. Real search
produces identical score components, relevance and section, with empty hard-query
constraints; recommendation relation also agrees. The otherwise identical peer
priority is evidenced, not assumed from a bare OS list. Stable original order
**a,b,c,d** is both expected and observed, including repeated requests.

The tests preserve all response fields except added context annotations and
permitted peer ordering, bind each selected SKU to its unchanged original
variant/price/URL, and compare products/profile/response before/after.
Profile `None` returns the original payload. Interleaved Windows/Linux profiles
and edits to nested context evidence and synthetic relationship notes cannot
change a repeated response or the inputs. Changing the displayed price or URL
causes context **unknown** with empty evidence. An unrelated `рецепт торта`
query retains four genuine synthetic catalogue keys, zero relevant results and
fallback sections even when the context OS itself matches.

## Commands and results

Actual runtime: Python 3.15.0, host `nagimov-timur-x`. Existing uv environment,
one dedicated pytest process at a time; no listening server or feed access.

- Strict ordinary imports on unchanged baseline:
  `.venv/bin/python -B -m pytest -q --tb=no -rN tests/test_context_platform_source_faithful.py`
  → **32 failed, 8 passed in 0.72s**, exit 1. This is retained negative evidence:
  the current main does not contain the reviewed helper/rank integration.
- Exact real-source staged diagnostic below → **40 passed in 0.71s**, exit 0.
  It is diagnostic evidence only, not ordinary integrated-main proof.
- `uv run --offline --no-sync ruff check tests/test_context_platform_source_faithful.py`
  and `git diff --check` passed.
- Development diagnostics initially had six explicit-case assertion failures
  from newly written overly specific prose/section assumptions (6 failed,
  34 passed: 4.08s, 0.73s, 0.72s). Inspection of the exact rank source resolved
  these: unknown OS has an explicit verification warning; a *separate* licence
  conflict controls the section. No source-status, tie, historical test, or
  acceptance requirement was weakened. All original audit bytes stayed intact.
- The existing Starlette TestClient deprecation warning was emitted. No package
  installation was performed. A shell heredoc was refused before execution;
  the same Python was run using `-c`.

To reproduce the staged run, execute this Python with `.venv/bin/python -B -c`
(or a heredoc in an environment that permits it):

```python
import hashlib
import subprocess
import sys
import types
from pathlib import Path
import pytest
pins = [
 ('2f373ee6af47b3d2b3c43efbdd553d0faa05c5fb', 'src/search/platform_evidence.py', '10a0d1f66a022d3977b95d899c0197831b90dd142901bf2cf42749c4fd99f61a', 'search.platform_evidence'),
 ('70604f490077582fb1e97d11b2d064896ec58c1b', 'src/search/rank.py', '0cbad3a164b48716b6cf947aab9acc7f0eaee5207af17dfb707bf1fcd6ca3b43', 'search.rank'),
 ('6c04c039995b9a67a605b88e624e71be235d4dd1', 'tests/test_context_profile_conflicts.py', 'd95e7626fcdf817facd4e5ec06e5615a7f807a10ecca70d64b78a5aa3488c95d', None),
 ('e1e5a7c9b6b6e7d8a2089f52ef3bb5285d348ee0', 'docs/qa/context_profile_conflicts/observations.json', 'eb396ec7101d6a182de3717cad5d301e43779ed346a426dc22a3413d3ded370e', None),
]
paths = subprocess.check_output(['git','ls-files','-z']).decode().split(chr(0))
before = {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths if p and Path(p).is_file()}
for commit, path, expected, name in pins:
    source = subprocess.check_output(['git','show', f'{commit}:{path}'])
    assert hashlib.sha256(source).hexdigest() == expected, path
    print('PIN', commit, path, len(source), expected)
    if name:
        module = types.ModuleType(name)
        module.__file__ = f'{commit}:{path} (read-only staged diagnostic)'
        sys.modules[name] = module
        exec(compile(source, module.__file__, 'exec'), module.__dict__)
code = pytest.main(['-q','--tb=short','tests/test_context_platform_source_faithful.py'])
assert before == {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
for commit, path, expected, name in pins:
    assert hashlib.sha256(subprocess.check_output(['git','show', f'{commit}:{path}'])).hexdigest() == expected
print('PRESERVED', len(before), 'tracked file hashes and all four pinned blobs')
raise SystemExit(code)
```

## Remaining gates

A1: bounded real-source assembled rank/context/FTS/TestClient evidence passes.
A2: independent exact-fixture, true-tie, mutation and selected-SKU binding
evidence passes. Both still require ordinary integrated-main verification.

gap: Obtain reviewed T-1396/T-1397 merges, merge current origin main, and run the
strict successor through ordinary imports; do not import historical T-1387
invalid expectations or treat the staged overlay as a merged runtime.
gap: Obtain explicit canonical/native/publication admission and run the required
guarded unfiltered `bash scripts/check.sh`; it was prohibited in this bounded
phase and is not claimed passed. No fullsuite/feed/DEV/install/native/pub run.
gap: Complete T-1397's retained canonical/DEV/no-regression gates and actual
other-vendor review with runtime vendor verification. This report grants none.

