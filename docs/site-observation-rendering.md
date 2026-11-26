# Saved site observations

Site mode renders each API result through `siteObservation`, regardless of its
catalogue mapping. The result list is an ordered array of observations, not a set
of product families. Every occurrence is retained, including exact identical
name/URL rows. This matches the JSON manual-import and HTTP replay contracts,
which preserve the input array. The visible observation count is the number of
rendered occurrences. A single site section preserves response order even if
rows carry different section labels.

Each card uses only its observed name and HTTP(S) link. Text is assigned with
`textContent`; unsafe links have an unavailable label. Price, quote status, SKU,
photo and availability are explicitly described as absent from the snapshot.
Mapping a row to a catalogue family supplies none of these fields. The status
line retains the actual cached search source and capture timestamp. Unavailable
or denied caches remain unavailable; observed-empty caches show zero observations.
Smart results retain family deduplication and the existing selected-variant UI.
No API, cache schema, acquisition, evaluation or source data changes are made.

`tests/test_web_site_observations.py` creates temporary integrity-valid **synthetic**
manual-import caches and checks the actual API. Its `--browser` entry serves the
actual API and web assets over a temporary loopback HTTP bridge, then closes both
Chromium and the server. It checks interleaved mapped/unmapped/same-family rows,
distinct URLs and names, identical occurrences, hostile literal markup, rejected
unsafe cache URLs, denied/missing/empty caches, source/date, count and absent
purchase claims. Additional explicitly malformed response controls exercise the
browser URL guard and interleaved section labels. Mode switching checks all 803
native Astra option labels, selected SKU prices/links/terms and reversed completion
of actual search responses with abort deliberately ignored.

These controls contribute **zero genuine website observations**, do not establish
website quality or coverage, and do not satisfy T-1036. The source-cache bytes are
compared before and after each test session. Playwright/Chromium are external audit
tools; no runtime or locked dependency is added.

Run the API regression with:

```sh
uv run --offline --no-sync pytest tests/test_web_site_observations.py -q
```

With Playwright and Chromium available, run the one-shot visible regression with:

```sh
uv run --offline --no-sync python tests/test_web_site_observations.py --browser
```

The existing `test_web_variant_option_labels.py --browser` covers native keyboard
type-ahead and stale selection replies. `test_web_ime_composition.py --browser`
covers synthetic composition event orders and keyboard handling, without claiming
physical IME validation. The complete project check remains `bash scripts/check.sh`.
