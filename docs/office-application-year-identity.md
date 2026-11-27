# Office application historical year identity: bounded checkpoint

This predecessor report records its original phase. See
[the T-1436 integration checkpoint](krome-exclusions.md) for current merged
helpers, corrected spelling assertions and remaining integration failures.

Interface: `understand(query, products, knowledge_dir)` is unchanged. A complete
primary SKU title can now prove a historical year identity despite a newer group
display name. Product entities may add `identity_sku: {sku, name, source}`, pointing
to the catalogue evidence used. Ranking still evaluates every requested condition
against the selected SKU. No rank, helper, API, recommendation, knowledge, shared
model, frozen label or inherited test was changed by this repair.

This is an incomplete bounded checkpoint. The lead explicitly requires BLOCK,
retention of active failures, and final reviewed integration before acceptance.
No submission, whole-suite check, full-feed run, DEV measurement, install,
benchmark, current-main merge or publication was attempted in this phase.

## Source and diagnosis

The task began at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` and fast-forwarded
to the specifically authorized T1243 checkpoint
`3d606b8e4e92a41d75893d0a93d8c0bae74f7b6c`.
This preserves its existing parser guards; it is not final assembly of the
independent rank/licence/capacity/API checkpoints.

Original T1125 messages 2584/2586 and its committed complete ordered SKU witnesses
were read before repair. Manifest SHA-256:
`d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6`.
Original source feed SHA is
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`;
original full products SHA is
`f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`.
These are producer provenance, not a new full-source verification here.

The genuine fixture group names say 2021 but contain real 2019 releases. The
qualification guard previously accepted only the year in the group display name.
On both starting code and exact T1243 base, all three original queries parsed
`year=2019`, empty entities, unknown intent and
`unavailable_identity=<normalized exact query>`; rank correctly suppressed
identity retrieval after that false-absence flag.

The repair recognizes a complete primary SKU identity, with exactly the requested
year, before shorter family qualification. It strips parenthesized licensing
prose and requires complete identity equality. Support mentions, mixed years and
unknown edition labels cannot prove the identity. An inexpensive group-name word
prefilter limits SKU inspection. There are no Office names, group IDs, query
strings or year constants in the rule. All purchase/version constraints remain
available to the existing rank evaluator.

Tests use the genuine feed fixture plus all original ordered name/URL/parameter
projections for the manifest's nine groups. Missing projected prices, availability
and descriptions remain unknown; this is a source-derived tiny catalogue, not
the complete original catalogue. Invented neutral controls are labelled synthetic.

## Exact unmerged dependency custody

Original helper files are ordinary read-only files under the owned ignored
`data/office-application-year-check/overlay/`, appended to `search.__path__`.
No tracked helper was recreated or stubbed.

| Exact Git revision and source path | Full byte SHA-256 |
| --- | --- |
| `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19:src/search/identity_candidates.py` | `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931` |
| `7a1ece8239660e68c395d586016e9cbc7066f139:src/search/router_scope.py` | `77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc` |

## Bounded evidence

Tests-first commit: `c86c86c`; its first red test reproduced false absence.
Repair/test commit: `abf778ae6b8a0ab960bdea34b06bc20efb2ae722`.
Parser SHA-256:
`bf16cc8f586aa490a6ba8494dba0ad6d557e8778bf3ddaea32535679e0928129`.
Rank is unchanged from the authorized base, SHA-256:
`9e2acb16157e219a369ffa1b31659e0e321dede27753c2c30781f5a36eb3e5ff`.

Existing dependencies only:

```sh
uv run --offline --no-sync ruff check src/search/understand.py tests/test_office_application_year_identity.py
uv run --offline --no-sync python data/office-application-year-check/run-focused.py -q tests/test_office_application_year_identity.py tests/test_qualified_brand_typo.py tests/test_unresolved_negative_identity.py tests/test_understand_plan_identity.py tests/test_understand_switch_identity.py tests/test_unavailable_identity_retrieval.py
```

Ruff passed. Final focused run: **791 passed, 25 failed**, one existing dependency
deprecation warning, 19.01 seconds. The new file contributes **83 passed, 5 failed**.
All tracked byte hashes were identical before and after the process.

The original three queries return the following top card on memory, fresh SQLite
FTS, injected-product HTTP and disk-index HTTP. The direct parser also identifies
the same family without false absence. Every HTTP client closes.

| Query | Product | Selected SKU | Constraint |
| --- | --- | --- | --- |
| Microsoft Office Excel 2019 | group:162090 | 1550 | year: match |
| Microsoft Office Word 2019 | group:162037 | 1520 | year: match |
| Microsoft Office Outlook 2019 | group:162110 | 1580 | year: match |

Novel genuine controls cover all three 2021 application releases and native
`Microsoft Excel/Word/Outlook 2019` names without “Office”. Neutral synthetic
controls preserve version 5.1, 24-month term, complete historical identity,
exact-before-fuzzy priority, and support/mixed-year negatives. Missing 2099
releases, unknown editions, Office suites and Microsoft 365 cannot substitute
for the applications. Supported `без` exclusion passes with unchanged assertions.

## Active failures retained

