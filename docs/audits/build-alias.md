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

## Canonical gate

Pending explicit serial runner admission; no full suite launched during focused
work. Lead message #3297 queues R1001 behind T1334, T1321, T1344 and T1339 and
instructs commit/handoff/block until admission. The canonical check remains
unverified; this audit is not submitted as complete.

Focused tests and their original report were committed at
`29da3c9490c0a58adfa4ed89e546b58e7d91ef0d`. This subsequent report-only edit
clarifies the product/category names and records the scheduling dependency;
runtime, test and synthetic input bytes remain unchanged from the focused run.
