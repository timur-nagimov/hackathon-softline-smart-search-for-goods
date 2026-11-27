# Exact source SKU lookup

`search.exact_sku.resolve_exact_sku(query: str, products: Sequence[Product])`
is a pure helper for T-1287's ranking integration. It imports only the standard
library and the existing Product model. It does not perform ranking or choose a
price, URL, licence or stock status.

The helper accepts one complete original `Variant.sku` token, optionally preceded
by the ASCII marker `SKU` and whitespace. Only the marker is case insensitive.
Outer query whitespace is trimmed; identifier case, leading zeros, punctuation,
Unicode spelling and normalization form are preserved. Unicode whitespace may
surround the query or separate the marker and identifier. Internal whitespace,
extra words, purchase constraints and exclusions are rejected. There is no
substring, fuzzy, vendor-code or product-key matching.

The result is `None` for an empty, longer or absent identifier. An existing token
returns a fresh dictionary:

```python
{
    "product_key": "group:121231",  # None when ambiguous
    "sku": "487941",              # original, literal source SKU
    "explicit": True,             # query included the SKU marker
    "ambiguous": False,
}
```

An ambiguous result always has `product_key=None`. Ambiguity includes the same
SKU under different product keys, or different source offer evidence for the
same SKU under one key. Duplicate rows retain identity only when every Variant
field agrees, including ordered parameters and `raw_fields`; even a difference
in raw price spelling is treated conservatively. Product or variant order,
availability and price cannot break ties.

Bare tokens of one to three digits (including `365`), years `20xx`, dotted or
comma-separated numeric releases (optionally prefixed with `v`/`V`), and `v`/`V`
followed by digits remain ambiguous when they exist in the catalogue. A release
may include a suffix introduced by `-` or `+`. The explicit marker bypasses only
this bare-token guard; it cannot override conflicting source rows. Tokens that
do not exist still return `None`. This policy declines an identity shortcut;
it does not parse or redefine the query interpreter's years or versions.

Every call scans the supplied current products and leaves all models, fields
and list order unchanged. It retains no cache or references between calls. Callers
may mutate the catalogue between calls without stale lookup results.

T-1287 owns use of this helper in rank, HTTP/API, memory/FTS parity, selected SKU
price/URL and 466-query DEV validation after T-1269. It must use only an
unambiguous result as identity evidence and retain the original query and hard
constraints. A rejected longer request must continue through normal query
interpretation. No rank/API integration is included in T-1376's owned paths.

Focused validation uses the original feed fixture (without renumbering offers)
and explicitly synthetic catalogues:

```bash
.venv/bin/ruff check src/search/exact_sku.py tests/test_exact_sku_lookup.py
.venv/bin/python -m pytest -q tests/test_exact_sku_lookup.py
```

These exercise original SKUs `487941`, `487942`, `197905`, `3574` and `503657`,
novel identifiers, conflicting duplicates, ordering, Unicode and case controls,
constraint/exclusion rejection, and catalogue mutation without stale results.
They do not establish complete application integration.

## Guarded author validation, 2026-11-27

Recovered durable task commit `d92737da85ec1dc23e27ed0763e8b9362a78d5df`
and normally merged green main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
One unfiltered `bash scripts/check.sh` passed on frozen integrated HEAD
`0abdc44aaf8ea32e47ef8d01facc34ebd129207d`: **Ruff and all 5,337 tests**,
including this helper's 68 tests, with one existing Starlette deprecation warning.
Pytest took 570.53 s; the monitored command exited 0 in 582.684629 s,
02:46:04.863399Z–02:55:47.548544Z. No retry or additional check followed.

Actual host: `10.211.59.139-vpn.dhcp.yndx.net` (R1002); checkout:
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1376-e2-a2`.
Runtime: existing Python 3.14.7 environment, uv 0.13.10. Lead clearance #4671
and the current task contract admitted this author run after predecessor cleanup.
Independent numeric PID-deduplicated preflight at 02:45:51.716165Z found runner
root 27403, no heavy job and 616,972,288 B runner RSS. The guard's own fresh
preflight at 02:46:04.862932Z measured 698,957,824 B and no heavy job.

The unchanged 4,842-byte guard extracted from the committed T-1427 document
has SHA-256 `2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Its 7,000,000,000 B job / 8,000,000,000 B runner-union thresholds did not fire.
Sampled peaks were 5,669,142,528 B job and 6,294,814,720 B runner union.
Configured polling was 0.5 s; 1,064 snapshots produced 1,063 gaps:
min 0.534917 s, median 0.545133 s, nearest-rank p95 0.549788 s,
p99 0.591921 s, max **2.179999 s**. Exactly one gap exceeded 1 s,
elapsed 518.200991–520.380990 s. This deviation was reported; sampled maxima
do not establish continuous memory bounds.

