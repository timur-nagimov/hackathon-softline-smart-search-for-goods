# Independent saved-session audit — 2026-11-26 UTC

Task: T-1319. Observed production revision:
`955b45e63fa8896894d4091d3faa5596225176c8`.
Observed renderer `src/search/export_session.py` SHA-256:
`542bf489f31d211e752e92bc7f17704ac13c9331d9e7ac0c193108af2dc1c12a`.

## Scope and provenance

All new query, catalogue, SKU, quantity, URL, badge and relationship inputs are
explicitly SYNTHETIC controls, not genuine website observations or commercial offers.
No network acquisition, full catalogue measurement, frozen evaluation edits or
production changes were performed. Existing export tests were inspected first;
this audit uses independent stdlib `html.parser.HTMLParser` structural parsing.
It does not establish browser execution or visual ordering of bidirectional text.
It verifies preservation of the exact Unicode code points in DOM text.

The test builds real sessions with `build_session`, then adds synthetic nested
query-understanding sources/constraints, badge `conditions`/`source_url`/
`verified_on`, card sources, recommendation source/date, catalogue dates, file
hash labels and build metadata. It checks both results and recommendations.
This covers additional nested evidence fields beyond the existing hostile-card tests.

The CLI control writes a tiny synthetic YML feed using XML escaping, calls
`build_index`, then invokes the actual subprocess entry point. No ranking or
rendering function is mocked. A single real synthetic family and selected SKU
are sufficient for this rendering audit; this is not four-family relevance evidence.
The index pathname itself contains literal markup, quotes, ampersands and Unicode
direction controls. HTTPS URLs contain Cyrillic, quotes, ampersands and angle brackets.

## Concrete uncovered defect

Empty userinfo passes the credential rejection check. Both
`https://@example.invalid/sku` and `https://:@example.invalid/sku` become active
anchors. Expected: no anchor for either URL, just the normal product-link label
or literal evidence text, as required by A1's credentialed-URL exclusion.

Public minimal reproduction (offline, from the checkout):

```sh
uv run --offline --no-sync python - <<'PY'
from html.parser import HTMLParser
from search.export_session import build_session, render_session
from search.models import Product, Variant

class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            print(dict(attrs))

p = Product("group:synthetic", "SYNTHETIC audit", variants=[
    Variant("audit", "SYNTHETIC licence", "https://:@example.invalid/sku")])
Links().feed(render_session(build_session([p.name], [p])))
PY
```

Observed output:

```text
{'href': 'https://:@example.invalid/sku', 'rel': 'noreferrer noopener'}
```

`_link` uses `not parsed.username and not parsed.password`; empty strings pass
both tests even though userinfo is present. Reproduced in product links,
query-understanding evidence, badge evidence, card sources and recommendation
evidence, plus end-to-end CLI exports of synthetic feeds containing each URL.
This is a link-policy defect; the audit did not observe script execution.
Reported immediately to lead in message #3056, with dependency requested;
the strict regression is not marked xfail or skipped. Production repair belongs
to a separately assigned owner, not this audit's owned paths.

## Invocations and results

Commands run with locked installed dependencies, offline:

| Invocation | Observed result |
| --- | --- |
| Minimal public `build_session`/`render_session` reproduction above (equivalent `python -c` invocation run) | Exit 0, prints prohibited credentialed anchor |
| `uv run --offline --no-sync ruff check tests/test_independent_session_render.py` | Passed |
| `uv run --offline --no-sync pytest -q tests/test_independent_session_render.py` (initial 77-case version) | 10 failed, 67 passed; only empty-userinfo matrix cases failed |
| `uv run --offline --no-sync pytest -q --tb=no tests/test_independent_session_render.py` (82-case version) | 12 failed, 70 passed in 1.22 s |
| `bash scripts/check.sh -q --tb=no tests/test_independent_session_render.py` | Repository-wide ruff passed; focused pytest: 12 failed, 70 passed |

Each CLI test runs this public command with its temporary index and literal
hostile query as individual subprocess arguments (not shell interpolation):

```text
python -m search.export_session --index <synthetic-index> --query <HOSTILE>
    --output <session.html> --json-output <session.json>
```

All six CLI invocations exit 0 and produce JSON/HTML. Four cases pass the full
oracle (HTTPS, javascript, data, nonempty credentials); two fail the strict
no-anchor assertion for empty userinfo. Before that assertion, all six verify
the exact selected SKU, known price, original URL, exported source SHA-256
values, source feed hash, and byte-identical feed/index/knowledge files.

Full unfiltered `bash scripts/check.sh` has not been run: the strict regression
already fails, and lead standing rule #3014 requires scheduling heavy canonical
runs due to shared-runner contention. Scheduling requested in #3053; no full-suite
success is claimed. A production repair and subsequent integrated check remain
required before successful submission.

## Fidelity and input preservation

The 70 passing cases establish inert literal script/img/onerror strings in DOM
text, absence of executable nodes/handlers/assets, preservation of quotes,
ampersands and direction controls, exact HTTPS attributes and evidence dates,
selected SKU `SYNTHETIC-SKU " & <selected> \u2066A\u2069` (escapes here denote
the literal U+2066/U+2069 code points), price `1234567.89 RUR`, and the selected
SKU's exact quantity-source text including surrounding whitespace. Fifteen URL
controls are exercised in five independent link sinks. The two empty-userinfo
controls account for ten failing matrix cases and two failing CLI cases.

The tests compare original `Product.to_dict()` snapshots around assembly and
session snapshots around rendering. CLI tests retain original file bytes and
compare them after export; they also independently compute exported SHA-256
values using `hashlib`. These hashes establish preservation of these synthetic
inputs, not independent authenticity of a genuine feed.

`git diff -- src/search tests/fixtures knowledge` was empty after the audit.
The untouched versioned fixture SHA-256 was
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
No historical evidence has been reconstructed or described as byte-exact.

Acceptance status: A1 fails for credentialed URLs with empty userinfo; A2 is
covered by this dated, revision-pinned report and executable byte-preservation
checks. Await the formal production dependency; retain the strict oracle.
