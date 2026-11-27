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
The admitted integration check is recorded below; publication remains gated.

## Integration check — 2026-11-27

ROOT release #4860 admitted one author check on actual R1002,
`10.211.59.139-vpn.dhcp.yndx.net`, in checkout `T-1339-e2-a3`.
Frozen revision: `cad7af459c1be4e7b72bb04416c38ad36fc0a652`, merging
`origin/main` at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
Existing runtime: CPython 3.14.7 and uv 0.13.10; no install or configuration change.
The historical test SHA-256 remained
`f7ebefde2d1da4308d79c88433c18be7ab2f0b9878eb1b31d08ef32d012bcaf2`.

Independent full-host numeric process preflight at 04:35:50.225625Z found no
heavy command and PID-deduplicated runner RSS 563,200,000 B. The exact 4,842-byte
guard from `docs/evidence-verifier-peak-memory.md` was extracted unchanged,
SHA-256 `2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Its immediate preflight found no heavy job and 644,431,872 B runner RSS.

Actual invocation (exec session 4397):

```text
.venv/bin/python data/xml-unicode-check/guard.py canonical bash scripts/check.sh
All checks passed!
5278 passed, 1 warning in 607.14s (0:10:07)
```

This was one plain unfiltered `bash scripts/check.sh`, exit 0, including all nine
audit cases through public parse/build CLI/load boundaries. The existing warning
concerns Starlette TestClient/httpx deprecation. No focused repeat or retry ran.
Guard PID 38691, check PGID 38696, uv PID 38703, pytest PID 38704.
Start 04:35:58.498602Z; finish 04:46:18.848016Z; wall 620.348046 s.
All 1,636 tracked hashes and HEAD were equal before/after.

Configured polling was 0.5 s across 1,130 snapshots. Observed gaps: minimum
0.537002 s, median 0.547177 s, p95 0.550888 s, p99 0.567798 s, maximum
3.240952 s; one gap exceeded 1 s. This deviation was reported; no rerun followed.
Sampled maxima were job 5,104,418,816 B and runner union 5,635,031,040 B.
The 7e9/8e9 guards did not fire. These samples establish no continuous RSS bound.

Independent full-host numeric readback at 04:46:55.812774Z confirmed all 189
seen job PIDs, their descendants, job PGID, guard PID and guard PGID absent.
The first cleanup-summary attempt stopped before process readback because its
guard command matcher assumed lowercase `python`; the retained preflight showed
the actual macOS `Python` executable, and matching its script path corrected the
evidence extractor. The check and its evidence were unchanged.

Ignored evidence is retained under `data/xml-unicode-check/canonical/`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| check.log | 16879 | `469a8ece641c208ca1f27683ff6a39d231d2818f05eee51a90499b2aa412c9a3` |
| memory.jsonl | 270779 | `cbf591f3f192c88c43c9a3da8808c806cda8be03e05d0d2562cbe64d357c646a` |
| result.json | 29496 | `6b294f27a2dd5cd942b558823f4d9c9974557abeaa4eea939b91989f824397e1` |
| frozen-before.json / frozen-after.json | 204723 each | `a40069e68296226e072efd9030309c53baaff3c64d2b5295a03d31a5415e19ae` |
| preflight.json | 1555 | `57e4f54f6c04e4ff085e465b3c45b9b5deb5b2344c84b0d09a07d1d3180ddce5` |
| cleanup.json | 2193 | `61c115c282eb915670715ea969c616ef44da1203c8fe2270ad6fad1253df3687` |
| cleanup-independent.json | 210844 | `41b62a233bf1cf717aa09e4eb009f978cdf37a45e10698878d354df2b87505db` |

A1 is verified by the nine passing public boundary cases within this full run.
A2 is verified by the independent oracle, reproducible source identities and dated
invocations/results above. No concrete production defect was found.
The subsequent change is documentation only. Submission/native publication remains
blocked pending the specified Claude T-1429/account review, this task's actual
other-vendor review with runtime verification, and new native placement.
