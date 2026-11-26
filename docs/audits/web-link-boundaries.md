# Literal rendering and catalogue URI audit — 2026-11-26

No new actionable defect was found in the tested static UI. Chromium
148.0.7778.96 rejected all 16 disallowed/empty URI controls across product,
image and evidence boundaries. Nested badge conditions stayed literal. HTTPS
product and evidence links opened at their exact intended destinations with
`window.opener === null`. Product files are unchanged.

This is explicitly **SYNTHETIC** transport evidence using the checkout's actual
`web/index.html`, `web/app.js` and `web/style.css`. It does not establish catalogue
quality, source verification, live API integration or full SPEC AC-11 acceptance.
One result and one recommendation isolate each boundary; they do not exercise
the separate four-product requirement. No external network transport is used.

## Reproduce

The owned [test/replay](../../tests/test_web_link_boundaries.py) runs in two modes:

```sh
uv run --offline --no-sync pytest tests/test_web_link_boundaries.py -q
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright uv run --offline --no-project --python 3.13 --with playwright==1.60.0 python tests/test_web_link_boundaries.py --browser
bash scripts/check.sh
```

The isolated uv Python 3.13 / Playwright 1.60.0 environment and matching Chromium
were already cached. No dependency, manifest, lockfile or shared-file edit is
required. Browser execution on this macOS runner needed sandbox escalation:
the initial launch failed at Mach-port registration before opening a page; its
outer server context still closed. The successful replay exited 0 and printed
per-case observations, HTTP requests, intercepted destinations, asset hashes,
empty page-error/dialog lists and both cleanup flags.

The initial harness assertion compared raw nested text against escaped JSON;
it was corrected to compare the decoded nested structure. A variant assertion
was also corrected to allow the documented UI behavior of falling back to a
safe product picture when the variant picture is empty. Neither was a product
defect. Every suggestion check waits for its own exact response and visible
popup, rather than counting retained hidden option nodes.

Audited after merging `origin/main` at
`25f82a58e4a4e2ce1c49f1ee745b1d3c9493e2a0`; merge commit
`487dde1f700a327e6d9c6653c96a6c21b2bba160`. Asset SHA-256:

| Asset | SHA-256 |
| --- | --- |
| index.html | `3819943ced99be45ef92876909bb6ea9cb1f2892eea5db9bfa9ec95bffec8253` |
| app.js | `0a0b20711e8f6cacd43d0b8fec02c1f91a9fc616c3d7ebee7ae5259123097726` |
| style.css | `1e5cf7bcba6e28ed82b7030580f2dacc1045a7428d959395857d91cc0e1e7436` |

## Literal content, distinct from URI handling

The literal marker is exactly the Python string
`'SYNTHETIC Ω <audit-probe data-x="\'"> & </audit-probe> \u2028 конец'`.
It appears in names, explanations, recommendation caveats, badge labels,
evidence date/verifier strings, understanding fields and selected variant
parameter name/value/unit. Product `description` also carries this marker in
the response, but the current card does not display descriptions; no claim of
displayed-description coverage is made. F7 does not require a description field.

The newly targeted nested evidence object is:

```python
{'nested': ['</p><img src=x onerror="window.auditExecuted.push(\'nested\')">',
            {'text': LITERAL}]}
```

It is supplied as `badges[0].conditions` on both result and recommendation.
The result badge paragraph equals the full compact JSON representation; it
creates no image or event handler. Result heading `textContent` exactly equals
the marker, including U+2028. Product names, reasons and variant parameters
retain the literal text. No `audit-probe`, injected script, iframe or image
with an `onerror` attribute appears in the inspected DOM. The script sentinel
`window.auditExecuted` remains `[]` throughout; no dialog or page error occurs.

Earlier [accessibility audit](ui-accessibility.md),
[native keyboard audit](native-keyboard.md),
[ordering audit](web-response-ordering.md), and `tests/test_web_ui.py` were read.
Those already cover basic inert HTML and plain javascript/data URLs. This audit
adds scheme parser obfuscation, nested conditions and variant revalidation;
it does not report the already fixed T-1057 keyboard/error/label findings again.

## URI response/event sequence and outcomes

For each key below, start from the previous case's site-mode suggestions (the
first case starts from a fresh page). Fill the key; switch to smart mode if
needed, otherwise press Enter. The harness returns `/search?q=KEY&mode=smart`
HTTP 200 JSON from `payload('/search', KEY)`. The candidate URI occupies the
result and recommendation `url`, `picture`, top-level `source`, badge `source`,
understanding `sources[0].source`, and baseline `source`.

After checking the smart DOM, check the site radio. The harness returns
`/search?q=KEY&mode=site` HTTP 200, baseline status `available` and one unmapped
site observation carrying the same URI as its URL/source. Finally fill the
same key and await that exact `/suggest?q=KEY` HTTP 200 response and a visible
popup. Its three groups contain literal query/category/product names; the
product suggestion carries the candidate as `url` and `picture`. Suggestion
URLs are not rendered as anchors by the current UI.

