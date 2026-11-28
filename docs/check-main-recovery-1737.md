# Main check recovery: T-1737

This operational record distinguishes an executor timeout from an assertion
failure. Only this document is owned by T-1737. Product code, tests, fixtures,
evaluation data, dependencies and check configuration remain unchanged.

## Retained executor provenance

Read-only inspection of the R-1002 runner journal at
`/Users/mikemoiseev/.agflow/runner/runner.db` used SQLite URI `mode=ro`.
The journal's outer `ok: true` means the command was handled; the nested
`check.status` is the actual check outcome.

| Run | Exact SHA | Check result |
| --- | --- | --- |
| T-1683 submission S-1695, command `2-R-1002-3260` | `fc5c78c6a20a7e7575873aa2d0d14d2f456addc6` | Passed; 10,029 tests, 3 warnings, pytest 393.54 s; check 394.319 s |
| Previous main, command `2-R-1002-3287` | `e9b7873cf14dbad9bf87a1c818bad3ddf86dee02` | Passed; 10,112 tests, 3 warnings, pytest 572.49 s; check 574.574 s |
| Reported main failure, command `2-R-1002-3328` | `e8375580a4817621989d03a21b5967f4902d181b` | Failed; timeout at 600.039 s; retained tail reaches 70% |

The failed main command started at `2026-11-28T00:02:15.920Z` and finished
at `00:12:32.856Z`; these journal timestamps include preparation around the
600.039-second check. Its retained tail ends with:

```text
........................................................................ [ 70%]
..................................
The check timed out after 10 min.
```

There is no assertion failure or traceback in that tail. The incomplete tail
does not prove that every test would pass. It also does not identify a product
regression or justify changing tests or the check command.

The submitted T-1683 tree is `6e7156c25440120c915833aecdc77efbf3bb4e83`;
merged main's tree is `51dd7b5d1a7f6962bf9d6565b0adab6361db1637`.
`git diff --stat fc5c78c6..e837558` shows nine files, 1,280 insertions and
15 deletions from T-1681 buyer eligibility integration: the helper and ranker,
its documentation, and six test files. Consequently, the submitted T-1683
green result is not verification of merged main.

## Controlled verification status

At initial inspection HEAD and `origin/main` both resolve to the exact reported
main SHA above. `git merge origin/main` reports already up to date. The worktree
was clean before this document was added.

Lead message #7501 reopened memory admission and gave this P0 check priority,
subject to immediately measuring aggregate runner process-tree RSS and fitting
the new job's expected peak within the owner's 8,000,000,000-byte budget.
At `2026-11-28T00:26:08Z`, the measured baseline was approximately
3,247,472,640 bytes, with T-1558's existing runner check still active. The first
sampler conservatively included its own tiny wrapper because its command text
matched the runner root string; subsequent measurements use the actual runner
PID and recursive descendants. Load averages were 10.015 / 13.955 / 20.859.

No replacement full check has started at this checkpoint. Admission awaits a
defensible expected aggregate check peak or sufficient headroom after existing
work completes. Historical largest-single-process RSS cannot substitute for
the sum across the check's workers and subprocesses. A1 is not yet verified;
A2 has no test changes. Final measurements and outcome will be recorded here
after the single admitted immutable-main run terminates.
