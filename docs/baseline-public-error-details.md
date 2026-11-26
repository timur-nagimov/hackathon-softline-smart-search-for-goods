# Cached baseline public diagnostics

T-1367 repairs the SPEC F7/F8, AC-11/AC-13 diagnostic disclosure reported by
T-1364 at source revision `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.
All test observations below are synthetic and are not website quality evidence.

`GET /search?mode=site` now reports the stable reason `Недостоверный снимок`
when cache reading, decoding or provenance validation fails. It retains
`unavailable_provenance`, empty results and empty recommendations. The failure
boundary clears source, date and original status because these fields were copied
before validation and could contain rejected source content. No exception text,
filename or traceback is included. Valid observations and validated unavailable
records keep their original behavior, ordering, source and date. The shared
validator still rejects invalid evidence with its existing validation errors.

`WebsiteBaseline.observation()` also handles a metadata hash read failure as
`unavailable_provenance`, with no observation and a null cache hash. Its generic
reason uses the same constant. Its provenance evidence remains an internal
evaluation record; its path is not copied to the public HTTP response. The
existing raw-hash, missing, robots and parse categories are preserved.

Focused verification uses the installed Python environment without acquisition,
installation, a full feed, or a listening server:

```sh
.venv/bin/python -m pytest tests/test_baseline_public_error_details.py \
  tests/test_baseline.py tests/test_api.py tests/test_baseline_cache_integrity.py \
  data/t1367-audit/test_independent_api_error_detail.py -q --tb=short
.venv/bin/ruff check src/search/api.py src/search/baseline.py \
  src/search/baseline_cache.py tests/test_baseline_public_error_details.py
```

The new tests cover metadata and raw-original PermissionError, OSError and
UnicodeDecodeError; malformed JSON and UTF-8; rejected date, URL and status
content; raw-byte/hash corruption; manual and robots-authorized automated
controls; ordered known/unknown results; byte preservation; and recovery through
the same client or adapter. They also exercise the unchanged shared validator.

The independent T-1364 test is staged unchanged under ignored `data/t1367-audit/`
from commit `fa8aece`. Its 6,709 original bytes were verified against independently
supplied SHA-256
`15b3ccfc0dbb64dd563c2eac7babacee5e3e8b67bc47b0735059417d4d958493`.
The artifact is neither modified nor committed by this task.

On actual runner `10.211.59.139-vpn.dhcp.yndx.net` (R1002), the initial 11 new
cases reproduced nine failures and two valid controls. After repair, all 17 new
cases passed; the final combined run above passed all 138 cases in 10.82 seconds,
including all nine unchanged independent T-1364 cases. Ruff and
`git diff --check` passed. Origin main was fetched and merged
(already up to date at `b90c404`).

Canonical `bash scripts/check.sh` remains unverified pending explicit serial
admission: lead rule 3731 and messages 3821/3837 reserve R1002's heavy slot for
T-1355 recovery. No installation, full suite or publication was attempted.
T-1349 retains ownership of its later authorized-provenance feature; this repair
does not add new provenance types.
