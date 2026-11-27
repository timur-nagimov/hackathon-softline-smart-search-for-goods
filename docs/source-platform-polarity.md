# Selected-SKU source platform polarity (T-1397)

## Interface and scope

`rank._constraint_status` delegates its OS branch to
`search.platform_evidence.platform_status(requested, fields, fallback_text='')`.
The list contains original selected-SKU OS/platform parameter values in source
order, including repeated names. Parameter names use the existing OS-field
selector; values retain punctuation, case and whitespace. The fallback is the
selected variant's original name, a newline, and its original description. The
newline preserves independent source clauses. Product and sibling text cannot
supply evidence for the selected SKU.

This is the existing helper contract: explicit requested negatives conflict,
unresolved evidence stays unknown, and all requested platforms need positive
evidence to match. Fields control positive evidence; fallback negatives can
veto it. Architecture-only fields permit explicit fallback support clauses.
An incidental title mention cannot assert support. Generic Linux and Astra
Linux remain distinct. These verdicts do not certify compatibility.

Only the helper import, OS branch, and its now-unused normalized-text temporary
changed in rank. Version, edition, duration, capacity, licence, retrieval and
selection ordering logic are unchanged. Context and HTTP variant selection
already call this evaluator, so no shared wiring change is needed.

## Implementation checkpoint

Implementation and dedicated tests: `70604f4` on base/current local origin main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. T-1232's corrected final commit
`a1c1ccf2798d7d0f6fa0a3d16f76f6d4f7493b10` is an ancestor of this base.

The corrected T-1396 helper is **not published in this checkout**. Its original
Git blob is available read-only at:

```
2f373ee6af47b3d2b3c43efbdd553d0faa05c5fb:src/search/platform_evidence.py
SHA-256 10a0d1f66a022d3977b95d899c0197831b90dd142901bf2cf42749c4fd99f61a
```

T-1396 reports author-check documentation at
`1da9bbfa30c1de55517200c51ec777aa4ccb840b`; that result is not evidence of
reviewed publication or an integrated T-1397 full check. The older rejected
helper revision is not used. The diagnostic below loads the exact corrected
blob into memory. It neither writes an unowned source file nor fabricates a
replacement implementation. Ordinary rank imports require the published helper;
this branch is an implementation checkpoint, not a standalone green release.

## Bounded diagnostic evidence

Actual host: `nagimov-timur-x`. Existing dependencies were used, one process at
a time, with four explicitly synthetic products per case. No server persisted.
No full suite, full-feed read/build, DEV capture, install or native submission
was run. Task objective Human4939 and lead messages #4952/#4963 permit only
these dedicated tiny tests while the heavy-check slot remains held elsewhere.

Before: the unchanged base rank module was loaded from its Git blob and the
eight dedicated original-negative tests were executed. **8 failed, 54 deselected
in 2.72s**, exit 1. All failures had actual `context_status.os = match` against
the literal expected `conflict`. Cases were:

| Source field | Original source value | Backends |
| --- | --- | --- |
| OS parameter | `Windows; Linux не поддерживается` | memory, SQLite FTS |
| OS parameter | `Windows supported; Linux not supported` | memory, SQLite FTS |
| Description | `Linux не поддерживается; Windows` | memory, SQLite FTS |
| OS parameter | `Linux is not supported` | memory, SQLite FTS |

After: the new rank file plus the hash-verified helper diagnostic passed
**62 tests in 0.88s**, exit 0. The same eight negative cases return `conflict`
without confirmed-Linux prose in both result and synthetic recommendation
cards. Twenty-five additional cases run through broad search, context, and
explicit OS search in memory and SQLite FTS. They cover Windows/Linux/Astra
positives, RU/EN negatives, repeated contradictory and unresolved fields,
questions and quotes, six platform names, multiple requested platforms,
additive `not only`, architecture-only metadata and text fallback precedence.
Expected values are literals in the test, not calls to the helper as oracle.

Four TestClient cases exercise memory/FTS and cached/direct query interpretation.
Broad `/search` selects the original Windows/unsupported-Linux SKU; its response
passed to public `apply_context` reports conflict. Explicit Linux `/search`
chooses the supported sibling with its own price and URL. Selecting each SKU
through `/variant-badges` yields its own conflict/match verdict; a cross-product
selection returns 404. The API has no profile input in this revision, so the
context check is applied to the actual HTTP response by the caller. The tests
do not claim a new HTTP context interface.

Both runs emitted the existing Starlette TestClient deprecation warning.
Owned-path ruff and `git diff --check` passed. Original source parameters,
selected SKU, price, URL, nested raw fields, inputs and existing card claims
are asserted unchanged by context. Every scenario and complete expected
verdict is retained losslessly in the dedicated test source.

