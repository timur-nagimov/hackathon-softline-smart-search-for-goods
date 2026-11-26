# Exact SKU preflight: verified source received

Update 2026-11-27 UTC: exact helper and author tests received through lossless
numbered relay #4281–#4283 and verified before execution. Helper: 2,092 bytes,
SHA-256 `d4c0460493641c3d56b46ab204c60230ad51d5cde8b3226be6219d26cc54b277`.
Author tests: 7,668 bytes, SHA-256 recorded in `author_manifest.json`.
The exact files are inert `reviewed_source.py.txt` and `author_tests.py.txt`.
The original doc remains pending; no behavioral result is claimed yet.
The previous preparation status below is historical and will be replaced by
the completed bounded review report.

Review date: 2026-11-26 UTC. Target: T-1376 commit
`d92737da85ec1dc23e27ed0763e8b9362a78d5df`, `src/search/exact_sku.py`.

This artifact is preparation for an independent snapshot review. It contains no
executed helper result or acceptance verdict. It does not certify current main,
ranking, API behavior, selected prices/URLs, or full-catalogue quality.

## Receipt blocker

The target object is absent from this checkout (`git show
d92737d:src/search/exact_sku.py` fails with `invalid object name`). The local
origin vault has no published T-1376 branch. These observations say nothing
about availability in the central repository. Lead message #3986 independently
supplied the full commit, source size (2,092 bytes), and SHA-256 recorded in
`manifest.json`. The source itself and original author tests/docs have not been
received. Lead #4013 reports the broker relay is pending after a restricted HTTPS
transport attempt; no override or reconstruction is authorized.

`reviewed_source.py.txt` is deliberately absent until the exact bytes arrive.
Running `replay.py` now fails on that missing input. There is no substituted
helper, fabricated output, or production source change.

## Prepared artifacts

- `review-plan.md`: interface-derived review oracle and scope.
- `make_cases.py`: deterministic construction of 16 complete synthetic inputs
  with independently chosen expected outputs.
- `cases.json`: generated inputs and expectations. Novelty remains provisional
  until the original author tests are read.
- `manifest.json`: independently supplied expected source pins.
- `replay.py`: verifies the source size/hash, loads the archived public helper in
  an isolated module, and checks exact output equality and caller nonmutation.

Preparation checks on actual hostname `nagimov-timur-x`:

```text
.venv/bin/python docs/helper-preflight/exact_sku/make_cases.py
Wrote 16 independent expected-output cases; no helper execution
.venv/bin/ruff check docs/helper-preflight/exact_sku/
All checks passed!
```

The generator uses the current shared `search.models` defaults and emits every
Product/Variant field explicitly, so replay does not depend on omitted defaults.
The baseline checkout was `b90c404`. Synthetic URLs and source strings are test
data, not acquired catalogue or compatibility evidence.

## Resume

1. Receive the exact Git object/ref or lossless byte handoff, including original
   author tests/docs. Verify the independently supplied pins before execution;
   archive exact helper bytes as inert `reviewed_source.py.txt`.
2. Read original tests and confirm at least six genuinely novel cases. Run the
   actual helper through `replay.py`; preserve complete actual/expected records.
   Report concrete defects immediately to lead/T-1376 with the exact source hash.
3. Add strict `tests/test_preflight_exact_sku.py` coverage, including integrity
   corruption, a helper-sensitive bad-result control, mutable nested provenance,
   permutations, and preservation of source and caller inputs. Do not relax
   expectations or xfail a confirmed defect; request a formal repair dependency.
4. Review the whole diff. Obtain actual-runner admission, merge origin/main, and
   run required `bash scripts/check.sh` before eventual submission. No admission
   exists for this review: lead #3983/#4003/#4013 reserve the runner slots for
   other work and prohibit full checks/install/publication here.

A1: not verified; no target helper execution or original-test novelty review.

A2: not verified; source archive, strict replay tests, corruption/semantic
controls, and canonical check remain blocked or unexecuted.
