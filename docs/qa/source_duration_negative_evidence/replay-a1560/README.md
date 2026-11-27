# Independent staged replay, A-1560

Interface: the original `tests/test_source_duration_negative_evidence.py`, its 20
synthetic cases, four search modes, independent HTTP selection controls and four
raw-preservation checks remain unchanged. Production owners must preserve these
oracles. This diagnostic does not authorize production edits or final acceptance.

The single replay exited **1: 23 failed, 101 passed, one warning in 2.28s**
(wrapper wall time 2.465734542s). Of the 23 failures, 22 are product assertions and
one is an optional recorder error. This is not a clean 124-case validation result.
There was no retry. The original **78 failed / 46 passed** evidence, original
observations and commits e8301df, 3520d11 and 7ecd5ea remain intact.

The command was:

```sh
uv run --offline --no-sync python docs/qa/source_duration_negative_evidence/replay-staging/replay.py run > docs/qa/source_duration_negative_evidence/replay-staging/pytest-replay-a1560.log 2>&1
```

The exact executed script is retained as `read-script.txt`; it calls pytest once
with the original test path, `-q` and `--tb=short`. No evaluator, source or oracle
was patched. `pytest.log` is the complete unique terminal log; `reports.json`
contains every setup/call/teardown result. `remaining-failures.json` joins every
failed node to its unchanged expected input, raw selected SKU and exact failing
assertion. HTTP actuals in that file are assertion values only, never fabricated
HTTP responses.

The remaining product findings are:

| Input | Actual | Original expectation | Failing nodes |
| --- | --- | --- | --- |
| `description-conflict`, request 12, term parameter `12 месяцев`, selected-SKU description `Срок действия: не 12 месяцев` | `match` | `unknown` or `conflict` | Four search modes and two independent selection modes: six |
| `negative-not-other`, `unknown`, `compound-source`, `compound-no-fragment` | Card section `Точное совпадение` | Every non-match verdict must use another section | Four search modes each: sixteen |

The description finding is a false duration verdict. The section finding is
presentation: retained memory/FTS responses return `unknown` and explain the
unverified duration. These findings remain distinct. The two failed independent
HTTP selection tests stop at the direct-response assertion; the cached verdict
for this description case is not independently established by this run.

The separated and compact Russian/English negations return `conflict` in retained
memory/FTS responses. Positive parameter/title controls return `match`, perpetual
returns `conflict`, explicit 18 plus excluded 12 returns `match` for 18, and the
selection case picks `synthetic:selection:positive`. The ordinary positive controls
pass all modes. All four raw/source/order checks pass. No new source grammar or
decimal coverage is claimed beyond the original unchanged oracle.

The optional profiler assumed every `run` closure contained `request`. The HTTP
closure does not. On `http-memory-ru-negative` it raised `KeyError` after the
HTTP responses had been computed, causing that test to fail and disabling the
profiler. Therefore full HTTP payloads were not retained. Eighty complete
memory/FTS records were retained: forty strict search responses and forty equal
raw-preservation repeats. `memory-fts-outcomes.json` commits the forty unique
responses; equality of the repeats was checked without another product call.
The first HTTP Russian-negative strict verdict is unverified because of the
recorder exception. The exception is preserved verbatim; the capture was not
repaired and rerun. This limitation prevents treating 23/101 as a fully isolated
product failure count for the original suite.

The import preparation also ended with a display-only `KeyError: search.context`
after successfully writing `before.json`: the historical API does not import
that module. There was no search/test call during preparation and no second
preflight. The run verified the saved custody manifest before invoking pytest.

Actual host: `nagimov-timur-x` (R1001), macOS 26.6.2 arm64, existing offline
Python 3.15.0. The historical handoff was on R1002; this is a different runtime.
Run HEAD: `7ecd5ea121a27eb39e4b8d4bd43370c3bfb9f162`.
The runtime executable is 34640 bytes, SHA-256
`9520366c4a127326582aa17cbdcd95fe615ba8d2e6fc350af8dac328f204af2a`,
verified again after the run. Full cwd, executable, Python build and platform
are in `before.json`.

The exact independently pinned read-only staged files were:

| File | Original revision | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| rank.py | 208b8318e6162fa415f826b15c608539163a9f1b | 31710 | ad1a2ab09ea26dd996a5fe9d71e57d3b648b092ba942e27a7d224d8b1601714a |
| duration_evidence.py | fb823f023efca8ba4cce1ec78d20772668515f3e | 4674 | de55d1e96df40e0babd6378d686f8ca7a9717de84e4c19ed910d02c8c9788710 |
| understand.py | b48db3049e34558dcd76aeeca7901a9d6ebcee9e, identical to 208b8318 parser | 60327 | 4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8 |

The rank/helper Git objects were absent locally and in local origin. Lead packets
5332–5337 supplied exact gzip/base64 transport; the worker decoded and independently
verified both files. The original parser was recovered directly with `git show`
from the locally available b48 object because checkpoint rank requires
`is_excluded` and `positive_query`, absent from this audit branch's old parser.
Only these three original files were staged in the owned ignored directory.
No neighbor tree was merged or tracked source copied. The API, build, feed,
normalization, knowledge and other runtime modules are this branch's historical
ab5141a versions; context.py is present but not imported. This is not current-main
or T1408 integration proof.

Before the run the worker independently compared the oracle and every original
audit evidence file to full original commit 7ecd5ea, and sent custody ACK #5342.
`before.json` and `after.json` preserve size/hash/path pins for all actual imported
runtime files: 650 module entries before, 744 after. Every preflight imported file
was hashed again and equal. The 94 later-loaded module entries have after pins;
no separate pre-execution hash is claimed for them. All 50 pinned source,
knowledge, script and original evidence files are equal before/after. Source
code, tests, raw XML, exact query strings and original observations are unchanged.
`artifacts.json` pins the new log, manifests, executed script, reports and retained
responses. No recorder overwrite or `--record` was used.

Whole owned evidence was reviewed against the contract, including all 23 failure
records and forty unique complete responses. No helper suite, install, full feed,
DEV, benchmark, full check, main merge, submission or publication ran. Lead #5347
assigned description and section repairs to separate serialized successors and
directed evidence/handoff/BLOCK without a retry.

evidence A1: ONE unchanged original124-case invocation; negative-source and positive
controls improve, but six description-contradiction assertions still falsely
report `match`. Full criterion remains unsatisfied; one HTTP negative case is
additionally unverified because of the recorder error.

evidence A2: four raw/source/order checks pass, repeated/title/perpetual controls
remain intact, but description and sixteen unknown-section assertions fail.
Full HTTP payload retention is incomplete. Criterion remains unsatisfied.

gap: Serialized production owners must resolve selected-SKU description conflicts
and the separate unknown-card section presentation without weakening the oracle.
gap: A later explicitly authorized clean original124 replay must establish the
HTTP case/capture missing from this diagnostic; no retry is authorized here.
gap: Final reviewed T1414/T1415/T1408/current-main integration and public-SKU/full
catalogue acceptance remain required.
gap: Durable independently verified full source/index, all466DEV paired payloads,
official quality/no-regression and admitted scripts/check.sh remain required.
gap: Actual other-vendor/runtime and Claude-account reviews, plus new native and
publication clearance remain lead-owned gates.
