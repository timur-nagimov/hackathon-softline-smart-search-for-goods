# Offline search session

Export a dated observation for demo review without starting a listener or fetching
anything. The page includes inline styles, actual cards, selected SKU prices and
links, source dates, recommendations and input hashes. It opens directly from disk
at desktop and mobile widths. Images are omitted so opening it makes no asset
requests. Links are ordinary HTTP(S) links and need a connection only when clicked.

From the repository root, using the committed genuine feed fixture:

```bash
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml --output data/export-fixture
uv run --offline --no-sync python -m search.export_session --index data/export-fixture --query 'astra linux' --query 'крипто про csp 5.0 на 2 года' --output data/session.html --json-output data/session.json
```

Open `data/session.html` from disk. This fixture contains 348 products and 2,263
SKU variants; it is not the full catalogue. The Astra observation includes real
recommendations and a feed discount badge. The CSP observation retains version
5.0 and the two-year term, with the selected SKU price rather than a cheaper
unrelated licence. These are saved observations, not current offers.

Try these additional inputs with repeatable `--query` (one to eight per export):

```bash
uv run --offline --no-sync python -m search.export_session --index data/export-fixture --query 'Microsoft Office 2024 для дома и бизнеса' --query 'Microsoft Office 2021 для дома и бизнеса на 7 пользователей' --query '<script>window.exportInjected=1</script>' --output data/review.html --json-output data/review.json
```

The first is a valid supplied identity. The absent 2021 identity retains its
absence explanation and shows honest fallback cards. The hostile string is shown
as text. No script executes. Unsafe SKU/source URLs also remain text. Unknown
prices show «Цена по запросу»; an empty or small supplied catalogue does not gain
invented cards. Missing source dates remain unspecified.

The module exposes `build_session(queries, products, index_dir=None,
knowledge_dir="knowledge") -> dict` and `render_session(session) -> str`.
They write no files and make no network requests. The builder uses real
`rank.search`, `recommend.recommend` and `badges.load_badges` with the same relevant
key selection and selected-SKU binding as `/search`. Responses retain every
search field and actual recommendations/badges. The HTTP-only `catalog` label is
represented by the export's more detailed top-level `source` population/scope.
Rendering leaves the snapshot unchanged; returned nested data is isolated from
supplied products. `--knowledge PATH` selects the same local knowledge inputs as
the demo. Default knowledge paths resolve from the project, independently of cwd.

JSON schema version 1 contains `created_at` (UTC export clock), `observation_scope`,
`source` and `queries: [{query, response}]`. Source includes product/SKU counts,
available catalogue dates, canonical catalogue SHA-256, individual SHA-256 hashes
of the supplied index and existing runtime knowledge files, and build metadata.
The canonical catalogue hash covers the ordered array of `Product.to_dict()` as
UTF-8 `json.dumps(..., ensure_ascii=False, sort_keys=True, allow_nan=False)`.
The feed hash in build metadata is explicitly builder-reported; the exporter
does not claim independent verification of an unavailable original feed.
Source observation dates never become the export date.

For a managed built index, one `.current` generation is resolved before loading.
The exporter verifies JSON/SQLite populations agree, then rejects changes to
hashed inputs during assembly. Keep inputs fixed for the whole command. Hashes
identify the saved inputs; retain those files if a later rerun is required.
The returned snapshot is an observation, so freshness-sensitive badges may change
on a later rerun with another clock. Nothing is published or served.

`--index`, at least one nonblank `--query`, and `--output` are required. The index
must contain genuine `products.json` and `search.sqlite3`; build metadata is
preserved when supplied. Output parent directories must already exist. Missing,
malformed or mismatched inputs, more than eight queries, colliding destinations,
and attempts to overwrite inputs fail with exit code 2. Validation and staging
finish before either output is replaced, preserving existing files on input
errors. Each replacement is atomic; the two files are not a transactional pair
against an external filesystem failure during publication.

Run `uv run --offline --no-sync pytest tests/test_export_session.py -q` for CLI
equivalence against the actual fixture `/search`, hashes, unknown/absent/small
catalogues, isolated response containers, hostile content/URL controls, input
mutation rejection, and invalid-input output preservation.

Monetary amounts render as plain decimals without rounding the selected response
price or using scientific notation. For example, genuine server SKU `542027`
shows `1100488 RUR`, and genuine SKU `205735` retains `8315970.3 RUR`.
The regression suite checks these large amounts and fractional SKU `3574`
(`1054.17 RUR`) through the public helpers and a multi-query CLI export:

```bash
uv run --offline --no-sync python -m search.export_session --index data/export-fixture --query 'купить сервер' --query 'Kaspersky Security for xSP' --query 'Kaspersky Threat Intelligence Аналитические отчеты об АРТ-угрозах' --output data/prices.html --json-output data/prices.json
```

Quantity conditions appear beside the selected SKU's price as safely escaped,
verbatim source text from that variant's `raw_fields.fields.sales_notes`. Multiple
nonblank notes retain their order, spacing and line breaks. Missing, blank and
placeholder-only notes (`-`, `–`, `—`, `n/a`, `другое или отсутствует`,
`не определено`, `не определен`, `не определена`, `не указано`, ignoring case and
outer whitespace) produce no condition. Product-level notes and other SKUs' notes are not used.
These are source quantity conditions, not inferred licence seats, discounts or
order totals. A source condition can accompany «Цена по запросу» without making
the price known. The complete JSON response and source metadata remain unchanged.

For example, this one-shot export from the fixture index built above preserves
SKU `3574` at `1054.17 RUR` with `Кол-во от 100 до 149 шт. `, and ContentReader
SKU `324024` at `13566 RUR` with `Кол-во от 3 до 10 шт. ` (including each source
note's trailing space):

```bash
uv run --offline --no-sync python -m search.export_session --index data/export-fixture --query 'Kaspersky Security for xSP' --query 'ContentReader PDF 15 Business' --output data/quantity.html --json-output data/quantity.json
```

Run `uv run --offline --no-sync pytest tests/test_export_quantity_conditions.py -q`
for genuine CLI/API payload equivalence and source-note binding, plus explicitly
synthetic multiple/hostile/missing/foreign-SKU notes, unknown price/currency,
badge separation, output preservation and staging cleanup controls.
