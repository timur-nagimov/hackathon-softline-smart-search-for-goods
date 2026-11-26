# Negative source capacity audit (T-1410)

The product falsely confirms explicitly negated seat and device counts. This is a
synthetic audit of source polarity, not an original-feed observation or a catalogue
quality measurement. No production code, frozen labels, shared interfaces or source
feed bytes changed.

Audited source: `ab5141a4559901e5c89a83eb837e9988637c30d8` on R1002
(`10.211.59.139-vpn.dhcp.yndx.net`). Exact module SHA-256 values, full raw Product
and Variant dictionaries, ordered repeated parameters, positive queries, profiles,
complete actual responses and explicit expected outputs are in
[observations.json](observations.json). Each case also records its independent
rationale. All fixture URLs use `example.test`; all fixtures are explicitly synthetic.

Immutable evidence commit: `1b79436de04aff982dfcf9664b64614facf1152a`.
Artifact SHA-256: `333c5b255d24f26d1edb49e9a651d79a03d24b0b9e6fe89b7ab774872d3d84bb`.
Strict test SHA-256: `3049b1aeca802b57d3b3c1c7af728fb8c74d76d8697a501af7fbccfac637662b`.

## Evidence

The strict pytest module covers 22 cases through three public paths:

- `search(query, products)` with a positive count request;
- FastAPI `GET /search?q=...`, then `GET /variant-badges` for the actual requested
  SKU with the same positive `q` (cached interpretation path);
- `apply_context` on a real broad search response with a synthetic positive count
  preference. Explicit query constraints are absent in this path.

| Independently justified witness | Count | Search / selection / context | Expected |
| --- | --- | --- | --- |
| Title `не 10 пользователей` | users 10 | match / match / match | conflict or unknown |
| Title `not 17 users` | users 17 | match / match / match | conflict or unknown |
| Title `not 5 devices` | devices 5 | match / match / match | conflict or unknown |
| Title `не 23 устройства` | devices 23 | match / match / match | conflict or unknown |
| Description `Не поддерживает пользователей: от 7 до 17` | users 13 | match / match / match | conflict or unknown |
| Description `Не поддерживает устройств: от 7 до 17` | devices 11 | match / match / match | conflict or unknown |
| Negative title versus positive upper-bound parameter | users 13 | match / match / match | conflict or unknown |
| Negative title versus repeated agreeing exact parameters | devices 11 | match / match / match | conflict or unknown |
| Negative title with customer type and unknown seat parameter | users 19 | match / match / match | conflict or unknown |
| Cheap `not 17 users` alongside independently positive `17 users` | users 17 | wrong SKU / match / match | positive SKU in search; no confirmation of negative SKU elsewhere |

The last witness has two available SKUs priced 1 and 100. Search selects
`synthetic:negative-sku` at price 1 and certifies its users count, despite the
independently positive peer. Context evaluates the selected SKU without changing
the selection. Selection explicitly requests the negative SKU.

Twelve controls pass across all three paths (36 passing observations): joined
`не10пользователей`, `not10users`, `not5devices`, unfamiliar repeated fields,
unsupported negated-description syntax, and absent capacity stay unknown;
positive exact title, separate-unit range, upper bound, from/to title and description
range match; a known different exact count conflicts. These controls preserve the
difference between missing evidence and a known conflicting count. An unsupported
negative syntax is allowed to remain unknown; no test requires invented capability
or a universal interpretation of every title mention.

All 66 observations assert preservation of caller products and ordered raw fields.
API snapshot preservation and context response/profile preservation are also checked
before verdict assertions. No source/caller mutation failure occurred.

## Minimal reproduction

```python
from search.models import Product, Variant
from search.rank import search

products = [Product(
    "synthetic:negative-capacity", "Synthetic Ledger",
    variants=[Variant(
        "synthetic:negative-sku", "Synthetic Ledger не 10 пользователей",
        "https://example.test/negative-sku",
    )],
)]
response = search("Synthetic Ledger на 10 пользователей", products)
assert response["understanding"]["constraints"] == {"users": 10}
assert response["results"][0]["constraint_status"]["users"] != "match"
```

The last assertion fails at the audited revision: actual status is `match`.
Expected is `conflict` or `unknown`, never confirmation derived from the negative
numeric mention. The complete matrix provides minimal source dictionaries for
every additional claimed defect.

## Commands and outcome

```text
uv run --offline --no-sync python docs/qa/source_capacity_negative_evidence/record.py
66 recorded observations: 30 FAIL, 36 PASS

uv run --offline --no-sync pytest tests/test_source_capacity_negative_evidence.py -q --tb=short
30 failed, 36 passed in 1.11s

uv run --offline --no-sync ruff check tests/test_source_capacity_negative_evidence.py docs/qa/source_capacity_negative_evidence/record.py
All checks passed!
```

`record.py` records actual responses and reports their verdicts; its exit status is
not an acceptance gate. Pytest is the strict gate, with no xfail, skips, weakened
assertions or production-function replacement. A Starlette TestClient deprecation
warning is unrelated to the verdicts; existing locked dependencies were used.
The recorder now refuses to overwrite an existing artifact. For a later repaired
revision use a new `--output` path and retain the original `observations.json`.

## Handoff and limits

Concrete defects were reported immediately to the lead in agflow #4183; expanded
three-path evidence and selected-SKU consequence followed in #4199. The shared
capacity evaluator scans title numbers without clause polarity and recognizes
description ranges inside explicitly unsupported clauses. The public API and
context reuse that evidence, so presence alone becomes false confirmation.

Production repair requires separate formal ownership. Preserve independent raw
assertions, ordered repeated fields, ordinary positive ranges/units and conservative
unknown outcomes while addressing source polarity. Run these strict regressions
against the assigned repair, then perform the admitted canonical check.
Lead #4206 assigned helper repair T-1416 and rank integration T-1417, serialized
after T-1415 and before T-1350. T-1410 now formally depends on T-1417.

`bash scripts/check.sh` and publication were not admitted: lead #4189 identifies
this runner as R1002 and reserves its canonical slot for T1356 PID54540. This
branch therefore retains a red oracle and must not be published as a green change.
No full feed, installation, browser server, benchmark or live store access ran.

A1 is disproved on current production by the negative title/description cases;
ordinary controls retain their documented meaning. A2's source immutability and
unknown controls hold, but title/parameter negative contradictions still falsely
confirm. Both criteria need the separately owned production repair and an admitted
canonical check before acceptance can be claimed.
