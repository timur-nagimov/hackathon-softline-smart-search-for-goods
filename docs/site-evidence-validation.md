# Genuine website evidence, 26 November 2026 UTC

Collector: **agent:A-1355**. Person #3210 explicitly authorized automated
`https://store.softline.ru/search/` collection despite the actual robots
disallow. No login, captcha workaround, catalogue edits or synthetic rankings
were used. All requests shared the existing two-second limiter.

## Captured source cohort

All **169 frozen test queries** were requested once in corpus order, between
`2026-11-26T20:58:14.060996+00:00` and
`2026-11-26T21:11:08.173159+00:00`. The observed responses were:

- **155 HTTP 200 rankings**, containing 1–10 retained ordered rows each;
- **14 HTTP 302 exact-product redirects**, preserved and excluded from A1;
- **565 observed rows**: 541 unique exact-name mappings and 24 null mappings.

The original available responses total **73,249,789 bytes**. Each original,
response headers, exact query/source URL, timezone-aware capture date,
collector, byte size and SHA-256 remain in the ignored
`data/baseline/authorized-A1355/cohort/` cache. The minimum observed completion
gap across all 169 requests was 2.819793 seconds. Dispatch itself uses the
cross-process `SiteLimiter` at the same cache root.

[`cohort_sources.json`](../tests/fixtures/genuine_site/cohort_sources.json)
attributes every retained source and excluded redirect. The
[`rankings/`](../tests/fixtures/genuine_site/rankings/) snippets preserve exact
original anchor byte spans, joined with newlines. They are not complete pages.
Extraction used `.b-search__result a.b-product-item__description`, excluding
navigation and prediction areas. Site-corrected headings remain alongside the
original requested query; for example, the layout query
`ящрщ ьфтфпуутпшту сдщгввты` displayed `zoho manageengine clouddns`.

Frozen corpus SHA-256:
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`.
No frozen query, split, label or expected identity was changed or used to infer
website mappings.

## Conservative mapping

The full 12,538-product index was copied as ordinary consumer-owned files and
verified against independently supplied hashes from lead messages #3250/#3366:

- `products.json`: `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`;
- `search.sqlite3`: `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6`.

Acquisition passes used the small read-only SQLite name/key projection. The initial
collector's full JSON load was reported at about 1.52 GiB RSS and exited before
the browser started. The audit considered 237 distinct normalized observed
names. Seven names were absent and six ambiguous; all corresponding 24 rows
retain the actual name, link and ranking position with `product_key: null`.
Only case and whitespace folding were allowed. No URL similarity, fuzzy match,
family-ID attribute or expected evaluation label supplied a missing mapping.

On the resumed runner, the historical SQLite object was unavailable. Under the
contract amendment #5799/#5800, finalization instead uses an ordinary local copy
of the **same original products.json**, verified before and after copying from
the completed T-1193 index into `data/site-mapping/products.json`. A streaming
decoder projects one product at a time, retaining only 12,538 names and keys.
It does not load the full catalogue's SKU objects together. Current verification
is recorded separately in `mapping_replay`; `mapping_sqlite_sha256` continues
to identify the historical acquisition object, not a rebuilt database.

The deterministic projection SHA-256 is
`1e2c432a705a87c5d33135d090c8b210b93803eabd5099b4605af66bda17ec19`.
It hashes the ordered projection serialized as UTF-8 JSON with sorted keys,
`ensure_ascii=False`, compact separators and no trailing newline. Every ordered
result, mapped/null key and excluded redirect matches the frozen acquisition
draft retained in the committed archive.

## Actual server-before screenshot

The actual public page was captured by one Playwright Chromium tab at
`2026-11-26T21:20:28.397277+00:00`, HTTP 200, with a 1440×1600 viewport:

`https://store.softline.ru/search/?query=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80`.

The [original PNG](assets/server-before.png) and
[verified PNG](assets/server-before-verified.png) contain identical bytes:
**339,242 bytes**, SHA-256
`f125af8aea6e3715756f645b40856a43e9852a07112a3018711bf90ee4b122e8`.
Agent A-1355 inspected the actual image with `view_image` before copying it.
Agent A-1641 re-inspected that unchanged PNG on resumption.

