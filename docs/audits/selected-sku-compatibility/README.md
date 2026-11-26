# Selected-SKU compatibility audit — T-1246

Observed **2026-11-26 17:29:43 UTC**, fixed main snapshot
`3475a52f775c750d334d1a7bab77459e1a31a11a`. This is an offline audit of the
assembled `GET /search` response using FastAPI TestClient and the genuine
versioned feed fixture. It is not a full-feed measurement, fresh vendor review,
or certification of any product pair. No network acquisition was performed.

**Result:** all 12 genuine query/SKU observations have **unknown** selected-SKU
compatibility. The 11 real complement records preserve their functional reasons,
source dates and caveats and emit no compatibility badge. There are **zero**
real `compatible_with` records. Thus no genuine positive certification could be
tested. A separately labelled synthetic matrix found an assembled API defect:
changing the selected source version leaves a badge certifying a different SKU.
T-1253 owns that runtime fix; the strict regression remains active.

## Inputs and scope

[observations.json](observations.json) retains the complete local relation inventory,
query constraints, actual selected source and target SKU dictionaries (including
original titles, URLs, ordered repeated parameters and units), emitted reasons,
caveats, source/date/badges, computed verdicts and reasons. It records the exact
replay command, snapshot commit, UTC observation time, and SHA-256 for the local
fixture, knowledge and selected runtime inputs. The hash of the supplied full feed is
copied from fixture provenance, not represented as a new full-feed verification.

The fixture hash was independently checked against committed fixture provenance:

- Fixture: `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
- Relations: `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3`.
- Full-feed hash supplied in provenance:
  `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.

`knowledge/relations.yaml` has 20 ordinary directed entries: 11 `complements`,
9 `alternative`, 0 `compatible_with`. Its separate unavailable-source FineReader
alternative is outside this compatibility inventory. All 11 complements have
`evidence_status: task_template`, `compatibility_badge_eligible: false`,
`direction: source_to_target`, and `verified_on: 2026-11-26`.
These dates are retained source-record observation dates, not a request clock.
No record supplies exact source/target SKU, version, platform, edition or
architecture certification scopes, or a verified matrix/certificate URL.

The audit does not infer that a functional complement is unsuitable merely
because certification is missing. Nor does a source URL establish support for
unspecified versions, OS, terms, capacity or purchase status. Terms and purchase
parameters are preserved as original evidence; no user's existing rights or
product integration is invented. Alternative-term transfer, changed-card reasons
and explicit exclusions remain outside this task (T-1204/T-1206/T-1233).

## Genuine API cases

Every row below is a `complements` recommendation; every compatibility verdict is
**unknown**. `—` means the structured field is absent, never a verified match.
The raw title is retained in JSON even when it names a version that is absent or
different in a structured parameter. In particular, Astra's title says `1.8`
while the actual `Версия` parameter says `Орел`; the audit preserves both.

| Query | Relation ID | Source SKU; structured version / OS | Target SKU; structured version / OS | Source scope and caveat |
| --- | --- | --- | --- | --- |
| astra linux | astra_myoffice | 517991; Орел / — | 420216; — / — | MyOffice general system requirements; exact Standard 3/Astra edition manual and certificate not checked |
| astra linux | astra_r7 | 517991; Орел / — | 267672; — / — | R7 vendor page mentions Linux; exact R7/Astra versions, architecture and macros require checking |
| astra linux | astra_backup | 517991; Орел / — | 530623; — / — | Cyberprotect portfolio; check Astra version, agent, workload and restoration; no pair certificate |
| astra linux | astra_remote | 517991; Орел / — | 487234; — / — | RuDesktop overview; check OS/client version, access, audit and licence units |
| windows 11 | windows_office | 380385; — / — | 473582; — / — | Office Home & Business 2024 page; check OS, organization and device count |
| windows 11 | windows_protection | 380385; — / — | 503646; — / — | KSOS product overview; check Windows edition, devices, servers and new/renewal |
| windows 11 | windows_backup | 380385; — / — | 530623; — / — | Cyberprotect portfolio; select workloads, volume, term and Windows agent |
| крипто про csp 5.0 | csp_token | 197894; — / — | 434393; — / — | CryptoPro Rutoken page; check token model, driver, CSP version and OS |
| крипто про csp 4.0 | csp_token | 197905; — / — | 434393; — / — | Same generic relation; different actual CSP SKU/version does not extend source scope |
| RuDesktop | remote_protection | 487234; — / — | 503646; — / — | KSOS task architecture for supported Windows/macOS; no RuDesktop integration or Astra claim |
| Кибер Бэкап | backup_storage | 530623; — / — | 500230; — / — | Cyberprotect portfolio is not a matrix; check protocols, capacity, location, versions and restoration |
| сканер-вс | scanner_protection | 519523; — / — | 531245; — / — | Scanner vendor page plus EPP supporting source; distinct roles, no automatic integration |

