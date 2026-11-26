# XML text and external-entity boundary audit — T-1134

Audited 2026-11-26. All new evidence is explicitly synthetic temporary XML,
not source-feed measurements or a claim about every possible XML input.
Production code, parser options, dependencies and genuine fixtures are unchanged.

## Coverage and results

Existing `tests/test_feed.py` covers basic unsafe declarations, malformed XML and
an inert standard declaration. `tests/test_build.py` and
`tests/test_index_fidelity.py` cover source fidelity and failed rebuilds. The new
`tests/test_feed_xml_boundaries.py` supplies the missing focused boundaries:

| Acceptance | Synthetic input | Observed public behavior |
| --- | --- | --- |
| A1 | Unicode names, predefined escapes, decimal/hex character references, a double-escaped ampersand, percent-encoded URL paths and repeated query keys | `parse_feed` decodes XML exactly once; `build_index`/`load_products` retain names, URLs and raw field evidence; SQLite retains name/description |
| A1 | Repeated Unicode parameter names with distinct units and missing unit | Ordered values/units survive the published JSON round trip |
| A1 | CDATA containing literal markup and `&entity;` | Accepted as literal description text, retained in raw fields and FTS; no entity expansion |
| A1 | No declaration, or standard `SYSTEM "shops.dtd"` pointing at a deliberately invalid harmless DTD | Both succeed, without loading the DTD; no blanket DOCTYPE ban imposed |
| A1 | Local-file general entity, HTTPS general entity, local external parameter entity, HTTPS external DTD | Both public parser and builder raise `ValueError: Only the inert standard shops.dtd declaration is accepted`; no secondary resolution or Python transport attempted; no index published |
| A2 | Truncation, mismatched close tag, bare ampersand, undefined entity after a valid complete offer and 90,000 bytes of padding | `XMLSyntaxError` includes a line diagnostic; first build creates no output or generation; rebuild leaves generation pointer, JSON, SQLite and metadata byte-identical and still loadable |

The local entity target is a test-created harmless sentinel containing only
`SYNTHETIC_SENTINEL_MUST_NOT_ENTER_CATALOG_1134`. No user files or secrets are
referenced. No network acquisition occurs. A test resolver intercepts libxml2
secondary resource requests before native I/O; socket/DNS guards also forbid
Python transports. Every test asserts zero attempts, even if an exception were
caught by the application. Production parser configuration is left intact.

The rejected declarations are explicit invalid-input diagnostics under the
current parser policy, not successful preservation of unresolved entity nodes.
By contrast, escaped literal text and entity-like text inside CDATA are accepted.
No new parser defect was found; no production fix is requested.

## Reproduction

Run from the checkout, using only locked installed dependencies:

```sh
uv run --offline --no-sync pytest -q tests/test_feed_xml_boundaries.py
```

Result: **10 passed**. Individual reproductions use pytest node selection, e.g.:

```sh
uv run --offline --no-sync pytest -q 'tests/test_feed_xml_boundaries.py::test_a1_external_references_fail_without_resolution_or_publication[file]'
uv run --offline --no-sync pytest -q 'tests/test_feed_xml_boundaries.py::test_a2_invalid_tail_never_publishes_partial_catalog[truncated]'
```

Full-source field fidelity remains T-1120's scope; these tests establish boundary
behavior through the public APIs and do not repeat or replace that audit.
