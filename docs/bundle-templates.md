# B2B bundle templates

`knowledge/bundle_templates.yaml` is the version 1 data interface consumed by
T-1455's `search.agent.bundle.build_bundle`. It contains exactly five task plans:
`workplace`, `signing`, `remote_access`, `backup_storage`,
`vulnerability_protection`. These are proposed workflows, not measured baskets.

Each template has `id`, `title`, `trigger_categories: list[str]`,
`applicability_limits: str`, and `roles: list[object]`. Each role has `role: str`
(Russian display label), `product_keys: list[str]` (ordered alternative candidates),
`why_together: str`, `source: str` (HTTPS URL), `date: str` (ISO review date),
`compatibility: check_required | verified`, and `caveat: str`.
Category triggers are semantic task/category hints, not feed category IDs or
free-text substring rules. The consumer resolves them alongside the anchor and
task intent. A trigger alone does not prove that a component suits a customer.

Choose at most one suitable product per role; candidates within the office role
are alternatives. Preserve explicit version, platform, term, count, exclusions
and new/renewal rights when selecting an actual SKU. Skip a role if its key is
absent, all vendors are excluded, stock is unavailable, a SKU conflicts, or no
eligible licence exists. Missing metadata must remain unverified and must never
be presented as a satisfied requirement. Deduplicate anchors and selected keys.
Do not fabricate a missing product to complete the plan. Product count and
compatibility are independent of the number of roles in this file.

All current roles are `check_required`. Display their reasons together with
the caveats and template limits under “Может понадобиться для задачи”. A product
page establishes a function, not a certificate for the selected configuration.
Neither a shared vendor nor a family name justifies a compatibility badge.
No popularity, sales history, promotion or price advantage is asserted here.
The consumer alone applies `badges.py` to a selected SKU's commercial evidence.

## Sources and catalogue provenance

This curation reuses the dated official-page reviews in
[relations.yaml](../knowledge/relations.yaml),
[sources.md](../knowledge/sources.md), and
[recommendation evidence](recommendation-evidence.md), plus the supplied research
[external knowledge §3.2](spec/external-knowledge.md). The date `2026-11-26`
means the inherited source review date, not a new retrieval or publication date.
Agent A-1602 assembled the templates from those records. No fresh online
verification is claimed. Reasons describe proposed tasks within those sources'
limits. The office role's primary source supports МойОфис; its caveat cites the
separate inherited Р7 source for the second candidate.

Every key resolves to actual offers in the committed
[feed fixture](../tests/fixtures/feed_sample.xml), not just a category leaf.
There are **no full-only identities**. The genuine fixture and its source hashes
are recorded in [feed provenance](../tests/fixtures/feed_provenance.json).
The inherited full-feed SHA-256 is
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`;
this task does not claim a new independent full-feed verification.

| Key | Catalogue identity / task use |
| --- | --- |
| group:121231 | Astra Linux Special Edition / workplace base |
| group:22268 | КриптоПро CSP 5.0 / cryptographic protection for signing; group also has 4.0 SKUs |
| group:344604 | МойОфис Стандартный 3 / documents |
| group:222227 | Р7-Офис для юридических лиц / alternative documents candidate |
| group:173614 | Кибер Бэкап Стандартная редакция / backup |
| group:360667 | RuDesktop / remote support |
| group:37267 | Рутокен ЭЦП / signing key carrier |
| group:3761 | Kaspersky Small Office Security / supported small-office endpoints |
| group:412674 | Кибер Хранилище / storage target candidate |
| group:46421 | Эшелон СКАНЕР-ВС / vulnerability scanning |
| group:437421 | MaxPatrol EPP / endpoint protection; fixture SKUs are renewals |

## Applicability limits and omitted roles

The Astra kit includes an optional **СЗИ** role specifically scoped to CSP as
cryptographic protection when signing is needed. CSP is neither general protection
against unauthorized access nor a VPN. A request for either must skip this role.
The kit includes backup, office and remote access. It deliberately omits an
antivirus role: existing verified relation evidence covers KSOS for Windows/macOS,
not Astra. Fixture Dr.Web Desktop SKU 5317 explicitly lists Windows; Enterprise
SKU 532989 is Windows distribution media. A family label is insufficient to
invent a Linux licence. Add antivirus only after a real suitable candidate and
dated source evidence are curated. Likewise do not add a general SZI product
whose actual catalogue membership and intended function have not been verified.

The [existing configuration audit](audits/catalogue-compatibility-source/findings.json)
also leaves Astra/CSP and Astra/office pairs unverified: update/build, selected
SKU entitlement and security-mode limitations remain material. Therefore even
these candidate pairs retain `check_required`.

Novel applicability example: “удалённая поддержка офиса на Astra, без Kaspersky”.
RuDesktop may be considered subject to its platform/licence checks. The KSOS
protection role is skipped for both the platform limit and vendor exclusion;
do not substitute an unrelated Windows antivirus or duplicate RuDesktop.
Another limit is “новая защита после сканирования”: fixture EPP renewals cannot
satisfy a new licence request, so the EPP role must be skipped.

Run `uv run --offline --no-sync pytest tests/test_bundle_templates.py` to load
the actual YAML, validate fixture membership/evidence and exercise corrupted
copies. Runtime selection and SKU checks belong to T-1455's tests.
