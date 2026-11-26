# Inspect local demo inputs

After the normal project installation, run this one-shot command from the checkout:

```bash
uv run --offline --no-sync python -B -m search.doctor
uv run --offline --no-sync python -B -m search.doctor --index data/index --knowledge knowledge --json
```

The module reads existing inputs, prints one report, and exits. It does not install,
download, build, repair, write reports or start a server. `-B` also suppresses Python
bytecode writes. With an already activated project environment, the equivalent command is:

```bash
python -B -m search.doctor --index /absolute/local/index --knowledge /absolute/local/knowledge --json
```

Exit **0** means the selected input mode passed these readiness checks. Exit **2** means
an input or command argument needs attention. Text reports show `Next:` actions for errors;
JSON reports contain `checks[].diagnostic` and `checks[].action`. Neither form prints
catalogue content, metadata source paths or private exception strings. Errors are reported
independently, so a missing index can appear alongside a missing web directory.

`--index` accepts an index directory or a Product JSON array file, with any filename.
It overrides `SEARCH_INDEX_DIR`; otherwise that environment variable overrides `data/index`.
`--knowledge` defaults to `knowledge`. Relative asset paths are rooted at
`search.PROJECT_ROOT`, independently of the current working directory, matching the demo's
asset configuration. Absolute paths are used directly. For a deployed wheel or another cwd:

```bash
SEARCH_PROJECT_ROOT=/absolute/deployment/root python -B -m search.doctor --json
SEARCH_PROJECT_ROOT=/absolute/deployment/root python -B -m search.doctor --index /absolute/local/products-export.json --knowledge /absolute/local/knowledge
```

Set `SEARCH_PROJECT_ROOT` before Python starts. That root must contain readable
`web/index.html`, `web/app.js` and `web/style.css`, plus the default knowledge directory
unless `--knowledge` supplies another location. The command never substitutes the demo
fixture when an index is absent. A missing default index therefore fails even though the
ordinary demo may use its explicitly labelled fixture fallback.

## What the checks establish

The command resolves one `.current` generation before reading any members; an explicit
JSON file is resolved once and its parent supplies companion files. A later pointer move
does not change the retained generation. Producers must retain that completed generation
and leave its bytes immutable during inspection. Companion files pointing outside that
generation and dangling companion symlinks fail rather than mixing snapshots.

Product JSON must be a nonempty array that reconstructs through `Product.from_dict` and
the existing serialized-field validator, with nonempty unique product keys, names and
variant lists. Duplicate JSON fields and nonfinite JSON constants fail. The report includes
product/variant counts and SHA-256 of the inspected JSON bytes. Counts describe only those
inputs; a tiny fixture index is never evidence of full-catalogue readiness or search quality.

With a present `search.sqlite3`, mode is `json+fts` only after readonly SQLite checks pass:
FTS5 table and required columns, unindexed identity, Unicode61 tokenizer, `quick_check`,
exactly one row per JSON product key, and a bounded MATCH probe. SQLite opens with
`mode=ro&immutable=1` and query-only mode. Existing WAL or rollback journals fail because
an immutable reader cannot certify their pending contents. Restore a completed snapshot
instead of inspecting a database being written. No journal is created or recovered.

With **no** SQLite companion, valid JSON is intentionally supported as `json-only`, with
a visible warning. A corrupt present database never silently selects JSON-only mode.
To intentionally use a JSON export, choose a separate directory without an SQLite
companion. Present optional metadata must be readable JSON with matching product/variant
counts when those fields are declared. Missing metadata is a warning. The command does
not modify either situation.

Metadata source declarations, including a purported full-feed hash, are **not** independently
verified. `source_scope` remains `unknown` and `source_verified` remains `false`; the source
feed is not read. Input hashes identify inspected bytes, not provenance, freshness or a
verified expected hash. Follow [the durable data handoff](data-handoff.md) before measuring.

The existing `load_knowledge` validates aliases/intents; an accepted empty vocabulary is a
warning. Hashes cover its present files. This check does not validate recommendation relations,
promotions, compatibility or vendor evidence. Web checks establish readability of three assets,
not browser behavior. Even a successful FTS check does not compare every indexed field or
prove full posting fidelity, ranking quality, canonical acceptance, or commercial suitability.
The JSON report's `limitations` repeats these bounds.

## Focused regression command

```bash
uv run --offline --no-sync pytest -q tests/test_doctor.py
```

Tests build only four real fixture offers and use synthetic corruptions. They exercise the
actual CLI in subprocesses, including renamed/read-only inputs, unrelated cwd, path precedence,
missing/corrupt inputs, private loader errors and a controlled generation-pointer move.
They compare source bytes and directory entries before/after. They are not full-feed benchmarks
or a replacement for the required project check, `bash scripts/check.sh`.
