# Independent build input/output alias audit

Observed 2026-11-26 UTC on `nagimov-timur-x` (R1001), checkout
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1341-e2-a1`.
Production revision: `b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`.
`git fetch origin` followed by `git merge origin/main` reported already up to date
at that same revision. No production files changed for this audit.

## Expected behavior, derived before the checks

SPEC F1 requires a reproducible offline index, AC-13 requires reproducibility, and
the architecture contract makes explicit CLI paths relative to the caller's cwd.
These imply preservation of the input needed for a rebuild. A different spelling
of the same input, including a hard link, does not authorize overwriting it.
Publication may succeed if source bytes survive, or refuse clearly before output
writes. On refusal, an existing valid generation must remain readable and its
pointer and files must remain unchanged. Safe publication may advance the pointer
while preserving the previous generation for existing readers.

This does not require rejecting every nested source: a builder that writes fresh
generation files can safely retain a source inside its managed output directory.
The tests accept successful safe publication in that case. No oracle comes from
the builder's private implementation functions.

## Reproducible new input and public entry point

The complete synthetic XML is the `FEED` constant in
`tests/test_independent_build_alias.py`: one electronics offer `alias-47`, category
`734` (`Лабораторные приборы`), product `QuartzScope 47`, dated
`2026-11-24 09:17`. These are hand-derived
audit data, not acquired catalogue records or evaluation labels. UTF-8 bytes:
487; SHA-256 `92b452efbd9d75979fdf0fbebf22dae7b55b662f842d7d2f9916ab64efa09e3d`.
There are no external sources or frozen-corpus changes.

Every invocation uses the installed interpreter through a subprocess:

```text
<sys.executable> -m search.build <relative-feed> --output <relative-output> --aliases "empty aliases.yaml"
```

The cwd is a temporary `unrelated working directory` outside the checkout;
`SEARCH_PROJECT_ROOT` is that directory. The local aliases file contains exactly
`entries: []` followed by a newline. Filenames intentionally include spaces.
The test helper uses `os.path.relpath` for both explicit paths. Setup builds use
`incoming catalogue.xml` as input and the table's real index destination.
Each subprocess has a 20-second timeout, captures stdout/stderr and exits without
starting a server. Reproduce all actual invocations with:

```bash
uv run --offline --no-sync pytest -q tests/test_independent_build_alias.py
```

## Actual results

| Case (pytest parameter) | Input / output placement after setup | Exit / outcome |
| --- | --- | --- |
| `same` | Incoming XML itself is output | 1, real-directory error |
| `symlink` | Output symlink to incoming XML | 1, real-directory error |
| `hardlink` | Output hard link to incoming XML, verified same file | 1, real-directory error |
| `inside` | Input hard link named `products.json` inside unmanaged output | 1, unmanaged-nonempty error |
| `via-parent` | Same nested input read through a symlinked directory | 1, unmanaged-nonempty error |
| managed `direct` | Copy `retained source.xml` inside managed output | 0, safe generation swap |
| managed `symlink` | Same nested name symlinks to incoming XML | 0, safe generation swap |
| managed `hardlink` | Same nested name hard-links incoming XML | 0, safe generation swap |
| destination `directory` | Output symlinks to a valid published index | 1, real-directory error |
| destination `parent` | Output parent symlinks to real storage | 0, safe generation swap |
| unmanaged `symlink` | Output contains input symlink named `search.sqlite3` | 1, unmanaged-nonempty error |
| unmanaged `hardlink` | Output contains input hard link named `search.sqlite3` | 1, unmanaged-nonempty error |

The exact refusal messages are `Output must be a real directory` and
`Output is nonempty and not a managed index; choose a new path`. Refusals have
empty stdout. Before/after snapshots compare every real directory, file byte
sequence and symlink target in the temporary workspace. Thus no extra generation
or temporary publication link is allowed on refusal. Source inode identity is
also checked in the first eight cases. Existing products load through
`search.build.load_products`; SQLite is opened read-only and its FTS table queried.
Successful rebuilds preserve all three old-generation file byte sequences and
leave both old and current generations usable. New metadata is checked against
the synthetic source byte count/hash and expected single product/variant.

Focused validation: ruff exit 0; pytest exit 0, **12 passed in 3.48 seconds**.
No concrete production defect was found in these placements. This is a bounded
static-filesystem audit, not a claim about concurrent path mutation, full-feed
performance, or the separately assigned `explore_knowledge` export repair.

## Historical canonical scheduling

No full suite launched during the original focused work. Lead message #3297
queued R1001 behind T1334, T1321, T1344 and T1339 and instructed
commit/handoff/block until admission. That historical gate is superseded by the
author-only admission and completed run below.

Focused tests and their original report were committed at
`29da3c9490c0a58adfa4ed89e546b58e7d91ef0d`. This subsequent report-only edit
clarifies the product/category names and records the scheduling dependency;
runtime, test and synthetic input bytes remain unchanged from the focused run.

## Author canonical validation, 2026-11-27 UTC

Admission #4851, reconfirmed #4863, allowed exactly one author check on actual
R1001 after predecessor cleanup. Checkout is now
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1341-e2-a2`,
host `nagimov-timur-x`, existing CPython 3.15.0 / Clang 21.0.0. Normal fetch/merge
of authoritative main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` produced clean
frozen HEAD `2a9c015f34fdca9efafc0b7ec01ed048aa863624`. The whole owned diff was
reviewed; the audit test bytes remain unchanged from the original focused run:
SHA-256 `5bb4ab26624e94ea51f9b854c0053f981872903a6d29fede24d4a5f4d6087bf1`.
Merged build source SHA-256:
`64b7c07e866113ccb51f17c0da477d183f102c66d883415017e4168a54d84eda`.

Own physical-host numeric PID-deduplicated preflight at 04:30:34.711175Z found
runner root 28926, no heavy job and 1,261,830,144 B idle RSS. The exact prescribed
4,843-byte guard SHA-256 is
`73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`;
only the documented R1001 union threshold changes from 8e9 to 10e9 B, with the
job threshold held at 7e9 B. Its fresh preflight at 04:30:48.610235Z found no
heavy job and 1,343,455,232 B idle RSS.

Command: `.venv/bin/python data/build-alias-check/guard.py canonical bash scripts/check.sh`.
Unfiltered `bash scripts/check.sh` passed Ruff and **5,281 tests in 582.99 s**,
including all 12 alias cases. Check and guard both exited 0; monitored wall
time was 597.141043 s, 04:30:48.610718Z–04:40:45.749864Z. One existing Starlette
TestClient deprecation warning was reported. No retry or focused repeat occurred.
All 1,636 tracked file hashes and HEAD were identical before/after the run.

Configured polling was 0.5 s, with 1,107 snapshots. Actual gaps in seconds:
minimum 0.526348, median 0.536529, p95 0.549800, p99 0.579763, maximum 2.077081;
exactly one exceeded 1 s (elapsed 514.971709–517.048790 s). This deviation was
reported to the lead. Sampled RSS
maxima were job 6,561,742,848 B and runner union 7,831,781,376 B; the guard did
not fire. These sampled maxima do not establish a continuous memory bound.

Guard PID 10539, job PGID 10550, uv PID 10560 and pytest PID 10561 were retained
in the running handoff. Guard cleanup and a subsequent independent complete
numeric physical-host snapshot at 04:41:01.756536Z confirmed all 192 seen job
PIDs, descendants, job PGID and guard absent. Complete PID lists and snapshots remain in the ignored
consumer-owned `data/build-alias-check/` evidence directory.

| Evidence under `data/build-alias-check/canonical/` | SHA-256 |
| --- | --- |
| `check.log` | `2a65150867cf10ce2c32a34c605b0312efe441130c97bc4a5c9c1906bcbb10e0` |
| `memory.jsonl` | `3ed8d28ef2489c2ea26a3c718a7cfa95a17fad955c2986ce7a0e6fce44092124` |
| `result.json` | `2b82e4262fd112252c2247c10100d5e5d17b4b632df430e43af5707f9f1059e0` |
| `frozen-before.json` / `frozen-after.json` | `481c63efe79c3bc674acbed93c530491ff210c72341d922b366cbc121a703809` |
| `preflight.json` | `f33dd546bed77074ef09b72f8c3b14ad3b79d0398bd144f6827cd11465c436ec` |
| `cleanup.json` | `377612427b33e9afa286bed514b4c862a72dc546993da05d368c985292f3c56d` |
| `cleanup-independent.json` | `bb08fc3a3413e5c781ab3989b5d99856b61f6b7e093e7b8698527bcacb7958d2` |

Pre-execution setup failures are separate from validation: the sandbox refused
shell heredoc temporary-file creation and later `ps`; the first extraction helper
also omitted `__file__` and raised NameError. The ignored helper was corrected;
permitted process access then passed preflight. No check had started during
those failures, and no environment, dependency or check configuration changed.

This final change is documentation only. A1 and A2 have passing author evidence;
publication remains blocked pending actual Claude T1429/account review, this
task's independent other-vendor review verified from its actual runtime, and
new native placement admission. No submit, push or main-check trigger occurred.
