# Catalog order and unambiguous identity

This audit uses public `understand`, `search`, and `suggest` calls. It changes
only tests and this note; it does not tune production dictionaries or access
frozen evaluation queries. Synthetic rows are explicitly marked `synthetic:`;
they are controls, never evidence about actual inventory or performance.

Reproduce from the checkout:

```bash
uv run --offline --no-sync pytest -q tests/test_identity_permutation_boundaries.py
bash scripts/check.sh
```

Use the current pytest collected/passed/failed counts and exit status to judge
a rerun. This note is a dated manual observation, not a generated success report.
An empty selection (pytest exit 5), interrupted run, or any failing test provides
no current success evidence and must not inherit the historical result below.

## Coverage and oracle

The oracle is the independently selected requested key and literal constraints,
not whichever product happens to win the first ordering. Five-product catalogs
use original and reversed orders plus independent shuffles from seeds 17, 83,
211, and 997, deduplicated by index order. Catalogs of at most three products
exhaust every permutation. A generator control checks reproducibility,
nonempty coverage and product membership.

| Acceptance | Controls and assertions |
| --- | --- |
| A1 | Eight novel full identities: Velora Ledger, Neroli Archive, Caldera Telemetry, Saffron Gateway, Lunaris Studio, Juniper Signal, Marigold Console, Quartz Relay. Each faces a shorter product, a vendor named after the requested product, an incidental connector, and server hardware. Understanding must emit exactly the intended key; search and full-name suggestions must put that key first. Version 7.3, year 2027, nine users and 24 months must remain extracted in understanding and search. |
| A1 genuine | Unchanged feed_sample.xml subsets: анидеск→306539 and сканер-вс→46421 use existing sourced one-target aliases; full Программа КриптоПро CSP 5.0→22268 and MDaemon Messaging Server→16940 test names. Alias evidence must survive. Each subset includes genuine software and incidental-platform distractors. |
| A2 | Missing Common/Education editions of synthetic Velora Archive, each literal and wrong-layout, face Special Edition and shorter Archive. Neither product may become a strict identity or suggestion. Version/year/users/term/edition constraints survive. Adding the requested edition back must resolve it through all three entry points under every permutation: these are recognition-positive counterfactuals. |
| A2 additional | Transliterated and typo-shaped unavailable names remain non-strict; these two extra negatives are not claimed as successful correction recognition. Genuine Astra Linux Common Edition, literal and wrong-layout, stays unavailable against Special Edition plus two genuine distractors, with all purchase constraints preserved. |

Suggestion calls use the complete identity without purchase clauses. Suggestion
cards do not expose a constraint schema, so constraint extraction is asserted
on understanding/search. SKU selection correctness is owned by the separate
variant audit; this audit does not treat product-name constraints as SKU proof.

Broad family organiser preferences, equally relevant names, arbitrary short
prefix target presence, fallback ordering and rankings among alternatives are
deliberately outside the invariant. An unavailable query can still return
honestly labelled fallback cards. Inventory unavailability here means the
requested edition is absent, not an available flag on an existing SKU.

## Dated observations, 2026-11-26

Initial development run: 16 passed and one failed. The failure was independent
of order: `suggest('КриптоПро CSP 5.0', [p])` returned no product for genuine
fixture `group:22268`, whose full name is `Программа КриптоПро CSP 5.0`.
Understanding and search resolved the shorter query correctly. Full canonical
suggestion resolved it too. This is a smallest singleton witness, so there is no
smaller catalog/order witness. It is a suggestion recall gap, not ambiguous
ties or identity displacement. The short-form observation remains tested
separately and is not counted as A1 identity success.

Lead message #1771 assigned this gap to T-1149 A3 (general resolved-identity
retrieval, including the catalog-only Программа prefix). No source fix is made
here. This differs from T-1105 suite/plan specificity, T-1107 switch scope, and
T-1123 numeric SKU identity evidence; none is duplicated as a new finding.

Final focused and full-suite observations are recorded in the task submission.
These bounded fixtures do not establish full-catalog quality or latency.
