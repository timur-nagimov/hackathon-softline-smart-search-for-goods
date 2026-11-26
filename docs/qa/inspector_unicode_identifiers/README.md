# Inspector literal Unicode audit (T-1390)

The existing public `python -m search.inspect_product` entry point preserved all tested
literal identifiers. No defect was observed in this bounded synthetic audit. The audit
uses the source-observation contract in [inspect-product.md](../../inspect-product.md)
and the exact hardware URL key contract in [architecture.md](../../architecture.md).
It adds no normalization rule or SKU resolver interface.

## Inputs and expectations

[products.json](products.json) is an explicitly synthetic 14-product index, with literal
UTF-8 identifiers stored in the source bytes. [cases.json](cases.json) gives escaped
lookup strings, expected source row indices and missing-key cases. Each pair has a
different visible synthetic product name, so selecting its neighbour cannot pass.

| Cases | Expected behavior |
| --- | --- |
| NFC `caf\u00e9` / NFD `cafe\u0301` | Each literal product key returns its own source row |
| ASCII space / interior NBSP `\u00a0` | Distinct source products |
| No suffix / trailing NBSP | Distinct source products |
| Plain text / zero-width space `\u200b` | Distinct source products |
| Plain text / zero-width joiner `\u200d` | Distinct source products |
| Latin A / Cyrillic A `\u0410` | Distinct source products |
| Hardware URL `%C3%A9` / `%c3%a9` | Original full URL keys stay distinct |
| Extra combining mark, narrow NBSP, leading NBSP, word joiner, ZWNJ, Cyrillic P, decoded URL, fullwidth A | Missing literal key fails, with empty stdout and prior output preserved |
| Duplicate exact NFC or NFD key appended after the distinct pair | Index fails for both the duplicate key and an unrelated valid key |

The first product has eight variants containing NFC/NFD, ASCII/NBSP, zero-width and
Cyrillic SKU IDs, different URLs, availability and prices, plus ordered position
parameters. Expected JSON equals the entire source product; parsed HTML original model
fields equal every source variant in order. The inspector has no single-SKU selection
argument; this verifies preservation of the selected product's original SKU evidence.

Duplicate-key inputs are generated deterministically by appending a copy of source row
0 or 1 with `name` changed to `SYNTHETIC ambiguous second record`, serialized with
`json.dumps(..., ensure_ascii=False)`. The committed test and capture script contain the
complete construction. Missing-case output starts with the binary sentinel
`b"SYNTHETIC previous output\x00\xff"`.

## Actual evidence and reproduction

[actual.json](actual.json) records complete stdout/stderr, actual argv, exit codes,
expected row/exit/diagnostic, explicit key code points, source hashes before/after,
output preservation and the verdict for all 48 CLI invocations. It pins the commit,
hostname, Python version and hashes of the source modules, test, inputs and recorder.
Paths in argv are the actual temporary paths used during capture.

Run from the installed checkout using existing dependencies:

```bash
.venv/bin/python -m pytest -q tests/test_inspector_unicode_identifiers.py
.venv/bin/ruff check tests/test_inspector_unicode_identifiers.py docs/qa/inspector_unicode_identifiers/capture.py
.venv/bin/python docs/qa/inspector_unicode_identifiers/capture.py
```

The capture script exits nonzero if any recorded expectation fails. It replaces
`actual.json`; retain the committed historical capture when comparing later changes.
The 46 pytest cases cover A1 (literal distinction, source SKU evidence and duplicate
rejection) and A2 (missing lookalikes, exit/diagnostics, original source bytes and prior
output). There are 48 captured invocations because each duplicate test invokes both
an exact duplicate lookup and an unrelated valid lookup.

These are tiny synthetic checks. They do not measure full-feed search quality, establish
licence suitability, test the separate source-SKU resolver, or certify current main.
On input/test commit `e94fac6`, the focused run passed **46 tests in 2.42 s**, the capture
passed **48/48** observations, and the owned Python files passed ruff. An earlier run
against escaped JSON input passed 46 tests in 2.82 s; the literal UTF-8 input is the
final evidence. Source SHA-256 for that input is
`b6b2f7ed64a0975d8d11ab1d1eb2a679c309af0db8979dbf029cc398751a010c`.
Canonical `bash scripts/check.sh` and publication remain pending explicit serial
admission on the actual runner; focused results do not replace that requirement.
