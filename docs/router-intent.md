# Complete-router semantic integration

The dependency custody and bounded verification below record the predecessor
phase. See [the T-1436 integration checkpoint](krome-exclusions.md) for current
ordinary imports and merged helper dependencies.

Interface: `category:routers` is an additive knowledge category with
`product_type: электроника`. `understand()` resolves its `product_keys` using
`search.router_scope.router_evidence(product)["complete"]`; ranking rechecks the
same helper before confirming category relevance. No caller should infer router
membership from raw category IDs or ancestry. Explicitly empty scope stays empty
even when lexical/FTS text matches. Exact named products, including expansion
modules, retain their original product identity and remain retrievable.

The five directed catalogue aliases are `маршрутизатор`, `маршрутизаторов`,
`роутер`, `router` and `routers`. Existing Russian morphology handles plurals and
purchase phrases. The exact genitive plural appears in module source titles
473262/473263; keeping that sourced form explicit also supports exclusions in the
existing literal negative-vocabulary resolver without fuzzy negation repair.
The source witness pairs `router` with `маршрутизатор` in software option 463791;
this supports terminology, not physical completeness or compatibility. English
plural is the regular inflection of that term. Positive English hardware titles
in tests are explicitly synthetic, not extra catalogue rows. No query-specific
branch, vendor allowlist, SKU allowlist or duplicate completeness predicate was
added to application code.

The helper requires corroborated original physical-router identity and checks
negative evidence first, including components, chassis, options, support,
software and incidental compatibility references. It checks supplied original
SKU titles and source parameters. Its verdict is only semantic membership;
selected-SKU constraints, entitlement, compatibility and commercial evidence
remain independent. This task changes no other constraint evaluator.

Source category IDs/paths, names, SKU identifiers, URLs, parameters, availability
and prices are preserved. The nine available LTE witnesses are 84937, 371481,
372541, 424281, 462209, 490422, 535738, 535739 and 535745. Separate source controls
cover Wi-Fi 85096, wired 233387/540594 and unavailable LTE 129185. Modules
473262/473263 have functional category `Сетевые карты`; their full original
titles describe expansion modules for routers. They do not enter the complete
router scope. They can still be exact named product matches.

## Dependency custody and phase limits

The local branch inherited exact parser source
`fead765f448ab6dd513b46f7b170541595c6a821` by fast-forward from main checkpoint
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. Its strict tests are unchanged.
This does not claim a reviewed merge of prerequisites or current main.
Lead message 5192 explicitly keeps divergent capacity checkpoint 3fc4288 out of
this phase pending its separate helper repair; capacity branches remain unchanged.

Unmerged dependencies are exact original Git bytes, held chmod 0444 in ignored
`data/router-intent-integration-check/`, without tracked helper copies or stubs:

| Original Git source | Bytes | SHA-256 |
| --- | ---: | --- |
| `7a1ece8239660e68c395d586016e9cbc7066f139:src/search/router_scope.py` | 6416 | `77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc` |
| `7a1ece8239660e68c395d586016e9cbc7066f139:docs/router-scope-source.json` | 283063 | `9cde5d0a13a7df84533724c5c130d1ced05bcd83db8407ee3412ce34dffe0f7c` |
| `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19:src/search/identity_candidates.py` | 7283 | `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931` |

The immutable 166-row witness is a direct matching-title XML inventory from feed
SHA-256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
It is not an exhaustive inventory of complete routers. Tests select 17 recorded
rows and derive Product wrappers only from recorded fields, leaving vendor,
prices and parameter units unknown. They are not full-feed parser output.
The genuine fixture parser independently supplies complete router 84937.

The new test defaults to the producer's `docs/router-scope-source.json`; an
explicit `SEARCH_ROUTER_WITNESS` may point to the same hash-pinned original bytes
in the ignored overlay while prerequisites remain unmerged. Missing source
evidence fails; there is no skip or permissive substitute. The temporary runner
extends `search.__path__` with the read-only overlay before importing pytest
tests. The final installation requires reviewed producer modules in the package.

## Bounded verification

Implementation checkpoint 551e3e4 and correction c819380 produced tested HEAD
`c8193801e2eb573dc522e8025ff321df8cd0e052`. Owned Python lint passed using
`.venv/bin/ruff check src/search/understand.py src/search/rank.py tests/test_router_intent.py`.
The final corrected bounded process passed **267 tests in 5.16 seconds**, including
38 new router cases and 229 unchanged inherited identity/switch/server guards.
There was one existing Starlette/httpx deprecation warning. Actual host was
`10.211.59.139-vpn.dhcp.yndx.net`, using existing Python 3.14.7. This is not a full
project check or full-feed measurement.

