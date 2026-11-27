# Saved session URLs with empty userinfo

The shared session link helper now requires both parsed username and password to
be `None`. An empty string is still a present credential component. This keeps
`https://@example.invalid/sku` and `https://:@example.invalid/sku` inert in product,
understanding, badge, card evidence and recommendation links. Existing scheme,
host, whitespace, control-character and backslash checks remain in place.
Eligible links retain their original URL, including query strings and fragments;
source labels and other text retain the existing HTML escaping.

## Evidence

- Baseline observed at `019ad17`: a one-shot public `build_session`/`render_session`
  comparison using the original `_link` function loaded from that Git object
  emitted one anchor for each empty-userinfo example. The fixed helper emitted
  zero for each, with the same built session. The original file was not modified.
- `uv run --offline --no-sync pytest tests/test_export_empty_userinfo.py
  tests/test_export_session.py -q`: **174 passed** in 12.37 seconds, with one
  existing Starlette deprecation warning. The new file contributes 145 cases.
- `uv run --offline --no-sync ruff check src/search/export_session.py
  tests/test_export_empty_userinfo.py`: passed.
- The independent oracle `tests/test_independent_session_render.py` was inspected
  through `git show` at both `11832c2` and `b53bf6a`; it was not edited or copied
  into the working tree. Its owning task is T-1319.

The new controls cover seven renderer locations, empty and nonempty credentials,
percent-encoded credentials, repeated userinfo markers, IPv6 authority, literal
controls, and preserved encoded path/query/fragment text. Structural checks parse
every active anchor and require absent userinfo. Hostile markup remains visible
text. SKU, exact price and quantity notes are checked in public rendering and
real CLI exports. For literal CR, serialized text is checked before the HTML
parser's standard CR-to-LF normalization.

CLI coverage uses explicitly synthetic XML for adversarial URLs and a separate
byte-for-byte copy of the genuine committed feed fixture for ordinary exports.
These are fixture checks, not full-feed or live-website measurements. Feed,
index and copied knowledge bytes remain unchanged during exports, and recorded
SHA-256 values are independently recomputed in the tests.

The production fix and regression tests were committed as `159b7b8`, then
`origin/main` at `4dc5c05` was merged before the required canonical check.
On resume, current `origin/main` at `b999d8d` was merged as
`c243c581c428c9cdeb5247b081cb75765ad13926`. At that revision the focused command
above passed again: **174 passed**, one existing warning, in 12.90 seconds;
scoped ruff also passed. These results used the unchanged code, tests and inputs
at that revision; this evidence update is documentation only.

The resumed workspace lacked installed development tools. The canonical command
exited 1 in 0.04 seconds because `ruff` could not be spawned, before any lint or
tests executed. `bash scripts/install.sh --offline` then installed the committed
lock and development tools successfully without configuration changes.

The resumed hostname `10.211.59.139-vpn.dhcp.yndx.net` is R1002, so the previous
R1001 admission does not apply. Lead messages #3254/#3262 require waiting for an
explicit R1002 slot after T-1232 and the T-1323 diagnostic, before T-1322. No full
suite is running and no canonical retry was made. The full check remains
unverified and must complete before submission.

## Author validation recovery, 2026-11-27

Attempt T-1333-e2-a3 recovered the clean implementation at
`cbc087674484c7db239d99812644ac28edf8c7f8` and merged authoritative
`origin/main` `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` without conflicts as
`5542aa424ae52a412d3cbf8d3c6e549699c17854`. The entire owned diff against that
main was reviewed: the one-line URL eligibility fix, 145 regression cases and
this evidence document. No production or test changes were needed.

SHA-256 pins after the merge:

| File | SHA-256 |
| --- | --- |
| `src/search/export_session.py` | `c7040465b915c2225dcabe0142adeef2d12453b976a94cfb46a0826acacc5a0c` |
| `tests/test_export_empty_userinfo.py` | `6e44c6966926af6b8b1338795f686c8a1fa32d5f87d17465bd76a94a8d432f8a` |
| This document before this recovery note | `6c55278d2478fbaed0f63a420f6b8d08b8e77aa0ffc5059870fa5cedcba44be4` |
| `scripts/check.sh` | `be3d1ba0ceb24880e5ac4edcb69d23d1f4e6707df0a03e1747dc08d46577091d` |
| `pyproject.toml` | `fcbcbe040a5597e9e1fc2699453f9a587463ac8b1ba7ef98da77d26fcac148aa` |
| `uv.lock` | `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead` |

