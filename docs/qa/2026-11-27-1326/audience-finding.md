# Business buyer shown an academic-only licence

Reproduction from the documented demo, on both the fixture and full catalogue:

1. Search `офис для коммерческой организации на 7 пользователей`.
2. The first result is `«Р7-Офис» для высших образовательных учреждений`,
   `product_key=group:222293`, selected SKU `267744`, section `По намерению`,
   `relevant=true`.
3. The selected SKU's catalogue parameter is `Тип организации: Академическая`;
   the source SKU name also explicitly says higher educational institutions.
   The response extracts only `users=7`, and the reason warns only that the user
   count is unknown. It does not reject the known academic eligibility mismatch.

`офис на 10 человек на линуксе` also puts that academic family first. The simpler
`офис для бизнеса` includes it in the top four. The control
`Р7-Офис для юридических лиц` returns the legal-entity family first, so a suitable
family is present in this catalogue.

The explicit commercial-organisation query and `офис для ООО на 7 пользователей`
were rechecked after the final main merge in the
[post-merge real browser walk](post-merge-observations.json), with own-01/own-02
screenshots. The earlier fixture/full walk used
`офис для небольшой компании на 7 пользователей` and produced the same first SKU.

See [real HTTP response projections](audience-probes.json), [probe output](audience-probes.log),
the fixture `own-04` and full `own-04` screenshots, and the `task-01` screenshots.
These are deliberately authored QA queries, not customer records.
The projection preserves the top four cards, their selected SKU and source
parameters; unrelated sibling SKU arrays and pictures are omitted.

SPEC §0 prohibits unsuitable products and identifies the main buyer as a legal
entity; F2/F4 require retaining and checking the requested purchase conditions.
This finding concerns a known customer-eligibility restriction from the feed,
independently of the already tracked unknown seat count or platform proof.
Open-task board review found no owner for academic-versus-commercial eligibility:
T-1435 concerns unknown hard constraints in exact sections, T-1582 functional
Office alternatives, T-1625 platform proof, and T-1457 orchestration of the existing
verifier. The existing verifier/ranker have no organisation-eligibility check.
