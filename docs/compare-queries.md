# Compare two shopper queries

This offline report shows what the existing public `search.rank.search` returns for two
queries on the same inputs. It keeps the original strings, interpreted entities, mechanisms,
constraints, source URLs and dates. The HTML table shows the first four real result cards on
each side, including selected SKU, price, stock, constraint status, relevance and explanation.
The complete responses, including all returned variants and source fields, remain in the HTML
as escaped JSON. `--json-output` also saves a machine-readable report.

From an installed checkout, build a small index from the committed feed sample, then compare:

```bash
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml --output /tmp/query-comparison-index
uv run --offline --no-sync python -m search.compare_queries --index /tmp/query-comparison-index --left 'КриптоПро CSP версия 5.0 на 1 год' --right 'крипто про csp 4.0 для сервера' --output /tmp/query-comparison.html --json-output /tmp/query-comparison.json
```

Open `/tmp/query-comparison.html` in a browser. The command exits after creating the report;
it starts no server and performs no network requests. The page has no JavaScript, external
stylesheets or remote images. Only safe absolute HTTP(S) evidence URLs are clickable; other
URL strings remain literal text. Following a link is a separate browser action.

For a supplied completed index, substitute its directory or `products.json` path in `--index`.
Explicit index/output paths are relative to your current directory. Knowledge defaults to the
checkout's `knowledge/`, independently of current directory; `--knowledge-dir PATH` chooses
another local knowledge directory. `python -m search.compare_queries --help` lists all options.
The tool uses the public rank function's default result limit of ten, without HTTP API badge
or recommendation enrichment. It changes neither ranking nor query interpretation.

The source section records the resolved catalogue generation, product/variant counts,
observed catalogue dates, SHA-256 hashes and filesystem identities of input files. It does
not infer that the supplied catalogue is complete. A fixture report is evidence about that
fixture, not a full-feed measurement. Missing catalogue dates stay unknown (an empty date
list). There are no relevance labels or new quality, revenue or latency claims.

Differences are computed from raw response JSON and recorded as JSON Pointer paths. Highlighted
rows compare raw values, including entities, constraints and evidence; they do not compare
translated labels. Identical responses have no differences. Stock, price, per-SKU constraint
status and product relevance are separate facts. Unknown constraints remain unknown. An absent
requested identity remains absent, with honest fallback cards: fallback ≠ relevance. The
catalogue's fallback section label does not establish measured sales popularity.

Both searches use a private temporary copy of one resolved `products.json` and its optional
`search.sqlite3`/`metadata.json`, plus the runtime `aliases.yaml` and `intents.yaml`. JSON-only
catalogues use the existing in-memory retrieval path. Nonempty SQLite journal/WAL files are
rejected; provide a completed offline generation. The tool checks content hashes, filesystem
identities and resolved paths after copying, after each search, and before publishing. A
changed source or public generation pointer aborts without publishing a report. This guards
observed changes; it is not an operating-system lock against another process writing later.

For directory indexes, outputs must be outside the index/generation directories. Outputs
must also be outside the knowledge directory and must not alias input files or each other,
including through symlinks or hardlinks. Parent output directories
must already exist. Input files are never written. Each output is staged then atomically
replaced only after validation; replacing the optional HTML/JSON pair is not one filesystem
transaction. A filesystem failure during the final replacements can publish only the first
file. Errors print to stderr and exit nonzero; staged temporary files are removed.

Bounded regression checks (no full feed or server):

```bash
uv run --offline --no-sync ruff check src/search/compare_queries.py tests/test_compare_queries.py
uv run --offline --no-sync pytest tests/test_compare_queries.py -q
```

The task's canonical `bash scripts/check.sh` still requires the coordinator's separate
actual-runner admission; a focused pass alone is not publication evidence.

Development verification on 2026-11-27 (`nagimov-timur-x`): owned-path ruff passed; the
complete focused file passed **30 tests in 4.06 seconds** using existing `.venv/bin/python`.
This includes complete-response equality against public search for both example CSP forms,
unavailable identity/fallback handling, hostile text and URLs, unknown constraints, output
aliases, source mutation before publication, generation pointer changes, and a network/bind
audit guard. The unfiltered canonical check remains pending separate runner admission.
