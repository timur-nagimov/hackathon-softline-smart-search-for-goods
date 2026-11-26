# Source capacity evidence

`search.capacity_evidence.capacity_status(requested, *, kind, params=(),
title='', description='') -> str` evaluates the original selected SKU fields.
`kind` is `users` or `devices`; `params` is the original ordered sequence of
parameter mappings, including repeated names and units. The helper returns
`match`, `conflict` or `unknown`, without modifying any input. Invalid requested
counts return `unknown`; an unsupported dimension raises `ValueError`.

Positive integer assertions intersect, as in the existing `rank._capacity`
contract documented in [repeated-capacity-evidence.md](repeated-capacity-evidence.md).
Two exact assertions of 5 and 50 conflict for every requested count. An explicit
`5–50` range can support 20. English `from 5 to 50` / `5 through 50` also
explicitly name both endpoints. Repeated overlapping ranges intersect; disjoint
ranges conflict. A field ending in `до`, or a value such as `до 31`, preserves
the inclusive upper bound starting at 1. Parameter units must belong to the
requested dimension (or `шт`); unknown physical units do not prove capacity.
Raw decimal, signed and fractional fragments never become integer suffixes.
Empty, zero and unbounded placeholders do not establish a positive count.

Titles and descriptions retain explicit count-first statements and noun-first
ranges, including punctuation between the characteristic and its range.
Original inflected title units and the combined `ПК, мобильных устройств,
пользователей` phrase remain supported. The reader keeps numeric punctuation
intact, rather than normalizing a negative sign or decimal separator away.

Bounded RU/EN source clauses carry polarity. For example, `не10пользователей`,
`not 5 devices`, and `Не поддерживает пользователей: от 7 до 17` explicitly
exclude their named points. The excluded point yields `conflict`, including
when another parameter claims that point. An exclusion does not prove any
other capacity: the unsupported range alone yields `unknown` for 19. A separate
positive range may establish 19, provided no other evidence contradicts it.
Repeated assertions, title-versus-parameter contradictions and source order
cannot suppress an explicit exclusion. Negative parameter names and values
receive the same checks after the dimension and unit guards.

Clause punctuation and contrast words bound negation. Punctuation inside an
assertion remains part of the assertion, preserving legacy description forms
such as `users; от 7 до 17`. A separate `not 13 users; 19 users` clause rejects
13 and supports 19. `not only` / `не только` retain the ordinary positive
assertion. Questions, uncertain negation, double negation and unrecognized
compact negative syntax cannot establish suitability, even if another source
contains the requested positive count. Explicit conflicting evidence still
takes precedence over uncertainty.

This is a bounded evidence reader, not a natural-language entailment system.
Unrecognized capacity forms remain unknown; the helper never interprets the
buyer's query, consults a vendor allowlist or infers a positive count from the
complement of an exclusion. It has no runtime dependency on `rank`.

T-1416 adds only this helper, its synthetic tests and this document. T-1417 owns
integration into the shared ranking/SKU validator after duration integration.
No ranking, API, context, parser, models or original catalogue files change here.

Focused validation: `uv run --offline --no-sync pytest -q
tests/test_capacity_evidence.py` passes 322 cases. The corresponding focused
ruff check passes. These are synthetic evidence controls, not catalogue,
retrieval-metric or latency measurements. Canonical check results are recorded
in the task submission after serial admission.
