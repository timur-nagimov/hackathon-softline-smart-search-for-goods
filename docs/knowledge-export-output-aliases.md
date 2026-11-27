# Knowledge export destination identity (T-1312)

`search.explore_knowledge` validates both HTML/JSON destinations against all
three consumed YAML inputs and each other before either write. The private
helper combines resolved-path equality for missing paths and symlinks with
`Path.samefile()` for existing hard links. Missing files have no inode to compare;
other filesystem errors retain the existing CLI failure path.

Public CLI arguments, `explore()` schema, original directed records, HTML
rendering and safe symlink writes remain unchanged. No cross-module API, shared
wiring, knowledge records, loaders or independent audit tests were changed.
This is a preflight alias guard, without an adversarial concurrent-path-change
guarantee or a general multi-file atomic publication redesign.

## Reproduction and coverage

Read the independent T-1304 report and unchanged test at commit `e01cf9e`.
At production `e34b264`, its HTML hardlink to `aliases.yaml` exited 0 and
replaced YAML with HTML. Before this repair, new subprocess regressions also
observed exit 0 for source and output-output hardlink collisions. Tests were
committed first in `d3132ec`; the production repair is `7a0655d`.

The dedicated suite has 52 real subprocess cases, using copied genuine knowledge
and explicitly synthetic link/output sentinels:

- A1: 36 combinations of all three knowledge files, direct/symlink/hardlink
  aliases, HTML/JSON destinations and missing/existing peer outputs. Every
  rejection requires exit 2, useful input/output diagnostics, original source
  hashes and an untouched peer. Three additional HTML-only cases protect
  consumed inputs that themselves are symlinks to files outside the knowledge directory.
- A2: nine output-output alias cases cover existing hardlinks, direct names,
  symlinks, parent-directory symlinks and normalized paths, including missing
  destinations. Four separate-output controls cover new/existing files and
  existing/dangling safe symlinks in distinct Unicode/spaced directories. JSON
  and parsed HTML retain independently read YAML records, direction, templates
  and hashes; JSON also matches the public Python API.

## Validation

Historical validation from the previous attempt used Python 3.15.0. Integrated code revision:
`7af068f4f92ecb94218d5d73eb60c71b8122c956`, after merging `origin/main` at
`4b88025`. No server or network acquisition was used.

- `uv run --offline --no-sync pytest -q tests/test_knowledge_export_output_aliases.py tests/test_explore_knowledge.py`:
  78 passed in 17.88s (the first run preceded the final diagnostic assertions).
- `uv run --offline --no-sync pytest -q tests/test_knowledge_export_output_aliases.py`:
  **52 passed in 12.02s**, with the final diagnostic assertions included.
- Earlier canonical runs were interrupted by runner restarts; no successful
  completion is attributed to those attempts.
- The independent `e01cf9e:tests/test_audit_cli_failure.py` was copied
  byte-for-byte to ignored `.agflow/run/tmp/test_audit_cli_failure_original.py`.
  `uv run --offline --no-sync pytest -q .agflow/run/tmp/test_audit_cli_failure_original.py`:
  **17 passed in 10.51s**, including the original hardlink source preservation
  oracle. Its tracked source/report remain untouched. Formal T-1304 resumption
  and integrated audit documentation belong to its owner.

Resumed validation at `db323b601fd58fc9834224ad97010f1627f33e59` uses
Python 3.14.7 / pytest 9.2.0. A fresh fetch and merge confirmed `origin/main`
remains at `4b88025`. The initial check could not start ruff because this fresh
workspace lacked dependencies; `bash scripts/install.sh` installed the committed
lock without changing tracked files. The subsequent exporter command above
passed **78 tests in 12.74s**, including all final diagnostic assertions.
At `4cb1048`, the resumed unfiltered `bash scripts/check.sh` completed with
**exit 0: ruff passed; 4,612 tests passed in 578.54s (0:09:38)**. Its one warning
was the dependency's Starlette/httpx TestClient deprecation. The final change
after that check only records this result in this document. The complete diff
was reviewed against the contract and changes only the three owned paths;
`git diff --check` passed. No server was left running.
The independent oracle's 17-test result above remains historical; its commit is
not available in this resumed checkout, and no fresh independent rerun is claimed.