Actual selected target SKUs include a support/cross-update licence (530623),
cross-grade (503646), and renewal (531245). Those are retained purchase
characteristics, not converted to new full licences by a family relation.
This audit makes no new suitability claim about them.

## Independent oracle and negative controls

`replay.py:assess` is independent of the runtime recommendation validator. A
verified verdict requires the correct directed endpoint identities, actual
selected SKU bindings, dated active eligible matrix evidence, and exactly one
matching version/platform/edition/architecture assertion per endpoint. Missing
values remain unknown; mismatches or repeated contradictory values are
unsuitable. Unsupported scope fields remain unknown. A functional complement
always remains unknown for certification, even when its task reason is valid.

Tests deliberately forge a saved `verdict: verified` and require the oracle to
reject it for each of these novel controls:

- Reversed endpoints or reversed direction.
- Changed selected target version or platform.
- Missing matrix, observation date, version, platform, edition or architecture.
- Empty parameter observation, contradictory repeated platform assertions, and
  unsupported user-count/kernel scope fields.
- Missing selected endpoints; an empty observation set returns `None`, with no
  fabricated zero error rate or positive success. An observed empty API response
  is separately labelled `observed_no_recommendations`; its compatibility
  evidence remains unavailable.

Since no real matrix exists locally, all positive certificate controls use
`synthetic:` catalogue identities, `example.org` URLs and explicit synthetic
reasons/caveats. They prove oracle/runtime behavior only. Positive source v1
works through the assembled API; reversed relation, changed target version/OS
and missing-matrix controls suppress the certificate through that same entry.

## Defect and reproduction

The synthetic source family has available src1/version 1.0 at price 10 and
src2/version 2.0 at price 20. The matrix certifies src1 with the one target SKU,
version 7.0, Linux, Business, x86_64. On the initial snapshot:

1. `GET /search?q=Synthetic Scope Host версия 1.0` selects src1; certificate passes.
2. `GET /search?q=Synthetic Scope Host версия 2.0` selects src2 in the actual result.
3. Recommendation `_compatible` validates the cheapest family source (src1),
   and the API emits `compatible_with` and a confirmed-configuration badge.
4. The independent oracle rejects that emitted claim with `source selected SKU
   differs from matrix` and `source version differs or is contradictory`.

Reported to lead #2392; assigned T-1253 in #2396, before T-1233. Fix ownership
includes recommendation/API/architecture; this audit edits none of those paths.
The owner must validate the actual assembled source selection, and preserve
unconfirmed status when bindings or source scope are unavailable.

From the repository root, regenerate the genuine ledger:

```bash
PYTHONHASHSEED=0 uv run --offline --no-sync python docs/audits/selected-sku-compatibility/replay.py --output docs/audits/selected-sku-compatibility/observations.json
```

Run the full audit or minimal strict defect reproduction:

```bash
PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q tests/test_selected_sku_compatibility_audit.py
PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q tests/test_selected_sku_compatibility_audit.py::test_a2_changed_source_selection_cannot_reuse_other_sku_matrix
bash scripts/check.sh
```

The saved ledger deliberately remains the fixed initial observation; replay on
a later tree records that tree's own SHA/date/hashes rather than claiming it is
the original observation.

## Validation and remaining work

Initial focused run: **22 passed, 1 failed**, retained in
[initial-focused-check.txt](initial-focused-check.txt). All oracle mutations and
genuine cases pass. Only the changed selected-source certificate regression
fails. Ruff passed on both new Python files.

Merged `origin/main` (`e31b4de`, local merge `bfb96df`) before the full check.
`bash scripts/check.sh` finished with **ruff passed; 3,475 passed, 1 failed**
in 356.07 seconds. The only failure is the same selected-source certificate
regression. The complete project result is retained in
[initial-project-check.txt](initial-project-check.txt); its failure
is not waived or marked expected. No test was skipped or weakened. Before final
submission, resume after T-1253, merge current main, replay the strict audit and
full project check, review the complete diff, and record the resolved result.

Acceptance A1: 12 actual API cases across every real complement, selected source
and target SKU evidence plus precise unknown verdicts and intact caveats.
Acceptance A2: active independent positive/negative controls and exact dated,
hashed reproduction retained; final passing check is blocked by T-1253.