The visible search box and heading say `сервер`; the product count is **389**,
not the specification's earlier narrative count of 414. The first visible row
is Альт СП 10, РЕД Виртуализация, «Альт Домен», Wondershare PDFelement. The next
row is С-Терра Клиент, Кибер Бэкап Расширенная редакция, CryptExpert, Альт
Сервер 11. No physical server appears among these eight visible cards. The
cookie banner covers part of the third row; there is no visible captcha.

No DOM or image edits, saved-page replay, or generated substitute was used.
Only GET resources from `store.softline.ru` and `img.softline.com` were allowed;
unrelated third-party resources were blocked. The browser dispatched 87
permitted requests with minimum recorded gap **2.000467 seconds**. Its response
trace contains 87 HTTP 200 and two HTTP 302 responses. The tab, browser and
driver closed; the one-shot command exited 0. Compact provenance is in
[`screenshot-source.json`](../tests/fixtures/genuine_site/screenshot-source.json);
the complete resource trace stays ignored with the raw cache.

The first launch was denied by the macOS sandbox before navigation. A later
attempt exposed callback reentry while holding the limiter lock. Its own
processes were terminated and verified absent before the replacement tab
started. The helper now releases the lock before entering Playwright, with a
nonblocking-flock regression covering the observed deadlock.

## Parser and final import status

The original `сервер` HTTP body has 24 actual result anchors, but the initial
parser reported `unavailable_captcha` from global SmartCaptcha resource/privacy
references and lacked the real product selector. Original body SHA-256 is
`55bcefd9687d846b642508f98d9d8001e49a92540f5b5eb4fd4f7d7e26f4e8f5`,
807,390 bytes, captured `2026-11-26T20:55:21.152804+00:00`. Exact source spans
and reproduction were sent to **T-1347**, which owns the parser repair.

No genuine empty page was observed. The frozen no-answer queries `qzxvplm123`
and `!!!???` each returned five actual AI-assisted product cards. Their source
pages must not be called empty; genuine empty-selector validation remains an
explicit external-evidence gap. Existing synthetic empty regressions belong to
the parser owner and are not genuine website evidence.

Reviewed **T-1347** and **T-1349** are merged into the task branch. The offline
finalizer successfully imported all **155 original HTTP HTML responses** into
`data/baseline/authorized-A1355/authorized-imported/`, with the original raw SHA,
source URL and capture time. Records use `automated_authorized`, retain actual
`robots.allowed: false`, and reference person #3210. Complete-response parser
output matches every ordered observed name and full URL. Early ordered JSON
and offline-import drafts remain unchanged as dated acquisition steps.

The real `/search?mode=site` API returned all **155 queries as available**;
`WebsiteBaseline.observation` returned all **155 as ok**. Both preserved source,
date and ordered results, including mapped identities and unmapped positions.
Replay made zero network requests and opened no listening server. Final records
are [site_results.json](evidence/site_results.json), with source, mapping,
selector limitations and replay counts in the
[manifest](evidence/site_results_manifest.json). This supplies website evidence;
it does not measure comparative search quality or close AC-9's metric targets.

Completed one-shot checks:

```sh
.venv/bin/python tests/fixtures/genuine_site/restore.py
.venv/bin/python tests/fixtures/genuine_site/finalize.py
.venv/bin/python tests/fixtures/genuine_site/audit.py
.venv/bin/python tests/fixtures/genuine_site/replay.py
.venv/bin/pytest -q tests/test_genuine_site_evidence.py
.venv/bin/ruff check tests/fixtures/genuine_site tests/test_genuine_site_evidence.py
```

Restore verifies the committed archive hash before extracting under
`data/baseline`, refuses changed retained files, and performs no acquisition.
Before finalization, place an ordinary copy of the full catalogue at
`data/site-mapping/products.json`; the helper enforces its independently supplied
SHA above. No historical worker path is required. The archive's original draft
files remain the comparison inputs even after final records are regenerated.

