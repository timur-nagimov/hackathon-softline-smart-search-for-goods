# Suggestion snapshot independence audit — T-1063

Audited 2026-11-26 against main `4a35142223529e995d4262f1b44458272e6f9e7d`.
Scope: SPEC F5 / AC-8 correctness, task A1–A2. No new actionable defect found.
Only the owned regression file and this note were changed; no wiring required.

Existing coverage was inspected first in `tests/test_suggest.py`: genuine grouped
prefixes and card payload selection, empty/limited queries, exact versus fuzzy
precedence, cached response independence, scoped historical identities, unavailable
VM/SIEM guards, semantic categories, image fallback and selected currency. Agflow
suggestion task/message history also identifies the already fixed missing-VM fuzzy
rewrite (T-1011). This audit does not report that finding again.

The added tests call public `search.suggest.suggest` and assert returned results;
they never inspect cache keys, patch internals or clear caches between requests.

| Added case | Novel control and observed result |
| --- | --- |
| Equal cardinality, disjoint identities | Two two-product snapshots share names and query vocabulary but have different keys, categories, prices, URLs and images. Six alternating calls return only the supplied snapshot's keys and payloads. |
| Equal cardinality, repeated identities | The same two keys exist in both snapshots, with different SKU URLs/prices/images/categories. Known price becomes null, and variant image becomes product-image fallback. Each response retains its own snapshot values. |
| First letter, prefix, transposition | Both controls above run with `n`, `nebu`, and novel synthetic typo `nebual`. Older retained responses are rechecked after interleaving. |
| Repeated products | Each list or tuple repeats the same Product object three times. Alternation with another snapshot retaining that key returns exactly one card, one query, and one category, with the current payload. |
| Genuine fixture subsets | Unmodified Astra/AnyDesk and CryptoPro/Kaspersky rows form two equally sized subsets. Interleaved Cyrillic aliases, prefix and keyboard-layout requests return the expected identities and genuine SKU price/URL/image combinations. |
| Explicit identity availability transition | Synthetic VM-only and EPP-only one-product snapshots alternate. `max patrol vm` returns VM where present and entirely empty groups where absent; it never substitutes EPP as a correction. This adds the state transition missing from existing static absent-identity coverage. |

`tests/fixtures/feed_sample.xml` is the existing genuine extracted feed fixture,
with provenance in `tests/fixtures/feed_provenance.json` (source SHA-256
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`).
The fixture subsets preserve every selected product field. Nebula and MaxPatrol
control objects, their prices, and all `example.test` URLs/images are explicitly
synthetic, including where they use genuine knowledge aliases. These controls are
neither measured catalogue quality nor website evidence. No latency target or
full-index benchmark is claimed. Requests are sequentially interleaved; this is
not a concurrent thread-safety audit. In-place mutation is outside the documented
snapshot usage; replacements are separate sequences.

Reproduce all added public-entry cases:

```sh
uv run --offline --no-sync pytest -q tests/test_suggest_snapshot_isolation.py
```

Observed: **10 passed**. A standalone public-entry probe also passed without pytest:

```sh
uv run --offline --no-sync python -c 'from search.models import Product, Variant
from search.suggest import suggest
a = [Product("synthetic:shared", "Nebula Suite", variants=[Variant("A", "A", "https://example.test/A", price=11, picture="https://example.test/A.png")])]
b = [Product("synthetic:shared", "Nebula Suite", variants=[Variant("B", "B", "https://example.test/B", price=None, picture="https://example.test/B.png")])]
for snapshot in (a, b, a, b):
    card = suggest("nebual", snapshot)["products"][0]
    expected = snapshot[0].variants[0]
    assert (card["price"], card["url"], card["picture"]) == (expected.price, expected.url, expected.picture)
    print(card["product_key"], card["price"], card["url"], card["picture"], card["mechanism"])'
```

Observed four rows: A / 11, B / None, A / 11, B / None, each with its
corresponding URL/image and `typo` mechanism. No server was started.

Final integration: `git fetch origin main` then `git merge origin/main` reported
already up to date. `bash scripts/check.sh` passed ruff and all **604 tests**.
Whole authored diff reviewed against the task contract; no product/shared files,
frozen corpus, generated measurement artifact or check script changed.

Actionable defects: none; no fix handoff required. Full-catalogue latency and HTTP
integration remain outside this audit and require their owners' separate evidence.