Resumed attempt A-1374 integrated main `78b4dbb` at
`475d270c1c402874acf40426698151cd7361c36b` on R1002
(`10.211.59.139-vpn.dhcp.yndx.net`, checkout prefix `/Users/mikemoiseev`).
The exporter and its dedicated tests were unchanged by the merge. The fresh
workspace initially lacked pytest (focused command exited 2); locked
`bash scripts/install.sh` then succeeded without tracked dependency changes.
With Python 3.14.7 / pytest 9.2.0, the same focused command above completed
with **78 passed in 8.00s, exit 0**, and repository-wide
`uv run --offline --no-sync ruff check .` exited 0.

These results do not replace a successful full check of this integrated tree.
The earlier runner check on `e4478be` timed out after ten minutes around 64%
(all 52 alias cases passed before that point); dependency re-preparation exited
101. Submission S-1293 was refused. Current main's successful check on R1001
cleared that global gate, but a new full check on R1002 still requires explicit
lead admission under the shared-runner scheduling rules.

Lead message #3500 explicitly withheld R1002 full-check admission while T-1323
repairs the measured archive JSON parse memory blocker. The task therefore
parks after bounded verification; no new unfiltered check or submission was
attempted. On resume, obtain admission for the actual runner, integrate any
new main changes, and run `bash scripts/check.sh` to completion before submitting.
Preserve the original T-1304 oracle and the historical results above; its owner
must resume the independent audit after the reviewed repair merges.

## Integrated author check, 2026-11-27 (A-1496)

The earlier scheduling hold above is historical. The updated contract and lead
#4794 admitted one author check on actual R1002 after T-1419's terminal success
and independent process cleanup. Normal merge of green main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e` produced clean checked revision
`0cef872ef35b183c2880ebdba58d9e8b745a0c54`. Recovered starting revision was
`aa50f28434565fd0a14a54aca7a02ed5b0e6e262`; implementation and tests remain
`7a0655d83a05ae542c881da6d51397a44fb15224` and
`d3132ec8cf280480d42d382e65b497ea0c3d66d5`. No production/test changes or focused
reruns were needed. Their SHA-256 pins remain:

| File | SHA-256 |
| --- | --- |
| `src/search/explore_knowledge.py` | `4bb157b38eba6e3351460683e6bd4070fccd635fa12e5d206b53382fa201bb6e` |
| `tests/test_knowledge_export_output_aliases.py` | `82ddb8724c370bcff53b5c2a90f3f245b0309119f8a52841e68640359c3992f8` |
| This document before the evidence addition | `8ebeea8a94989f7f74c0c2e09bfdf31a703642d08dd78acd5e13dd90724f823a` |

Host: `10.211.59.139-vpn.dhcp.yndx.net`; checkout:
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1312-e2-a5`.
Runtime: Python 3.14.7, pytest 9.2.0, uv 0.13.10, existing venv. No install,
environment/config changes, feed acquisition or server was required. Initial
sandbox denial of `ps` occurred before any check; approved execution allowed the
required process snapshots. Own complete physical-host numeric-PID snapshot at
03:51:05.244875Z found no heavy checks and runner-root `27403` tree RSS
738,590,720 bytes. The guard's fresh 03:51:24.509757Z preflight found no heavy
checks and 640,139,264 bytes.

