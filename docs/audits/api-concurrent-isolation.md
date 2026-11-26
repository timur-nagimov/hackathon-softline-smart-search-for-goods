# Concurrent HTTP request isolation — T-1194

Audited 2026-11-26 against main `8803f7f9ad160138d0d91e6b3a32022fc7d82b65`,
with regression implementation commit `b82b17a`. Scope: SPEC F3/F7, AC-4/5/11,
§7 and task A1–A2. No production defect was observed in the audited cases.
Only the owned test and this audit were added; no wiring is needed.

The existing API tests cover real HTTP responses, index loading, input validation,
and sequential injected-catalogue mutation. The suggestion and recommendation
snapshot audits cover sequential interleaving and nested returned-container edits.
They do not establish simultaneous request isolation. This audit adds that boundary
through `create_app(index_dir=...)` and one live FastAPI `TestClient` per case.

## Fixed inputs and independent checks

Every run builds a temporary SQLite FTS index from the unchanged genuine
`tests/fixtures/feed_sample.xml`, loads that index through the real app lifespan,
and uses the actual ranking, understanding, suggestion, recommendation and badge
implementations. The fixture contains 2,263 offers grouped into 348 products.
Its SHA-256 is
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`;
`tests/fixtures/feed_provenance.json` records extraction from the 2026-11-25 feed
whose SHA-256 is
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
No full-feed measurement or external workspace handoff is used.

Each query's complete serial HTTP JSON is the isolation oracle on the same tree,
app and index. Separate assertions check exact parsed constraints, real distinct
product keys (at least four), nonempty sections/explanations, and selected SKU
identity. Selected price/URL are checked both against separately parsed fixture
products and directly against the raw XML offers. The selected returned variant
must equal the original complete variant, including ordered parameters and raw
fields. Source/date/verifier/relation/from/to evidence is matched to supplied YAML
records; recommendation provenance is matched to its original relation record.

## Deterministic overlap

Two caller threads use the same live app. Test-only scheduling wrappers wait at
two-party barriers before the real delegates run and after their computed outputs
exist. For two-search pairs, additional barriers around the real rank understanding
call ensure both parsed understandings coexist before either request proceeds to
ranking. Each pair runs in both caller launch orders, with no cache clearing.
These wrappers schedule the real implementation; they do not replace its outputs.

All barrier/event waits have a 10-second deadlock guard, with bounded worker joins
and barrier abort/event release in cleanup. There are no scheduling sleeps or
latency assertions. A negative control deliberately launches one HTTP request
without a peer, using a zero barrier timeout. It raises a useful assertion naming
`/search`, the query and `entry missing peer`; the restored real endpoint then
returns its original serial response. This checks a failing control rather than
allowing an absent participant to hang the audit.

## Current observations

| Overlapping requests | Independent current observations |
| --- | --- |
| `крипто про csp 5.0 новая лицензия` / `Microsoft Office 2024 для дома и бизнеса` | Constraints remain `version=5.0, license_type=new` versus `year=2024`. First cards retain `group:22268` / SKU `411620` / 1,850 ₽ and `group:391338` / SKU `473582` / 36,584 ₽. Both selected cards report matching constraints. |
| `Astra Linux Special Edition на 12 месяцев` / `AnyDesk на 12 месяцев` | Astra retains its edition, 12-month term and Astra OS; AnyDesk retains its own 12-month term. First cards remain `group:121231` / SKU `517991` / 3,100 ₽ and `group:306539` / SKU `402265` / 37,358 ₽, with matching constraints. The Astra SKU is the genuine support SKU named in the fixture; this is not a claim that it is a new base licence. |
| `MaxPatrol EPP на 10 устройств` / `MaxPatrol VM на 10 устройств` | EPP retains `devices=10`, `group:437421`, SKU `531245`. Its device constraint remains honestly `unknown`. VM is independently absent from fixture product names, retains `devices=10` and `unavailable_identity=maxpatrol vm`, has zero relevant results and no recommendations. All its cards remain explained nonrelevant catalogue fallback, with zero identity score. It inherits no EPP relevance. |
| `купить стоечный сервер` / `ПО для сервера на 10 пользователей` | The hardware request retains empty constraints and actual electronics in its first four cards. The software request retains `users=10` and software in its first four. Its leading Dr.Web SKU `356798` reports a matching capacity. Each selected price and URL still matches its XML offer. |

A1 covers eight overlapping waves / sixteen responses. Every complete concurrent
response equals its own serial response, including understanding, card order,
scores, relevance, selected SKU price/URL, source evidence and recommendations.
Original fixture products, app catalogue/by-key mapping, suggestion vocabulary
entries/terms/by-key mapping, and hashes of knowledge/fixture/generated index files
remain unchanged after both waves.

A2 adds two overlapping `/search` + `/suggest` waves, pairing the constrained
CryptoPro query above with `аст` (Astra suggestions). In one wave the search caller
mutates its decoded nested JSON; in the other the suggestion caller does so.
The peer delegate stays in flight until that edit completes. Edits cover nested
constraints, source/date evidence, category lists, variant parameter/raw-field
containers, recommendation provenance, and suggestion groups. The unedited peer
response, previously retained decoded responses, original products, app catalogue,
cached suggestion vocabulary, and input/index file hashes remain unchanged.
Subsequent serial HTTP calls return their exact original JSON without clearing
caches. The mutation marker is explicitly synthetic caller-owned data, never
catalogue or source evidence.

## Reproduction and limits

```sh
uv run --offline --no-sync pytest -q tests/test_api_concurrent_isolation.py
bash scripts/check.sh
```

Focused result on the fixed regression file: **7 passed**. Tests exit through
TestClient cleanup; no listening server or network acquisition is started.

Final integration: `git fetch origin main` followed by `git merge origin/main`
reported already up to date at the main revision above. `bash scripts/check.sh`
exited 0: **ruff passed; 2,926 tests passed**, on Python 3.14.7 / pytest 9.2.0.
The run took 374.90 seconds; this is check execution time, not product latency.
The single warning is the existing Starlette/httpx TestClient deprecation.
Tracked application/test/knowledge/build inputs stayed fixed throughout the run.
Before and after, SHA-256 over sorted tracked paths under `src`, `tests`,
`knowledge`, `scripts`, plus `pyproject.toml` and `uv.lock` (each path, NUL,
contents, NUL) was identical:
`99edd873e65a9bd332b1e83da180cd722e282fa742a09161d8cbde3cc9559071`.
Whole authored test and audit diffs were reviewed against the task contract.

This establishes the chosen deterministic overlaps on a genuine fixture and built
SQLite index. It is not a proof for every thread interleaving, process topology,
cold-cache/eviction schedule, live catalogue update, or arbitrary hung production
delegate. App startup deliberately warms suggestion vocabulary, as in production.
The snapshot check reads the private suggestion vocabulary only to observe its
contents; it never clears or rewrites it. Decoded JSON mutation models a client
boundary, not direct access to server-side Python objects. Full-catalogue quality,
latency/load, SQLite syntax parity and rank-cache optimization remain outside this
task. No broader success conclusion is inferred from earlier audits.
