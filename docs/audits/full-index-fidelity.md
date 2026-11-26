# Full-feed indexed variant fidelity

T-1120 independently compared the genuine organizer XML directly with the saved
`products.json` population. All **136,040 distinct SKUs in 12,538 products** matched;
there were **zero missing, extra, duplicate or misgrouped SKUs and zero field
discrepancies** under the projection described below. This is full-population
SPEC F1/AC-13 evidence. Synthetic controls establish auditor sensitivity separately.

## Provenance and durable ownership

The source is the official [SPEC Google Drive download](https://drive.usercontent.google.com/download?id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t),
catalog date `2026-11-25 14:12`. Acquisition provenance supplied by lead A-1064 in
agflow message **#1576** on 2026-11-26: original download through T-1013, independently
verified and copy-owned through T-1009 to the lead. The index was produced by
T-1075's public `uv run --offline --no-sync python -m search.build data/feed.xml`,
at build revision `61da1002c346d89bddc5c61598832aeb27ff365a`; the recorded build
observation is dated `2026-11-26T13:24:48.532997+00:00` in
[the earlier build evidence](../qa/2026-11-26-1318/full-build-observations.json).

The lead separately supplied both expected hashes before copying. Consumer A-1129
copied actual ordinary files with `shutil.copyfile(..., follow_symlinks=True)` from
`lead-e2-a1006/.review/full-data` into its own `data/full-fidelity-t1120/`, verified
their SHA-256 values independently, and acknowledged the successful durable copy
in message #1586. `received-manifest.json` beside the ignored copies records the
received expectations and provenance. Measurements use these consumer-owned files,
without depending on another worker's workspace or a moving generation symlink.

| Canonical file | Bytes | Independently supplied expected SHA-256; also observed before and after audit |
| --- | ---: | --- |
| `feed.xml` | 291988701 | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| `products.json` | 417135612 | `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab` |

This task's handoff contains exactly these two files. The lead held no SQLite or
metadata backup; no four-file manifest or SQLite integrity claim is implied.
`git check-ignore` confirmed the feed, JSON and generated audit report stay ignored.
No frozen queries, splits, labels, production feed/build/models, knowledge, or
source data were changed, and this audit makes no network requests.

## Independent comparison and intentional projection

[`scripts/audit_full_index_fidelity.py`](../../scripts/audit_full_index_fidelity.py)
uses `lxml.etree.iterparse` directly and ordinary `json.load`; it imports no `search`
module, feed helper, model converter or builder. It retains categories and releases
completed XML subtrees; the persisted JSON is loaded in memory. Independently
derived expectations follow [the shared contracts](../architecture.md).

- Every source and indexed SKU has a separately counted multiplicity. Product keys
  must be exactly `group:<group_id>` for software and `url:<full-original-url>` for
  hardware, including URL encoding and query strings. Product multiplicities and
  the complete ordered SKU list within each group are checked independently.
- Ordered parameter lists are compared as complete JSON structures. Every
  parameter's name, value and nullable unit is also counted separately. Repeated
  names remain distinct entries; neither values nor units are normalized.
- Every offer attribute and every non-parameter child tag is captured without an
  allowlist and compared with `variant.raw_fields`. Repeated child values keep
  their order within each tag. This includes raw vendor, name, URL, price,
  oldprice, currency, availability and fields lacking a typed variant property,
  such as `group_id`, delivery, pickup and sales notes. Missing fields differ from
  present empty strings. Extra indexed fields also cause a mismatch.
- Positive numeric prices use the documented float projection and numeric
  int/float equivalence, with no tolerance for price changes. Original price
  strings are compared separately and exactly. Feed zero and missing/blank prices
  map to JSON null, never zero or a fabricated price. Raw zero, blank and missing
  remain distinguishable in `raw_fields`.
- Availability is the case-insensitive `true` attribute test; a missing attribute
  defaults to false. Missing/empty currency defaults to `RUR`. Empty picture and
  vendor code project to null, and absent description to the empty string. Typed
  scalar properties use the first corresponding XML child; raw fields keep all
  occurrences. JSON boolean values cannot silently equal numeric zero/one.
- A software product name is its full group category name. Hardware uses the first
  offer name. Product vendor cleanup collapses whitespace, strips outer
  `«»" ` characters, then removes the case-insensitive leading phrase
  `Программы и лицензии `. Raw vendor strings remain exact on every variant and
  on the first offer's product evidence. Vendor URL, picture and description are
  first-offer projections. Product category IDs are ordered unique functional
  categories; a software group category projects to its parent if necessary.
  Raw category ancestry is compared without semantic reclassification.
- Product minimum price is the minimum known positive SKU price, or null; product
  availability is the OR of its SKUs. Product raw group/date/vendor and the current
  `complete_server` classification (electronics category 86563 or 87268) are also
  compared. This checks the recorded classification rule, not the semantic
  adequacy of that rule for future catalogs.

The representation preserves XML text content rather than XML bytes: entity
escaping/CDATA boundaries, XML attribute order and whitespace between child tags
are not product evidence. Relative order between different non-parameter tag
names is not represented; per-tag repeated values and the entire parameter order
are preserved. Additional child attributes, nested child elements, extra parameter
attributes, or significant child-tail text would fail the
`xml.unrepresented_structure` check rather than silently disappearing; none were
present in this full source. External entities and nonstandard DTDs are refused.

## Reproduce

After obtaining durable copies and independently supplied expected hashes as above,
run from the checkout root:

```bash
uv run --offline --no-sync python scripts/audit_full_index_fidelity.py \
  data/full-fidelity-t1120/feed.xml data/full-fidelity-t1120/products.json \
  --expected-feed-sha256 27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148 \
  --expected-products-sha256 f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab \
  --expected-offers 136040 --expected-products 12538 \
  --index-build-revision 61da1002c346d89bddc5c61598832aeb27ff365a \
  --source-url 'https://drive.usercontent.google.com/download?id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t' \
  --output data/full-fidelity-t1120/audit.json
uv run --offline --no-sync pytest -q tests/test_full_index_fidelity_audit.py
bash scripts/check.sh
```

The one-shot auditor prints JSON and optionally saves the same JSON. Exit 0 means
all comparisons passed; exit 1 means discrepancies were counted with diagnostics;
exit 2 refuses invalid/unverified input or an output path that overwrites an input.
Expected hashes are mandatory and are checked before any measurements. Both files
are hashed again afterwards. The 136,040/12,538 count guards prevent a small sample
from accidentally serving as production evidence. `--source-url` records supplied
provenance without fetching it; synthetic controls omit it.

`field_counts` reports matching, mismatching and total compared counts per check.
The complete raw mapping check also detects field omissions on records where the
field is absent; individual raw-tag rows count the union of source/index presence.
The aggregate checks overlap, so their sum is a count of comparisons rather than
distinct independent facts. Diagnostics show the exact SKU, expected product key,
first differing nested field and both values. The default diagnostic limit is 100;
all discrepancy counts remain complete even if examples are capped.

## Synthetic sensitivity controls (A2)

The 18 tests in
[`tests/test_full_index_fidelity_audit.py`](../../tests/test_full_index_fidelity_audit.py)
exercise the auditor through subprocesses. A tiny explicitly synthetic catalog
with `example.test` URLs is built using the real public `python -m search.build`
entry point. It is not substituted for genuine full-feed evidence and does not
extend or rewrite the earlier fixture-projection oracle.

The unchanged control passes with zero/missing prices mapped to null, a positive
`17.250` numeric price, repeated parameter names and units, raw unknown fields and
attributes, vendor normalization, missing availability/currency and group-to-parent
category projection. Eleven separately altered copies remain loadable through
`search.build.load_products`; each is rejected with SKU **`control-zero`** and an
exact diagnostic, including `variant.params[2].unit`,
`variant.raw.fields.future_field[1]`, `variant.raw.fields.price[0]`, name, URL,
availability, currency and typed price/oldprice. Changing only the raw zero-price
text fails even when the typed price correctly remains null. Each test checks
unchanged source/original-index hashes and the altered input's unchanged hash.

Four additional controls remove a SKU, insert an extra SKU, duplicate a SKU, and
move a product to a contradictory group; multiplicity or identity checks fail
with the affected identity. Other controls refuse an incorrect independent hash,
prevent an output from overwriting the audited input, and reject a three-SKU
sample presented with the full-population count guards.

## Findings and scope

No new production data-loss defect was observed in the compared fields. No
production fixes or shared wiring changes were needed. This certifies fidelity of
the identified saved JSON generation to the identified XML under the documented
projection, including source fields with no typed property. It does not measure
search quality, latency, live price freshness, website baseline quality, SQLite
contents, or fidelity of a later rebuilt generation. No frozen held-out queries or
labels were used by the auditor or to tune these changes.

## Recorded full-population result (A1)

Observed at `2026-11-26T14:00:17.517526+00:00` with auditor revision
`0fd0dcd3f5b02d49317a31c3b98c138c1ee1fa17`. The auditor exited **0** with
`status=pass`, `mismatching_checks=0`, and no diagnostics.
The complete local JSON is `data/full-fidelity-t1120/audit.json`; its SHA-256 is
`ac359cf4dff129cc845bdf663c4dd548d32121c80a92f0ed433561b2a430d7a3`. All input hashes before and after
the run equal the independently supplied expectations in the provenance table.

### Population

| Counter | Observed |
| --- | ---: |
| `extra_sku_occurrences` | 0 |
| `index_products` | 12538 |
| `index_unique_skus` | 136040 |
| `index_variants` | 136040 |
| `missing_sku_occurrences` | 0 |
| `offers_with_repeated_parameter_names` | 18586 |
| `source_available_offers` | 44601 |
| `source_categories` | 9311 |
| `source_offers` | 136040 |
| `source_offers_type:софт` | 127915 |
| `source_offers_type:электроника` | 8125 |
| `source_parameters` | 1903038 |
| `source_parameters_with_unit` | 7648 |
| `source_products` | 12538 |
| `source_products_type:софт` | 4413 |
| `source_products_type:электроника` | 8125 |
| `source_unique_skus` | 136040 |

### Normalization counts

These are intentional projections, counted separately from discrepancies. Counters
with no events are omitted by the JSON reporter: notably this full feed had no
missing/blank price, currency-default, missing-availability, or group-to-parent events.

| Projection | Offers or products |
| --- | ---: |
| `oldprice.missing_or_blank` | 55739 |
| `oldprice.positive` | 32 |
| `oldprice.zero_to_null` | 80269 |
| `price.positive` | 55771 |
| `price.zero_to_null` | 80269 |
| `product.vendor_cleaned` | 598 |

The 80,269 raw zero prices become null while 55,771 positive prices remain known.
Oldprice has 80,269 zeros, 55,739 absent values and only 32 positive values.
Exactly 598 product vendor strings change under the documented cleanup.

### Complete field counts

Each row is an actual counter from the one-shot JSON report. No mismatching row
was dropped. Raw-tag rows count offers containing that tag, rather than parameter
or text occurrences; the parameter rows count every ordered parameter entry.

| Check | Compared | Matching | Mismatching |
| --- | ---: | ---: | ---: |
| `coverage.index_sku_unique` | 136040 | 136040 | 0 |
| `coverage.product_multiplicity` | 12538 | 12538 | 0 |
| `coverage.sku_multiplicity` | 136040 | 136040 | 0 |
| `coverage.source_sku_unique` | 136040 | 136040 | 0 |
| `immutability.feed.xml` | 1 | 1 | 0 |
| `immutability.products.json` | 1 | 1 | 0 |
| `parameter.name` | 1903038 | 1903038 | 0 |
| `parameter.unit` | 1903038 | 1903038 | 0 |
| `parameter.value` | 1903038 | 1903038 | 0 |
| `population.expected_offers` | 1 | 1 | 0 |
| `population.expected_products` | 1 | 1 | 0 |
| `product.available` | 12538 | 12538 | 0 |
| `product.category_ids` | 12538 | 12538 | 0 |
| `product.category_path` | 12538 | 12538 | 0 |
| `product.description` | 12538 | 12538 | 0 |
| `product.min_price` | 12538 | 12538 | 0 |
| `product.name` | 12538 | 12538 | 0 |
| `product.picture` | 12538 | 12538 | 0 |
| `product.product_key` | 12538 | 12538 | 0 |
| `product.product_type` | 12538 | 12538 | 0 |
| `product.raw_fields` | 12538 | 12538 | 0 |
| `product.variant_skus` | 12538 | 12538 | 0 |
| `product.vendor` | 12538 | 12538 | 0 |
| `product.vendor_url` | 12538 | 12538 | 0 |
| `variant.available` | 136040 | 136040 | 0 |
| `variant.currency` | 136040 | 136040 | 0 |
| `variant.description` | 136040 | 136040 | 0 |
| `variant.name` | 136040 | 136040 | 0 |
| `variant.oldprice` | 136040 | 136040 | 0 |
| `variant.params` | 136040 | 136040 | 0 |
| `variant.picture` | 136040 | 136040 | 0 |
| `variant.price` | 136040 | 136040 | 0 |
| `variant.product_key` | 136040 | 136040 | 0 |
| `variant.raw.attributes.available` | 136040 | 136040 | 0 |
| `variant.raw.attributes.group_id` | 127915 | 127915 | 0 |
| `variant.raw.attributes.id` | 136040 | 136040 | 0 |
| `variant.raw.fields.categoryId` | 136040 | 136040 | 0 |
| `variant.raw.fields.currencyId` | 136040 | 136040 | 0 |
| `variant.raw.fields.delivery` | 136040 | 136040 | 0 |
| `variant.raw.fields.description` | 136040 | 136040 | 0 |
| `variant.raw.fields.group_id` | 127915 | 127915 | 0 |
| `variant.raw.fields.name` | 136040 | 136040 | 0 |
| `variant.raw.fields.oldprice` | 80301 | 80301 | 0 |
| `variant.raw.fields.pickup` | 136040 | 136040 | 0 |
| `variant.raw.fields.picture` | 136040 | 136040 | 0 |
| `variant.raw.fields.price` | 136040 | 136040 | 0 |
| `variant.raw.fields.sales_notes` | 28096 | 28096 | 0 |
| `variant.raw.fields.url` | 136040 | 136040 | 0 |
| `variant.raw.fields.vendor` | 136040 | 136040 | 0 |
| `variant.raw.fields.vendorCode` | 136040 | 136040 | 0 |
| `variant.raw.fields.vendorUrl` | 136040 | 136040 | 0 |
| `variant.raw_fields` | 136040 | 136040 | 0 |
| `variant.sku` | 136040 | 136040 | 0 |
| `variant.url` | 136040 | 136040 | 0 |
| `variant.vendor_code` | 136040 | 136040 | 0 |
| `xml.unrepresented_structure` | 136040 | 136040 | 0 |

### Source non-parameter field occurrences

| XML child tag | Occurrences |
| --- | ---: |
| `categoryId` | 136040 |
| `currencyId` | 136040 |
| `delivery` | 136040 |
| `description` | 136040 |
| `group_id` | 127915 |
| `name` | 136040 |
| `oldprice` | 80301 |
| `pickup` | 136040 |
| `picture` | 136040 |
| `price` | 136040 |
| `sales_notes` | 28096 |
| `url` | 136040 |
| `vendor` | 136040 |
| `vendorCode` | 136040 |
| `vendorUrl` | 136040 |

### Code and knowledge hashes

These hashes describe the audit checkout; the saved index was built at the earlier
revision named in provenance, without being rebuilt or modified for this audit.

| Audit-checkout file | SHA-256 |
| --- | --- |
| `scripts/audit_full_index_fidelity.py` | `4ebacae789ecc5c2d5cd6fd533be0262fd46687b2284c8a3320484550288e707` |
| `src/search/feed.py` | `6034e18304f3235d949ca5c57e19ca2841c7fccfd48fcffcc827261ca3be64a0` |
| `src/search/build.py` | `d4f0c3b44f76dd7c6c7c3301b0c5dd624936a34e811cd71c584ccb9c8e08c771` |
| `src/search/models.py` | `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db` |
| `knowledge/aliases.yaml` | `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf` |
| `tests/test_full_index_fidelity_audit.py` | `4e887a631148b00ad6bd515dcc821a44c7377e7f225972b4b60213e5c85a6fe5` |

The original build's `src/search/build.py` SHA-256 is
`27725f98be8e52d33edd307d1e9c96bc9a19496d4be4c05b270ed3af208824a4`.
`feed.py`, `models.py` and `aliases.yaml` are unchanged between the recorded index
build revision and this audit checkout (verified with `git diff`). The intervening
main-branch builder change adds knowledge diagnostics; it was not used to
reinterpret the saved source/index evidence.

## Final validation

- Focused public-CLI sensitivity suite: **18 passed** after the final provenance
  refinement; every altered input remains separate from the original files.
- Merged `origin/main` at `c876a23` through merge commit `4d24ced` before final
  measurement and checks.
- Final `bash scripts/check.sh`: **ruff passed; 1,141 tests passed in 97.34 seconds**.
- Read the entire owned diff against the task contract. `git diff --check` passed;
  a separate one-shot verification matched all 56 documented field-counter rows,
  the complete JSON report hash and the historical builder hash to their artifacts.
- Only the three assigned audit/script/test paths changed relative to merged main.
  No shared wiring or production changes were needed.

## T-1147 CLI hardening observation — 2026-11-26

The T-1120 report above is archived evidence of the run at
`2026-11-26T14:00:17.517526+00:00`, using its recorded auditor revision, input
hashes, counters and JSON hash. Its text and recorded results are unchanged.
This followup does not rerun the full population or apply that historical pass
to new inputs. Every new run derives its status from its current observations.

The public flags remain unchanged. Output paths resolving to an input, including
through a symlinked parent, are refused; existing hardlinks to either input are
also refused with `Path.samefile()`. Checks run before measurement and again
before writing. Such refusals exit **2**, print an explicit diagnosis on stderr,
and publish no report. A separate report path can still be created or overwritten.

Four mandatory `population.nonempty_*` checks require positive source offer,
source product, indexed product and indexed variant counts. Empty populations
produce **status=fail**, exit **1**, and population diagnostics even when neither
optional population guard is supplied. The source offer counter explicitly
records zero. Valid nonempty synthetic catalogs remain usable without the
136,040/12,538 production guards; passing them does not establish full-feed
coverage. Field discrepancies and empty populations never inherit a prior pass.

The focused command below passed **31 tests** through the actual CLI, including
the original 18 sensitivity tests and 13 new controls. Eight new controls cover
direct paths, hardlinks, symlinks and symlinked parents for both audited inputs.
Four controls cover both populations empty, only the feed empty, only the index
empty, and nonempty product rows with no variants. The remaining control replaces
a separate report successfully for a nonempty synthetic catalog without population
guards. Every new control verifies byte-identical input SHA-256 values afterwards.
All alias experiments use disposable synthetic files; no genuine data was linked
or changed.

Final T-1147 validation after fetching and merging `origin/main` (already current):
`bash scripts/check.sh` passed ruff and **1,654 tests in 210.57 seconds**, with one
dependency deprecation warning. The complete diff contains only the three owned
audit paths, and `git diff --check` passed. No shared wiring was needed.

```bash
uv run --offline --no-sync pytest -q tests/test_full_index_fidelity_audit.py
```

### Resubmission validation — 2026-11-26

The first submission's runner check failed on an unrelated timestamp-sensitive
assertion in the suggestion audit tests (1,653 passed, one failed). The reviewed
T-1158 fix was merged from `origin/main` (`4182f89`) in merge `a77147e` before
this validation; no competing changes to that shared test were made here.

`bash scripts/check.sh` then passed ruff and **1,662 tests in 233.98 seconds**, with
one dependency deprecation warning. This includes all **31** fidelity auditor
CLI tests and **18** suggestion audit tests. The original report's **18,038-byte**
prefix was compared against `origin/main` and remains byte-identical. This is a
synthetic-control and project-check observation, not a new full-feed measurement.
