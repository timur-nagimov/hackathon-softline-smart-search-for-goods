# Free-form B2B agent evaluation, v2

This is a new synthetic evaluation set, not observed customer demand. Its 60 queries cover
negation (10), compound requirements and known defects (15), business tasks (15), absent
identities (10), and comparisons (10). They were authored in commit ef7a1ca before catalogue
labelling. Original queries and labels were written before any agent output was inspected.
Neither agent nor rules search was invoked or its output inspected to select original labels.
The six defect queries were supplied by the task contract; their prior failure descriptions are not new
measurements. No quality or agent-over-rules improvement is claimed here.

Version 2 corrects the rejected S-1350 submission following review T-1471: Kaspersky-powered
families sold under other vendors are explicitly excluded, all labelled DEPO models are
deduplicated, and misclassified DEPO workstations are excluded. Schema version 2 changes
`deduplicate_model` (nullable string) to `deduplicate_models` (nullable list of canonical strings).
The exact submitted v1 CSV, README, catalogue labels and manifest remain under `v1/`.
The active root manifest records the SHA-256 of that parent manifest and the correction rationale.
The review disclosed rules output for dev query b2b-001 only; no test output was inspected.
These are disclosed catalogue/rule corrections, not tuning on test results. All 60 authored
id/query/category/intent values and the 25/35 split remain unchanged. A-1590 authored the
original labels; A-1598 made these review corrections, as recorded in the manifest.

## Catalogue provenance and labelling

Acquisition: `bash scripts/fetch_data.sh`, using the documented Google Drive source, into a
regular consumer-owned ignored `data/feed.xml` on 2026-11-27. The validated original catalogue
is dated 2026-11-25. Independently expected and observed SHA-256:
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
The independent expectation comes from `docs/data-handoff.md`; no other worker's workspace
or index is used. Only raw catalogue records are inspected, with `search.feed.parse_feed`.

Labels identify product families, not SKUs: software `group:<group_id>`, hardware
`url:<original offer URL>`. For each query we read the business purpose, map it to catalogue
names/categories, and inspect variants when an edition/version is named. `catalogue_labels.json`
records each labelled family's actual name, vendor, example SKU/URL and source hash, allowing
offline review without committing the full feed. Examples establish identity/existence;
they do not assert that that example SKU satisfies every query constraint. Each non-fixture
key is explicitly listed in the row's `full_catalogue_only_keys`. Those rows require the
full catalogue for quality measurement. No invented fixture product or relabelled family
is substituted. Labels are conservative, non-exhaustive acceptable sets. An unlabelled
family is unknown for hit/analog scoring, not automatically incorrect or unsuitable.
Report this unknown count separately; independently apply all unsuitable rules to it.
The manifest explicitly marks judgments partial and names broad rows b2b-010/032/058
(scanners), b2b-038/046 (mail), b2b-049 (backup) and b2b-036 (NAS). Their lists are examples
of acceptable families, not exhaustive relevance ground truth.

`acceptable_product_keys` is a JSON list of alternatives for a correct exact family hit;
`acceptable_analog_keys` is a disjoint JSON list of reasonable alternatives, requiring an
honest alternative section and a caveat. An analog is never an exact hit. For comparisons,
either named family is a correct family hit; showing both should be reported separately.
Task labels describe the primary solution, not every possible bundle item. Absent queries
have no exact keys and explicitly request replacement; their invented year/edition is
absent in the inspected snapshot. A real family's older release is an analog only.
Explicit capacity, OS and commercial constraints still require selected-SKU verification;
a family label never certifies a SKU. Unknown evidence must not be counted as a match.

## Machine-readable unsuitable rules, schema version 2

CSV cells containing lists/objects use JSON, not delimiter splitting. `unsuitable_rules`
has the same typed fields in every row. The evaluator must apply these rules to **every top-4 card**,
including fallback, analog and upsell sections. There is no section-based exemption.
The evaluator implementation is a downstream task; this change supplies the frozen data
contract and its tests, without changing shared application/evaluation code.

- `excluded_vendor_patterns`: case-insensitive Python regex search of the raw and normalized
  vendor. A match rejects a card globally. `exclude_product_keys` rejects exact identities,
  including Kaspersky-powered families group:34031, group:65615 and group:123659 under
  other vendors for b2b-001/002; a vendor-only exclusion is insufficient for those queries.
- `required_product_type`: exact Product.product_type match. `require_complete_server`
  requires a full server: Rack/microserver category AND an actual server product name,
  excluding workstation, chassis and option identities. DEPO Race ST918/ST948 are
  workstations misclassified in Rack-серверы and are explicitly excluded by key.
