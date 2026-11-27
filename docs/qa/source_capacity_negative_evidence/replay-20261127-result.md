# Independent unchanged-oracle staged replay

One authorized replay passed **66/66** original cases, exit 0, in 1.43 seconds.
The original 30-failure/36-pass observations remain unchanged history. This is a
synthetic staged diagnostic, not current-main or catalogue acceptance.

Run: 2026-11-27 06:58:07.190842–06:58:08.753481 UTC, actual R1001 host
`nagimov-timur-x`, existing Python 3.15.0 / uv 0.13.8. Checked HEAD:
`6fb740ff5a3f51a3e77dda120fee359484e61087` (documentation checkpoint following
recovered `54a4877cb44ba497959d20410d0739a5fdc3fb77`).

```text
.venv/bin/python docs/qa/source_capacity_negative_evidence/replay-staging/run_replay.py run
pytest.main(['tests/test_source_capacity_negative_evidence.py', '-q', '--tb=short'])
66 passed, 1 warning in 1.43s
exit_code=0; unchanged=true; reports=66; observations=66
```

The ignored capture harness adds the staging directory to `search.__path__`, then
uses the original pytest module. A Python profile hook captures returns from its
original `observe` function during those same 66 calls. Application functions,
tests and assertions are never replaced or patched. No recorder, second test run,
installation, feed read, listener, full check or merge was used.

The existing Starlette/httpx deprecation appears during import. Pytest also reports
an anyio assertion-rewrite warning because the capture harness imports the test
before pytest starts. Neither warning hides a failed or skipped case.

## Runtime custody

The preflight report records the two missing Git objects and lossless original
relays. Rank requires the checkpoint parser; lead #5304/#5314/#5316 independently
confirmed its exact bytes against locally readable `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
Only these three original source files were loaded from ignored, mode-0444 staging:

| Runtime module | Original Git source | Bytes | SHA-256 before and after |
| --- | --- | ---: | --- |
| search.capacity_evidence | `0928b0e7cecbb290f7835edb20d9def7bc9049fd` | 8845 | `335b9e5f0ff200068a9cdb9383d03087bd1807289e8b24edc8a9b36fe9a93495` |
| search.rank | `3fc4288cb1ece3b9054ced51aa8c4d8c5690d8f2` | 32523 | `d9ddac402e4c199b58e57c68185e6d060c25982b45a7d3a3e10c15d6facc5577` |
| search.understand | same rank checkpoint; byte-identical local `b48db304` source | 60327 | `4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8` |

Actual API and context are the recovered branch's base implementations, not a
merged integration. API SHA-256:
`6283ed17200c9a752f75a33052c52c2421b96c4b0cf3cf53a7ef3dcabacfc3dd`;
context SHA-256:
`8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc`.
Other application modules and knowledge files remain at recovered `54a4877`.
Full imported file paths and hashes, including dependency modules and modules
first imported during the run, are retained in the new custody artifact.
Lead #5318 received the actual runtime and source custody ACK before execution;
#5319 acknowledged it. Terminal result was reported in #5320.

All 1,590 tracked file hashes and HEAD were equal before and after the run.
The helper/rank/parser bytes, modes and all pre-imported runtime file hashes
were equal. All 66 original cases, raw products, ordered parameters, queries,
profiles and expected outcomes compare equal to the original observations.
The tests also pass their source, API snapshot, response and profile preservation
assertions. Oracle SHA-256 remains
`3049b1aeca802b57d3b3c1c7af728fb8c74d76d8697a501af7fbccfac637662b`;
original observations SHA-256 remains
`333c5b255d24f26d1edb49e9a651d79a03d24b0b9e6fe89b7ab774872d3d84bb`.

## Public outcomes

| Original witness group | Search | Cached API selection | Context |
| --- | --- | --- | --- |
| Four spaced RU/EN title negatives | conflict | conflict | conflict |
| Two negated description ranges | conflict | conflict | conflict |
| Title versus upper/repeated parameters; placeholder plus negative title | conflict | conflict | conflict |
| Three joined negatives | conflict | conflict | conflict |
| Unfamiliar repeated fields; unsupported description syntax; absent capacity | unknown | unknown | unknown |
| Five positive exact/range/unit controls | match | match | match |
| Known different exact count | conflict | conflict | conflict |
| Cheap negative SKU versus positive peer | positive SKU, match | requested negative SKU, conflict | original selected negative SKU, conflict |

Joined negative expectations always allowed conflict or unknown; no test expectation
changed when their observed status became conflict. In the peer's selection path,
`selected_sku` in the captured ranked card is the positive SKU, while the actual
`selection` response explicitly evaluates the requested negative SKU. Context
preserves the SKU from its broad, unconstrained search.

Evidence A1: all original search/selection/context negative-count assertions pass;
ordinary positive ranges and units retain their original expected meanings.

Evidence A2: all original contradiction, unfamiliar-value, placeholder, raw-field
and caller-preservation assertions pass. Full expected and actual public responses
are preserved for all 66 observations; no remaining failures were suppressed.

## Artifacts and remaining gates

- [Strict pytest log](replay-20261127-0658-pytest.log), SHA-256
  `3ac4b0a76783bc2554cc4ded8e8ef8868f7e0f417084db0f9210e83f5a1a2375`.
- [Complete new public responses](replay-20261127-0658-public-results.json), SHA-256
  `f1aa2620492e0a58ca8e3d40d53e737f86f45b5939d913a62928ddba6a47592a`.
- [Runtime and input custody](replay-20261127-0658-custody.json) records full runtime
  module pins and SHA-256 identities of the original full before/after manifests,
  which remain in ignored staging. The original evidence is never overwritten.

Final acceptance remains unverified. The contract requires prompt BLOCK after
documentation and handoff. Still required: reviewed T-1416/T-1417/current-main
integration and unchanged independent oracle; all actual memory/FTS/API/context
behavior; a durable independently verified full catalogue/index; fixed 466-DEV
paired complete payloads and official quality without regression; admitted
`scripts/check.sh`; runtime-verified actual-other-vendor, actual Claude account,
and new native-validation gates. This phase authorizes no submit or publication.