The process called `pytest.main` with `-q --tb=short`, an owned ignored basetemp,
`-p no:cacheprovider`, the three whole files
`tests/test_qualified_brand_typo.py`, `tests/test_unresolved_negative_identity.py`
and `tests/test_understand_switch_identity.py`, the whole new
`tests/test_router_intent.py`, and these unchanged individual guards:

- `tests/test_understand.py::test_real_fixture_hardware_and_software_scopes`
- `tests/test_understand.py::test_real_fixture_semantic_membership_excludes_incidental_and_conflicting_identity`
- `tests/test_official_queries.py::test_complete_servers_and_real_feed_contradiction`
- `tests/test_official_queries.py::test_explicit_server_software`
- `tests/test_rank.py::test_synthetic_novel_accessory_query_overrides_generic_server_entity`

All 1637 tracked file hashes were equal before/after each diagnostic; all three
original overlay files were independently checked for size/hash/read-only mode
before/after the behavior runs. No original tests were edited, skipped or weakened.
The final source/test bytes have not changed since that passing run.

Raw artifacts remain in the ignored owned directory; migration must preserve
them separately if needed:

| Artifact | SHA-256 |
| --- | --- |
| `focused.log` | `441af4f44abd276296e12310a90e6f620a2a4d8b50ecee23f8404489bfe5faf7` |
| `tracked-before.json` and `tracked-after.json` | `d3daf8bc7d28d314de5cdae0207ccc6bb15ae4e98f0c8e5a525c3c9d3caa4cff` |
| `missing-identity.log` | `a2e49ab0da20c317ac12d8075c57d224dfc9b68a92ce01447589c28d21f879c1` |
| `before-plural-fix.log` | `464e9ad1befecf33c360abc22d6405b95bb81e6bf25bac7f449940e52a21133b` |

The new controls exercise public `understand`, `search` and actual FastAPI
`TestClient` startup/search through injected memory and freshly written FTS/JSON.
Every negative also has deliberately tempting FTS aliases. Assertions check an
independent 13-router source oracle, all nine available LTE witnesses, top-four
complete routers, exact original module retrieval, selected SKU/URL/price,
untouched ancestry and source objects. Novel synthetic vendor-prefixed negative
titles test both prefix/suffix component and support identities, other devices,
compatibility and software. Empty-scope tests reject category, description and
conflicting original-title lures. Existing fixture categories and semantic
negation are covered without modifying frozen evaluation labels.

An initial setup diagnostic failed all 267 selected cases before behavior because
the inherited parser's `search.identity_candidates` dependency was omitted from
the overlay. Its original source was then recovered and independently verified;
no source workaround or test change was used. The failed diagnostic log remains
in ignored `missing-identity.log`, with equal before/after tracked hashes.

The first substantive run passed 265 cases and failed two new strict controls
(5.06 seconds). The literal exclusion vocabulary did not contain the actual
source form `маршрутизаторов`; the sourced alias fixed that without changing the
negative parser or weakening the exclusion assertion. The new smoke incorrectly
assumed a switch existed in the fixture: direct XML inspection found zero switch
offers and 50 notebook rows. It now explicitly supplies synthetic
`Cedar Networks R750 Switch` while retaining its nonempty-scope assertion. The
genuine fixture is unchanged. Lead messages 5221/5222 confirm these dispositions.
The failed log is preserved as `before-plural-fix.log`, with equal tracked hashes.

Evidence A1: the focused pass confirms the independent 13-router selected-source
scope, including all nine available LTE witnesses, genuine fixture router84937,
hardware intent, complete top-four results and module exclusion through public
memory/fresh-FTS/HTTP entry points. Full-feed inventory and actual full-catalogue
SKU acceptance remain **not verified** in this bounded phase.

Evidence A2: the same pass confirms prefix/suffix synthetic negatives, empty-scope
FTS lures, original full module-name retrieval, selected-SKU/source preservation,
strict plural exclusion and unchanged identity/switch/server controls. Official
466-DEV quality remains **not verified** because this phase prohibits DEV runs.

Final acceptance remains blocked on reviewed prerequisites/current-main assembly,
completed repaired capacity integration, strict full-source inventory and public
SKU/memory/FTS/API checks, unchanged 466-DEV before/after quality, admitted
unfiltered `bash scripts/check.sh`, and required canonical/runtime-verified
other-vendor/native review gates. No full feed, DEV evaluation, benchmark,
dependency installation, native push, main trigger or submission ran in this
bounded phase. No lasting server was started. No shared wiring line was needed.
