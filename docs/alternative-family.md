# Alternative family proposals

`search.alternative_family.resolve_alternative_families(query, understanding, products,
knowledge)` returns evidence-backed functional alternative **proposals**, without choosing
licences. It is independent of `recommend.py`. No shared entry point has been changed;
T-1237 owns integration after T-1233's exclusion work.

The accepted inputs are the original query string, its existing `QueryUnderstanding`
dataclass, a sequence of existing `Product` dataclasses, and this in-memory snapshot:

```python
from pathlib import Path

import yaml

from search.alternative_family import resolve_alternative_families
from search.knowledge import load_knowledge

# Construct once from the same knowledge generation used by the caller.
knowledge = {
    "aliases": load_knowledge(knowledge_directory),
    "relations": yaml.safe_load(
        (Path(knowledge_directory) / "relations.yaml").read_text(encoding="utf-8")
    ),
}
proposals = resolve_alternative_families(query, understanding, products, knowledge)
```

There is no existing `Knowledge` class. `KnowledgeSnapshot` is a typing-only description of
this wrapper around existing dictionaries. `load_knowledge` supplies a list of directed rows
from aliases/intents, **not** recommendation relations. `relations` is the complete parsed
`relations.yaml` mapping; the helper reads its `entries` list. It does not consume
`unavailable_source_alternatives` or task templates. It performs no loading, writes, clock
reads, network requests, catalogue scans outside the supplied products, or SKU selection.
Snapshot acquisition and freshness policy belong to the caller. Dates are validated as ISO
dates; there is no request-date substitution or claim of current verification.

Each proposal has exactly these fields:

| Field | Meaning |
| --- | --- |
| `source_family` | Typed sourced identity, for example `family:Microsoft Office` |
| `source_product_keys` | Existing catalogue keys anchoring this directed relation (currently one per proposal) |
| `target_product_key` | Existing catalogue key proposed for independent assessment |
| `relation` | Always `alternative` |
| `source`, `date`, `reason`, `caveat` | Original functional relation evidence |
| `evidence.family_alias` | Deep copy of the complete original vocabulary row |
| `evidence.alternative` | Deep copy of the complete original relation row |

The source keys identify the relation anchor. For an absent Office 2021 request,
`group:391338` anchors existing Office-to-МойОфис/Р7 edges; it does not identify an available
Office 2021 product or a selected replacement release. The original
`understanding.constraints.unavailable_identity`, entities and all other constraints remain
unchanged. The output makes no assertion about strict identity match, relevance, eligibility,
compatibility, stock, price, entitlement or selected SKU. Original evidence fields, including
their original qualifications/status, are retained inside `evidence`.

Resolution requires a complete normalized prefix from a sourced `alias` row targeting
`family:…`. Prefix spelling is exact after ordinary normalization: no year removal, fuzzy
family matching, or year-specific rules. The absent identity supplied by understanding is
used when present. Otherwise the query must be the complete alias or understanding must
already contain a real product entity in that family. A mismatched query/understanding pair
returns no proposals. This helper trusts the caller's interpretation of unavailable identity;
it does not independently establish absence, parse exclusions, or repair the request.

The longest matching sourced alias controls specificity. A longer named family without a
relation cannot borrow a shorter family's edges. Existing family membership rules reject
incidental mentions such as connectors/support products. Both endpoints must exist in the
supplied catalogue. Each edge must be an outgoing `alternative` with
`evidence_status: functional_alternative`, public HTTP(S) source URL, date, verifier, reason
and caveat. Aliases require their existing source/date/verifier/scope/note fields; accepted
statuses are `proposed`, `catalog_documented`, `official_observed`, and `brief_supplied`.
`proposed` vocabulary means a sourced identity interpretation, not observed query usage or
an upgraded verification status. `former_name`, `successor`, `compatible_with` and
`complements` are never traversed as aliases or functional alternatives. Reverse edges are
never inferred. Separate valid relation records retain separate proposals and evidence in
input order; callers may group them without discarding their provenance.

T-1237 must retain the original request when integrating this helper, apply exclusions and
purchase/platform terms with their polarity, choose the actual target SKU and validate its
metadata, then construct recommendation cards and explanations. A proposal alone never
authorizes displaying a suitable product or transferring a source licence's conditions.

Focused verification uses the real helper entry point:

```bash
.venv/bin/ruff check src/search/alternative_family.py tests/test_alternative_family.py
.venv/bin/python -m pytest tests/test_alternative_family.py -q
```

Tests use the genuine committed small feed for Office 2021, Office 2024 and generic Office;
invented Helio Ledger/Lumen Accounts rows are clearly labelled synthetic and never enter
verified knowledge. Controls cover a missing release/edition, unknown names, family digits,
wrong directions/types, missing evidence/endpoints/relations, incidental membership, longer
family specificity, detached nested evidence and input immutability. No full-feed measurement
or recommendation/API integration result is claimed by these checks.
