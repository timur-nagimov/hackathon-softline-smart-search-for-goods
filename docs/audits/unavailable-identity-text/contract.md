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
No substitute runtime or reconstructed helper has been executed.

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
These counts/pins are received evidence, not a new local baseline run.

| Category/count | Original identity | Corrected identity / reported actual absence | Original test expected absence |
| --- | --- | --- | --- |
| Microsoft family typo / 4 | `microsfot 365 Business Premium` | `microsoft 365 business premium` | `microsfot 365 business premium` |
| Neutral family typo + edition / 8 | `eNbula Workshop Pro Edition`, `eNbula Workshop Pro Edtion`; `oCbalt Ledger Pro Edition`, `oCbalt Ledger Pro Edtion` | `nebula workshop pro edition`; `cobalt ledger pro edition` | `enbula workshop pro edition`; `cobalt` cases expect `ocbalt ledger pro edition` |
| Neutral family typo + absent year / 8 | `eNbula Workshop 2021 Home`, `eNbula Workshop 2021`; corresponding `oCbalt Ledger` inputs | `nebula workshop 2021 home` / `nebula workshop 2021`; corresponding `cobalt ledger` identities | Same normalized identity with original `enbula` / `ocbalt` prefix |

The four Microsoft cases cross memory/SQLite and empty/purchase suffix
` new license for 7 users on 2 years`. The sixteen neutral cases cross the two
families, memory/SQLite and four suffixes. Corrected *complete* query for a
purchase case is the original query with only `microsfot` replaced by `microsoft`;
its absent identity excludes the purchase suffix while users=7, licence=new and
duration=24 remain constraints. Exact original node IDs and complete payloads
are pending the original T1270 document/artifacts; no invented node IDs or
assertion substitutions are presented as captured evidence.

Original test `assert_unavailable(response, identity)` asserts
`constraints['unavailable_identity'] == normalize(identity)`. Its typo callers
pass the original family typo. However its layout control passes corrected
identity, and edition controls already expect `edtion` repaired to `edition`.
Therefore these assertions do not establish a universal raw-text identity role.
Preserve every inherited assertion pending formal contract curation.

## Initial adjudication and remaining evidence

The reported corrected spelling is compatible with interpreted absence semantics
provided exact `query`, original `normalized`, protected qualifiers and honest
fallback gating survive. Changing absence to raw text would be inconsistent with
existing layout/marker expectations. Do not force a production change merely to
make these twenty assertions pass. A final finding requires the original custody
and tiny strict parser/memory/FTS/HTTP controls against the exact pinned runtime.
No new tests have yet been authored or run because that prerequisite is missing.

Original bytes independently hashed in the starting checkout (SHA-256):

| Path | Hash |
| --- | --- |
| `src/search/models.py` | `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db` |
| `docs/architecture.md` | `698f77dd6632aa4cce38870c804339df8822f34f5992e2614e96330ca4d624ee` |
| `tests/test_unavailable_identity_retrieval.py` | `bef578955cf950b1c0d9520c039019d7663495ccf1d6f3bcce91e968eaf6d337` |

Canonical check, full-catalogue 466 DEV, reviewed current-main/all-checkpoint
assembly, actual-vendor and native gates remain held. No full suite, baseline
repeat, install, feed run, benchmark or publication is authorized in this phase.