All 1,637 tracked file hashes and HEAD were identical before/after the run.
Guard cleanup found no remaining job processes. Independent complete numeric
process readback at 02:56:19.556242Z found all 179 observed job PIDs,
their descendants/process groups, job PGID 10716 and guard PID/group 10712 absent.

Frozen owned source/test/document SHA-256 pins, respectively:

- `src/search/exact_sku.py`: `d4c0460493641c3d56b46ab204c60230ad51d5cde8b3226be6219d26cc54b277`
- `tests/test_exact_sku_lookup.py`: `05a9894bf3510d5f7ccf8f9845f7c6ba2b2cb675b0f02245c01338de0bd0b01c`
- This document before this evidence-only update: `597eb0d8f67ab5031079b0ff54699213b5b1e75dc395052e35e78c8551714610`

Ignored evidence is retained in `data/exact-sku-check/`; canonical files:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| check.log | 16959 | `4c97c7908632873967d504ce13eea96775486b657ea6fd0ca629ad11c35d99e4` |
| memory.jsonl | 254953 | `f4a21327170280cf80623bf073da2d5e93ab3284f61fd12ad9f1bd95419f73b1` |
| result.json | 27825 | `da16bee60265139eae149f9c5f7aa06683b4064e9b6a0c38005c0dbe9a1f3dbc` |
| preflight.json | 1553 | `3b96131ac23e31d5abafc8a70bc4d11ad2bd62d3909bea45bfb15d72161a501e` |
| frozen-before.json / frozen-after.json | 204813 each | `3e3f77563887df97bdab2beb508a9169b66c4c19cab420f3d8813528ae412097` |
| cleanup.json | 2083 | `6c68f55730c212f7d156d8d6a750778ae0510f2a49d8062f51963e5fcf79e41c` |
| cleanup-final.json (complete numeric process snapshot) | 207581 | `38e71c158ffbcf3763bd70c5398e491085ac0fe24447d18ffb0da9eb23e65a9f` |
| audit.json (gap statistics and cleanup receipt) | 632 | `c0d71fb6d25c40483bd6b0e888a436b5be44b5f46aed8a37ff322e384501f5d0` |

The independent preflight snapshot is 206821 bytes, SHA-256
`406b4d2766c6684b5cf7fbc1dea2c00951e444a557ee8205daf2acc96bdd6a5b`.
`canonical/hashes.json` also pins these files. This is component author evidence;
T-1287's rank/API/selected-offer/memory–FTS/466 DEV integration remains external.
The publication holds recorded during that run were superseded by lead rule
#5424 and the updated task contract: merge current `origin/main`, run
`bash scripts/check.sh` once, then submit for the hub's check and review.

## Restart validation, 2026-11-27

Attempt T-1376-e2-a3 fetched `origin/main` at
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`; merging reported already up to date.
After the documentation correction, one ordinary, unfiltered
`bash scripts/check.sh` ran at `1743118a08e6ab111adde728ff49de52795736e9`.
It exited 0: Ruff passed and **5,337 tests passed** in 748.55 s under Python
3.15.0 and pytest 9.2.0, with one existing Starlette deprecation warning.
All 68 helper tests passed within that run. No source or test changes were needed.

- A1: genuine fixture SKUs `487941`/`487942` map to `group:121231`, `197905`
  to `group:22268`, `3574` to `group:3655`, and `503657` to `group:3761`.
  Novel whole identifiers resolve independently of catalogue order.
- A2: absent, partial and longer constrained queries are rejected; cross-family
  and contradictory duplicate evidence stays ambiguous. Bare family/year/version
  controls remain conservative, caller data stays unchanged, and catalogue
  mutations are read afresh.

The whole owned diff was reviewed and `git diff origin/main --check` passed.
T-1287 still owns the application integration described above.

## Validation after T-1443, 2026-11-27

Attempt T-1376-e2-a4 merged `origin/main` at
`19b19ae` into `4c9116ddfef2b1feaad86020f21fd4b8d74fc300` and ran
`bash scripts/install.sh` successfully to install the updated committed lock.
One unfiltered `bash scripts/check.sh` then exited 0: Ruff passed and all
**7,109 tests passed** in 467.39 s, including the 68 helper tests. The command
took 472.55 s under Python 3.15.0, pytest 9.2.0 and three xdist workers, with
three existing Starlette deprecation warnings. The ignored log is
`data/exact-sku-check/restart-a4.log`.

This verifies A1's original fixture identities and order-independent novel
identifiers, and A2's absent/partial/longer requests, ambiguity, bare-token
guards and unchanged caller data against current main. Source and tests needed
no changes. The whole owned diff was reviewed and passed `git diff --check`.
S-1343's earlier hub refusal was a 600-second timeout; this run uses T-1443's
merged check optimization. Rank/API integration remains T-1287's responsibility.