Actual host is `nagimov-timur-x` (R1001); cwd is
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1333-e2-a3`.
The existing environment reports Python 3.15.0 and ruff 0.17.6. No install or
environment change was made. The independent test at `11832c2` was inspected
read-only again; its assertions and ownership remain unchanged. Historical
focused results and the failed canonical setup above remain historical evidence;
no tests were repeated during this recovery and the merged head is unverified.

The updated task contract and lead messages #4823/#4824 supersede the historical
queue above. Author validation on R1001 must wait for ROOT to relay T-1395's
terminal status, all-seen PID/PGID/guard cleanup and explicit runner release.
After release, a fresh physical-host preflight and the prescribed host-specific
guard must precede one unfiltered `bash scripts/check.sh`. No canonical command
or guard was started in this recovery. Readiness is complete; the task must block
until release rather than repeat focused checks. Submission also remains gated
on the specified account review, actual other-vendor review and new native
placement; author validation alone does not authorize publication.

## Completed author canonical check

ROOT released R1001 in #4830 and accepted the fresh preflight in #4836.
One unfiltered `bash scripts/check.sh` ran at clean frozen
`35a48a1b4d809583f970d5c41be20eb36057f93b`, using the exact 4,843-byte R1001
guard SHA-256 `73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`.
Its own PID-deduplicated preflight at 04:14:57.002092 UTC found runner root
28926, no heavy job and 1,344,700,416 B runner RSS.

**Ruff and all 5,414 tests passed, exit 0**, with one existing Starlette
deprecation warning. This includes all 145 new regressions and 29 existing
session-export tests, covering A1 and A2 through public rendering and the real
CLI. Pytest took 583.94 s; guard wall time was 597.353769 s, from
2026-11-27 04:14:57.002538 to 04:24:54.348792 UTC. No retry occurred.

The 7 GB job / 10 GB runner-union guards did not fire. Sampled maxima were
5,654,200,320 B job and 6,925,877,248 B runner union. Configured polling was
0.5 s, with 1,107 snapshots. Actual gaps: minimum 0.526638 s, median
0.536620 s, nearest-rank p95 0.547957 s, p99 0.579844 s, maximum 2.222448 s.
One gap exceeded 1 s, at elapsed 460.312654 to 462.535102 s. This deviation
was reported to the lead; sampled maxima do not establish a continuous bound.

All 1,636 tracked hashes and HEAD were identical before/after and independently
rechecked before this documentation update. Guard cleanup was empty. A separate
complete numeric physical-host process snapshot at 04:25:32.434712 UTC (671
rows) found all 179 seen job PIDs, descendants, PGID 4590 and guard 4575 absent.
The terminal and cleanup evidence was sent to the lead in #4850.

Ignored evidence remains in `data/export-empty-userinfo-check/a3/canonical/`:

| File | SHA-256 |
| --- | --- |
| `check.log` | `ee1d699cf668911bd30026ffeb981c51573c535bc8d0df578bdc47f121fe286f` |
| `memory.jsonl` | `2fdbe42a048ecaf974c1217ee7005566364cf2f6e937f3e9c0e8990add327fa5` |
| `result.json` | `690de52c44903b30a569accd95db3dc006b48e4f076d6e7b2aaaff11eda21d1d` |
| `frozen-before.json` / `frozen-after.json` | `873cb5eca12988e345817540daf39dec637718756fb8b629a358bab0efa59136` |
| `cleanup.json` | `8bd64107532a3b1826c0539fe86b497c5140361e6e4b16224689d6c2463c4658` |
| `cleanup-independent.json` | `1d781d2d2bff0ca16dc002bfd9a2ae3562b81e7570c4aad31afe08217cde85ff` |

Author validation is complete. The task remains blocked for the specified
account review, runtime-verified other-vendor review and new native placement.
No submission, native push or main check was triggered.
