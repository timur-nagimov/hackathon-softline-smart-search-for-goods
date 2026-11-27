# Unavailable identity text contract audit (T-1437)

## Scope and custody

Research only: no production, shared-contract, inherited-test or frozen-evaluation
changes. Checkout starts at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
The task requires the exact completed T1270 runtime and original evidence before
novel controls. At initial inspection, neither local Git nor origin advertised
the required T1270 objects; `git show`/`git cat-file` could not read
`a9058cfd28163b105abbb97c2a7ce578a1735184` or
`abf778ae6b8a0ab960bdea34b06bc20efb2ae722`.
`docs/office-application-year-identity.md` is absent from this checkout.
Custody was requested in agflow messages #5360 (T1270) and #5362 (lead).
That initial custody gap was resolved by original lossless transfers from T1436
on host `nagimov-timur-x` (messages #5367–5384). Each file was independently
decoded, length/SHA-256 checked, then saved read-only (0444) in owned ignored
`staging/`; lead accepted custody in #5388. No helper was reconstructed.

| Original revision/path | Bytes | SHA-256 |
| --- | ---: | --- |
| `a9058cfd28163b105abbb97c2a7ce578a1735184:docs/office-application-year-identity.md` | 12544 | `977d81a08e574f3bd59adbf8e24de4d70b9defc935317c15a59bbab7163360d1` |
| `a9058cfd28163b105abbb97c2a7ce578a1735184:src/search/understand.py` | 70217 | `bf16cc8f586aa490a6ba8494dba0ad6d557e8778bf3ddaea32535679e0928129` |
| `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19:src/search/identity_candidates.py` | 7283 | `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931` |
| `7a1ece8239660e68c395d586016e9cbc7066f139:src/search/router_scope.py` | 6416 | `77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc` |

## Contract from requirements and consumers

SPEC F2 requires spelling/layout interpretation while retaining year, version,
edition, platform, term, capacity and exclusions. F3 requires truthful explanations
and forbids representing an incompatible fallback as a match. Neither section
requires a misspelling in the interpreted absent identity.

The existing `docs/architecture.md` Query understanding contract explicitly says
`unavailable_identity` retains interpreted spelling after layout or bounded
edition-marker repair. This supports distinct representations:

| Field | Required meaning |
| --- | --- |
| Search response `query` | Exact submitted string, including spelling, case, spaces and exclusion syntax. |
| `understanding.normalized` | Normalization of the whole submitted query, including original misspelling and negative clauses; not a corrected display name. |
| `constraints.unavailable_identity` | Normalized interpreted positive identity absent from this supplied catalogue. Preserve requested plan/edition label and year/version numbers; remove recognized purchase/platform and resolved exclusion clauses. Apply supported family spelling, layout and bounded marker repairs without inventing an unknown plan correction. |
| Other constraints | Independently retain version/year, edition/OS edition, term, capacity, licence status and resolved exclusions. Absence does not erase or turn them into matches. |
| Card explanation | Truthfully describe interpreted absent identity; keep cards nonrelevant and labelled as fallback. A correction must not imply the user literally typed its corrected spelling. |

No new dataclass field is necessary to preserve user input: the search envelope
already has it. The architecture does not explicitly enumerate family-prefix
typo repair in its sentence about interpreted spelling; formally documenting
that case is a shared-contract curation decision, not permission to change tests
or parser in this research task.

Static consumers in the starting checkout:

- `models.py` serializes `QueryUnderstanding`; no raw-query field exists there.
- `understand()` restores `result.normalized = normalize(query)` after extracting
  resolved exclusions, so the complete original normalized query remains visible.
- `rank.search()` returns `query` verbatim and serializes understanding. It gates
  lexical/FTS relevance on absence, excludes the metadata from SKU constraints,
  and interpolates the absent identity into a fallback explanation.
- `/search` forwards `q` into rank and caches constraints under the original `q`.
  `/variant-badges?q=` also returns exact `q` and omits the absence metadata from
  SKU evaluation. This is a source trace, not pinned-runtime verification.
- `web/app.js` displays `data.query || q`, normalized query and mechanisms; it
  hides the absence key from the purchase-constraint list. The card explanation
  can therefore show interpreted identity alongside separately retained user text.

## Preserved failures: reported evidence, not independently replayed

T1270's original agflow handoff reports an exact T1243 baseline run:
400 passed / 20 failed in 9.93 seconds, baseline checkpoint
`3d606b8e4e92a41d75893d0a93d8c0bae74f7b6c`, parser SHA-256
`2ba898cda845531048cb94318d0ba95f77b0fd4c0925fe3487ee3c1789a65d38`,
log SHA-256 `b40d5798e57adc1eee73cbb2799515ea90191263f12273cf15c057b21ec05b98`.
It reports the same twenty spelling failures after the Office repair, plus five
separately owned `кроме` failures. Its final 791 passed / 25 failed run took
19.01 seconds; final log SHA-256
`7a12fcbcf9428e90d260c0db21beac5a4680a51e191ecdbde3312b9c9e3823dc`.
The verified original document contains all 25 failing IDs and the quoted
baseline/repair expected/actual evidence; it was read in full. These counts/pins
are received evidence, not a new local baseline run. The twenty spelling IDs
are extracted unchanged into `preserved-failure-ids.txt`; the five `кроме` IDs
remain in the retained original and under T1436 ownership.

| Category/count | Original identity | Corrected identity / reported actual absence | Original test expected absence |
| --- | --- | --- | --- |
| Microsoft family typo / 4 | `microsfot 365 Business Premium` | `microsoft 365 business premium` | `microsfot 365 business premium` |
| Neutral family typo + edition / 8 | `eNbula Workshop Pro Edition`, `eNbula Workshop Pro Edtion`; `oCbalt Ledger Pro Edition`, `oCbalt Ledger Pro Edtion` | `nebula workshop pro edition`; `cobalt ledger pro edition` | `enbula workshop pro edition`; `ocbalt ledger pro edition` |
| Neutral family typo + absent year / 8 | `eNbula Workshop 2021 Home`, `eNbula Workshop 2021`; corresponding `oCbalt Ledger` inputs | `nebula workshop 2021 home` / `nebula workshop 2021`; corresponding `cobalt ledger` identities | Same normalized identity with original `enbula` / `ocbalt` prefix |

The four Microsoft cases cross memory/SQLite and empty/purchase suffix
` new license for 7 users on 2 years`. The sixteen neutral cases cross the two
families, memory/SQLite and four suffixes. Corrected *complete* query for a
purchase case is the original query with only `microsfot` replaced by `microsoft`;
its absent identity excludes the purchase suffix while users=7, licence=new and
duration=24 remain constraints. The corrected complete neutral queries replace
only `eNbula`/`oCbalt` with `Nebula`/`Cobalt` and, when present, the syntax marker
`Edtion` with `Edition`; 2021 and Home remain unchanged. The preserved assertion
expects the same absence gate, empty entities and nonrelevant fallback as the
implementation; its differing expected field is the family-prefix spelling in
`constraints.unavailable_identity`. Original baseline/repair full log and payload
files themselves were not transferred; their hashes above remain producer pins.
No invented payload is represented as a captured original failure.

Original test `assert_unavailable(response, identity)` asserts
`constraints['unavailable_identity'] == normalize(identity)`. Its typo callers
pass the original family typo. However its layout control passes corrected
identity, and edition controls already expect `edtion` repaired to `edition`.
Therefore these assertions do not establish a universal raw-text identity role.
Preserve every inherited assertion pending formal contract curation.

## Adjudication and independently observed evidence

The reported corrected spelling is compatible with interpreted absence semantics
provided exact `query`, original `normalized`, protected qualifiers and honest
fallback gating survive. Changing absence to raw text would be inconsistent with
existing layout/marker expectations. Do not force a production change merely to
make these twenty assertions pass. **No production text-field fix is indicated
by this audit.** A formally assigned shared-contract/test curation owner must
resolve the historical assertions; none has been weakened, skipped or replaced.
The proposed curation is explicit: for
`tests/test_unavailable_identity_retrieval.py::test_a1_genuine_absent_identity_survives_retrieval`
input `microsfot 365 Business Premium`, retain exact response `query` equal to
that input and normalized original `microsfot 365 business premium`, while
expecting interpreted absence `microsoft 365 business premium`. Apply the same
separate raw/interpreted assertions to the sixteen family-typo cases in
`test_a1_a3_novel_sourced_family`, without changing labels, qualifiers, relevance,
FTS gating or fallback assertions. This is a recommendation for the formal
owner, not an edit made here or permission to remove any existing regression.

Lead #5389 explicitly authorized a mixed runtime for this narrow field audit:
the exact original T1270 parser and two helpers above, with unchanged starting
`b48db30` rank/API/models/normalization/knowledge and other modules. Original
T1270 rank SHA-256 is `9e2acb16157e219a369ffa1b31659e0e321dede27753c2c30781f5a36eb3e5ff`;
this audit uses b48 rank SHA-256
`6cdafbdcf64661b0564009413ecb8df34b7a5db723e3db3dc844171290b672e3`.
This is neither a full T1270 runtime replay nor final checkpoint integration.
The runner verifies overlay hashes before import; 42 tracked source/knowledge/
architecture/inherited-test paths were compared byte-for-byte with b48 after
the run and all remain identical. Python is 3.14 in the installed environment.

```sh
uv run --offline --no-sync ruff check tests/test_unavailable_identity_text_contract_audit.py docs/audits/unavailable-identity-text/run-pinned.py
SEARCH_AUDIT_CAPTURE=docs/audits/unavailable-identity-text/staging/responses.jsonl uv run --offline --no-sync python docs/audits/unavailable-identity-text/run-pinned.py
```

Ruff passed. **21 tests passed, 1 existing dependency deprecation warning, 1.43s.**
Five novel synthetic inputs run through direct parser, memory rank, fresh SQLite
and disk-index HTTP; one additional exact available HTTP control passes. Every
TestClient closes; no listening server was started. Fixture FTS descriptions
deliberately contain complete absent identities and are proven retrievable;
none becomes a relevant identity. HTTP also verifies exact `q` retention and
absence-key omission on `/variant-badges`.

The complete HTTP field observations are in `http-observations.json`. Examples:

| Exact input (purchase suffix abbreviated below) | Public normalized original | Interpreted absence | Other retained constraints |
| --- | --- | --- | --- |
| `  rOion Invoice Pro Edtion` + purchase + `  ` | `roion invoice pro edtion` + normalized purchase | `orion invoice pro edition` | edition=pro edition, users=11, duration=36, licence=new, exclusion=Atlas Backup |
| `Orion Invoice Pro Edition` + purchase | `orion invoice pro edition` + normalized purchase | `orion invoice pro edition` | Identical requirements and exclusion |
| `rOion Invoice 2031 Home on 4 devices` | `roion invoice 2031 home on 4 devices` | `orion invoice 2031 home` | year=2031, devices=4 |
| `rOion Invoice PlatinumPlus` | `roion invoice platinumplus` | `orion invoice platinumplus` | Unknown plan label remains unchanged |
| `щкшщт штмщшсу зкщ увшешщт` | Same Cyrillic original | `orion invoice pro edition` | edition=pro edition, mechanism=layout |

Here purchase is exactly ` new license for 11 users on 3 years without Atlas Backup`.
All HTTP envelopes retain the exact input, including leading/trailing spaces;
all five absence cases have relevant_count=0, at least four distinct honest
fallback cards and identity/full-text scoring suppressed. Typo cases expose
mechanism=typo while normalized text retains the typo. The excluded product is
absent from cards. Exact available `  Orion Invoice Basic Edition  ` returns
that product as relevant with no unavailable identity. These are invented,
labelled synthetic controls, not claims about the real catalogue.

Retained ignored artifacts:

| Artifact | SHA-256 |
| --- | --- |
| `staging/responses.jsonl` (21 complete parser/search captures) | `d6e8d6415a54c46d3e28a4485897975cb45f67ff4de25c76196cd52e4e3a1658` |
| `staging/runtime-manifest.json` (all 42 unchanged paths and custody pins) | `b715fc5c0b94fb41abedae63119367e04560b31081d108907d73525d893f1def` |

A1 evidence: original pinned document read, all twenty IDs preserved, 4+8+8
categories mapped above; producer baseline proves these precede Office repair.
New independent parser/memory/FTS/HTTP controls verify the public field mapping.
Original full logs/payloads were not independently replayed or rehashed here.

A2 evidence: all 21 strict controls pass the documented raw/normalized/interpreted
contract without losing requested edition/year, purchase or exclusion semantics.
No concrete field defect was observed in this bounded runtime; production source
change is not recommended. Historical assertion adjudication and formal contract
curation remain external decisions.

Original bytes independently hashed in the starting checkout (SHA-256):

| Path | Hash |
| --- | --- |
| `src/search/models.py` | `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db` |
| `docs/architecture.md` | `698f77dd6632aa4cce38870c804339df8822f34f5992e2614e96330ca4d624ee` |
| `tests/test_unavailable_identity_retrieval.py` | `bef578955cf950b1c0d9520c039019d7663495ccf1d6f3bcce91e968eaf6d337` |

Canonical check, full-catalogue 466 DEV, reviewed current-main/all-checkpoint
assembly, actual-vendor and native gates remain held. No full suite, baseline
repeat, install, feed run, benchmark or publication is authorized in this phase.
Origin main was observed still at b48; no merge/whole-tree assembly was performed
under the bounded contract, and no canonical/full-suite acceptance is claimed.

gap: Assign formal shared-contract/inherited-test curation for the twenty spelling assertions; preserve original assertions until that decision.
gap: T1436 retains the independent кроме grammar repair and its five active original controls.
gap: Assemble reviewed current-main/T1270 and all parser/rank/helper/API checkpoints, then run admitted canonical/full-catalogue 466 DEV/actual-vendor/native gates.
