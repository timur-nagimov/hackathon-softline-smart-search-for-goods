# Catalogue-load regression

`tests/test_fast_catalogue_load.py` compares the real `search.build.load_products`
entry point with the public, copying `Product.from_dict` path. No production code
or public interface changes are needed.

Run the focused acceptance check with:

```bash
uv run pytest -q tests/test_fast_catalogue_load.py -n 0 --durations=5 -s
```

The synthetic export retains all 12,538 families of the November 25 feed's scale,
with three SKUs per family (37,614 SKUs). Each SKU still contains repeated
parameters, nested raw fields, prices and optional values. This smaller SKU count
bounds memory while keeping decoding and container-copying costs measurable.
These synthetic timings are regression evidence, not full-feed performance claims.

The fixture warms both loaders on a separate 200-family, 600-SKU export before
timing either catalogue-scale load. It runs the warm-up and measurements in one
fresh Python process so `resource.getrusage(RUSAGE_SELF).ru_maxrss` does not include
unrelated tests' earlier high-water marks. The report normalizes macOS bytes and
Linux KiB to bytes, records `catalogue_peak_rss_bytes` as a pytest property, prints
the peak and CPU ratios, and asserts a peak below 500,000,000 bytes. Use `-s` to
display the printed report on a passing run.

Only loading is timed, using `time.process_time`; export generation, warm-up,
garbage collection and field fingerprints are outside the timed interval. Each
loader's products are fingerprinted and released before the next loader runs.
Only compact fingerprints survive for comparison. Product/SKU counts and every
field fingerprint must agree on every attempt. The existing exact edge-row,
build-index round-trip, mutation-isolation and invalid-input tests remain in place.

The private path must be at least twice as fast. A timing failure permits at most
three pairs of loads; success stops immediately. All three CPU durations and
ratios appear in the final failure message. Correctness exceptions fail immediately.
Deterministic tests force both paths to the same loader and equal CPU durations,
check exactly six loader calls and three `1.000x` ratios, cover success on attempts
one through three, and prove that correctness failures are never retried.

Local macOS focused validation after implementation: 57 tests passed in 6.05 s;
the catalogue measurement peaked at 348.4 MB with a 2.680x CPU ratio. The original
test on the same checkout took 13.28 s in its catalogue call; the revised call
took 3.85 s before moving measurements into fixture setup. Results vary by runner.
