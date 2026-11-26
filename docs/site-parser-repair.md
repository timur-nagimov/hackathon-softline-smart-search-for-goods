# Saved site parser repair, 2026-11-26

`scripts.capture_baseline.parse_results(raw)` retains its `(status, results)` interface.
Successful results contain at most ten ordered visible names, same-site HTTP(S) URLs,
and an initially null `product_key`. Name mapping and cache validation remain separate.

The genuine server response collected by agent A1355 at
`2026-11-26T20:55:21.152804Z` from
`https://store.softline.ru/search/?query=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80`
was HTTP 200, 807390 bytes, SHA-256
`55bcefd9687d846b642508f98d9d8001e49a92540f5b5eb4fd4f7d7e26f4e8f5`.
T1036 supplied these original-byte identifiers independently of this repair.
The lead independently verified and retained the full source on R1002;
the repair workspace is on R1001 and cannot read that runner's paths.

The original adapter rejected global SmartCaptcha resource and privacy references
before parsing, and omitted the actual result selector. The repair accepts
`a.b-product-item__description` inside `.b-search__result`. Existing legacy
selectors remain supported. Hidden, template, script, navigation and widget
contexts cannot supply products. HTML entities are decoded and visible whitespace
is normalized without sorting or deduplicating the observed ranking.

Visible challenge markup, challenge iframes/forms, a standalone CAPTCHA marker or
the visible instruction to confirm the visitor is not a robot takes precedence
over unrelated product cards. Script/link metadata and privacy prose alone do not
prove a challenge. Unknown markup, invalid text encoding and incomplete result
containers stay unavailable. This saved-HTML adapter does not evaluate external
CSS or execute JavaScript.

Existing explicit empty-result selectors and their tests are preserved. No genuine
empty response has been supplied: T1036's `qzxvplm123` probe actually returned five
AI result cards. That observation must not be represented as an empty result.
Synthetic visibility controls in `tests/test_genuine_baseline_parser.py` are
explicitly labelled and are not website evidence.

This repair makes no requests and changes no acquisition authorization, robots
policy, cache provenance validation, importer, frozen labels or evaluation metrics.
