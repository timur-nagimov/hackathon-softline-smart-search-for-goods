# Query vocabulary and source register

Schema version: **1**. Curated on **2026-11-26** by **agent:A-1010**.
The checker is an automated agent, not a human approval or a claim about query logs.
These files provide query interpretation data for F2, not recommendation edges or licence entitlements.

## Consumer contract

Both YAML files have `schema_version: 1` and an `entries` list. Each row requires:

| Field | Meaning |
| --- | --- |
| `id` | Stable unique row identifier within the file. |
| `type` | `alias`, `slang`, `former_name`, or `successor`. |
| `source` | Query expression, or historical name for a directed historical edge. |
| `target` | Typed entity reference below. |
| `direction` | Always `source_to_target`; do not automatically reverse edges. |
| `source_url` | Public evidence URL or literal `catalog`. |
| `verified_on` | ISO date of the agent's evidence/design review, not publication date. |
| `verified_by` | Checker identity, with agent checks explicitly labelled. |
| `evidence_status` | One of the statuses below; never infer observed slang from a vendor identity page. |
| `scope` | Required boundary on interpretation; preserve it when consuming the row. |
| `note` | Explanation, source limitation, or ambiguity to expose to the user. |

Optional `mechanism` is `alias`, `transliteration`, or `normalization` for display explanations.
Consumers translate data `transliteration` to the architecture's runtime mechanism `translit`;
`slang`, `former_name`, and `successor` semantics come from `type`, not a generic alias label.
Optional `effective_on` is the documented transition date, independent of check date.
Intents may additionally specify `product_type`, `vendor`, `category_id`, and `product_keys` as
catalogue selection hints. Product keys are a list, not four fabricated equivalent products.

References approved for downstream consumers:

* `group:<id>` is a software product key from SPEC §1.2 / feed-profile §7. A group may mix versions;
  a match never removes explicit version, year, OS, count, term, edition or renewal constraints.
* `vendor:<canonical>` selects a vendor, never a single arbitrary SKU.
* `family:<canonical>` is a named product family. Resolve against catalogue product names and
  normalised vendor/category data; lack of a verified group ID is deliberate. A family reference
  does not assert catalogue stock or that every family member is equivalent.
* `category:<semantic-slug>` is an intent label, **not** a feed category ID. `intents.yaml`
  defines its selection hints. Only `category_id` is an actual feed ID (1033 here).

`aliases.yaml` holds names, variants, slang and history. `intents.yaml` defines category expressions
and the catalogue scopes used by generic slang. Match source expressions after casefold, ё→е,
separator and whitespace normalization. Match meaningful phrases rather than arbitrary substrings;
prefer longer exact names and retain original queries. Split/merged forms are proposed design
aliases grounded in named entities, not observed traffic. Keyboard conversion and fuzzy spelling
are algorithms, not knowledge rows. Their synthetic examples live only in tests.

`alias` expresses query interpretation within its scope, not universal legal/product equivalence.
`slang` can select a category or vendor. `former_name` follows an exact historical name within
the stated company/plan scope; prefer a surviving exact historical catalogue match and show the
rename separately. Do not rewrite historical SKU names. `successor` provides a labelled migration
candidate, never an alias expansion or automatic upgrade. Alternatives and compatibility belong
to `relations.yaml`, owned by the recommendation task. In particular FineReader/ContentReader,
Windows/Astra, and MaxPatrol EPP/SIEM/VM are not synonym pairs.

## Evidence statuses

| Status | What was checked |
| --- | --- |
| `official_observed` | Public official page read in this task supports the exact identity/transition. |
| `secondary_observed` | Public distributor page read in this task supports the exact company transition. |
| `catalog_documented` | Group/scope documented in supplied SPEC §1.2 and docs/spec/feed-profile.md §7; no independent full-feed verification claimed. |
| `brief_supplied` | Meaning explicitly requested by organiser/spec; no independent community observation claimed. |
| `proposed` | Agent-designed query interpretation; URL supports entity identity or supplied research, not observed spelling/usage. |

