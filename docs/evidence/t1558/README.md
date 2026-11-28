# T-1558 canonical check evidence

Command: `bash scripts/check.sh`, offline, on exact tested commit
`c0b766e106fbaed91883102781e4ba96fa35e489`, integrated main
`903283d6f5c6f728ad1bebe02bdfc8c9e6210000`.

Ruff passed. Pytest finished with **10,342 passed, one failed, three warnings
in 363.76 seconds**; exit status 1. The failure is the historical full-payload
suggestion digest in `test_suggest_layout_inner_words.py`; the separate comparison
with 26 explicit sourced-alias changes among 2,395 inputs passed. This run is
failed evidence, not a green certification.

`start.json` and `end.json` contain SHA-256 hashes of all 3,819 tracked inputs;
they are identical (file SHA-256
`8dfac3139c3170be85e113adae2cc084db2f712e9b87647b0dcdbaad487a8aac`).
`check.log` is the complete captured output (SHA-256
`b2632ec112131ee9bcc2ad6053dd12cfab4699e5b82ab2f490b2f5697ab85312`).
`metadata.json` records the start; `result.json` records the terminal exit,
elapsed time and equality check. Evidence was copied and read after natural
terminal; no tracked inputs changed during the run. This later evidence commit
was not part of the tested commit. Contents contain test output, repository
paths and hashes; no credentials or customer recordings were found on review.

Historical comparison evidence is recorded in agflow handoffs only: the one-off
`uv run --offline --no-sync python tests/test_antivirus_brand_spellings.py`
passed 673 complete unrelated frozen-query HTTP response comparisons on
`c4ab60a8817cab353158d63ac98baae50787b2e7`, against literal baseline
`929e544e891d5d6d260e8b2a869405e3c0b38450:knowledge/intents.yaml`.
Its recorded log hash is
`a43629555fbcd1e68787347e47426958058166b6c47210bb670bed6a3282f41c`;
that historical log and manifest are absent locally, not recovered here.
The baseline revision stays pinned so merging the aliases cannot silently
change the control data. The intervening main merge changed UI code and its
test only; search runtime, YAML, fixture and frozen queries remained identical.

The subsequent narrow retained-comparison repair preserves the original digest
against literal baseline knowledge and pins the current complete digest
`695e0a5530d1a3f60b3ca4b432ce9888bc0e2c419f448a1c6b912eb32fbcf446`
after checking exactly the existing 26 changed inputs. Every field is compared.
Three of those inputs also change category lists as sourced vendor candidates
replace product guesses; category objects retain their original names/counts:

- `Др`: IDs `327030,5584,3775,650` → `327030,5584,650,3775`.
- `Касперс` and `Касперск`: IDs
  `3775,687,171505,3656,650,121467,62564,233731` →
  `3656,650,3775,687,121467,62564,171505`. The displaced firewall leaf
  `233731` (Межсетевые экраны, count 2) disappears.

Serial affected check:
`uv run --offline --no-sync pytest -n 0 -q tests/test_suggest_layout_inner_words.py tests/test_suggest_category_ranking.py`
passed all 25 tests, one dependency warning, in 16.98 seconds. Ruff passed.
This is focused repair evidence; it does not make the failed canonical run green.

The one admitted replacement canonical check **passed** Ruff and all **10,343
tests**, three dependency warnings, in **356.27 seconds** (wrapper 358.48 seconds),
exit 0, on exact tested commit `65180c5e8cc4c075c97b6227d7c3ded5aba1c017`.
Main remained `903283d6f5c6f728ad1bebe02bdfc8c9e6210000`.
Complete output, metadata and manifests are retained in `replacement/`.
All 3,825 tracked inputs remained identical; start/end manifest SHA-256:
`cb0f5a74be53907ecd4f634fd99cb0dbd062932a85dcaa4d1c8683010b5f0ce0`.
Replacement log SHA-256:
`a25352fcbd52e73ec72442a674bdb04e10e461a953882bc6201ded724dd09d87`.
The copied terminal files were read and checked for credentials/customer data;
none were found. Their later documentation commit is distinct from the tested
commit; the normal runner submission check must cover that final commit.