The exact 4,842-byte R1002 guard from the committed T-1427 document appendix
has SHA-256 `2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
It ran once, without filters:

```sh
.venv/bin/python data/knowledge-export-alias-check/guard.py canonical bash scripts/check.sh
```

Same session `64988` actually exited **0**: ruff passed and **5,321 tests passed,
one dependency deprecation warning, in 621.29s**. This includes all 52 dedicated
alias cases and 26 existing exporter cases, verifying A1 and A2 through the real
CLI tests. Guard exit was 0 with no guard stop, wall 635.319545s, from
03:51:24.510230Z to 04:01:59.831276Z. All **1,636 tracked file hashes and HEAD**
matched before/after; only this evidence text was edited afterwards.

Configured sampling period was 0.5s; 1,154 snapshots yielded 1,153 observed gaps
(seconds, nearest-rank percentiles): min 0.536661, median 0.547470,
p95 0.552283, p99 0.567865, mean 0.550308, max **4.178863**. Exactly **one gap
exceeded 1s**. Sampled RSS maxima were **5,619,449,856 bytes** for the job tree
and **6,104,547,328 bytes** for the PID-deduplicated runner/job union, against
7,000,000,000 / 8,000,000,000-byte guard thresholds. These are sampled maxima;
the late snapshot prevents any continuous memory-bound claim. No retry was run.

After terminal exit, an independent complete physical-host numeric-PID snapshot
at 04:02:04.224709Z found all 188 seen job PIDs plus guard PID/PGID `27262`
(189 total), their descendants and job PGID `27267` absent: `remaining: {}`.
Guard cleanup separately reported no remaining job processes.
Raw evidence is currently retained locally under ignored
`data/knowledge-export-alias-check/`; it is not a committed historical archive.
The summary retains the full gap distribution and artifact hash inventory:

| Artifact relative to that directory | SHA-256 |
| --- | --- |
| `own-preflight.json` | `72aa53cac1422b1092dacf3463de7de8ce48a70cbf9408340b4b340261c5feec` |
| `canonical/preflight.json` | `24e9ca4c3702df66afe466f3dbf78d114d07cc58cb814d40e599a9f9081940c4` |
| `canonical/check.log` | `b4daae707d6a1919069b325b05a63281ab258498c0ceb62d020b86254ed1644c` |
| `canonical/memory.jsonl` | `73b503bb0d51f609743b750cd88a36d91a0063b790ad32a779481bbbbb979a78` |
| `canonical/frozen-before.json`, `canonical/frozen-after.json` | `9ef9a5c6a5085625d0efff7f49c36e9162801a95cc418bc973edda27cdcf50f2` |
| `canonical/result.json` | `6638483ac1b50acf8f677b35b185b965fe91071b2d5bf170b4a5468d274d2009` |
| `canonical/cleanup.json` | `e132ab7e345c06d497ce86a77df386a21a76f994d029941601f293e042755635` |
| `canonical/independent-host-cleanup.json` | `54a06fef6e90ac2e86ab08d837d8da11f37000aa3599df11757f7cb13c1c6799` |
| `canonical/summary.json` | `8827fc8136beb438eb24eaacf271a508b78bfb14c0a185409ce6420eb19edcd1` |

The earlier successful `4cb1048` check and later refused S-1293 timeout/install
failure remain distinct historical results. Original ignored historical logs and
the independent `e01cf9e` object are unavailable here; no replacement historical
bytes or new independent audit result were created. Original T-1304 tests stay
untouched. The updated contract requires a publication hold after this author
success: actual Claude T-1429/account review, this task's actual other-vendor
review and new native placement remain gates. No submit, native push or main
check trigger is authorized by this author result.

## One-shot real CLI observation

During the previous attempt, a fresh one-shot control copied committed knowledge into a temporary Unicode
path, used `os.link(knowledge / "aliases.yaml", output)`, created an existing
synthetic peer, and ran the real module. It independently hashed every consumed
YAML before/after. Only the disposable temporary prefix is replaced with
`<temp>` below; process stdout/stderr otherwise retain complete content.

```json
{
  "argv": [
    "-m", "search.explore_knowledge",
    "--knowledge-dir", "<temp>/Знания с пробелами",
    "--output", "<temp>/hardlink.html",
    "--json-output", "<temp>/другой.json",
    "--query", "WEBINAR", "--type", "former_name"
  ],
  "returncode": 2,
  "stdout": "",
  "stderr": "Knowledge export failed: output <temp>/hardlink.html cannot overwrite knowledge input <temp>/Знания с пробелами/aliases.yaml\n",
  "before": {
    "aliases.yaml": "9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf",
    "intents.yaml": "0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92",
    "relations.yaml": "470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3"
  },
  "after": {
    "aliases.yaml": "9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf",
    "intents.yaml": "0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92",
    "relations.yaml": "470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3"
  },
  "peer_unchanged": true
}
```

These results establish filesystem/source preservation. They are not
full-catalogue search measurements or evidence certification.
