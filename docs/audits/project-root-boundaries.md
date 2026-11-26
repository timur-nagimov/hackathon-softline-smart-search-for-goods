# Checkout-independent path audit (T-1087)

This audit covers the editable checkout and the merged public entry points, using
`tests/test_project_root_boundaries.py`. It does **not** establish wheel deployment,
full-feed performance, API integration, or complete SPEC AC-11/AC-13 compliance.
No wheel was built or installed and no data was downloaded. The new audit checks
start no servers; existing full-suite HTTP tests use bounded local servers.

## Method and evidence

Run `uv run --offline --no-sync pytest -q tests/test_project_root_boundaries.py`.
All subprocesses use the installed test interpreter, an unrelated temporary cwd,
a sanitized `SEARCH_PROJECT_ROOT`, captured output and a 90-second timeout.
Temporary directories are removed by fixture teardown. The fixture root and cwd
have spaces and Unicode characters. Invalid cwd knowledge and an empty cwd index
serve as decoys against accidental default-path fallback.

The real versioned `tests/fixtures/feed_sample.xml` is copied and indexed through
`python -m search.build`; its SHA-256 is checked against the build report. This
produces 348 products / 2,263 variants from 4,213,999 bytes. Copied knowledge and
web assets retain their original contents and evidence. The explicit-alias test
uses an empty test document solely to distinguish path selection; it asserts no
catalogue or external-source facts. Benchmark runs use one measured iteration and
one warmup only to verify paths and report contents, never latency acceptance.

| Boundary | Observed result | Acceptance |
| --- | --- | --- |
| Fresh import without override | Checkout-root data/knowledge/web paths; real knowledge loads and web HTML hash matches | A1 |
| Fresh import with absolute alternate root | All three asset paths and actual file reads use alternate root; absolute asset path passes through | A1, A2 |
| Build, relative input, default output/aliases | Feed resolves from cwd; index resolves below alternate root; FTS contains sourced Astra alias | A1 |
| Build explicit feed/output/aliases | Relative paths use cwd; absolute paths pass through; empty alias override reaches FTS | A2 |
| Effect, catalog audit, benchmark defaults | Each consumes alternate-root fixture index rather than cwd decoy; benchmark hashes alternate knowledge | A1 |
| Catalog provenance | Copied root provenance matches fixture source hash and reports `stratified_fixture` | A1 |
| Explicit index JSON, relative and absolute | All three consumers succeed even with nonexistent default root; benchmark receives absolute explicit knowledge | A2 |
| Benchmark output | Explicit relative report output is written beneath caller cwd, matching stdout JSON | A2 |
| Benchmark explicit relative knowledge | Resolves beneath project root, consistent with `project_path`; cwd malformed decoy is ignored | A2 |
| Missing root or regular file as root | Three index consumers fail, naming the intended default index path; no decoy fallback | A2 |
| Missing explicit feed / knowledge | Build identifies absent caller feed; benchmark identifies missing root-relative knowledge | A2 |
| Demo `--smoke --port 0` | Exits with HTML and HTTP 200 even with absent root; only inline landing response is exercised | A2, limited |

The existing skeleton already checks the absolute `scripts/demo.sh --smoke` command
from another cwd and verifies smoke does not instantiate its HTTP server. This
audit extends that coverage rather than starting a persistent service.

## Concrete integration gaps

1. **Missing knowledge can silently produce an alias-free index.** Reproduction:
   from the isolated cwd containing the copied feed, run
   `SEARCH_PROJECT_ROOT="<cwd>/empty asset root" python -m search.build "catalog Ω.xml"`.
   The missing root is created, exit status is zero, and every FTS alias field is
   empty. `search.build._aliases` treats an absent default alias file as an empty
   dictionary. This may be intentional optional-knowledge behavior, but it does
   not diagnose an incorrectly configured deployment asset root. The audit has
   a named characterization test so this difference from benchmark is visible.
   The build owner must decide whether to reject missing required knowledge or
   expose a clear degraded-build diagnostic.
2. **Web resolution is verified through the public path helper, not demo asset
   loading.** `web/index.html`, `app.js` and `style.css` exist, but the merged
   `search.demo` serves its inline `LANDING_HTML`; `search.api` is absent at the
   time of this audit. Smoke succeeding with a missing root does not demonstrate
   web asset availability, `/search`, `/suggest`, or AC-11. The API/demo owner
   must wire actual web assets and extend these checks through its one-shot
   TestClient/smoke entry point once merged.
3. **Invalid-root diagnostics differ.** Effect reports an argparse error;
   benchmark and catalog audit print filesystem tracebacks. All name the correct
   missing/non-directory index path and avoid cwd fallback. Consistent concise
   CLI diagnostics would be an integration improvement, not a path fix here.

No application, settings, package, script, or shared interface files were edited.
Relative `SEARCH_PROJECT_ROOT` itself is not claimed to be cwd independent:
the implementation resolves it when imported. Deployment should provide an
absolute root before import; this audit tests that documented usage.

## Validation

- Targeted audit suite: **25 passed**.
- Full `bash scripts/check.sh` after merging `origin/main` at `1817512`:
  ruff passed; **740 tests passed** in 28.33 seconds.

Remaining owner checks: build missing-knowledge policy; actual API/web loading;
wheel deployment only if separately built and installed with external assets.