- `base_licence_not_add_on`: applies to software cards; it has no effect on hardware.
  True rejects selected support-only, training, additional-user,
  additional-channel/connection, upgrade-only or other add-on SKUs sold without a base
  entitlement. A valid base renewal is allowed when renewal is requested. Check selected
  SKU name, description and licence parameters, not just the family's display name.
- `required_edition`, `required_platform`, `required_version`: conjunctive requirements
  on the selected SKU (case-insensitive normalized canonical names). An empty list imposes
  no requirement. Version/year must match whole tokens, never substring `2019` in `20190`.
  Platform `Linux` includes explicitly supported Linux distributions; `Astra Linux` requires
  that distribution or dated compatibility evidence, not merely a generic Linux mention.
- `license_type`: `new`, `renewal`, `perpetual`, or null. `duration_months` requires that
  purchased term. `users` and `devices` are required licensed capacities (greater capacity
  is allowed only when the sold SKU covers the stated quantity). Null imposes no constraint.
- `budget_rub`: total selected licence cost in RUB, inclusive of the required quantity;
  unknown price, foreign currency or an unpriced quantity cannot satisfy a budget cap.
- `deduplicate_models`: null or a nonempty list of canonical model strings. Match each
  string case-insensitively in the product name with whole-token boundaries and whitespace
  normalized. Collapse all matching configurations into one family per model before
  counting four results; distinct SKU URLs do not make distinct server model families.
  Server rows list every labelled DEPO model, including 3470E2A, 3470S2A and 3470Z1A.
  Three S2A configurations plus one E2A therefore count as two families, not four.
- `absent_identity`: null or the requested unavailable identity. Reject an exact-match
  claim for that identity. Do not apply its nonexistent version to honestly labelled
  replacements; those rows intentionally have no `required_version` constraint.

`rule_evidence.json` records source catalogue identities for the five explicit exclusions,
exact product-key membership of all six model groups, and the edition aliases below with
genuine SKU names and URLs. Its catalogue hash matches this snapshot. Edition canonicalisation
must recognize these source-witnessed terms case-insensitively:

| Canonical edition | Selected-SKU evidence aliases |
| --- | --- |
| workstation | рабочее место (411620); рабочем месте (410137) |
| server | на сервере (25267) |
| Home and Business | для дома и бизнеса (473582) |
| Special Edition | Special Edition (482091) |
| EPP | Endpoint Protection Platform (531243) |

Aliases normalize evidence; they do not establish absent entitlement or compatibility.
The Special Edition spelling witness is a support SKU, and the EPP witness a renewal;
neither establishes a new base entitlement.
Negated aliases and support/add-on wording cannot certify a base licence.

Rules are strict and global. An unknown value is a failed suitability verification, not
permission to fill four cards. If fewer than four verified distinct families are available,
report the shortage and the four-card failure separately; do not weaken constraints or
invent catalogue products. Hit@1 and analog success must be reported separately from the
zero-unsuitable metric. This set does not guarantee that every strict request has four
eligible families in the snapshot. That is a product/catalogue limitation to expose.

## Split, hashes and use

`manifest.json` freezes the split by ID alone:
`int(sha256(id UTF-8).hexdigest(), 16) % 100 < 40` selects dev, otherwise test.
The explicit ID lists are sorted: 25 dev and 35 test queries. Hashing does not depend on row
ordering or search output.
The manifest records SHA-256 of queries.csv, README.md, catalogue_labels.json and rule_evidence.json. It cannot
hash itself without a circular definition; its committed Git blob is the manifest's identity.

Use only dev IDs for prompt, parser, rule or verifier tuning. Nobody tunes on test. Test
queries, labels, rules and split are frozen at submission. Seeing this authored corpus is
not a held-out evaluation; do not send test failures to implementation owners as tuning
examples. Any future corrections require a new version with a disclosed reason, never a
silent rewrite. This disclosed revision changes only the reviewed rules and their note;
other frozen evaluation assets remain unchanged.

Coverage limitations remain visible: the hash split places only two negation queries in
dev; absent-category queries use synthetic future versions/editions. Do not rebalance the
split or rewrite those queries to improve results. Report category-level and absent-identity
metrics separately, including the genuine missing identities noted in other categories.

Validation (offline, no model and no search calls):

```sh
uv run --offline --no-sync pytest -q tests/test_agent_b2b_set.py
```

Downstream integration must load this schema, resolve `selected_sku` against the same full
catalogue, apply all rules to all four cards, deduplicate model families, and compare agent
against rules on the fixed split. No benchmark result or compatibility claim is supplied
by this data-only task.
