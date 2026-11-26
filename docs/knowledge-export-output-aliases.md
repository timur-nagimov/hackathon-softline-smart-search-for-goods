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