The audit reported 155 available, 14 excluded and 237 observed names. Finalization
and runtime replay succeeded at integrated revision `f699a7c`. All 155 full
responses are also checked against the real parser by a portable test that
restores the pinned archive; the original 807,390-byte server response is checked
separately against its ten observed anchors. Genuine empty markup remains the
explicit evidence gap above.

Focused verification passed: all 12 evidence tests in 8.76 seconds, plus the
subsequent original-draft refusal regression in 0.10 seconds; scoped Ruff passed.
The required unfiltered `bash scripts/check.sh` at frozen revision `25e5a3b`
merged main `a476fbe`, with the committed lock installed, finished **exit 1**:
Ruff passed; **5,875 tests passed, one failed**, with three existing dependency
deprecation warnings, in **598.85 seconds**. All 13 tests in
`tests/test_genuine_site_evidence.py` passed in that full run.

The sole failure in that run was
`tests/fixtures/baseline_imported/test_acquisition_audit.py:88`,
`test_a2_screenshot_explicitly_absent_and_not_substituted_by_denial`. Its
historical absence audit asserts that `docs/assets/server-before.png` does not
exist (and next asserts the verified copy does not exist). This contradicts
T-1036 A2 and SPEC AC-12, which require the genuine screenshot now retained at
that path. The exact failure was returned to the lead in message #5843. The
amended contract (#5847/#5850/#5851) assigned the exact historical screenshot
test for a dated-snapshot repair. It now pins the unchanged audit's SHA-256
`eae87c49471ff7cc89be550305078b31f429b30a86c8d2ca64f9d5adba9b281b`,
date, author, intended screenshot paths, empty import inventory and 169 missing
responses. All historical screenshot metadata, denial, split and provenance
assertions remain. Its absence finding describes that audit, without imposing
absence on the checkout after authorized acquisition.

The separate genuine-image test pins the independently retained PNG hash and
size, identical verified copy, dimensions, capture time, live collector, source
URL and first eight observed software names. Replacing both image and metadata
with denial or generated content cannot satisfy the original PNG hash.
Agent A-1657 visually re-inspected the unchanged image during this repair.
Focused historical and genuine checks passed together: **16 passed**, one
existing Starlette dependency warning, in **12.75 seconds**; scoped Ruff passed.

After the repair, main `861f6a3` was merged as frozen revision `85d04bb` and
`bash scripts/install.sh` installed the committed lock. One unfiltered
`bash scripts/check.sh` then finished **exit 0**: Ruff passed and **6,108 tests
passed**, with three existing Starlette dependency warnings, in **517.70
seconds**. This includes every historical audit and genuine-site evidence test.
Only this validation record changed after that successful run. No capture,
frozen query/split/label, historical audit bytes, runtime code or shared wiring
changed in the repair.

## Raw-source custody

The bounded, streaming archive
`data/site-evidence-acquisition-20261126.tar.gz` contains all original HTTP
responses and sidecars, unchanged early draft inputs/imports, the source/mapping
manifest, complete screenshot resource trace, and prepared final integration
tests. It excludes the full catalogue and browser binaries. Archive size is
**12,115,822 bytes**, SHA-256
`2d449492eb79cd871967ebd67570813c4bd0bcc96e5bc9add7ae29a993a2e90f`.
This expected hash and size were sent separately to the lead. Message #3555
confirms independent size/hash checks before and after its ordinary copy;
#3564 likewise confirms independent retention of the original PNG.

The task's explicit transport exception (#3565/#3566) additionally preserves the
**exact same archive bytes**, without recompression, as inert
[`site-acquisition-20261126.blob`](evidence/site-acquisition-20261126.blob), with
an [acquisition-only manifest](evidence/site-acquisition-20261126.blob.manifest.json).
The portable artifact remains acquisition-only and contains historical drafts,
not the final cache. Its `final_cache_validated: false` describes its unchanged
contents. The separate final manifest records successful subsequent import and
replay. No outside-workspace storage or additional capture was performed.
