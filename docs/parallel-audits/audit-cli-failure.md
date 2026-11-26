# Bounded command-line failure audit (T-1304)

Initial production revision: `e34b26438f4332638a120a73b070df3d977b3173`.
Observed 2026-11-26 UTC. Runtime: CPython 3.15.0, Clang 21.0.0,
macOS 26.6.2 arm64. This audit changes only its dedicated test and report.

The independent oracle is input preservation plus process status/diagnostics,
with genuine `tests/fixtures/feed_sample.xml`, its committed provenance hash,
copied committed knowledge, and copied `reports/metrics.json`. All path sentinels
and invalid byte streams are explicitly synthetic. No source observations,
catalogue rows, frozen labels or historical measurement evidence are edited.
This is fixture regression coverage, not full catalogue quality, performance,
genuine website coverage or certification of source claims.

## Expectations fixed before inspection

All commands use `sys.executable -m search.<module>` in subprocesses with a
30-second limit; no server or network is started. Tests print complete argv,
exit status, stdout and stderr as JSON with pytest `-s`.

| Novel combination | Independent expectation |
| --- | --- |
| Each of four modules with no arguments | Exit 2, usage/required diagnostic, no files created |
| Inspect KSOS (`group:3761`) via canonical JSON in a Unicode/spaced caller directory, `--limit 1`, JSON file | Exit 0; every original product field and all 31 variants retained; input hash exact |
| Explore history by `2023-10-19` and `former_name` in copied Unicode/spaced knowledge | Exit 0; original dated directed records match committed YAML, machine-readable JSON |
| Export `МТС Линк Про` from built fixture, Unicode HTML and JSON destinations | Exit 0; JSON population exact; selected SKU, URL and price belong to genuine source row; input hashes unchanged |
| Compare separately copied Unicode `до.json` and `после.json` | Exit 0, comparable, source bytes exact |
| Each module with destination beneath a regular-file parent | Nonzero, useful filesystem diagnostic, input bytes and caller sentinel unchanged; deterministic even when permission bits are bypassed by root |
| Explore/export HTML and JSON destinations resolving through a symlink to one file | Exit 2, alias diagnostic, existing output and sources unchanged |
| Explore HTML hardlinked to a consumed knowledge file | Exit 2 before writing; source bytes unchanged |
| Inspect/export output hardlinked to private source copy | Atomic replacement may detach output inode safely; source bytes must remain exact |
| Compare output hardlinked to private input report | Exit 2 with overwrite diagnostic; both names retain original bytes |
| Inspect/compare input beginning with invalid UTF-8 byte `ff` (no encoding BOM) | Nonzero decoding diagnostic; existing result and source bytes intact |

Missing observations remain unavailable, never a zero score or a valid result.
The positive export uses genuine MTS fixture SKU `541591`, URL
`https://store.softline.ru/webinar/-541591/`; the test independently binds the
selected SKU to its original product and retains the original parameters.

## Historical failure and formal repair handoff

At the initial revision a hardlink bypassed the knowledge export pathname
guard and replaced the original YAML bytes with HTML. Reproducer:

```python
shutil.copytree("knowledge", temporary / "знания с пробелами")
source = temporary / "знания с пробелами/aliases.yaml"
os.link(source, temporary / "hardlink.html")
subprocess.run([
    sys.executable, "-m", "search.explore_knowledge",
    "--knowledge-dir", str(source.parent), "--output", str(temporary / "hardlink.html"),
    "--query", "WEBINAR", "--type", "former_name",
])
```

Complete process output (temporary prefix replaced by `<temp>`):

```json
{"returncode": 0, "stdout": "matched 3 of 83: <temp>/hardlink.html\n", "stderr": ""}
```

Expected: nonzero with an overwrite diagnostic, no source mutation. Actual
`aliases.yaml` SHA-256 before:
`9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`;
after: `c18da6fafa34c5ec46250b89cb70021d3fed6acc15b245b4ab7a5b9a1a2cfaf1`.
No SKU applies to this knowledge-file corruption.

Reported immediately to lead in agflow #2875; formal production repair T-1312
was assigned in #2879 and added as this audit's dependency. Production code is
outside this audit's ownership. The independent regression retains its original
rejection/preservation assertions.

Other observed behavior: `compare_reports` emits a Python traceback for a
regular-file output parent, ending in `NotADirectoryError: [Errno 20] Not a
directory`. Its nonzero status, useful diagnostic and intact source bytes meet
this task's contract; traceback polish was reported separately in #2882.

Initial dedicated command after correcting two audit-input mistakes:
`uv run --offline --no-sync pytest tests/test_audit_cli_failure.py -q`:
**16 passed, 1 failed in 5.07s**, exit 1. The one failure is the source hardlink
defect above. Input corrections: MTS Pro has one fixture SKU, so the multi-SKU
inspection control uses KSOS; invalid byte input omits `ff fe`, which Python
correctly recognizes as a UTF-16 BOM. No product assertion was weakened and no
test was skipped, disabled or marked xfail.

## Integrated verification

Pending the reviewed T-1312 dependency. Final revision, complete command-output
transcript and canonical unfiltered check result will be recorded after merge.