Five new failures are the same query across parser/memory/FTS/injected HTTP/disk
HTTP: `Microsoft Office Word 2019 на 2 года кроме Microsoft Office Excel 2021`.
Expected: Word group162037; constraints year2019, duration24, exact Excel
exclusion, no unavailable identity; selected Word SKU year match and term unknown,
and no excluded Excel card.
Actual constraints: `{"year": 2019, "duration_months": 24,
"unavailable_identity": "microsoft office word 2019 кроме microsoft office excel 2021"}`;
intent unknown, entities empty. Existing negation grammar admits
`не/без/not/without` and does not recognize `кроме`. Lead message 5346 requires
preserving the original test and assertions and assigning a successor; no grammar
change or skip/xfail was made. The added `без` parameter passes separately.

Twenty inherited unavailable-identity spelling failures are independently
reproduced with exact original T1243 parser bytes (SHA-256
`2ba898cda845531048cb94318d0ba95f77b0fd4c0925fe3487ee3c1789a65d38`).
Its unchanged `tests/test_unavailable_identity_retrieval.py` result is
**400 passed, 20 failed**, 9.93 seconds. No baseline tests or assertions changed.
Representative expected/actual unavailable identities:

| Input | Expected | Actual on both base and repair |
| --- | --- | --- |
| microsfot 365 Business Premium | microsfot 365 business premium | microsoft 365 business premium |
| eNbula Workshop Pro Edition | enbula workshop pro edition | nebula workshop pro edition |
| oCbalt Ledger 2021 Home | ocbalt ledger 2021 home | cobalt ledger 2021 home |

The first case also fails with `new license for 7 users on 2 years`; purchase
clauses are absent from both expected and actual identity strings.
All twenty failures compare original versus corrected spelling, rather than
demonstrating loss of the requested year or acceptance of an absent identity.
Lead 5350 reserves contract adjudication to a separate successor.

Exact failing node IDs (no failures removed):

- `tests/test_office_application_year_identity.py::test_a2_native_identity_purchase_and_exclusion[parser-\u043a\u0440\u043e\u043c\u0435]`
- `tests/test_office_application_year_identity.py::test_a2_native_identity_purchase_and_exclusion[memory-\u043a\u0440\u043e\u043c\u0435]`
- `tests/test_office_application_year_identity.py::test_a2_native_identity_purchase_and_exclusion[fts-\u043a\u0440\u043e\u043c\u0435]`
- `tests/test_office_application_year_identity.py::test_a2_native_identity_purchase_and_exclusion[http-\u043a\u0440\u043e\u043c\u0435]`
- `tests/test_office_application_year_identity.py::test_a2_native_identity_purchase_and_exclusion[disk-http-\u043a\u0440\u043e\u043c\u0435]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_genuine_absent_identity_survives_retrieval[memory--microsfot 365 Business Premium]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_genuine_absent_identity_survives_retrieval[memory- new license for 7 users on 2 years-microsfot 365 Business Premium]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_genuine_absent_identity_survives_retrieval[sqlite--microsfot 365 Business Premium]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_genuine_absent_identity_survives_retrieval[sqlite- new license for 7 users on 2 years-microsfot 365 Business Premium]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-Pro Edition-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-Pro Edition-sqlite]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-Pro Edtion-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-Pro Edtion-sqlite]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-2021 Home-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-2021 Home-sqlite]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-2021-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Nebula Workshop-typo-2021-sqlite]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-Pro Edition-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-Pro Edition-sqlite]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-Pro Edtion-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-Pro Edtion-sqlite]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-2021 Home-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-2021 Home-sqlite]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-2021-memory]`
- `tests/test_unavailable_identity_retrieval.py::test_a1_a3_novel_sourced_family[Cobalt Ledger-typo-2021-sqlite]`

## Retained ignored artifacts

| Artifact under data/office-application-year-check | SHA-256 |
| --- | --- |
| final.log | `7a12fcbcf9428e90d260c0db21beac5a4680a51e191ecdbde3312b9c9e3823dc` |
| final-before.json and final-after.json | `9bd1e40783012deb3588b0a4f6e69c467a17f38e85b21233cb1712b307cbcaa3` |
| final-outcomes.json | `6798918cb7d171db911bcc6d38a721129eea844d3877194fa928a5ebdd46c99a` |
| baseline-adjacent.log | `b40d5798e57adc1eee73cbb2799515ea90191263f12273cf15c057b21ec05b98` |
| original-three-responses.json | `f55db790f4197c8ba1c360b69190fadd7d518ff41ae54caf577898566f83b63d` |

A1 evidence: the dedicated tiny genuine projection controls and captured complete
responses verify original group/SKU identity and truthful year status through
all five entry paths. Acceptance on the independently verified full catalogue
and the independent T1125 successor audit is **not verified**.

A2 evidence: 83 dedicated controls pass; five active exclusion regressions and
twenty inherited baseline spelling failures remain intact. Frozen source hashes
match. Complete 466 DEV paired response bodies and official no-regression quality
are **not verified**. Source hash preservation is not a quality measurement.

gap: Successor must implement кроме parsing while preserving all five active assertions.
gap: Independent owner must adjudicate the twenty inherited spelling expectations.
gap: Integrate reviewed T1244/T1243/current-main and completed rank/helper/API checkpoints under assigned ownership.
gap: Verify durable full catalogue, independent audit, complete 466 DEV paired bodies, official quality, canonical scripts/check.sh, and required actual-vendor/native review gates after admission.
