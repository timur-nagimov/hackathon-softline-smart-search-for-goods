# Evaluation report comparison

Status: comparable.

before report file SHA256: `485c8faca318e833dd0b1f3dffc218d52410df1c0110708cc07195d9fdf28ecf`.

after report file SHA256: `81df6f10e46a1f52508d84f44786678fe7eb4586b283b7326e2d214cc2d2b2bd`.

Deltas are after minus before; a negative empty rate change means fewer empty results.
Headline: v1/test unavailable.
Challenge is supplemental and never replaces the v1 test headline.
Website deltas describe observed evidence only; no website superiority is inferred.

## SYNTHETIC-cohort-boundaries/test (2 queries)

| System / metric | Before | After | Δ | n before | n after | Status |
|---|---:|---:|---:|---:|---:|---|
| engine / hit_at_1 | 0.000000 | 1.000000 | +1.000000 | 2 | 2 | measured |
| engine / recall_at_4 | 0.500000 | 1.000000 | +0.500000 | 2 | 2 | measured |
| engine / ndcg_at_10 | 0.315465 | 1.000000 | +0.684535 | 2 | 2 | measured |
| engine / mrr | 0.250000 | 1.000000 | +0.750000 | 2 | 2 | measured |
| engine / empty_rate | 0.500000 | 0.000000 | -0.500000 | 2 | 2 | measured |
| engine / four_card_rate | 0.500000 | 1.000000 | +0.500000 | 2 | 2 | measured |
| engine / intent_accuracy | 0.500000 | 1.000000 | +0.500000 | 2 | 2 | measured |
| naive / hit_at_1 | 0.000000 | 0.000000 | +0.000000 | 2 | 2 | measured |
| naive / recall_at_4 | 0.000000 | 0.000000 | +0.000000 | 2 | 2 | measured |
| naive / ndcg_at_10 | 0.000000 | 0.000000 | +0.000000 | 2 | 2 | measured |
| naive / mrr | 0.000000 | 0.000000 | +0.000000 | 2 | 2 | measured |
| naive / empty_rate | 1.000000 | 1.000000 | +0.000000 | 2 | 2 | measured |
| naive / four_card_rate | 0.000000 | 0.000000 | +0.000000 | 2 | 2 | measured |
| naive / intent_accuracy | 1.000000 | 1.000000 | +0.000000 | 2 | 2 | measured |
| website / hit_at_1 | unavailable | unavailable | unavailable | 0 | 0 | unavailable |
| website / recall_at_4 | unavailable | unavailable | unavailable | 0 | 0 | unavailable |
| website / ndcg_at_10 | unavailable | unavailable | unavailable | 0 | 0 | unavailable |
| website / mrr | unavailable | unavailable | unavailable | 0 | 0 | unavailable |
| website / empty_rate | unavailable | unavailable | unavailable | 0 | 0 | unavailable |
| website / four_card_rate | unavailable | unavailable | unavailable | 0 | 0 | unavailable |
| website / intent_accuracy | unavailable | unavailable | unavailable | 0 | 0 | unavailable |

## Provenance and implementation hashes

### before

Quality SHA256: `5e91c5f7518a3d07a0dde2e4cbc57c18eab6987f7fb0d98091debd89f32fe88c`.

Query/cohort provenance:

```json
{
  "SYNTHETIC-cohort-boundaries": {
    "csv_sha256": "1d971aba7402362e22bdcbdf580ce85719ab19bf226c21dedc831d551152164c",
    "freeze": "SYNTHETIC unfrozen control",
    "manifest_sha256": null,
    "metrics_contract": "SYNTHETIC binary control",
    "population": 2,
    "split_counts": {
      "test": 2
    }
  }
}
```

- `products.json`: `dd26d8bbd657103dcf9eedc16f0da17f571a53dbed9358219233a67eb2ecb56e` (317 bytes)
- `src/search/metrics.py`: `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb` (13788 bytes)
- `src/search/rank.py`: `6aa74bacfbf866ec910b1c2fe4df4063089b6f0cf339fd831c57396f5af5fea2` (32 bytes)

### after

Quality SHA256: `26fbce0237a2fdff91135a200792afc9c5915b6f1e2b9a8c33daf9d587854e32`.

Query/cohort provenance:

```json
{
  "SYNTHETIC-cohort-boundaries": {
    "csv_sha256": "1d971aba7402362e22bdcbdf580ce85719ab19bf226c21dedc831d551152164c",
    "freeze": "SYNTHETIC unfrozen control",
    "manifest_sha256": null,
    "metrics_contract": "SYNTHETIC binary control",
    "population": 2,
    "split_counts": {
      "test": 2
    }
  }
}
```

- `products.json`: `dd26d8bbd657103dcf9eedc16f0da17f571a53dbed9358219233a67eb2ecb56e` (317 bytes)
- `src/search/metrics.py`: `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb` (13788 bytes)
- `src/search/rank.py`: `c6237d0685da31513a10214177e7c3ee69fff8c5597ec02316cb545705455689` (31 bytes)

## Latency

Separate descriptive samples; no causal speedup claim. Environment, workload, warmup and sample counts may differ. Latency is outside the quality digest and is not integrity verified.

### before sample

```json
null
```

### after sample

```json
null
```