Reproduce the bounded baseline (expected exit 1):

```sh
.venv/bin/python -B - <<'PY'
import subprocess
import sys
import types
import pytest

source = subprocess.check_output([
    "git", "show", "b48db3049e34558dcd76aeeca7901a9d6ebcee9e:src/search/rank.py"
])
module = types.ModuleType("search.rank")
module.__file__ = "b48db30:src/search/rank.py"
sys.modules[module.__name__] = module
exec(compile(source, module.__file__, "exec"), module.__dict__)
raise SystemExit(pytest.main([
    "-q", "--tb=short", "tests/test_source_platform_polarity.py", "-k", "original_negative"
]))
PY
```

Reproduce the isolated corrected-helper diagnostic (expected exit 0):

```sh
.venv/bin/python -B - <<'PY'
import hashlib
import subprocess
import sys
import types
import pytest

source = subprocess.check_output([
    "git", "show",
    "2f373ee6af47b3d2b3c43efbdd553d0faa05c5fb:src/search/platform_evidence.py"
])
assert hashlib.sha256(source).hexdigest() == (
    "10a0d1f66a022d3977b95d899c0197831b90dd142901bf2cf42749c4fd99f61a"
)
module = types.ModuleType("search.platform_evidence")
module.__file__ = "2f373ee:src/search/platform_evidence.py (read-only diagnostic)"
sys.modules[module.__name__] = module
exec(compile(source, module.__file__, "exec"), module.__dict__)
raise SystemExit(pytest.main(["-q", "--tb=short", "tests/test_source_platform_polarity.py"]))
PY
```

## Revision and input identities

SHA-256 at the implementation checkpoint:

| Path | SHA-256 |
| --- | --- |
| `src/search/rank.py` | `0cbad3a164b48716b6cf947aab9acc7f0eaee5207af17dfb707bf1fcd6ca3b43` |
| `tests/test_source_platform_polarity.py` | `3e6581d2d12f949ba3cc80069b203e4742a0acdf1d58b428d9ba82c7f47117a1` |
| `SPEC.md` | `16c24874f51c6968a455a3c735298d58dd3c0ed474e0452d66d0f42dd81f996b` |
| `AGENTS.md` | `e27d70eafea7f7761e428e6bcccd7b8c23a4155d828d9de6516587f73fcdbde6` |
| `src/search/context.py` | `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc` |
| `src/search/api.py` | `6283ed17200c9a752f75a33052c52c2421b96c4b0cf3cf53a7ef3dcabacfc3dd` |
| `src/search/models.py` | `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db` |
| `src/search/understand.py` | `4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8` |
| `tests/fixtures/feed_sample.xml` | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `data/eval/queries.csv` | `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c` |

Only the three owned paths differ from the base. No supplied catalogue bytes,
frozen labels, splits, historical evidence or neighbouring source were edited.

## Required continuation gates

1. Obtain the reviewed T-1396 merge containing the exact corrected helper, then
   normally merge current origin main. No unreviewed prerequisite merge was made.
2. Run the dedicated tests through ordinary imports on that integrated runtime.
   The diagnostic pass above does not satisfy this gate.
3. Preserve the independent T-1387 oracle byte-for-byte. Its original test blob
   is `6c04c039995b9a67a605b88e624e71be235d4dd1:tests/test_context_profile_conflicts.py`,
   SHA-256 `d95e7626fcdf817facd4e5ec06e5615a7f807a10ecca70d64b78a5aa3488c95d`.
   Reading found an unresolved mismatch: `explicit_observation` expects
   `conflict` for Windows-only fields requested as Linux, and `tied_observation`
   expects the same for Windows/macOS-only fields. The corrected helper specifies
   `unknown` when the requested OS is unmentioned. No such oracle expectation,
   helper, profile or query was changed. Lead #4963 assigned independent
   adjudication. These old cases were not executed in this bounded run.
4. Under explicit actual-runner serial admission, verify durable independently
   expected source/index hashes and capture the required fixed 466 DEV paired
   complete responses and official quality results. Record legitimate OS-status
   changes and prove no quality regression. No such full-source evidence is
   claimed here, and no frozen input was changed.
5. Under the required admission, run unfiltered `bash scripts/check.sh` with the
   prescribed process/resource guard, frozen inputs and cleanup evidence. Obtain
   canonical/native/publication clearance and actual other-vendor review before
   final submission. No full-check or publication authorization transfers from
   another task.

A1: diagnostic evidence passes search/context and actual HTTP variant selection;
ordinary integrated verification remains pending the helper merge.

A2: novel synthetic polarity controls pass; original-oracle adjudication,
integrated verification and frozen DEV no-regression evidence remain pending.
