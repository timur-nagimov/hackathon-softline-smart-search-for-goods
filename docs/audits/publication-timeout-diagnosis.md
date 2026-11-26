# T-1261: preserved evidence publication timeout diagnosis

Date: 2026-11-26. Scope: read-only investigation of T-1193 publication;
only this report is authored. No runner/configuration/source change, remote push,
retry, upload, screenshot transformation, or history rewrite was performed.

## Finding and evidence boundary

The observed failure is the runner's **120,000 ms per Git command timeout**.
`timings.finalPush=60000` is a final-WIP retry-loop budget, not the submission
command timer. Increasing it alone does not repair submission transport.
`timings.submitRetry=900000` is a separate submission retry budget, reduced by
time already spent preparing/merging/checking that submission. Neither setting
establishes the duration allowed for a single Git push.

This worker runs on R1002 (`/Users/mikemoiseev`); the R1001 paths in the contract
do not exist here. R1001 facts below are explicitly attributed to lead messages
#2486, #2490, #2493, #2500 and T-1193 task/system records. No R1001 config body or
credentials were requested or copied. T-1193's WIP ref/object is absent in this
worker's repository; its preservation and inventory are supplied evidence,
not an independent local recount.

## Preserved submissions and exact failure evidence (A1)

| Item | Preserved value / source |
|---|---|
| First submission | S-1209; system #2308: still pending after 15 minutes; #2316: runner refused `remote`, detail `the push timed out after 120000 ms` |
| Authorized single retry | S-1234; system #2463: still pending after 15 minutes; #2470: runner refused `interrupted`, detail `a stop or hold arrived while the push was retried` |
| WIP | `refs/agflow/T-1193/e2-a1` (both system failure notices say work is safe) |
| Original final authored commit | `4348fb85b44ba7ff01519339e203943f3085db18` |
| Runner-integrated retry commit | `eb21d4c344e96fd46f97abb5ed57cc8ecffa773e` |
| Earlier submitted authored checkpoint | `7fb1bac`; runner merge `d139c7f5343842f6d9ec0efc9c4bd6ff64ca1cb5` recorded during S-1209 |
| Object population | Supplied new Git objects **125.41 MiB**, **220 original PNGs**, original hashes unchanged; task's earlier progress describes audit files as approximately 158 MB |
| R1001 worker object store (#2500) | `count=360`, `size=128484` KiB, `in-pack=0`, `packs=0`, `size-pack=0`, `prune-packable=360`, `garbage=0`; alternates point at vault objects |

125.41 MiB is a supplied new-object size, not a measured transmitted pack or a
single oversized blob. The approximate audit-file size has a different basis.
The 128484 KiB count is compressed loose-object disk usage (about 125.47 MiB),
not the same measurement as the supplied 125.41 MiB new-object estimate; objects
also visible in alternates account for the prune-packable population.
No largest-object size, negotiated pack size, upload rate, receiver progress or
server error was supplied; size alone does not prove bandwidth is the cause.

Sanitized R1001 log fields supplied in #2493 (2026-11-26; suffix `Z` is UTC):

| Submission | Failure timestamp | Exact detail | Retry delay supplied |
|---|---|---|---|
| S-1209 | 17:12:26.794Z | `the push timed out after 120000 ms` | not supplied |
| S-1209 | 17:14:27.825Z | `the push timed out after 120000 ms` | not supplied |
| S-1209 | 17:16:29.856Z | `the push timed out after 120000 ms` | not supplied |
| S-1209 | 17:18:33.897Z | `the push timed out after 120000 ms` | not supplied |
| S-1209 | 17:20:41.936Z | `the push timed out after 120000 ms` | not supplied |
| S-1234 | 17:38:35.133Z | `the push timed out after 120000 ms` | 1000 ms |
| S-1234 | 17:40:36.162Z | `the push timed out after 120000 ms` | 2000 ms |
| S-1234 | 17:42:38.182Z | `the push timed out after 120000 ms` | 4000 ms |

S-1234 preparation timestamp: **17:30:29.512Z**. First push timeout is
8m05.621s later. That interval includes preparation/check work and the first
120-second command; it is not eight minutes of continuous upload. Subsequent
failure spacings are 121.029s and 122.020s, consistent with two-minute attempts
plus 1s/2s backoff. S-1209 spacings similarly rise with backoff. The 15-minute
pending notices cover the submission lifecycle; they are not push durations.
The final retry interruption is distinct from its preceding transport timeouts.
Queue wait, exact check duration and precise first push start are not established
by the supplied extract.

R1001 allowlisted configured timings from #2493:

```text
finalPush = 60000 ms
submitRetry = 900000 ms
wip = 600000 ms
prep = 900000 ms
```

Worker `origin` is a **local filesystem vault** on both runners (R1001 supplied
#2490; R1002 locally verified). The failing `pushRefs` uses the vault's own
`origin` under the runner's remote environment. Lead #2500 classified the actual
R1001 vault origin as **HTTPS**, using a local-only config read that emitted no
URL or credentials. That separate observation establishes the failing transport;
worker-origin classification alone would not establish it.

## Bounded executable inspection

Public `agflow --help` reports version 0.3.0 and exposes no push-timeout switch.
This is not proof that every internal option is absent. A bounded Python scan
read the executable and printed only selected source-term contexts; no whole
binary strings dump, process environment, or config dump was used.

| Binary | SHA-256 |
|---|---|
| R1001, supplied #2490/#2493 | `418b41d9ff3294cdeec25902331f068fbb015ac09e6e314f7aed521e25511173` |
| R1002, locally read, 67,129,120 bytes | `c6fe0aa7d7ac8a8166fb78484731d3f9add321129b593e64b755e5dd0747eaa4` |

The distinct hashes prohibit assuming byte-for-byte equivalence. Local R1002
embedded JavaScript establishes this complete call path (decimal byte offsets):

| Offset | Source behavior |
|---|---|
| 61495555 | schema `finalPush: Ms.default(60 * SECOND)` |
| 61530246 | `remoteGitEnv(options = {})`; `timeoutMs: options.timeoutMs ?? REMOTE_GIT_TIMEOUT_MS` |
| 61533211 | `REMOTE_GIT_TIMEOUT_MS = 120000` |
| 64546696 | attempt dependency `remote: () => remoteGitEnv({ gitDir: vault.path })`, with no timeout override |
| 64455771 | submission handler sets `const began = Date.now()` before merge/check |
| 64458423 | after `mergeAndCheck`, retries receive `timings.submitRetry - (Date.now() - began)`; each push obtains `await this.deps.remote()` |
| 64406428 | retry loop calls push, checks remaining budget after failure, then backs off; it does not pass a remaining-time override into Git |
| 61535677 | `pushRefs` calls `runGit(input2.remote, ...)` without a timeout override |
| 61531588 | `runGit` defaults to `environment.timeoutMs`; timer sends SIGKILL to process group on expiry |
| 61536598 | timeout detail interpolates `input2.remote.timeoutMs` |
| 64487808 | `timings.finalPush` used as `pushWithRetries` budget for final `pushWip` |

Thus 120 seconds is a **fixed default**, not a `max(finalPush,120000)` minimum.
The helper accepts an explicit override internally, but the inspected submission
dependency does not supply one. Retry budgets are not strict wall-clock caps:
the loop starts a command before checking remaining time after failure, and a
single in-flight command can run beyond the remaining retry budget.

R1001 has matching timeout-detail source at byte 61536405 and final-WIP budget
use at 64487150 (#2486/#2493). Lead #2500 independently confirms its critical
source path: `remoteGitEnv` at 61530044 defaults to `REMOTE_GIT_TIMEOUT_MS`;
constant at 61533018 is 120000; submission dependency at 64545913 invokes
`remoteGitEnv({ gitDir: vault.path })` without override; `runGit` at 61531395
uses the environment timeout and its timer sends SIGKILL to the process group.
This confirms the mapping on the failing runner despite differing binary hashes.

## Proposed operator remediation and rollback (A2)

No infrastructure mutation is authorized or performed by this task. The
following is a reviewable proposal for the runner maintainer/operator:

1. Before any change, resolve the preserved WIP and both authored/integrated
   commits on R1001; record their full OIDs and retain a durable local copy of
   reachable objects/history. Recheck the existing 220-PNG manifest SHA-256s
   and record its own SHA-256. Keep that original manifest and screenshots
   unchanged. Compare the resolved WIP against recorded commits rather than
   assuming the WIP still points at the authored commit.
2. Confirm the actual vault-origin transport scheme using a local config read
   that emits only a classification, and verify the source path above on the
   installed R1001 binary. Inspect a bounded stderr/progress extract for
   receiver errors. Do not enable credential-bearing HTTP/SSH tracing. Stop if
   authentication, object rejection or remote storage limits appear: a longer
   timeout does not repair those failures.
3. Minimal source proposal in the runner's
   `packages/runner/src/attempt/controller.ts` (embedded source marker locally
   verified at 64433631): **only inside the `pushSubmission` call** in the
   submission retry closure, change
   `remote: await this.deps.remote(),` to
   `remote: { ...await this.deps.remote(), timeoutMs: 600000 },`.
   This creates a new environment object for submission publication and leaves
   the shared remote factory, final WIP and unrelated operations unchanged.
   Do not binary-patch this checkout or conflate it with `finalPush`.
   Ten minutes is a bounded diagnostic allowance, not a proven sufficient
   upload time. Hypothetically transmitting 125.41 MiB within that allowance
   would require about 0.21 MiB/s before negotiation/receiver overhead; the
   supplied disk-size estimate does not establish the actual wire payload.
4. Before deployment, maintainer tests must assert that the submission remote
   gets 600000, unrelated remote operations retain 120000, stop/hold interrupts
   retries, and a failed in-flight push reports its actual command timeout.
   Test with injected time/processes; no large external upload is needed.
   Reconcile the hub's 15-minute pending expiry with preparation/check elapsed
   time plus a ten-minute attempt before authorizing publication. Increasing
   `submitRetry` alone cannot extend hub expiry or the per-command timeout.
   If the current window cannot fit, maintainers must propose a coordinated
   window change or move preparation out of that window for separate approval.
5. Only after exact source/build/window changes are approved, record old/new
   binary hashes, drain/restart through the operator's documented lifecycle,
   and authorize **one** monitored publication of the preserved WIP. Record
   preparation/check start/end, push start/end, actual timeout value, resulting
   branch and WIP OIDs, and fresh-reader access to the original evidence.
   No worker push, external upload, forced history rewrite or evidence reduction
   is part of this proposal. No third blind submission is authorized.
6. Rollback: stop after a failed controlled attempt, preserve its sanitized log,
   restore the exact old runner binary/configuration from the operator's
   backup and record its hash, restart via the same lifecycle, and leave
   T-1193 blocked. Reverify WIP/commit OIDs and all original PNG hashes. Do not
   delete remote refs or local objects; revert only the infrastructure change.

A non-mutation outcome is valid: retain the original evidence/WIP and give
the operator this diagnosis until the timeout/window change is approved.

## Verification record

A1 is supported by the source path, exact supplied timestamp fields, task
records, explicit provenance and unverified boundaries above. A2 is supported
by the concrete proposed change, bounded validation gate and rollback above.
No repository test is added: the only owned path is this research report;
one-shot inspection exercises the real runner executable. A bounded Python
assertion command independently checked five local executable invariants:
fixed default, remote factory without override, command using environment
timeout, separate submission budget, and separate final-WIP budget. All five
passed; report assertions for both submission IDs, boundary timestamps, full
authored OID and bounded proposal/rollback also passed. These checks establish
source mapping and report completeness, not successful network publication.

- `git fetch origin main` (local vault only), then `git merge origin/main`:
  already up to date at `9d95139`; no incoming source changes.
- `bash scripts/check.sh`: Ruff passed; **3647 passed, 1 warning in 325.37s**.
  Existing Starlette/httpx deprecation warning only. Initial check lacked Ruff;
  runner dependency preparation crashed inside sandbox; approved locked
  `scripts/install.sh` succeeded before this complete passing run.
- `bash scripts/demo.sh --smoke`: exit 0, landing **HTTP/1.1 200 OK**;
  one-shot completed without a server left running.
- `git diff --check`: passed. Whole authored diff reviewed; only
  `docs/audits/publication-timeout-diagnosis.md` changes, no shared wiring.

Outstanding: operator/maintainer approval, implementation and controlled
publication validation. T-1193 remains blocked; this report does not claim its
evidence is remotely published or that ten minutes is sufficient.
