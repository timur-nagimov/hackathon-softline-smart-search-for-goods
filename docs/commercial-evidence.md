# Commercial evidence refresh

Reviewed 2026-11-26 by A-1028 for T-1029, SPEC F4/AC-7. Both published arrays
remain empty. This means **no verified external commercial badge evidence**.
Feed discounts (`oldprice > price > 0`) are independent. Runtime gating belongs
to T-1010 and must revalidate evidence at display time.

## Dated evidence gap

On 2026-11-26 the browser research tool returned an indexed copy of
[Softline specials](https://store.softline.ru/specials/), marked crawled last
month. The listing includes Astra Linux for smaller companies, but provides
neither a full year/timezone validity interval nor exact eligible catalog SKUs,
license quantities, taxes, delivery and combination conditions. It is not a
fresh capture and cannot establish a qualifying current promotion.
The research tool could not retrieve
[current robots](https://store.softline.ru/robots.txt); permission for a new
automated capture is therefore unverified. No direct page crawler was run.
The previously recorded 2026-11-26 policy denies `/search/`; do not automate it.

The earlier [Allsoft bundle](https://allsoft.ru/offers/vmeste-vygodno-kaspersky-microsoft/)
ended 2026-01-31 (see `docs/recommendation-evidence.md`). It is expired and is
not a Softline promotion. Existing competitor research in
`docs/spec/external-knowledge.md` lacks synchronized own/competitor captures,
normalized tax, availability and customer conditions. None is imported.
No competitor price observation was newly acquired or asserted current.

## One-shot import before the demo

Use `scripts/refresh_commercial_evidence.py`, a Python stdlib offline importer.
It makes **zero network requests**, including for robots; it has no queued
transport and cannot bypass a stop, captcha, 403 or 429. Acquisition is manual:

1. Check the current public robots policy and permission before saving source
   pages. Save the original robots text and public HTML with actual timestamps
   under ignored `data/baseline/commercial/`. Space requests at least two seconds
   apart (or the site's longer limit); stop acquisition on captcha, denial or
   rate limiting. Do not evade a challenge. If robots/permission is unknown or
   denied, leave that source out. The importer also rejects denied robots even
   for manually saved pages, a deliberately conservative policy.
2. Review exact article, edition/version, term, users/devices, license rights,
   OS, tax, stock, currency, delivery/region, customer, quantity, membership and
   combinability. Save both the selected Softline SKU and competitor page.
   Record the real capture operator, source URL and SHA-256 for each original.
   A hash proves byte integrity, not commercial truth: a reviewer must verify
   that all extracted values actually appear in the originals. Never fill
   unknown fields from assumptions. Do not substitute indexed snippets for
   fresh originals or represent synthetic test records as observations.
3. Create a JSON array manifest beside these originals following the schema
   below. An empty `[]` is the correct manifest if no candidate is complete.
   Use a fresh real `products.json` from the product's feed build. Run:

   ```sh
   uv run --offline --no-sync python scripts/refresh_commercial_evidence.py data/baseline/commercial/manifest.json --catalog data/index/products.json
   bash scripts/check.sh
   bash scripts/demo.sh --smoke
   ```

The command replaces `knowledge/prices.json` and `knowledge/promos.json` with
accepted rows only, at most six across both files, and prints/writes a dated
`data/baseline/commercial-report.json` with per-record rejection reasons. Old
published records are not retained when the refreshed manifest is empty or
rejected. All local paths in the manifest resolve relative to the manifest.
Use `--output` and `--report` to rehearse in an isolated directory first.
Preserve originals and manifests; published provenance paths are normalized
relative to the output directory's parent (the checkout for `knowledge/`).
If sharing populated arrays, make those evidence files available at those paths
in the checkout too; integrity tests intentionally fail without originals.

Run again immediately before the demo. The command's clock is real UTC and is
not overridable from the CLI. Every capture and robots check must be at most
24 hours old and never future dated; promotions additionally require
`starts_at <= now <= ends_at`. A fresh import is not permanent authorization:
runtime must hide an observation as soon as it exceeds 24 hours, loses exact
SKU/conditions agreement, or a promotion expires. No market-wide lowest-price
claim is supported. A comparison only supports a named, dated positive saving.

## Manifest and published schema

The manifest and output files are top-level arrays. Every accepted row is kept
with its provenance; no values are inferred or repaired. Schema agreed with
the lead and T-1010 on 2026-11-26:

| Row | Required runtime fields |
| --- | --- |
| Promotion | `product_key`, `sku`, `source_url`, `checked_at`, `starts_at`, `ends_at`, `title` |
| Price | `product_key`, `sku`, `store`, `source_url`, `checked_at`, `own_offer`, `competitor_offer` |
| Each offer | `article`, `price`, `currency`, `duration_months`, `devices`, `users`, `tax`, `availability`, `conditions` |

Importer metadata adds `kind` (`prices` or `promos`), `verified_by`,
`catalog_bindings`, and `own_offer` also for promotions. Each offer additionally
has `name`, `configuration` and `source`. Price row URL/time must equal the
competitor source; promotion row URL/time must equal its promotion `source`.
Promotion metadata also includes `source` and `eligible_skus` containing only
the selected SKU. Promotion source host must be `store.softline.ru`.

`configuration` contains explicit string values for `duration_months`, `devices`,
`users`, `edition`, `version`, `license_type`, `os`. `catalog_bindings` maps each
of these keys to the exact genuine feed parameter name. Each bound parameter
must appear exactly once and equal the corresponding configuration value.
The three count fields in the offer itself are positive integers equal to their
configuration strings. This importer deliberately rejects unsupported counts,
hardware term non-applicability and missing catalog parameters; it does not
guess equivalence. The shared runtime schema may support documented true
`not_applicable` values, but this importer does not publish them.

`conditions` is a mapping with nonempty `tax`, `delivery`, `region`, `customer`,
`membership`, `quantity`, `combinability` strings. `tax` also equals the top-level
offer tax. Unknown values are rejected. Both offers must match every comparison
field including configuration, conditions, name and availability; only price
and source differ. Prices must be finite positive numbers, the own price must
equal the selected catalog price, and the competitor price must be higher.
The article must equal the selected SKU's nonempty `vendor_code`; selected SKU
must be available, and its URL/name/currency must match the own capture.

Every `source` object has `source_url` (public HTTPS), `checked_at` (ISO8601 with
timezone), `authorized: true`, `status: "ok"`, `saved_by`,
`method: "manual_public_save"`, `raw_path`, `sha256`, and `robots`.
The `robots` object has same-origin `/robots.txt` `source_url`, `checked_at`,
`raw_path`, `sha256`, `status: "ok"`, `http_status: 200`. This conservative
importer requires an explicit User-agent policy and rejects HTML challenges.
Save actual bytes and hash them with
`shasum -a 256 PATH`. The importer evaluates the saved wildcard robots policy
and checks byte digests; source denial/challenge status is rejected.

## Verification

`uv run --offline --no-sync pytest tests/test_commercial_evidence.py tests/test_relation_data.py`
exercises the CLI and synthetic complete/rejected imports, freshness boundaries,
promo validity, condition and article mismatches, denied sources/robots, hashes,
exact catalog membership, duplicate rejection and the six-record cap. Synthetic
records live only in temporary test directories. Static knowledge tests retain
all relation checks and require any future commercial rows to pass the importer
against genuine feed variants and original snapshots at the current time.
