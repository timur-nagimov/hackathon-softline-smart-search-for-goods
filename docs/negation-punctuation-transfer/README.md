# Corrected punctuation evidence transfer

Status: preparation only. **The nine original payloads have not been received on
this R1001 attempt. There is no published capture manifest or receipt ACK here.**
The independent inventory totals 35,770,752 bytes; this document does not claim
that the bytes were inspected. Current main's T1355 gate also prevents a new
canonical check until explicit admission. Normal green submission remains required.

`producer-pins.json` transcribes the producer's nine rows in T1232 message #3397
(the inventory independently sent to the lead as #3396/#3410), before any local
copy. Custodian #3458 verified and retained those originals on R1002. Producer
original relative paths are resolved against `data/negation/punctuation-review/`;
the custodian's ordinary-file root is:

```
/Users/mikemoiseev/Documents/Codex/2026-11-26/new-chat/outputs/hackathon-softline-smart-search-for-goods/data/catalogue-source-handoff/punctuation-staging/
```

Capture revision is `b63759f52a5dcf0e739c11dd7df49e20fe2ec1fc`, corrected production
revision `a7d2510`; the baseline substitutes `24053006f93e169c7db944cd1a83aae23cd98f6e`
understand.py into that same merged runtime. A later transport commit is not a new
capture revision. Reported producer results (466 equal pairs, 32 source controls)
belong to that capture; T1345 owns independent complete-body reconstruction proof.

## Ordinary-file transfer

The standalone Python tool accepts a separately supplied pin inventory, checks
every pathname/size/SHA and revision, stages exact copies, checks destination
readback, then renames the new directory into place. It rejects missing, extra,
duplicate, unsafe or nonordinary inputs. It does not decompress, recompress,
import or execute the capture's `.py` files. Run with a NEW output directory whose
parent exists and contains no symlink components:

```bash
.venv/bin/python docs/negation-punctuation-transfer/transport.py publish SOURCE NEW_BLOBS --pins docs/negation-punctuation-transfer/producer-pins.json
.venv/bin/python docs/negation-punctuation-transfer/transport.py materialize NEW_BLOBS NEW_RECEIPT --pins docs/negation-punctuation-transfer/producer-pins.json
```

`SOURCE` must contain exactly the nine pinned originals. `NEW_BLOBS` contains only
`manifest.json` and the `.blob` files; the manifest records
`original_path/blob_path/bytes/sha256` plus capture/corrected/baseline revisions.
Keep this payload directory separate from the guide, pins and validator so its
exact-set check can detect extra blobs. Once accessible, commit the verified new
payload directory under this owned directory. Never update the independent pins
to accommodate a mismatching source or derive them from the new manifest.

Historical rejected S1304 evidence belongs under `docs/negation-transfer/` and has
a different nine-file inventory (34,958,359 bytes). Do not mix inventories, replace
historical bytes, recapture evidence or copy the raw feed/index. This attempt's
base main does not contain that historical transport directory; no historical
file has been modified.

Retain R1002 custodian originals until T1345 ACKs its own ordinary-file receipt
against the independent producer pins after normal publication. A producer result,
local synthetic test or custody ACK does not replace that consumer receipt.

## Bounded validation

```bash
.venv/bin/ruff check docs/negation-punctuation-transfer/transport.py tests/test_corrected_negation_transport.py
.venv/bin/python -m pytest -q tests/test_corrected_negation_transport.py
```

Synthetic tests cover a novel binary and punctuation-containing nested pathname,
CLI publication/readback, altered bodies, producer-pin/revision mismatches,
missing/extra/duplicate entries and traversal/symlink rejection before output.
These checks do not establish A1: exact source receipt, historical comparison,
merge of current origin/main, admitted canonical green and normal submission
remain pending.
