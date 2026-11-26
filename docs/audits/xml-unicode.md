# XML Unicode and entity fidelity audit — T-1339

Observed 2026-11-26 on `nagimov-timur-x` (R1001), Python 3.15.0.
Initial production revision: `b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`.
Scope: SPEC F1/AC-13 and task A1/A2, using only tiny explicitly synthetic input.
No production, shared configuration, frozen evaluation or historical artifacts changed.

## Independent expectation and public boundaries

`tests/test_independent_xml_unicode.py` hand-authors one software family, two ordered
variants and four ordered parameters per variant. Python stdlib
`xml.etree.ElementTree.fromstring` independently decodes the original source bytes;
it does not use the application's lxml parser or model serializers to derive expected
strings. Explicit code-point assertions also pin the oracle's interpretation.

The novel cases retain decomposed `e + U+0301` separately from composed `é`, decimal
and hexadecimal references, U+1D11E musical symbols, U+FE0F variation selector,
U+200D joiner, U+00A0 space and permitted XML scalar U+10FFFF. Leading/trailing
spaces remain meaningful. Literal CRLF becomes LF under XML parsing; referenced CR
and tab remain CR and tab, including inside attributes. Repeated parameter names
retain source order; units distinguish `m²\r`, empty string and absent (`None`).
Repeated unknown scalar fields remain ordered lists. Raw vendor text remains exact
despite the documented normalized display vendor.

The test calls public `parse_feed`, then runs
`sys.executable -m search.build SOURCE --output INDEX --aliases ABSENT_FILE`,
and calls `load_products` on both directory and JSON paths. It compares raw attributes,
all non-parameter scalar field lists, parameters, names, category paths, URLs and
description; checks persisted JSON and SQLite FTS content; and validates reported source
SHA-256 without changing source bytes. Each valid build reports one product/two variants.
Three valid byte encodings are exercised: UTF-8, UTF-16 little endian with BOM and
UTF-16 big endian with BOM. Both UTF-16 forms declare `utf-16`.

The reproducible generated inputs have these byte identities on this runner:

| Encoding | Bytes | SHA-256 |
| --- | ---: | --- |
| UTF-8 | 1657 | `fb9b2cd701b3e5bd0337e24ca2694a38f725eb24705bda4076592d539d298130` |
| UTF-16 LE BOM | 3258 | `5d9fe57d890d8be6e18fec8e9b2589867ec2a8814d8da0c370f6816ed45ad37b` |
| UTF-16 BE BOM | 3258 | `06e94e407397db302f9ee97a1515a7f155ef6181644fdd00edbf2526129651ba` |

These are generated audit inputs, not independently supplied feed handoff hashes.
The `source_bytes` function reproduces them (native `utf-16` is LE on this runner).

## Invalid input isolation

Six independently rejected malformed candidates replace only disposable source bytes:
numeric NUL, surrogate U+D800, above-range U+110000, forbidden XML U+FFFE,
overlong UTF-8 and an odd-length truncated UTF-16 document. Stdlib raises ParseError;
public parse/build raise XMLSyntaxError with a line diagnostic; the build CLI exits
nonzero, emits XMLSyntaxError/line information and publishes no success JSON.
After every failure, the prior `.current` generation target and every published file
remain byte-identical and `load_products` still matches the valid source oracle.
No invalid case is skipped, marked expected failure or normalized to pass.

## Execution and limitations

On the initial observed revision:

```text
uv run --offline --no-sync ruff check tests/test_independent_xml_unicode.py
All checks passed! (exit 0)
uv run --offline --no-sync pytest -q tests/test_independent_xml_unicode.py --basetemp=data/t1339-focused
9 passed in 0.66s (exit 0)
```

An initial harness run was 8 passed/1 failed: stdlib Expat does not support the explicit
`utf-16-be` encoding label used in the first draft. The generator was corrected to
emit the standard `utf-16` declaration plus BE BOM. This was an oracle/input issue;
no production expectation was relaxed. The corrected bytes above are the audited inputs.

No production defect was found in these cases. Existing XML security/CDATA examples
were inspected and left unchanged; nested scalar behavior belongs to T-1314 and is
outside this audit. Results establish these tiny boundary cases, not full-feed fidelity,
search tokenization behavior, performance or an exhaustive Unicode conformance claim.
Canonical check admission and final integration evidence are pending.
