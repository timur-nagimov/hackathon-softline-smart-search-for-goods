# Optional synthetic B2B context

`search.context.apply_context(response: dict, products: Sequence[Product],
profile: dict | None = None) -> dict` is a postprocessing step after search and
recommendation assembly. T-1217 owns API/UI wiring; this module needs no API changes.
It never calls retrieval or adds products. Call it once on the original response.

`None` returns a deeply independent, semantically equal snapshot with no new fields.
Profiles must contain `schema_version: 1`, nonempty `id` and `label`, and
`synthetic: true`. Only optional `preferred_os: [str]`, `users: int`, and
`devices: int` are accepted; counts must be positive integers (not booleans).
Unknown fields, including histories, orders, margin or popularity, raise ValueError.
OS values use the rank vocabulary: Windows, Linux, Astra Linux, macOS, Android,
РЕД ОС. Multiple OS values mean all listed platforms, following rank semantics.
The shipped profiles come from `search.context.load_profiles()`, which maps the agent's
`knowledge/agent_profiles.yaml` (gov, smb, enterprise; see demo-context.md); they are
fictional procurement scenarios, not customer observations.

Explicit `understanding.constraints.os/users/devices` override the corresponding
profile fields even when they agree. Context uses only missing preferences. It
does not reinterpret the raw query. Users and devices remain distinct dimensions.

The result adds `context` with `profile_id`, `label`, `synthetic: true`,
`applied_preferences` (constraint-key/value mapping: os/users/devices),
`ignored_preferences` (constraint-key to `{value, reason: "explicit_query"}`),
and `limits` (human-readable strings). Applied means evaluated, not proven suitable.
Each existing result/recommendation gets `context_status` (key to match, conflict,
or unknown), `context_explanation` (Russian text explicitly naming synthetic context),
and `context_evidence` (empty, or catalogue source, product key, selected SKU,
original SKU name/description/ordered parameters). No source date is invented.

This version keeps the selected SKU and all existing fields unchanged, including
price, URL, variants, explanation, badges, relation and source. It reuses
`search.rank._constraint_status` against the selected catalogue Variant; a missing
or inconsistent catalogue/listed-SKU binding yields unknown. A matching parameter
describes catalogue evidence, not certified compatibility. Missing metadata cannot
prove a match, and conflicts remain conflicts.

Capacity evidence follows the shared rank validator: independent exact device
counts are separate assertions, not the endpoints of an inferred range. For
example, repeated `К-во узлов` values 5 and 50 cannot confirm a preference for 20
devices. An explicit 5–50 interval can confirm 20; exact 5 conflicts; missing
capacity remains unknown. Conflicting assertions cannot earn a positive context
explanation or outrank an otherwise equivalent card with supported capacity.

Only adjacent cards with identical query relevance signatures can swap positions.
The signature includes section, relevant flag, relation, explicit constraint status,
and all score components except stock/known-price contributions. Thus query identity,
retrieval evidence and hard constraints retain their precedence. Within each such
group, fewer conflicting preferences and then fewer unknown preferences rank first;
ties preserve original order. Results and recommendations are handled independently.
Search scores keep their original meaning; context does not rewrite scores.

Limitations: no alternate SKU selection, no new candidates, no stock/price or
commercial claims inferred from a profile, no real customer data. A profile may
leave order unchanged when SKU evidence is missing, all cards agree, or query
relevance groups differ. HTTP error handling and profile selection belong to the
integration task; invalid profiles raise ValueError before modifying anything.

Validation: `PYTHONHASHSEED=0 uv run --offline --no-sync pytest tests/test_context.py`
exercises real feed/knowledge-backed search plus explicitly synthetic controlled
catalogues. Controls cover independent repeated counts, punctuated source ranges
contradicted by exact counts, and unselected sibling SKUs whose evidence cannot
prove suitability of the selected SKU. Both result and recommendation annotations
use the same shared validator; no alternate capacity parser is maintained here.
