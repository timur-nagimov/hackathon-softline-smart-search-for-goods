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
