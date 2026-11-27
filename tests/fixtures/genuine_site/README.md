# Genuine site observations, 26 November 2026

Collector: agent:A-1355. Person3210 and the updated T-1036 contract authorize
automated search requests despite the robots restriction. Requests use the
existing cross-process limiter at `data/baseline/authorized-A1355`, with at
least two seconds between completed requests and the next dispatch.

`sources.json` attributes the three initial original HTTP responses and exact
anchor byte spans. Each HTML snippet joins original anchor spans with a newline;
it is **not** the complete original page. Original responses, response headers,
and metadata remain unchanged in the ignored dated cache indicated by the
sources. Original SHA-256 and snippet SHA-256 describe different bytes.

The `probe-empty` filename records the intent of that probe. The actual
`qzxvplm123` response contains five product results, including `ai_search=1`
in their links. It is not evidence of an empty result page.

`server-widget-reference.html` is one exact original line from `server.raw`
(same source and date as the server entry in `sources.json`). Its preconnect
reference is not a captcha challenge. The initial parser returned
`unavailable_captcha` for the complete page; merged T-1347 repaired that failure. Real
product anchors use `b-product-item__description` inside `b-search__result`.
`server-all-anchors.html` preserves all 24 original result-anchor byte spans
for the parser repair owner; `server-result-context.html` preserves the original
opening result-container line. Both have the server response's provenance.

`collect.py --collect` reproduces authorized cohort collection using frozen
test queries and the independently verified full product index. It saves each
original before extraction and passes ordered observed names/links through
the existing offline importer. It stops for non-200 responses or unrecognized
markup. Raw pages and imported caches stay ignored; no source rows are invented.

`cohort_sources.json` and `rankings/` retain the completed source audit:
155 genuine HTTP 200 rankings from 169 frozen test queries, with 14 exact-product
HTTP 302 redirects excluded. The snippets preserve original anchor spans; the
full original responses and headers remain ignored. `audit.py` independently
checks all snippet bytes, ordered names/links and unique exact-name mappings
using the hash-verified original catalogue JSON, streamed into a name/key projection.
The historical SQLite hash remains separately labelled acquisition provenance.
It observed 565 rows:
541 uniquely mapped and 24 retained with null keys. No genuine empty page was
observed; both frozen no-answer queries returned five actual product cards.

`screenshot-source.json` attributes the original live server PNG and unchanged
verified copy under `docs/assets/`. `screenshot.py` is its one-shot browser
collector; Playwright is an optional task-local capture tool, not an application
dependency. It closes the browser and never replays saved HTML or changes the
DOM. The original screenshot has already been captured; do not recapture it.

The reviewed T-1347/T-1349 dependencies are merged. Offline reproduction from a
fresh checkout uses `restore.py`, then `finalize.py`, `audit.py`, and `replay.py`
in that order, from the repository root with the installed project interpreter.
`restore.py` verifies and extracts the exact committed
`docs/evidence/site-acquisition-20261126.blob` under `data/baseline`. Finalization
also requires an ordinary local `data/site-mapping/products.json` matching SHA
`f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`.
It refuses missing acquisition drafts rather than deriving them from final records.

Finalization preserved all 155 rankings, 541 mapped/24 unmapped rows and 14
excluded redirects unchanged. The real site-mode API and `WebsiteBaseline`
replayed all 155 complete original responses successfully with truthful
`automated_authorized` provenance. Tests also restore the committed archive and
check complete genuine responses against the parser without another workspace
or website request. Final records and replay metadata live in `docs/evidence/`;
the archive remains unchanged historical acquisition evidence.
