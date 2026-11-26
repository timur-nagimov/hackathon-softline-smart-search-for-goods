# Unicode identity through exported search sessions

Audit date: 2026-11-27 +03:00 (2026-11-26 UTC). Synthetic data only.
Production revision: `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.
Runnable regression revision: `54f2c0f` (unchanged production).
Actual host: `nagimov-timur-x`; Python 3.15 from existing `.venv`.

## Scope and independently expected boundaries

Read AGENTS.md, SPEC F7/F8 and AC11/13, models.py, architecture.md, export_session.py,
api.py, existing test_export_session.py and test_api_query_transport.py, and current board.
Known URL empty-userinfo, nested model ownership, licence polarity and certificate findings
remain their owners' scopes. These cases add Unicode combinations to exported sessions;
they do not claim general model ownership or search relevance correctness.

Each case supplies four synthetic products: two share the exact payload as their display
name and two have empty display names. All have distinct keys: `group:é`, `group:e\u0301`,
`group:🧪`, and `group:left\u202eright\u202c`. SKU names and nested raw fields contain
the payload too. Each product has one variant with an inert example.invalid URL containing
an ampersand and percent-escaped quotation mark. There is no feed or index build.

| Case | Explicit input (escapes identify invisible code points) | Independently expected positive/negative boundary |
| --- | --- | --- |
| combining | `SYNTHETIC Cafe\u0301 / Café / и\u0306 / й` | Preserve original code points, including composed/decomposed pairs; never collapse distinct keys despite equal display names. |
| astral | `SYNTHETIC 🧪 𐐀 👩\u200d💻 \ufe0f` | Preserve non-BMP characters, ZWJ and variation selector without replacement or splitting in decoded JSON/HTML. |
| bidi | `SYNTHETIC left\u202eright\u202c \u2067عربي\u2069` | Preserve logical order and controls as data without creating tags or attributes. Visual direction is not an identity oracle. |
| delimiters | `SYNTHETIC 🧪 </h2><script>alert("&")</script> {"x":"\\n"} &lt;b&gt;` | Preserve literal markup, JSON delimiters and literal entity text through exactly one HTML decode, without script nodes. |

Expected cards are checked against caller-owned Product/Variant literals, not derived from
rank or the exporter. Independent standard JSON decoding checks actual HTTP response bytes;
lxml parses exported UTF-8 bytes and verifies exact h2/h4 text, selected SKU text and href.
The parser forbids executable elements and event attributes. The source oracle checks exact
four-key population and complete nested variant dictionaries. An independently constructed
sorted-key UTF-8 JSON SHA-256 verifies catalogue provenance. API/export equality is an
additional cross-check, not the identity oracle. Public model conversion is round-tripped.

Negative controls: the identity oracle rejects collapsing the second key into the first
and replacing the last query code point with U+FFFD, for all four cases. Production
build_session rejects duplicate keys and embedded query NUL with ValueError; caller inputs
remain unchanged. Valid empty names are distinguished from invalid duplicate identities.

## Results and reproducibility

No novel product defect found in this bounded audit. No repairs or shared files changed.
Original caller products, reconstructed source products, query list, session after render,
and an on-disk UTF-8 evidence sentinel remain unchanged. This does not assert all Unicode
inputs, browser visual spoof resistance, or full catalogue behavior. No network acquisition.

Commands and observed results:

- `.venv/bin/python -m pytest -q tests/test_independent_unicode_session.py`: **10 passed**, 0.34s; one Starlette TestClient deprecation warning.
- `.venv/bin/ruff check tests/test_independent_unicode_session.py`: **All checks passed**.
- `git diff --check`: exit 0.
- `git fetch origin main` then `git merge origin/main`: already up to date at b90c404.
- `.venv/bin/python tests/test_independent_unicode_session.py`: exit 0; complete output below.
- Unfiltered `bash scripts/check.sh`: **not verified**. Requires explicit actual-runner serial
  admission and authoritative T1355 recovery/current-main green. Requested from lead. No
  full suite, install, PATH/config change or heavy workaround run. Submission requires
  this acceptance condition to succeed on the integrated branch.

Reproduce the four public-entry observations with the one-shot Python command above;
export times and temporary source paths naturally differ. JSON below contains the complete
decoded session and HTTP body plus complete rendered HTML for each case. Non-ASCII is
JSON-escaped so invisible/bidi/astral sequences remain inspectable. This is actual output.

## Complete public output

```json
{
  "astral": {
    "html": "<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\"><title>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</title><style>body{margin:0;background:#f3f5fa;color:#18243b;font:16px/1.55 system-ui}main{max-width:1150px;margin:auto;padding:24px;overflow-wrap:anywhere}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}.card,header,details{background:white;padding:20px;border-radius:12px;margin-bottom:16px;min-width:0}h1,h2,h3,h4{line-height:1.25}h4{font-size:1.15rem;margin:8px 0}.section,.badge{color:#354cb0;font-weight:650}.price{font-size:1.2rem;font-weight:700}.evidence{font-size:.9rem;color:#43516b}.quantity-condition span{white-space:pre-wrap}a{color:#2546a0}li{margin-bottom:8px}@media(max-width:480px){main{padding:12px}.card,header,details{padding:16px}}</style></head><body><main><header><h1>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</h1><p>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.</p><p>\u0412\u0440\u0435\u043c\u044f \u044d\u043a\u0441\u043f\u043e\u0440\u0442\u0430 (UTC): 2026-11-26T22:54:50.069515+00:00</p><p>\u041a\u0430\u0442\u0430\u043b\u043e\u0433: 4 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u043e\u0432, 4 SKU.</p><p>\u0414\u0430\u0442\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430: \u043d\u0435 \u0443\u043a\u0430\u0437\u0430\u043d\u0430</p></header><section><h2>\u0417\u0430\u043f\u0440\u043e\u0441: SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f</h2><h3>\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442\u044b: 4</h3><div class=\"grid\"><article class=\"card\"><p class=\"section\">\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435</p><h4>SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f</h4><p>\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic \ud801\udc28\u00bb.</p><p>SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:0:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/0?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4>SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f</h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:1:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/1?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:3:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/3?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:2:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/2?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article></div></section><details><summary>\u0412\u0445\u043e\u0434\u043d\u044b\u0435 \u0434\u0430\u043d\u043d\u044b\u0435 \u0438 SHA-256</summary><ul><li>\u041a\u0430\u0442\u0430\u043b\u043e\u0433 (\u043a\u0430\u043d\u043e\u043d\u0438\u0447\u0435\u0441\u043a\u0438\u0439 JSON): 869b8a42c0b510641b6c767521250a48b6a92b2baaef4178f2cab3a95788ddd9</li></ul></details></main></body></html>",
    "http_json": {
      "catalog": {
        "count": 4,
        "fixture": false,
        "label": "\u041f\u0435\u0440\u0435\u0434\u0430\u043d\u043d\u044b\u0439 \u0441\u043d\u0438\u043c\u043e\u043a \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430"
      },
      "query": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
      "recommendations": [],
      "relevant_count": 1,
      "results": [
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic \ud801\udc28\u00bb.",
          "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
          "picture": null,
          "price": null,
          "product_key": "group:\u00e9",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": true,
          "score": 100000.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0,
            "full_text": 0.0,
            "identity": 100000.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
          "selected_sku": "sku:0:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/0?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:0:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/0?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
          "picture": null,
          "price": null,
          "product_key": "group:e\u0301",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:1:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/1?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:1:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/1?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:left\u202eright\u202c",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:3:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/3?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:3:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/3?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:\ud83e\uddea",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:2:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/2?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:2:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/2?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        }
      ],
      "understanding": {
        "constraints": {},
        "entities": [
          {
            "kind": "product",
            "matched": "synthetic \ud801\udc28",
            "mechanism": "exact",
            "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
            "product_key": "group:\u00e9"
          }
        ],
        "intent": "product",
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "normalized": "synthetic \ud801\udc28",
        "sources": []
      }
    },
    "http_status": 200,
    "session": {
      "created_at": "2026-11-26T22:54:50.069515+00:00",
      "observation_scope": "\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.",
      "queries": [
        {
          "query": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
          "response": {
            "query": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
            "recommendations": [],
            "relevant_count": 1,
            "results": [
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic \ud801\udc28\u00bb.",
                "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                "picture": null,
                "price": null,
                "product_key": "group:\u00e9",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": true,
                "score": 100000.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0,
                  "full_text": 0.0,
                  "identity": 100000.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
                "selected_sku": "sku:0:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/0?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:0:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/0?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                "picture": null,
                "price": null,
                "product_key": "group:e\u0301",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:1:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/1?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:1:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/1?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:left\u202eright\u202c",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:3:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/3?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:3:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/3?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:\ud83e\uddea",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:2:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/2?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:2:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/2?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              }
            ],
            "understanding": {
              "constraints": {},
              "entities": [
                {
                  "kind": "product",
                  "matched": "synthetic \ud801\udc28",
                  "mechanism": "exact",
                  "name": "SYNTHETIC \ud83e\uddea \ud801\udc00 \ud83d\udc69\u200d\ud83d\udcbb \ufe0f",
                  "product_key": "group:\u00e9"
                }
              ],
              "intent": "product",
              "mechanisms": [
                "normalization",
                "exact"
              ],
              "normalized": "synthetic \ud801\udc28",
              "sources": []
            }
          }
        }
      ],
      "schema_version": 1,
      "source": {
        "build_metadata": {},
        "catalog_dates": [],
        "catalog_hash_format": "UTF-8 sorted-key JSON array of supplied Product.to_dict()",
        "catalog_sha256": "869b8a42c0b510641b6c767521250a48b6a92b2baaef4178f2cab3a95788ddd9",
        "file_sha256": {},
        "index_dir": null,
        "population": {
          "products": 4,
          "variants": 4
        }
      }
    }
  },
  "bidi": {
    "html": "<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\"><title>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</title><style>body{margin:0;background:#f3f5fa;color:#18243b;font:16px/1.55 system-ui}main{max-width:1150px;margin:auto;padding:24px;overflow-wrap:anywhere}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}.card,header,details{background:white;padding:20px;border-radius:12px;margin-bottom:16px;min-width:0}h1,h2,h3,h4{line-height:1.25}h4{font-size:1.15rem;margin:8px 0}.section,.badge{color:#354cb0;font-weight:650}.price{font-size:1.2rem;font-weight:700}.evidence{font-size:.9rem;color:#43516b}.quantity-condition span{white-space:pre-wrap}a{color:#2546a0}li{margin-bottom:8px}@media(max-width:480px){main{padding:12px}.card,header,details{padding:16px}}</style></head><body><main><header><h1>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</h1><p>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.</p><p>\u0412\u0440\u0435\u043c\u044f \u044d\u043a\u0441\u043f\u043e\u0440\u0442\u0430 (UTC): 2026-11-26T22:54:50.075209+00:00</p><p>\u041a\u0430\u0442\u0430\u043b\u043e\u0433: 4 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u043e\u0432, 4 SKU.</p><p>\u0414\u0430\u0442\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430: \u043d\u0435 \u0443\u043a\u0430\u0437\u0430\u043d\u0430</p></header><section><h2>\u0417\u0430\u043f\u0440\u043e\u0441: SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069</h2><h3>\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442\u044b: 4</h3><div class=\"grid\"><article class=\"card\"><p class=\"section\">\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435</p><h4>SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069</h4><p>\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic left right \u0639\u0631\u0628\u064a\u00bb.</p><p>SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:0:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/0?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4>SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069</h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:1:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/1?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:3:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/3?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:2:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/2?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article></div></section><details><summary>\u0412\u0445\u043e\u0434\u043d\u044b\u0435 \u0434\u0430\u043d\u043d\u044b\u0435 \u0438 SHA-256</summary><ul><li>\u041a\u0430\u0442\u0430\u043b\u043e\u0433 (\u043a\u0430\u043d\u043e\u043d\u0438\u0447\u0435\u0441\u043a\u0438\u0439 JSON): 20fa6c60dcc6bb36f702a0f3c25d49b32da49e3aa4ed9eb9be252948c5799c99</li></ul></details></main></body></html>",
    "http_json": {
      "catalog": {
        "count": 4,
        "fixture": false,
        "label": "\u041f\u0435\u0440\u0435\u0434\u0430\u043d\u043d\u044b\u0439 \u0441\u043d\u0438\u043c\u043e\u043a \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430"
      },
      "query": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
      "recommendations": [],
      "relevant_count": 1,
      "results": [
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic left right \u0639\u0631\u0628\u064a\u00bb.",
          "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
          "picture": null,
          "price": null,
          "product_key": "group:\u00e9",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": true,
          "score": 100000.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0,
            "full_text": 0.0,
            "identity": 100000.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
          "selected_sku": "sku:0:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/0?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:0:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/0?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
          "picture": null,
          "price": null,
          "product_key": "group:e\u0301",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:1:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/1?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:1:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/1?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:left\u202eright\u202c",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:3:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/3?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:3:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/3?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:\ud83e\uddea",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:2:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/2?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:2:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/2?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        }
      ],
      "understanding": {
        "constraints": {},
        "entities": [
          {
            "kind": "product",
            "matched": "synthetic left right \u0639\u0631\u0628\u064a",
            "mechanism": "exact",
            "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
            "product_key": "group:\u00e9"
          }
        ],
        "intent": "product",
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "normalized": "synthetic left right \u0639\u0631\u0628\u064a",
        "sources": []
      }
    },
    "http_status": 200,
    "session": {
      "created_at": "2026-11-26T22:54:50.075209+00:00",
      "observation_scope": "\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.",
      "queries": [
        {
          "query": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
          "response": {
            "query": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
            "recommendations": [],
            "relevant_count": 1,
            "results": [
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic left right \u0639\u0631\u0628\u064a\u00bb.",
                "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                "picture": null,
                "price": null,
                "product_key": "group:\u00e9",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": true,
                "score": 100000.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0,
                  "full_text": 0.0,
                  "identity": 100000.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
                "selected_sku": "sku:0:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/0?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:0:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/0?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                "picture": null,
                "price": null,
                "product_key": "group:e\u0301",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:1:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/1?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:1:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/1?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:left\u202eright\u202c",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:3:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/3?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:3:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/3?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:\ud83e\uddea",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:2:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/2?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:2:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/2?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              }
            ],
            "understanding": {
              "constraints": {},
              "entities": [
                {
                  "kind": "product",
                  "matched": "synthetic left right \u0639\u0631\u0628\u064a",
                  "mechanism": "exact",
                  "name": "SYNTHETIC left\u202eright\u202c \u2067\u0639\u0631\u0628\u064a\u2069",
                  "product_key": "group:\u00e9"
                }
              ],
              "intent": "product",
              "mechanisms": [
                "normalization",
                "exact"
              ],
              "normalized": "synthetic left right \u0639\u0631\u0628\u064a",
              "sources": []
            }
          }
        }
      ],
      "schema_version": 1,
      "source": {
        "build_metadata": {},
        "catalog_dates": [],
        "catalog_hash_format": "UTF-8 sorted-key JSON array of supplied Product.to_dict()",
        "catalog_sha256": "20fa6c60dcc6bb36f702a0f3c25d49b32da49e3aa4ed9eb9be252948c5799c99",
        "file_sha256": {},
        "index_dir": null,
        "population": {
          "products": 4,
          "variants": 4
        }
      }
    }
  },
  "combining": {
    "html": "<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\"><title>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</title><style>body{margin:0;background:#f3f5fa;color:#18243b;font:16px/1.55 system-ui}main{max-width:1150px;margin:auto;padding:24px;overflow-wrap:anywhere}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}.card,header,details{background:white;padding:20px;border-radius:12px;margin-bottom:16px;min-width:0}h1,h2,h3,h4{line-height:1.25}h4{font-size:1.15rem;margin:8px 0}.section,.badge{color:#354cb0;font-weight:650}.price{font-size:1.2rem;font-weight:700}.evidence{font-size:.9rem;color:#43516b}.quantity-condition span{white-space:pre-wrap}a{color:#2546a0}li{margin-bottom:8px}@media(max-width:480px){main{padding:12px}.card,header,details{padding:16px}}</style></head><body><main><header><h1>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</h1><p>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.</p><p>\u0412\u0440\u0435\u043c\u044f \u044d\u043a\u0441\u043f\u043e\u0440\u0442\u0430 (UTC): 2026-11-26T22:54:50.029694+00:00</p><p>\u041a\u0430\u0442\u0430\u043b\u043e\u0433: 4 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u043e\u0432, 4 SKU.</p><p>\u0414\u0430\u0442\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430: \u043d\u0435 \u0443\u043a\u0430\u0437\u0430\u043d\u0430</p></header><section><h2>\u0417\u0430\u043f\u0440\u043e\u0441: SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439</h2><h3>\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442\u044b: 4</h3><div class=\"grid\"><article class=\"card\"><p class=\"section\">\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435</p><h4>SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439</h4><p>\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic caf\u00e9 caf\u00e9 \u0439 \u0439\u00bb.</p><p>SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:0:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/0?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4>SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439</h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:1:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/1?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:3:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/3?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:2:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/2?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article></div></section><details><summary>\u0412\u0445\u043e\u0434\u043d\u044b\u0435 \u0434\u0430\u043d\u043d\u044b\u0435 \u0438 SHA-256</summary><ul><li>\u041a\u0430\u0442\u0430\u043b\u043e\u0433 (\u043a\u0430\u043d\u043e\u043d\u0438\u0447\u0435\u0441\u043a\u0438\u0439 JSON): da84faab823ee378274c539e2e9a3644a3a56c4123f817c7f0fb2e8a19c63113</li></ul></details></main></body></html>",
    "http_json": {
      "catalog": {
        "count": 4,
        "fixture": false,
        "label": "\u041f\u0435\u0440\u0435\u0434\u0430\u043d\u043d\u044b\u0439 \u0441\u043d\u0438\u043c\u043e\u043a \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430"
      },
      "query": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
      "recommendations": [],
      "relevant_count": 1,
      "results": [
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic caf\u00e9 caf\u00e9 \u0439 \u0439\u00bb.",
          "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
          "picture": null,
          "price": null,
          "product_key": "group:\u00e9",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": true,
          "score": 100000.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0,
            "full_text": 0.0,
            "identity": 100000.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
          "selected_sku": "sku:0:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/0?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:0:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/0?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
          "picture": null,
          "price": null,
          "product_key": "group:e\u0301",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:1:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/1?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:1:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/1?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:left\u202eright\u202c",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:3:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/3?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:3:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/3?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:\ud83e\uddea",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:2:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/2?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:2:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/2?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        }
      ],
      "understanding": {
        "constraints": {},
        "entities": [
          {
            "kind": "product",
            "matched": "synthetic caf\u00e9 caf\u00e9 \u0439 \u0439",
            "mechanism": "exact",
            "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
            "product_key": "group:\u00e9"
          }
        ],
        "intent": "product",
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "normalized": "synthetic caf\u00e9 caf\u00e9 \u0439 \u0439",
        "sources": []
      }
    },
    "http_status": 200,
    "session": {
      "created_at": "2026-11-26T22:54:50.029694+00:00",
      "observation_scope": "\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.",
      "queries": [
        {
          "query": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
          "response": {
            "query": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
            "recommendations": [],
            "relevant_count": 1,
            "results": [
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic caf\u00e9 caf\u00e9 \u0439 \u0439\u00bb.",
                "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                "picture": null,
                "price": null,
                "product_key": "group:\u00e9",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": true,
                "score": 100000.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0,
                  "full_text": 0.0,
                  "identity": 100000.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
                "selected_sku": "sku:0:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/0?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:0:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/0?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                "picture": null,
                "price": null,
                "product_key": "group:e\u0301",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:1:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/1?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:1:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/1?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:left\u202eright\u202c",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:3:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/3?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:3:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/3?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:\ud83e\uddea",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:2:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/2?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:2:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/2?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              }
            ],
            "understanding": {
              "constraints": {},
              "entities": [
                {
                  "kind": "product",
                  "matched": "synthetic caf\u00e9 caf\u00e9 \u0439 \u0439",
                  "mechanism": "exact",
                  "name": "SYNTHETIC Cafe\u0301 / Caf\u00e9 / \u0438\u0306 / \u0439",
                  "product_key": "group:\u00e9"
                }
              ],
              "intent": "product",
              "mechanisms": [
                "normalization",
                "exact"
              ],
              "normalized": "synthetic caf\u00e9 caf\u00e9 \u0439 \u0439",
              "sources": []
            }
          }
        }
      ],
      "schema_version": 1,
      "source": {
        "build_metadata": {},
        "catalog_dates": [],
        "catalog_hash_format": "UTF-8 sorted-key JSON array of supplied Product.to_dict()",
        "catalog_sha256": "da84faab823ee378274c539e2e9a3644a3a56c4123f817c7f0fb2e8a19c63113",
        "file_sha256": {},
        "index_dir": null,
        "population": {
          "products": 4,
          "variants": 4
        }
      }
    }
  },
  "delimiters": {
    "html": "<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\"><title>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</title><style>body{margin:0;background:#f3f5fa;color:#18243b;font:16px/1.55 system-ui}main{max-width:1150px;margin:auto;padding:24px;overflow-wrap:anywhere}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}.card,header,details{background:white;padding:20px;border-radius:12px;margin-bottom:16px;min-width:0}h1,h2,h3,h4{line-height:1.25}h4{font-size:1.15rem;margin:8px 0}.section,.badge{color:#354cb0;font-weight:650}.price{font-size:1.2rem;font-weight:700}.evidence{font-size:.9rem;color:#43516b}.quantity-condition span{white-space:pre-wrap}a{color:#2546a0}li{margin-bottom:8px}@media(max-width:480px){main{padding:12px}.card,header,details{padding:16px}}</style></head><body><main><header><h1>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u0430\u044f \u043f\u043e\u0438\u0441\u043a\u043e\u0432\u0430\u044f \u0441\u0435\u0441\u0441\u0438\u044f</h1><p>\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.</p><p>\u0412\u0440\u0435\u043c\u044f \u044d\u043a\u0441\u043f\u043e\u0440\u0442\u0430 (UTC): 2026-11-26T22:54:50.080781+00:00</p><p>\u041a\u0430\u0442\u0430\u043b\u043e\u0433: 4 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u043e\u0432, 4 SKU.</p><p>\u0414\u0430\u0442\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430: \u043d\u0435 \u0443\u043a\u0430\u0437\u0430\u043d\u0430</p></header><section><h2>\u0417\u0430\u043f\u0440\u043e\u0441: SYNTHETIC \ud83e\uddea &lt;/h2&gt;&lt;script&gt;alert(&quot;&amp;&quot;)&lt;/script&gt; {&quot;x&quot;:&quot;\\n&quot;} &amp;lt;b&amp;gt;</h2><h3>\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442\u044b: 4</h3><div class=\"grid\"><article class=\"card\"><p class=\"section\">\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435</p><h4>SYNTHETIC \ud83e\uddea &lt;/h2&gt;&lt;script&gt;alert(&quot;&amp;&quot;)&lt;/script&gt; {&quot;x&quot;:&quot;\\n&quot;} &amp;lt;b&amp;gt;</h4><p>\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic h2 script alert script x n lt b gt\u00bb.</p><p>SYNTHETIC \ud83e\uddea &lt;/h2&gt;&lt;script&gt;alert(&quot;&amp;&quot;)&lt;/script&gt; {&quot;x&quot;:&quot;\\n&quot;} &amp;lt;b&amp;gt;</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:0:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/0?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4>SYNTHETIC \ud83e\uddea &lt;/h2&gt;&lt;script&gt;alert(&quot;&amp;&quot;)&lt;/script&gt; {&quot;x&quot;:&quot;\\n&quot;} &amp;lt;b&amp;gt;</h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC \ud83e\uddea &lt;/h2&gt;&lt;script&gt;alert(&quot;&amp;&quot;)&lt;/script&gt; {&quot;x&quot;:&quot;\\n&quot;} &amp;lt;b&amp;gt;</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:1:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/1?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC \ud83e\uddea &lt;/h2&gt;&lt;script&gt;alert(&quot;&amp;&quot;)&lt;/script&gt; {&quot;x&quot;:&quot;\\n&quot;} &amp;lt;b&amp;gt;</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:3:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/3?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article><article class=\"card\"><p class=\"section\">\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</p><h4></h4><p>\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.</p><p>SYNTHETIC \ud83e\uddea &lt;/h2&gt;&lt;script&gt;alert(&quot;&amp;&quot;)&lt;/script&gt; {&quot;x&quot;:&quot;\\n&quot;} &amp;lt;b&amp;gt;</p><p>\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0439 SKU: sku:2:\ud83e\uddeae\u0301</p><p class=\"price\">\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443</p><p><a href=\"https://example.invalid/2?x=1&amp;y=%22\" rel=\"noreferrer noopener\">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430 \u0432 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0435</a></p><p>\u041d\u0435\u0442 \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438</p></article></div></section><details><summary>\u0412\u0445\u043e\u0434\u043d\u044b\u0435 \u0434\u0430\u043d\u043d\u044b\u0435 \u0438 SHA-256</summary><ul><li>\u041a\u0430\u0442\u0430\u043b\u043e\u0433 (\u043a\u0430\u043d\u043e\u043d\u0438\u0447\u0435\u0441\u043a\u0438\u0439 JSON): 9911386a160eb007dbbe3245129869636b5c8d9d24a1a180a8addb8cd455e01c</li></ul></details></main></body></html>",
    "http_json": {
      "catalog": {
        "count": 4,
        "fixture": false,
        "label": "\u041f\u0435\u0440\u0435\u0434\u0430\u043d\u043d\u044b\u0439 \u0441\u043d\u0438\u043c\u043e\u043a \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430"
      },
      "query": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
      "recommendations": [],
      "relevant_count": 1,
      "results": [
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic h2 script alert script x n lt b gt\u00bb.",
          "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
          "picture": null,
          "price": null,
          "product_key": "group:\u00e9",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": true,
          "score": 100000.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0,
            "full_text": 0.0,
            "identity": 100000.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
          "selected_sku": "sku:0:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/0?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:0:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/0?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
          "picture": null,
          "price": null,
          "product_key": "group:e\u0301",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:1:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/1?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:1:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/1?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:left\u202eright\u202c",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:3:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/3?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:3:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/3?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        },
        {
          "badges": [],
          "category_ids": [],
          "constraint_status": {},
          "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
          "name": "",
          "picture": null,
          "price": null,
          "product_key": "group:\ud83e\uddea",
          "product_type": "\u0441\u043e\u0444\u0442",
          "relevant": false,
          "score": 0.0,
          "score_components": {
            "availability": 0.0,
            "constraints": 0.0,
            "full_text": 0.0,
            "identity": 0.0,
            "intent": 0.0,
            "known_price": 0.0
          },
          "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
          "selected_sku": "sku:2:\ud83e\uddeae\u0301",
          "sources": [],
          "url": "https://example.invalid/2?x=1&y=%22",
          "variants": [
            {
              "available": false,
              "currency": "RUR",
              "description": "",
              "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
              "oldprice": null,
              "params": [],
              "picture": null,
              "price": null,
              "raw_fields": {
                "audit": [
                  "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                  {
                    "empty": "",
                    "null": null
                  }
                ]
              },
              "sku": "sku:2:\ud83e\uddeae\u0301",
              "url": "https://example.invalid/2?x=1&y=%22",
              "vendor_code": null
            }
          ],
          "vendor": ""
        }
      ],
      "understanding": {
        "constraints": {},
        "entities": [
          {
            "kind": "product",
            "matched": "synthetic h2 script alert script x n lt b gt",
            "mechanism": "exact",
            "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
            "product_key": "group:\u00e9"
          }
        ],
        "intent": "product",
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "normalized": "synthetic h2 script alert script x n lt b gt",
        "sources": []
      }
    },
    "http_status": 200,
    "session": {
      "created_at": "2026-11-26T22:54:50.080781+00:00",
      "observation_scope": "\u0421\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435 \u043d\u0430 \u0437\u0430\u043a\u0440\u0435\u043f\u043b\u0451\u043d\u043d\u044b\u0445 \u0432\u0445\u043e\u0434\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445. \u042d\u0442\u043e \u043d\u0435 \u0442\u0435\u043a\u0443\u0449\u0435\u0435 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430. \u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u043b\u0438\u0447\u0438\u0435 \u043c\u043e\u0433\u043b\u0438 \u0438\u0437\u043c\u0435\u043d\u0438\u0442\u044c\u0441\u044f. \u0420\u0430\u0437\u043c\u0435\u0440 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430 \u0443\u043a\u0430\u0437\u0430\u043d \u043d\u0438\u0436\u0435; \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433 \u043d\u0435 \u043f\u043e\u0434\u0440\u0430\u0437\u0443\u043c\u0435\u0432\u0430\u0435\u0442\u0441\u044f. \u00ab\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435\u00bb \u2014 \u0440\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u0432\u044b\u0434\u0430\u0447\u0430, \u0430 \u043d\u0435 \u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0430\u0436\u0438.",
      "queries": [
        {
          "query": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
          "response": {
            "query": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
            "recommendations": [],
            "relevant_count": 1,
            "results": [
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u0442\u043e\u0447\u043d\u043e\u043c\u0443 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044e \u00absynthetic h2 script alert script x n lt b gt\u00bb.",
                "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                "picture": null,
                "price": null,
                "product_key": "group:\u00e9",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": true,
                "score": 100000.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0,
                  "full_text": 0.0,
                  "identity": 100000.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u0422\u043e\u0447\u043d\u043e\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435",
                "selected_sku": "sku:0:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/0?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:0:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/0?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                "picture": null,
                "price": null,
                "product_key": "group:e\u0301",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:1:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/1?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:1:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/1?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:left\u202eright\u202c",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:3:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/3?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:3:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/3?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              },
              {
                "badges": [],
                "category_ids": [],
                "constraint_status": {},
                "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
                "name": "",
                "picture": null,
                "price": null,
                "product_key": "group:\ud83e\uddea",
                "product_type": "\u0441\u043e\u0444\u0442",
                "relevant": false,
                "score": 0.0,
                "score_components": {
                  "availability": 0.0,
                  "constraints": 0.0,
                  "full_text": 0.0,
                  "identity": 0.0,
                  "intent": 0.0,
                  "known_price": 0.0
                },
                "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
                "selected_sku": "sku:2:\ud83e\uddeae\u0301",
                "sources": [],
                "url": "https://example.invalid/2?x=1&y=%22",
                "variants": [
                  {
                    "available": false,
                    "currency": "RUR",
                    "description": "",
                    "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                    "oldprice": null,
                    "params": [],
                    "picture": null,
                    "price": null,
                    "raw_fields": {
                      "audit": [
                        "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                        {
                          "empty": "",
                          "null": null
                        }
                      ]
                    },
                    "sku": "sku:2:\ud83e\uddeae\u0301",
                    "url": "https://example.invalid/2?x=1&y=%22",
                    "vendor_code": null
                  }
                ],
                "vendor": ""
              }
            ],
            "understanding": {
              "constraints": {},
              "entities": [
                {
                  "kind": "product",
                  "matched": "synthetic h2 script alert script x n lt b gt",
                  "mechanism": "exact",
                  "name": "SYNTHETIC \ud83e\uddea </h2><script>alert(\"&\")</script> {\"x\":\"\\n\"} &lt;b&gt;",
                  "product_key": "group:\u00e9"
                }
              ],
              "intent": "product",
              "mechanisms": [
                "normalization",
                "exact"
              ],
              "normalized": "synthetic h2 script alert script x n lt b gt",
              "sources": []
            }
          }
        }
      ],
      "schema_version": 1,
      "source": {
        "build_metadata": {},
        "catalog_dates": [],
        "catalog_hash_format": "UTF-8 sorted-key JSON array of supplied Product.to_dict()",
        "catalog_sha256": "9911386a160eb007dbbe3245129869636b5c8d9d24a1a180a8addb8cd455e01c",
        "file_sha256": {},
        "index_dir": null,
        "population": {
          "products": 4,
          "variants": 4
        }
      }
    }
  }
}
```
