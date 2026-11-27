# Committed site observations in the demo

`search.baseline.default_site_response(query, products)` reads the committed
captures directly from the default project root. It requires no network,
`SEARCH_BASELINE_DIR`, restored archive, finalization, mapping index or writes.
Paths use `search.project_path`, so the caller's working directory does not matter.

The API wiring call for T-1595 is:

```python
return default_site_response(q, app.state.products)
```

Import it with `from search.baseline import default_site_response`. Use it for
the default site-mode path; retain explicit `baseline_dir` / `SEARCH_BASELINE_DIR`
cache handling for callers that deliberately supply their own evidence. T-1577
does not modify `api.py`, which is owned by T-1217; T-1595 owns HTTP integration.

The adapter returns the existing `/search?mode=site` response shape. `baseline`
contains `status`, `reason`, `source`, `date`, and `original_status`. Successful
captures have status `available`, their actual capture timestamp, and their
original search URL. Missing queries have status `unavailable_missing` and
«Нет сохранённого снимка для этого запроса»; corrupt evidence has status
`unavailable_provenance` and «Недостоверный снимок».

`original_status` comes from the selected recorded import or initial probe,
independently of whether its validated anchor spans are available now. For
`сервер` it remains `unavailable_captcha`; the ten repaired rows still equal
the screenshot's first ten DOM names. `baseline.repair` preserves the manifest's
`selector_validation` metadata, including `repair_task: T-1347` and the original
parser failure. `repaired_by` and `repaired_at` copy any recorded source values;
both are null in the current evidence, which records neither author nor repair
timestamp. The repair task is not presented as a person or timestamp. The final
`astra linux` import retains its recorded `ok` status and has no repair metadata.

Robots metadata and scoped authorization come from the manifest and must agree
with the independently recorded imports. Initial probes pass their recorded
status and the manifest's robots policy to provenance validation. Their legacy
authorization token (before the semicolon) must match the manifest reference,
with colons removed to accommodate its historical spelling. No authorization
identity is pinned in the adapter. Policy disagreements return
`unavailable_provenance` with a reason naming `robots` or `authorization`, without
including untrusted values or filesystem paths.

Each observation retains its site name and ranking position. Names are matched
by casefold and whitespace folding against the supplied catalogue. Exactly one
matching product gives a current `product_key` and the observed site URL.
Missing or ambiguous matches give `product_key: null` and `url: null`, so the
current site observation renderer shows text without a product link. Historical
keys in the committed records are never used as current catalogue identities.
No prices, stock, SKUs, images or recommendations are inferred.

The source is `docs/evidence/site_results.json` plus its source manifest and
`tests/fixtures/genuine_site/` source snippets. The cohort's 155 rankings are
validated against the attributed snippets' SHA-256 and exact ordered names/URLs,
alongside capture date, original URL and scoped acquisition authorization. The
initial probes use their separately attributed snippets and authorization.
The snippets contain original result anchor spans, rather than complete HTTP
responses. The retained archive and its historical raw-response hashes are
preserved unchanged; this adapter does not claim to restore or revalidate those
complete responses. It never runs `restore.py`, `finalize.py`, `audit.py` or
`replay.py`, which are separate evidence preparation tools.

For `astra linux`, the saved ranking starts with «Программа КриптоПро CSP 5.0»,
then «Astra Linux Special Edition», captured on 2026-11-26. Mapping changes with
the loaded catalogue; the ranking and observation timestamp do not.

Run the adapter acceptance checks with:

```bash
uv run --offline --no-sync pytest -q tests/test_site_baseline_provenance.py tests/test_site_baseline_default.py
```

They build the real fixture index, replay every cohort query, check conservative
mapping and missing queries, and refuse damaged temporary copies of captures.
No tracked manifest is changed. HTTP and browser toggle verification belong to
T-1595 after the one-line API integration.
