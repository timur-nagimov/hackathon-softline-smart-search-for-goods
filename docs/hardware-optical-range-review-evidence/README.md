# Corrected optical-range component DEV evidence — 2026-11-26

Run with Python 3.12+ from any working directory, without dependencies or a catalogue:

```sh
python3 -B -E -S /path/to/checkout/docs/hardware-optical-range-review-evidence/verify.py
```

Keep the sibling `hardware-optical-measurement-evidence` directory when exporting.
This driver reuses its unchanged `read_pairs`, body hashing and `ReplayMetrics`;
the corrected 38-control schema has a separate validator here. It checks original
compressed sizes/SHA-256, all 466 ordered complete response pairs and body hashes,
the complete changed-record inventory, all 38 controls, pinned source/input hashes,
and recomputes both full official aggregate objects using the archived original
metric implementation, frozen query rows and 12,538-product category evidence.
Every historical package file is also checked against the pinned byte identities.
No search server is started and no current application modules are imported.

The candidate is `e1de7e501a136401a653347341ca6af3fef29e71`, including the correction
for nonbreaking hyphens and tildes. The baseline interpreter is original
`03b4f5a2d65e42ac1ab52eb109bc20cfcd4418fd`, SHA-256
`8a936a2bf333eabff50ef069b1b055ca87a9b9e0b32144fed7bedc10f097cd08`.
Both arms use the same other merged runtime, fixed seed 0 and original source
generation. `comparison.json` retains every original source, runtime and frozen
input hash, 466 paired body hashes, both aggregate objects and the actual changes
list. `manifest.json` binds that original report and the supplementary replay files.
The corrected understand module SHA-256 is
`517c62fc9ea81a1af23a158920b0399bb86410cd56634d2e3dfd59a1ec3c6997`.

There are **zero changed DEV bodies**. Both aggregates reproduce Hit@1
0.9586956521739131, Recall@4 0.9652173913043478, nDCG@10 0.9671539574701183,
MRR 0.9615424430641821, intent accuracy 0.924892703862661, empty rate 0 and
four-card rate 1. Denominators remain 460 for Hit/Recall/MRR, 457 for nDCG and
466 for coverage/intent; the CLI outputs the entire objects, including counts
and metric coverage. This is scoped component DEV evidence, separate from
T1155's final integrated held-out evaluation and genuine website observations.

The 38 complete controls comprise 36 camera responses (search/HTTP × memory/SQLite
× two original names plus seven synthetic separator queries) and two genuine
CSP5.0 search controls. Synthetic queries retain original source camera offers;
they are not additional observed catalogue names. `camera-sources.json` derives
the unchanged SKU451723/453857 names, vendors, URLs and 42522/2344 RUR prices from
the independently retained XML witnesses at
`docs/audits/catalogue-name-sample/witness-source.xml.json`; its source hash is in
the manifest. Control validation checks these identities, selected variants,
version constraints, explanations, matrix completeness and four distinct families.

## Exact recovery and custody

The original producer workspace was cleaned before the corrected consumer-copy
ACK. Custodian A1190 recovered the five original byte sequences and verified them
against independently supplied producer sizes and full hashes (#2852/#2856),
reporting #2944/#2945. Its stable Mac staging path was unavailable to this runner.
Lead authorization #2977 formally amended T1299 to permit the identical local
lossless recovery. This was **local recovery, not a direct custodian copy**.

On this runner the corrected report's embedded artifacts (source revision
`4b88025`, `docs/hardware-optical-measurement-identity.md`) supplied controls via
base64 decoding, comparison via base64 decoding then gunzip, and capture.py via
the first Python fenced block, preserving the script's final LF and excluding
the display-only blank line before the closing fence. The two full gzip streams
were copied from the historical T1293 archive at merge `955b45e`. Only bytes
`[4:8]` of each copy were replaced with little-endian uint32 MTIME `1795721328`.
All other header, compressed and trailer bytes remained unchanged. There was no
recompression, search recapture or response substitution. Identical historical
body content alone would not prove original compressed identity; all five full
sizes and SHA-256 values below independently matched the original producer pins.

| Original artifact | Bytes | Original SHA-256 |
| --- | ---: | --- |
| before-dev.jsonl.gz | 16644716 | 061e17cfd6419d8a23fdd51f1eb8dcdb98e46adb69b7dc22e933fb6a01450da4 |
| after-dev.jsonl.gz | 16644715 | ee57c563016f60e04911dae6097dc849ca3c140e1ec05588d7a02ce09e708dec |
| controls.json.gz | 153436 | 5907ae577fbb8c799984fba2d015260b21549440ee2a70283ce5656b70906258 |
| comparison.json | 109752 | c7af2006da8ca16c4a3d4785a8279cc0324566f130ae591b4924404db5f87097 |
| capture.py | 6403 | 2c2f04328b168d1adca9718f3465fabfca315d7ad997c40cca9e214ba03df601 |

Ordinary ignored copies were independently read back in
`data/optical-review-retention-staging` before sending the exact five-file recovery
ACK to lead (#2990) and custodian (#2991); lead confirmed #2994. Those consumer
copies remain available through archival review. The five files committed here
are untouched copies of these verified original byte sequences. A local Ruff
I001 exemption preserves capture.py's original import spacing and original hash.
The older rejected-revision T1293 package remains byte-identical and separately
scoped. Supplementary metric/query/category files are byte-exact copies from it,
also bound to the corrected report's metric and query input hashes.

## Validation

`tests/test_optical_range_review_retention.py` exports both evidence directories
and invokes the standalone CLI from an unrelated cwd with `-B -E -S`. Novel
three-query miniatures retain two distinct nested response changes (citation
content and currency), reconstruct both bodies exactly, and reject truncated
gzip, corrupted body, missing/extra change records, incorrect changed bodies,
bad source pins and damaged/duplicate controls, even when outer hashes are resealed.
All original bytes plus replay support total less than 50 MiB. No application,
feed/index, frozen evaluation or historical verifier files are modified.
