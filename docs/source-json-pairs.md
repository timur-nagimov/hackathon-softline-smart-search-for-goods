# JSON source member fidelity

`search.source_json.unique_object_pairs(pairs) -> dict` is a pure callback for
the standard library JSON decoder:

```python
import json

from search.source_json import unique_object_pairs

record = json.loads(payload, object_pairs_hook=unique_object_pairs)
```

The decoder calls the hook for every object, including objects nested in arrays
or other objects, with ordered pairs of already decoded string keys and values.
A repeated key raises `ValueError("Duplicate JSON field: 'sku'")` (for example)
before a replacement value is inserted or an object is returned. Same-value
duplicates are rejected too. JSON escapes are resolved by the decoder, so `sku`
and `\u0073ku` are the same key. Keys are compared exactly as decoded: no case
folding or Unicode normalization is applied. Keys repeated in separate objects
remain valid.

Unique members produce a fresh dictionary in input order with the exact supplied
value references. The hook does not modify the supplied pair sequence, pairs or
nested containers, on success or failure. It accepts an iterable of pairs; an
iterator is consumed as it is read. Strings, nulls, lists, objects and values
created by decoder callbacks such as `parse_float` pass through unchanged.

This prevents ambiguous source identity or constraints from silently becoming a
last-write object. It does not retain raw JSON tokens or numeric spellings,
stringify keys or values, validate schema or money, or inspect nested containers
on direct calls. Recursion and string-key syntax belong to the JSON decoder;
product and monetary validation belong to their callers.

This task supplies the helper only. Public catalogue loader integration belongs
to T-1406 after its loader prerequisite; existing loaders are unchanged here.
Run the synthetic callback controls with
`uv run --offline --no-sync pytest -q tests/test_source_json_pairs.py`.

## Author verification, 2026-11-27

Recovered implementation `697e7ea2db7c194e3dad2fb848289c28c5551eba` and tests
`3b16c785226d62b377e95eda1a3c93a43d50f5e6` unchanged. The original focused
run passed all 22 controls and scoped Ruff. A1 covers literal, escape-equivalent,
Unicode, empty, nested and same-value duplicate identity/constraint fields.
A2 covers unique ordered keys, arrays/null/objects, value identity, nonmutation
on success/failure and Decimal pass-through without monetary interpretation.

After merging main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`, one admitted
unfiltered `bash scripts/check.sh` ran on frozen
`1deb2077dda9992dea19f52885468c41b5bc41bd`, actual R1001 (`nagimov-timur-x`),
in the T-1405-e2-a2 checkout, using existing CPython 3.15.0 and uv 0.13.8.
Ruff passed; pytest reported **5,291 passed, one Starlette deprecation warning,
581.50 seconds**. Guard exit was 0; external wall time was 594.959832 seconds,
03:31:02.479513–03:40:57.396731 UTC. No install or repeated focused run occurred.

The exact recovered T-1427 guard had only the admitted R1001 union limit change:
4,843 bytes, SHA-256
`73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`.
Its fresh numeric process preflight found no heavy job and 1,318,961,152 bytes
in the deduplicated physical runner tree. All 1,637 tracked file hashes and HEAD
matched before/after. Sampled peaks were 5,630,246,912 bytes for the check and
6,878,068,736 bytes for the runner union, below the 7/10 billion byte guards.
Polling was configured at 0.5 seconds: 1,103 samples, 1,102 gaps, minimum
0.525933, median 0.536558, p95 0.549976, p99 0.580387 and maximum 2.175224
seconds; one gap exceeded one second. These are sampled observations, not
continuous memory bounds. The guard found no remaining job processes; an
independent full-host numeric process snapshot at 03:41:46.436788 UTC confirmed
all 173 seen job PIDs, descendants, check PGID 91026 and guard PID/PGID 91022
were absent.

Original source/test SHA-256 pins remain
`1814832b29a4a6ae95dbab54785cd4ea9872edc199c0410e51fd4260c01693b9` /
`38a68be0e09a198d4fe0dc0510d3f2214cee36972d256d82aa156514a21b7d33`;
the recovered documentation before this evidence addition was
`cdafb3379aa5280ee740144c55a40a8e798b96feb7f6389e2df0fb21f77d44ba`.
Full local evidence is retained under ignored `data/source-json-check/canonical/`.
SHA-256 identities:

| Artifact | SHA-256 |
| --- | --- |
| check.log | `965a32d11adbc6a887ba256ab119c6ab919a0957b1c90c8d707ffa0dbe989877` |
| memory.jsonl | `8444f2b7eb36d7ee1cb79fb6f7a6a47474b699f5ed916cab4540f66d3ea5ef83` |
| frozen-before.json / frozen-after.json | `ef0e761cb3dd1af1ff8404e9a8ee159719f9bed5a12352ce2827a4e7aa859c7d` |
| preflight.json | `6aa474fe8e2a53de39481e15eb9c3224c53977554bbc47002d2f5255c67d81dd` |
| result.json | `eed5e65c2e2639886c96e686730b21b292562434b8d01b29227ffec37fbf2b6e` |
| cleanup.json | `083739344088c09595cf35ad111d32546bd03afed4bfd9a2cf645f62c8eb3823` |
| cleanup-independent.json | `3c9262e880aae62c3e65c5d1a1d525dd1d18197a69bb70b9923b1c4a84ebaadc` |
| compact-result.json | `b414ebbf33a40540216e4b64f52dd83075cc97e886a0f32d1e711e2bb879ed75` |

This author check verifies the helper contract. Public loader/API integration
and its strict independent source oracle remain T-1406/T-1400 work. The current
task contract and lead reset #5424 supersede the historical publication holds:
merge current `origin/main`, run `bash scripts/check.sh` once, then submit for
the hub's check and review.
