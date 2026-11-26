# Verifying the review-fix response archives

The [review-fix evidence pack](alternative-purchase-terms/review-fix/README.md) retains 466 complete baseline responses and a map of replacements by array index. In the retained pair that map is `{}`. Reconstructing the second arm therefore yields the same responses in the same order.

The verifier computes the canonical UTF-8 JSON and deterministic level-9 gzip digests once for an empty map. It checks that pair against **each arm's own manifest**. Any nonempty replacement map takes the two-computation path. Reuse is local to a single invocation. Verification also checks the retained files, official metrics, changed queries and replacement indices.

## Measured work on the retained pair

These measurements compare the baseline with the first reuse implementation at `68d4378`, before the change to buffered JSON encoding.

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

## Memory during canonical JSON encoding

The historical test re-encodes each returned array to check its original SHA-256. On the first reuse implementation a guarded suite stopped after 1,365 completed tests. The process tree reached 7,225,769,984 bytes of sampled RSS while running the original archive test. The sample identifies the test and leaves the exact allocation site unresolved.

The current encoder consumes the standard JSON encoder's fragments and writes UTF-8 into a byte buffer. It batches at most 65,536 characters per write and slices longer individual tokens. This avoids building one Unicode string spanning all 466 responses. The returned bytes, parsed response objects and individual tokens still require memory.

Two fresh CPython 3.12.12 processes encoded twelve references to the first genuine response. This synthetic repetition produced 11,481,864 identical bytes in both processes (SHA-256 `3de91baabfb2cd896b5ef063291afafab2446a76fc3040a7b85accd416ce6d38`). Timing and macOS process peak RSS were recorded on the first call, then each process repeated the call under `tracemalloc` to measure peak Python allocations.

| Encoding phase on the small input | Whole-string encoding | Buffered encoding |
| --- | ---: | ---: |
| Peak Python allocations, bytes | 44,937,331 | 13,317,830 |
| Process peak RSS, bytes | 61,407,232 | 47,775,744 |
| Process CPU time, seconds | 0.0492 | 0.2899 |
| Elapsed time, seconds | 0.0492 | 0.2899 |

Buffered encoding reduced memory use and took longer on this input. The comparison covers serialization alone. The test suite also exercises non-BMP text, escaping, negative zero, invalid inputs, a changed arm and independently corrupted manifests.

## Memory during gzip and JSON decoding

An isolated run of the original historical test at `a42c429` recorded the phase boundaries. At 0.67 seconds gzip had returned all 1,311,508,622 uncompressed bytes, and process peak RSS was 2,759,245,824 bytes. The next call, `json.loads`, was still parsing when the process-tree guard stopped the test. The stop threshold was 5,500,000,000 bytes and the sampled peak was 5,667,143,680 bytes. The monitor exited with code 75 after approximately 8.44 seconds including shutdown. Reconstruction and its hash checks had yet to run.

The revised verifier reads the baseline gzip in text chunks of 262,144 characters. It locates the outer array separators across chunk boundaries and passes each complete element to the standard JSON decoder. It keeps both complete response lists for its callers and consumes the gzip through its trailer on success. The transient source text is bounded by the largest element plus the read buffers.

The following medians cover five fresh processes per reader on macOS with CPython 3.12.12, alternating which reader ran first. Each parsed the same 11,481,864-byte JSON array containing twelve copies of the first genuine response. Across all ten processes, the ordered digest of the twelve canonical responses, each followed by one LF, was `56407465b23ad48a06ccbb30c67e391b28bb41a754507bd4e70af00add01b3c2`. The digest was computed after the timing and RSS measurements.

| Parsing the small input | Whole-document decoder | Per-element decoder |
| --- | ---: | ---: |
| Process peak RSS, bytes | 105,611,264 | 70,057,984 |
| Process CPU time, seconds | 0.0487 | 0.2683 |
| Elapsed time, seconds | 0.0489 | 0.2683 |

The focused tests cover chunk and gzip-member boundaries, Unicode encodings, invalid documents, truncated or corrupt gzip trailers, and the calls through the verifier. The table measures the parsing phase on the small input only.

## Retained response objects and verification digests

At `1445414` the isolated historical test completed the parse of all 466 responses in 34.76 seconds. Process peak RSS at the end of parsing was 4,666,687,488 bytes. The guard then stopped the first canonical encode inside `response_hashes` at a sampled process-tree RSS of 5,502,615,552 bytes. The 62.477-second monitored run exited with code 75.

The next revision shares equal string values while decoding each response and discards its string dictionary before reading the next one. Every JSON object and array still has its own mutable container. Internal verification sends the canonical UTF-8 chunks to SHA-256 and a level-9 gzip stream in the same pass. The gzip writer hashes its output, including the trailer. Public `encode` continues to return contiguous bytes for callers that require them.

The first four different responses in source order produced 7,993,485 canonical bytes. With string sharing, the measured reachable size of their decoded Python objects fell from 25,377,664 to 13,807,546 bytes, counting each object identity once. In five alternating fresh CPython 3.12.12 processes per reader, median peak RSS for the parsing phase fell from 71,172,096 to 58,753,024 bytes. Median CPU time rose from 0.181 to 0.205 seconds and median elapsed time rose from 0.181 to 0.205 seconds. These samples cover four responses.

The streamed digests for these four responses matched an independent whole-array `json.dumps` and single-write `gzip.GzipFile` reference. Raw SHA-256 was `ae64945c451e2426a9bd06969afede4bdc966217769d469db83f138f977f9b56`. The 195,739 compressed bytes had SHA-256 `e219be1febe3ecef1ae2acd956212b6941b718bb48bfd66ee29584327d5efaeb`.

At `cb7e802` the original isolated historical test passed in 159.93 seconds with exit code 0. All 466 responses had been decoded at 37.26 seconds, with process peak RSS of 2,656,108,544 bytes. Verification against both manifests finished at 77.64 seconds. The test then independently encoded, compressed and hashed each reconstructed arm and reproduced both historical digests. Peak sampled process-tree RSS across the test was 5,310,529,536 bytes, below the 5,500,000,000-byte stop threshold.

## Reproduce the initial work counts

Run from the repository root. The baseline is the verifier at `955b45e63fa8896894d4091d3faa5596225176c8` (script SHA-256 `2910c0abfae2c9c271cddbda1ba536a71628cb0a08d6a7c3cb4b61afa614ae90`). The measured verifier with reuse had script SHA-256 `aa7b7588bc4b8dd442bcabcbc5a9a3c34e21b849ee923a0bf3827a93bc2c7bf3`. This compact probe counts the full JSON and gzip operations and times the same verification path.

```sh
evidence=docs/alternative-purchase-terms/review-fix
scratch=$(mktemp -d)
git show "955b45e63fa8896894d4091d3faa5596225176c8:$evidence/pack.py" > "$scratch/baseline_pack.py"
git show "68d43788145161aa948dccebd7e274778143d1ee:$evidence/pack.py" > "$scratch/reuse_pack.py"
for verifier in "$scratch/baseline_pack.py" "$scratch/reuse_pack.py"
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