`JS` below abbreviates the exact suffix `window.auditExecuted.push('uri')`.
Escapes describe actual JSON-decoded control characters, not literal backslashes.

| KEY | Candidate URI | Observed outcome |
| --- | --- | --- |
| javascript | `javascript:JS` | Rejected |
| mixed-case | `JaVaScRiPt:JS` | Rejected |
| leading-controls | space + U+0001 + TAB + `javascript:JS` | Rejected |
| embedded-tab | `java\tscript:JS` | Rejected |
| embedded-newline | `java\nscript:JS` | Rejected |
| embedded-cr | `java\rscript:JS` | Rejected |
| data-html | `data:text/html,<script>window.auditExecuted.push("uri")</script>` | Rejected |
| data-svg | `data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" onload="window.auditExecuted.push('uri')"/>` | Rejected |
| vbscript | `vbscript:msgbox(1)` | Rejected |
| file | `file:///synthetic-catalog.html` | Rejected |
| blob | `blob:https://example.invalid/synthetic` | Rejected |
| protocol-relative | `//example.invalid/synthetic` | Rejected |
| relative | `/synthetic-catalog` | Rejected |
| encoded-colon | `javascript%3AJS` | Rejected |
| html-entity | `javascript&#58;JS` | Rejected |
| empty | empty string | No URL |

For **every row**, smart results/recommendations, understanding and status have
zero anchors; result/recommendation images are absent. Nonempty invalid sources
remain text. Product link slot reads `Ссылка на товар недоступна`; image slot
uses `Нет фото`. Site observation/status have zero anchors and the observation
heading remains literal. Its name is not turned into a catalogue identity.
The visible suggestion popup has three options, zero anchors and zero images.
The main page URL stays at the loopback root; no candidate triggers navigation,
network dispatch or script execution. No unsafe link exists to activate.

### Variant changes and usable HTTPS controls

Submit `variants` in smart mode. The primary card initially selects SKU
`synthetic:safe`, with product URL
`https://store.softline.invalid/synthetic/-42/?q=%22%3C%26&edition=5.0#sku`
and picture `https://images.example.invalid/synthetic.svg`. Its parameters are
literal. Call Playwright `select_option` for indices 1–16, in the table order;
this tests actual native-select change handling, not physical keyboard use.
Every outgoing product anchor disappears. For the first 15 variants no image
is created; the empty-picture variant uses the safe product image. Select 0
again: exact HTTPS anchor and image return; image `naturalWidth > 0`.

Submit `https`. Click the result `.product-link a`, then the nested badge
`.evidence a`, closing each popup after inspection. Both anchors have
`target="_blank"` and `rel="noopener noreferrer"`. Exact popup URLs are:

- `https://store.softline.invalid/synthetic/-42/?q=%22%3C%26&edition=5.0#sku`
- `https://vendor.example.invalid/matrix?q=%3C%26#edition`

Both show title `SYNTHETIC intercepted destination` and have a null opener.
Encoded punctuation, query parameters and fragments survive. The main page
remains on the loopback root. These `.invalid` hosts are deliberate synthetic
stand-ins, not real Softline/vendor destinations or verified source records.

## Isolation, cleanup and validation

The temporary `ThreadingHTTPServer` binds only `127.0.0.1` on port 0 and reads
actual static asset bytes. A browser-context route covers every page/popup;
only that origin reaches HTTP transport. All other requests are fulfilled
locally for the three explicit HTTPS controls or aborted. Service workers are
blocked. No remote page or image is fetched. The final browser assertion also
checks that every intercepted outside request belongs to those HTTPS controls.

Browser close runs in `finally`; the enclosing server context always calls
shutdown, socket close and thread join. Successful replay additionally confirms
`browser.is_connected()` is false and a fresh socket cannot connect to the old
port. Pytest separately induces a harness exception and checks that the port
is closed. The initial failed browser launch and intermediate failed assertions
also traversed server cleanup. No persistent server was started.

The two default pytest tests verify exact synthetic response delivery, unchanged
asset bytes and cleanup. They do not pretend to run browser assertions without
Playwright: the explicit `--browser` command is the A1 behavioral evidence.
No new defect requires a lead decision or product-file fix. The static harness
does not replace the live demo integration checks owned by other tasks.

Final post-merge browser replay completed before **2026-11-26 13:41:24 UTC**,
exit 0, with the asset hashes above, zero page errors/dialogs and
`browser_closed: true`, `server_closed: true`. After the merge,
`bash scripts/check.sh` passed: ruff clean and **905 pytest tests passed in
36.66 seconds**, including both new harness tests. The complete owned diff was
read against the contract; no wiring change was required.
