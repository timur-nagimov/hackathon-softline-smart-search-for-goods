# Duplicate catalogue JSON members: bounded synthetic audit

Audited revision: `ab5141a` on runner R1002, hostname
`10.211.59.139-vpn.dhcp.yndx.net`, 2026-11-27. This audit uses eleven tiny,
explicitly synthetic JSON files. No source feed, evaluation query, label, full
catalogue, dependency or production module was changed. The `.invalid` URLs are
data only; no network requests are made.

**Confirmed defect:** contradictory duplicate members inside one catalogue object
are silently discarded by `load_products`. Its returned models and the resulting
public HTTP responses are identical to a unique-member input containing only the
last value. `inspect_product` rejects those same files. The reader used by actual
search therefore has a weaker evidence boundary than the inspection tool.

## Contract and strict oracle

SPEC F1 requires real SKU, availability and URL data in the product document. F3
and AC-5 require the selected licence to satisfy source-backed constraints. The
shared architecture requires preservation of raw SKU names, URLs and versions,
real catalogue identity, and selected SKU evidence. AC-13 requires reproducible
source evidence. A decoder's ordinary last-member behavior is not evidence that
one of two conflicting declarations is true.

The input files contain literal duplicate member tokens; they are never rebuilt
from dictionaries before entering the application. `manifest.json` records their
repository paths, byte sizes, SHA-256 pins and the authored ordered source values.
The escaped-key case uses
literal `\u0073ku`, which denotes the same member name as `sku`.

Each conflict has the same final values as `inputs/unique.json`. The tests compare
complete model snapshots and complete HTTP responses against that control. They
accept explicit rejection or distinguishable retained evidence, without requiring
a particular decoder, metadata shape or diagnostic wording. They fail when the
contradiction has become completely indistinguishable from uncontradicted input.
Only the API's catalogue filename label is removed from that comparison; its
original value remains in `observations.json`. A filename alone does not preserve
the contradictory values or warn the consumer.

This is a necessary evidence-preservation check. If a future implementation
retains some evidence, additional review must check that it is sufficient and
actually gates the corresponding claim; arbitrary response differences do not
prove full suitability. No expectation is based on a replacement JSON parser.

## Field expectations and actual results

Every conflict below produces an exact search card (`relevant=true`, section
`Точное совпадение`), selected SKU `SYN-LAST`, and a successful exact SKU lookup.
The direct rank and suggest calls agree with their HTTP counterparts. All earlier
duplicate values disappear from the returned model snapshots.

| Case | Ordered raw declarations | Why the field matters | Actual outcome |
| --- | --- | --- | --- |
| `sku` | `SYN-FIRST`, `SYN-LAST` | Exact identity and lookup must refer to an unambiguous real variant. | Last SKU lookup is 200; earlier SKU is 404; no conflict evidence. |
| `escaped_sku` | `sku: SYN-FIRST`, `\u0073ku: SYN-LAST` | Escaping the same decoded key cannot establish a second reliable identity. | Same model and API response as clean input. |
| `name` | `Synthetic Nimbus 4.0`, `Synthetic Nimbus 5.0` | Raw SKU name carries the only version evidence in this input. | Query `Synthetic Nimbus 5.0` receives `version: match` in both rank and explicit selection. |
| `vendor_code` | `ARTICLE-FIRST`, `ARTICLE-LAST` | The article is retained offer identity; a last article cannot silently stand for both source declarations. | Only `ARTICLE-LAST` remains in the returned variant; exact card has no qualification. No competitor claim is asserted here. |
| `available` | `false`, `true` | F3 uses selected SKU stock as a commercial signal; aggregate product stock cannot resolve this variant's contradiction. | Variant is `available=true`; availability score is +2 with no conflict evidence. |
| `url` | `https://example.invalid/nimbus/first`, `https://example.invalid/nimbus/last?x=1&x=2#sku` | Card and suggestion links must retain real selected-offer evidence; no authority selects between the two links. | Only the final URL is shown, including its original query and fragment. |
| `product_key` | `group:synthetic-original`, `group:synthetic-nimbus` | Product identity controls deduplication, exact entity match and lookup. | Only the final family key remains; it is certified as the exact family. |

The variant name is deliberately the only version-bearing field. This avoids
confusing this audit with disagreement between independent name/parameter fields.
There is only one product and one variant per file. No repeated-row lookup,
cross-variant grouping, XML stock decoding or monetary-token precision issue is
being tested. Price 123 is an ordinary exactly representable positive number.

## Neutral controls and scope of rejection

| Input | Loader and API | Inspector | Expectation |
| --- | --- | --- | --- |
| `unique` | Accepted; exact card and version match. | Accepted; complete model matches loader. | Unique-member input must remain usable. |
| `same_values` | Accepted; model and HTTP output identical to `unique`. | Rejects duplicate `sku`. | Equal values introduce no source contradiction. A future strict reader may explicitly reject duplicate syntax; tests allow that policy. |
| `metadata_unique` | Accepted; nested arbitrary strings, arrays, objects and null are preserved. | Accepted. | Names such as `sku`, `available`, `name`, `url` inside opaque annotations do not impose model-field types or semantics. |
| `metadata_duplicate` | Accepted; nested annotation label keeps final prose. | Rejects duplicate `label`. | Opaque annotation prose does not certify SKU suitability. This documents the current difference; the audit does not demand semantic conflict handling for arbitrary text metadata. |

The inspector's all-depth duplicate rejection is documented, not reported as an
additional defect. This audit does not require blanket rejection of arbitrary
text metadata. Unique nested metadata is an acceptance control against imposing
model-field validation solely because an annotation reuses a familiar field name.

## Reproduction and retained evidence

From the repository root, using existing installed dependencies:

```sh
uv run --offline --no-sync python tests/test_json_duplicate_source_members.py --record docs/qa/json_duplicate_source_members/observations.json
uv run --offline --no-sync pytest -q tests/test_json_duplicate_source_members.py --tb=short
uv run --offline --no-sync ruff check tests/test_json_duplicate_source_members.py
```

The recorder invokes actual `load_products`, `inspect_product`, `search`, `suggest`
and a TestClient application loading each raw file independently. It retains full
model, rank, suggestion, search, selection, missing earlier-SKU and inspection
outcomes. Tests also exercise `python -m search.inspect_product` with a conflicting
stock file and confirm that a pre-existing output remains intact. Every audited
file's bytes remain unchanged after all read-only entry points.

Focused result at `ab5141a`: **14 failed, 12 passed** in 1.08 seconds. The seven
loader and seven API safety regressions fail strictly; the seven inspection
rejections, four control checks and CLI preservation check pass. Ruff passes.
The upstream Starlette/httpx deprecation warning does not affect these outcomes.
After adding an explicit check against each input pin, the final focused run
again returned **14 failed, 12 passed** in 1.12 seconds; its output is retained
in `focused-check.txt`.

Lead notified with the concrete public reproduction in agflow message #4134.
The lead assigned production repair to T-1406, after T-1366's monetary decoder
and T-1405's pure duplicate hook. T-1400 now formally depends on T-1406 (#4135/4136).
No regression was skipped, xfailed or weakened.
R1002 canonical check/publication admission was explicitly unavailable (#4121);
no full suite, full-feed check or publication has been run. A passing canonical
check cannot be claimed while the strict regressions reproduce this defect.

Remaining work: repair the loader boundary under separate ownership, review its
field and metadata policy, then obtain actual-runner admission for the required
canonical `bash scripts/check.sh` and publication. The audit itself has no shared
wiring change.