Proposed rows may be used in this prototype with their explanation; they must not be advertised as
verified customer vocabulary or measured frequency. No LLM-generated enrichment was promoted to
human-verified knowledge. `verified_on` on a proposed row means design review only.

## Sources consulted

Every URL used in an `aliases.yaml` / `intents.yaml` row is listed here; see the URL table in [Agent catalogue vendor aliases](#agent-catalogue-vendor-aliases-separate-sidecar) for the separate sidecar. Dates below are consultation/review dates, **2026-11-26**
unless a publication/effective date is explicitly stated. Only short facts are retained; no bulk
copies of forum posts or vendor documentation are redistributed.

| Source | Evidence and limitation |
| --- | --- |
| `catalog` — [SPEC](../SPEC.md) §1.2; [feed profile](../docs/spec/feed-profile.md) §7 | Supplied group IDs for ten organiser cases. `365`→Family and `max patrol`→EPP are scoped organiser preferences, not universal meanings. `/webinar/` is a legacy vendor route, not a product key. |
| [External knowledge](../docs/spec/external-knowledge.md) §1 | Supplied research distinguishes brief slang, observed community words and proposed spellings. Used to review design provenance, not as proof this agent read the original community posts. |
| https://help.mts-link.ru/article/19379 | Official page read: Webinar brand transitioned to МТС Линк effective 2023-10-19. Applies to Webinar Group products, not all MTS services. |
| https://mdaemon.com/pages/about-us | Official page read: MDaemon Technologies formerly Alt-N Technologies. Product pronunciation supports identity, not observed Russian spelling. |
| https://www.mont.ru/ru-ru/news/4657 | Distributor announcement read, published 2021-11-01: Russian company Акронис Инфозащита renamed 2021-10-18. Secondary evidence, not global Acronis rename. |
| https://www.microsoft.com/en-us/copilot/blog/2020/03/30/new-microsoft-365-offerings-small-and-medium-sized-businesses/ | Official announcement read, published 2020-03-30, changes effective 2020-04-21. Specific business/ProPlus plans changed names; many enterprise/education Office 365 plans did not. |
| https://learn.microsoft.com/en-us/entra/fundamentals/new-name | Official page read: Azure AD became Microsoft Entra ID; on-premises Active Directory and Azure AD B2C excluded. Service-plan display names changed 2023-10-01. |
| https://www.kaspersky.ru/downloads/standard | Official migration page read: Internet Security → Standard transition with mobile-platform limitations. Successor edge, not identity or universal licence entitlement. |
| https://cyberprotect.ru/blog/cyber-backup-start | Official article read, published 2026-10-02: Personal and Small Business capabilities consolidated into Start. Publication date is not asserted to be launch/effective date. |
| https://r7-office.ru/ | Official page read: Р7 office product portfolio. Proposed spacing alias does not select an edition or assert compatibility. |
| https://myoffice.ru/ | Official page read: МойОфис product portfolio. Proposed split form does not equate every product with a desktop suite. |
| https://cryptopro.ru/products/csp | Official product page read: CSP distinct from JCP/NGate; split brand spellings remain proposed normalization. |
| https://astralinux.ru/os/astra-linux-desktop/ | Entity identity supported by supplied external research S03; spelling variants are proposed. No fresh official-page verification claimed. |
| https://www.kaspersky.ru/small-business-security/small-office-security | Entity identity supported by supplied research S08; «каспер» is proposed vendor slang, not proof of a KSOS edition. |
| https://help.ptsecurity.com/ | Supplied research S21 documents distinct MaxPatrol products; fresh read timed out. No independent verification claimed. |
| https://npo-echelon.ru/scaner_vs/ | Supplied research S20 plus catalog group 46421 establish target; no fresh page verification claimed. |
| https://cyberprotect.ru/products/ | Supplied research S17 establishes current family identity; merged/spaced forms are proposed. |
| https://www.microsoft.com/en-us/microsoft-365 | Supplied research S07 establishes family identity. Generic Office 365 is ambiguous and is not a blanket rename. |

## Scope examples for consumers

* `антивирь` → antivirus category; `каспер` → Kaspersky vendor, edition unresolved.
* `офис на 12 человек` → office-suite task plus count=12; do not force a home/family plan.
* `УДАЛЁННЫЙ—ДОСТУП!` normalizes to the remote-access category expression; punctuation/ё
  normalization does not prove compatibility with any particular OS.
* `Webinar.ru` → МТС Линк with historical explanation; keep a historical product exact match.
* `офис 365` → Microsoft 365 family candidate, retain Office 365 plans and explicit constraints.
* `фыекф дштгч` → `astra linux` through keyboard conversion; no generated error in YAML.

Validation entry point: `uv run pytest tests/test_alias_data.py` (offline, no app imports).
Tests validate this data interface, not runtime ranking or full-feed membership. Consumers must
verify family resolution, constraint extraction and explanatory ranking through their own entry points.

## Rules antivirus spelling interpretations

Reviewed **2026-11-27** by **agent:A-1923** against the committed
[feed fixture](../tests/fixtures/feed_sample.xml) and its
[provenance](../tests/fixtures/feed_provenance.json). The already registered
https://store.softline.ru/drweb/ and https://store.softline.ru/kaspersky/ vendor URLs,
SKU `5314` (`group:4062`) and SKU `503646` (`group:3761`) establish the brand/vendor
identities described below. No fresh website observation or full-feed check is claimed.

The rules rows `drweb-brand`, `drweb-merged`, `drweb-cyrillic`, `drweb-russian-name`
map `Dr.Web`, `drweb`, `др веб`, `доктор веб` to `vendor:Доктор Веб`.
Rows `kaspersky-russian-name`, `kaspersky-genitive` map
`касперский`, `касперского` to `vendor:Лаборатория Касперского`.
These six directed alias records live in `intents.yaml`, loaded by the same
runtime vocabulary loader, so the frozen challenge's `aliases.yaml` source stays
byte-identical. Existing category intent records retain their category scopes.
The Russian surname forms are interpretations of the canonical vendor surname;
merged and Cyrillic spellings are agent-designed query interpretations. All six
rows use `proposed`: catalogue identity evidence does not establish observed customer
usage. Keyboard-layout errors and synthetic typos remain test inputs, resolved by the
existing algorithms, rather than verified vocabulary rows. Vendor interpretation
does not select an edition or override term, platform, licence or count requirements.
Broad Latin Kaspersky matching and its typo/layout forms require separate parser
precedence work: a short vendor alias must not override a longer product typo.
The composed query `drweb антивирус` also keeps the existing category order:
the brand/category composition currently accepts literal catalogue names only.

## Agent catalogue vendor aliases (separate sidecar)

[agent_vendor_aliases.yaml](agent_vendor_aliases.yaml) has its own `schema_version: 1` and
`entries` list for agent vendor identity matching. This section supplements the register;
the `aliases.yaml` / `intents.yaml` contract and historical consultation dates above remain unchanged.
Both rows have `type: alias`, `direction: source_to_target` and
`evidence_status: catalog_documented`. Here that status records review of the committed
[fixture](../tests/fixtures/feed_sample.xml), with its existing
[feed provenance](../tests/fixtures/feed_provenance.json), rather than a fresh website visit
or independent full-feed verification. The URLs below are the fixture's `vendorUrl` values.

| `id` | `source` → `target` | `source_url` | `product_key` | `sku` |
| --- | --- | --- | --- | --- |
| `kaspersky-catalog-vendor` | `Kaspersky` → `vendor:Лаборатория Касперского` | https://store.softline.ru/kaspersky/ | `group:3761` | `503646` |
| `drweb-catalog-vendor` | `Dr.Web` → `vendor:Доктор Веб` | https://store.softline.ru/drweb/ | `group:4062` | `5314` |

For each row, `catalog_reference: tests/fixtures/feed_sample.xml` and
`catalog_date: '2026-11-25 14:12'` identify the fixture and its catalogue timestamp, also
recorded as `source_date` in the provenance JSON. `verified_on: '2026-11-27'` dates the local
evidence review; `verified_by` is `agent:A-1617 (committed fixture vendor, vendorUrl and product brand review)`.
It does not update the 2026-11-26 website consultation dates above.

SKU `503646` has raw `vendor` = `«Лаборатория Касперского»` (outer guillemets removed by
catalogue vendor normalization) and a Kaspersky Small Office Security title. SKU `5314`
has `vendor` = `Доктор Веб` and a Dr.Web «Малый бизнес» title. These are identity evidence
references, not instructions to select these particular SKUs for every vendor query.
The Kaspersky row additionally has `morphological_forms: ['Касперский']`: the core Russian
lemma corroborates the complete surname token `Касперского` in the canonical vendor.
This is morphology evidence, not observed customer slang. Each row's `scope` and `note`
retain the exact catalogue boundary and supporting explanation.

The stored evidence is directed from `source` to `target`; the agent's `vendor_matches`
helper can compare either complete vendor form within that identity scope. Substrings,
an arbitrary matching URL, or extra company-name words do not establish another pair:
`Независимый Касперский Консалтинг` is not this Kaspersky vendor. These records establish
neither universal legal/product equivalence, current availability, licence entitlement,
nor equivalence of editions, versions, platforms or SKU conditions. They do not promote
the separate proposed `каспер` slang entry to verified customer vocabulary.

Read-only verification from the checkout root (offline; checks both pairs, local links,
fixture hash/rows/dates, documented fields and a non-pair through the real helper):

```bash
uv run --offline --no-sync python - <<'PY'
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml
from search.agent.tools import vendor_matches
from search.feed import normalize_vendor

register = Path('knowledge/sources.md')
section = register.read_text().split('## Agent catalogue vendor aliases (separate sidecar)', 1)[1]
for link in re.findall(r'\]\(([^)]+)\)', section):
    assert (register.parent / link).is_file(), link
data = yaml.safe_load(Path('knowledge/agent_vendor_aliases.yaml').read_text())
provenance = json.loads(Path('tests/fixtures/feed_provenance.json').read_text())
fixture = Path('tests/fixtures/feed_sample.xml')
assert hashlib.sha256(fixture.read_bytes()).hexdigest() == provenance['fixture_sha256']
root = ET.parse(fixture).getroot()
assert data['schema_version'] == 1 and len(data['entries']) == 2
for row in data['entries']:
    offer = root.find(f".//offer[@id='{row['sku']}']")
    assert offer is not None
    assert row['target'] == 'vendor:' + normalize_vendor(offer.findtext('vendor'))
    assert row['source_url'] == offer.findtext('vendorUrl')
    assert row['product_key'] == 'group:' + offer.get('group_id')
    assert row['catalog_reference'] == str(fixture)
    assert row['catalog_date'] == root.get('date') == provenance['source_date']
    assert row['direction'] == 'source_to_target'
    assert row['evidence_status'] == 'catalog_documented'
    for field in ('id', 'source', 'target', 'source_url', 'product_key', 'sku',
                  'catalog_date', 'verified_on', 'verified_by'):
        assert row[field] in section, field
    assert vendor_matches(offer.findtext('vendor'), row['source'])
    print(row['source'], '->', row['target'], row['sku'], row['catalog_date'])
assert not vendor_matches('Независимый Касперский Консалтинг', 'Kaspersky')
assert not vendor_matches('Unknown Vendor', 'Dr.Web', vendor_url='https://store.softline.ru/drweb/')
print('Local links, provenance, both pairs and non-pair limitations verified')
PY
```
