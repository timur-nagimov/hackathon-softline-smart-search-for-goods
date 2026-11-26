# Verifying the review-fix response archives

The [review-fix evidence pack](alternative-purchase-terms/review-fix/README.md) retains 466 complete baseline responses and a map of replacements by array index. In the retained pair that map is `{}`. Reconstructing the second arm therefore yields the same responses in the same order.

The verifier computes the canonical UTF-8 JSON and deterministic level-9 gzip digests once for an empty map. It checks that pair against **each arm's own manifest**. Any nonempty replacement map takes the two-computation path. Reuse is local to a single invocation. Verification also checks the retained files, official metrics, changed queries and replacement indices.

## Measured work on the retained pair

| Per complete `verify(directory)` call | Baseline | With reuse |
| --- | ---: | ---: |
| Responses verified (before / after capture) | 466 / 466 | 466 / 466 |
| Canonical JSON encodes of all 466 responses | 2 | 1 |
| SHA-256 calculations over reconstructed JSON | 2 | 1 |
| Level-9 gzip compressions of reconstructed JSON | 2 | 1 |
| SHA-256 calculations over reconstructed gzip | 2 | 1 |
| JSON reads per arm's manifest | 2 | 1 |
| Elapsed wall time, seconds | 57.881 | 57.145 |
| Process CPU time, seconds | 47.353 | 31.784 |

The reconstructed JSON is 1,311,508,622 bytes with SHA-256 `d15303486c7c0363a7b37e5958988c57f816ab9a937854b14b45a3cc93c70f54`. The reconstructed gzip is 31,564,278 bytes with SHA-256 `c004c14ecbf3a7c6641f0323ff09998e80c9d8c7f7af7efa8386cc153d3ab6b1`. Both implementations reproduced those digests. Both also hashed the eight retained evidence files and the capture script, including the separate read and hash of the on-disk baseline gzip. The retained 22-byte delta gzip has SHA-256 `c14bfcf1832a180081ce0abd2061eeb1dc780074f0c2cdfd923be805f2407368`.

The two runs used the same evidence directory, Python 3.12.12 interpreter, zlib 1.2.12 and `PYTHONHASHSEED=0` on macOS 26.3.1 arm64. Each ran once in a fresh process, sequentially, baseline first. Timers covered the entire public verification call, including reads, decompression, parsing, checks and reconstruction. Wrappers around `encode`, `sha`, `compress` and the two file-read methods recorded sizes, digests or counts without retaining response bodies. The measured CPU saving was 15.569 seconds. Wall time differed by 0.736 seconds on a shared machine with uncontrolled filesystem cache and host load. One observation per version gives no estimate of timing variability or suite-wide speedup.

## Reproduce the work counts

Run from the repository root. The baseline is the verifier at `955b45e63fa8896894d4091d3faa5596225176c8` (script SHA-256 `2910c0abfae2c9c271cddbda1ba536a71628cb0a08d6a7c3cb4b61afa614ae90`). The measured verifier with reuse had script SHA-256 `aa7b7588bc4b8dd442bcabcbc5a9a3c34e21b849ee923a0bf3827a93bc2c7bf3`. This compact probe counts the full JSON and gzip operations and times the same verification path.

```sh
evidence=docs/alternative-purchase-terms/review-fix
scratch=$(mktemp -d)
git show "955b45e63fa8896894d4091d3faa5596225176c8:$evidence/pack.py" > "$scratch/baseline_pack.py"
for verifier in "$scratch/baseline_pack.py" "$evidence/pack.py"
do
    PYTHONHASHSEED=0 uv run --offline --no-sync python - "$verifier" "$evidence" <<'PY'
import importlib.util
import sys
from collections import Counter
from time import perf_counter, process_time

script, directory = sys.argv[1:]
spec = importlib.util.spec_from_file_location("measured_pack", script)
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)
calls = Counter()

def instrument(name):
    original = getattr(pack, name)
    def counted(value):
        calls[name] += 1
        return original(value)
    setattr(pack, name, counted)

for operation in ("encode", "compress"):
    instrument(operation)
wall_start, cpu_start = perf_counter(), process_time()
before, after = pack.verify(directory)
print(script, len(before), len(after), dict(calls),
      "wall_s", perf_counter() - wall_start, "cpu_s", process_time() - cpu_start)
PY
done
```
