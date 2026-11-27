# Licence query polarity integration

`understand()` consumes T-1375's `parse_license_polarity(original_text)` helper.
The helper interprets query clauses only; it cannot establish source entitlement.
Public dataclasses are unchanged. Additional JSON constraint keys are:

* `excluded_license_types`: a nonempty list in canonical `new`, `renewal` order.
  A negative-only request excludes those types without implying the other type.
* `license_type_ambiguous`: `true` when positive requirements cannot be reduced
  to one supported type (including either/or, contradiction, or both exclusions).
  Omit `license_type` in that case; absence does not certify fulfilment.

`license_type` retains its existing `new`/`renewal` contract for an unambiguous
positive request. Omit empty exclusions and false ambiguity. Consumers must
enforce exclusions and ambiguity conservatively on actual selected SKU evidence.
Unknown source metadata must remain unknown. An explicit exclusion must never
produce a relevant or matching SKU. Disjunction must not become renewal-only.

## Prior query-only implementation phase

HUMAN4939/4961 allows only the licence-query part of `understand.py`, this doc,
and `tests/test_license_type_polarity.py`. `rank.py` remains outside this phase's
ownership (T-1397 initially; T-1408 after standing update 5020).
The source-entitlement repair for A3 and rank enforcement of the additive keys
remain required later; they are not implemented or certified by parser tests.
The final reviewed prerequisites are T-1232, T-1350, T-1375. There is no helper
fallback or duplicate grammar. Diagnostic injection of exact original helper
bytes is not a reviewed merge or ordinary-runtime acceptance.

The unchanged rank evaluator currently treats the additive keys as unknown
constraints. Positive-type selection tests below therefore check the existing
`license_type` verdict and selected SKU binding, not fulfilment of the complete
new constraint set. The negative-only/contradictory API tests check interpretation
transport only. They do not assert that rank already enforces those requests.

## Tests-first evidence

On unchanged base `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`, ran:

```
.venv/bin/python -m pytest tests/test_license_type_polarity.py -q --tb=short
41 failed, 4 passed, 1 warning in 5.17s
```

The cases use a clearly synthetic four-family catalogue, distinct new/renewal/
unknown SKUs, original price/URL binding, RU/EN polarity and punctuation,
disjunction/contradiction/opaque quoted identities, source immutability,
memory/fresh SQLite FTS/real TestClient `/search`, entity exclusions and existing
version/year/term/users/platform constraints. Independent expected results are
literal test inputs, not outputs computed by the helper. The dedicated tests
do not yet establish full negative-only/ambiguity/source-SKU enforcement.

## Remaining final gates

* Reviewed prerequisite merges and ordinary-runtime replay without injection.
* Reviewed integration of the bounded rank source-side repair below, including
  negative-only/ambiguous/unknown enforcement on search and variant selection.
* Own durable full-feed/index custody with independently verified hashes; fixed
  466 DEV complete before/after responses and official metrics without regression.
* Explicit actual-host admission for the required unfiltered
  `bash scripts/check.sh`, canonical/native validation and actual other-vendor review.

This phase permits no full suite, feed/DEV run, install, native push or submit.

## Bounded source-entitlement checkpoint (A-1555)

The updated T-1357 contract and lead messages 5233/5235 assign only the licence
evidence/status/eligibility branches of `rank.py`, new source tests, and this note.
The earlier query checkpoint `38b04120d1c66f9230262d666b645e4830ecf29a` and its
53 tests remain unchanged; current parser ownership belongs to T-1243.

`_constraint_status()` now uses the original shared polarity parser on each raw
licence-type field separately and on the actual selected SKU title. Repeated
fields retain their boundaries and order. A whole type-field label `Полная`,
`Новая`, `Первичная`, `full`, or `new` supplies its omitted licence noun locally;
the source string is unchanged. There is no duplicated negation grammar. A
populated field no longer hides a contradictory SKU title. Product names,
descriptions, cheap siblings and query interpretation do not prove entitlement.

A match requires a consistent explicit positive source assertion. Negative-only
source text never supplies its opposite type. Conflicting or disjunctive source
assertions remain unconfirmed. `excluded_license_types` matches only an explicitly
asserted allowed type; an excluded type conflicts. Ambiguous requests remain
unknown. The narrow licence eligibility guard keeps a card with an unfulfilled
licence requirement out of relevant results while preserving the selected SKU,
its price, URL and the independent constraints. Such cards retain the section
requiring constraint verification.

Tests-first commit: `3b53465`. The new synthetic controls separate plain positive
requests with difficult source fields from compound request/source cases. They
exercise in-memory search, a freshly persisted SQLite FTS catalogue, real HTTP
`/search`, direct and cached `/variant-badges`, contextual evidence, four distinct
families, unchanged raw catalogue serialization, and selected SKU/price/URL binding.

Actual runtime: Codex/OpenAI on `nagimov-timur-x`, Darwin arm64, existing Python
3.15 environment. This is not an actual Claude or other-vendor review. The local
tracked helper is still unmerged. A single bounded diagnostic process recovered
the original helper with `git show bf3ad7158d4673e44efe7824f2f9e4f6e79f1933:src/search/license_polarity.py`,
independently checked 6,357 bytes and SHA-256
`e75935b20094ea50c88d99e6965c2d3bdfa1978ddd7ae4902055aaf4ab4119d8`,
then loaded the exact read-only ignored file into
`sys.modules["search.license_polarity"]`. No rank/API substitute was injected.

The independent T-1404 test source was recovered unchanged from
`41a0cde:tests/test_source_licence_negative_evidence.py`, 9,578 bytes, SHA-256
`b014efd26772d3263fa010081320d3cd2c9b3686e582cb5c621ed59cd741b7ea`.
Both recovered files are read-only under `docs/__pycache__/t1357/` and ignored.
The diagnostic called:

```
pytest.main(["tests/test_source_license_polarity.py",
             "docs/__pycache__/t1357/test_source_licence_negative_evidence.py",
             "-q", "--tb=short"])
112 passed, 1 warning in 8.46s
```

That is 84 new controls plus the original 28 strict T-1404 controls. The latter
also cover recommendations and contextual recommendations without edits to those
modules. The warning concerns the environment's Starlette/httpx deprecation.
The shell initially could not create its heredoc temporary file in the sandbox;
the same bounded command succeeded with tool-granted escalation. Scoped Ruff and
`git diff --check` passed. No server was left running.

Diff review then found an ordinary positive source case worth preserving:
`Новая лицензия с поддержкой` explicitly asserts a new licence despite also
mentioning support. A support/upgrade/migration label alone still cannot assert
new/renewal, but auxiliary words no longer override a consistent positive type.
Eight additional RU/EN new/renewal controls cover this correction. One further
bounded replay, justified by that source change, verified both original hashes
again and ran the same two test files:

```
120 passed, 1 warning in 1.22s
```

Final focused evidence is 92 new controls plus 28 unchanged independent audit
controls. The whole new diff against `38b04120` was reviewed; the earlier query
source/tests have no diff. The final dedicated source controls and rank file pass
scoped Ruff and whitespace checks.

* A1: isolated RU/EN mixed-polarity/inverse and negative-only requests select an
  explicitly allowed SKU consistently in memory, fresh FTS and real HTTP. Unknown
  entitlement stays unknown in direct and cached selection. Genuine catalogue
  and reviewed merged-runtime acceptance remain unverified.
* A2: isolated disjunction/contradiction cannot confirm a type or make an excluded
  SKU relevant. Backend interpretations and selected-SKU verdicts agree, and raw
  synthetic catalogue serialization is unchanged. Frozen 466 DEV complete
  before/after responses and official no-regression metrics remain unverified.
* A3: the original 28 strict source audit controls and new source controls pass,
  including the exact source `Новая лицензия, не продление` under a positive
  renewal request on `/search` and direct/cached `/variant-badges`. Repeated
  contradictory fields, inverses, title conflicts and unknown controls cannot
  match; ordinary positive evidence and SKU/price/URL binding survive. Reviewed
  runtime/genuine-source/final integration acceptance remain unverified.

This is isolated checkpoint evidence, not final A1/A2/A3 acceptance. Reviewed
T-1232/T-1350/T-1375/query/current-main/router/capacity integration, ordinary imports
without injection, genuine catalogue controls, frozen 466 DEV complete responses
and official metrics, canonical unfiltered `scripts/check.sh`, actual other-vendor
and Claude-account review, and new native validation remain required. The bounded
contract explicitly requires a blocked handoff after committing useful work;
it prohibits full suite/feed/DEV/install/publication during this phase.

## Isolated after evidence (not final acceptance)

Tests-first commit: `ba31849`. Integration and all 53 dedicated tests:
`baf876754bfaf677afc0ad505f7554eea7dbd3e1`. Normal fetch and merge of
`origin/main` reported already up to date at
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.

Original helper custody was recovered losslessly from producer A-1532 messages
5024/5025/5026 (also 5028/5029/5030), not recreated. Its documented source is
`bf3ad7158d4673e44efe7824f2f9e4f6e79f1933:src/search/license_polarity.py`;
6,357 bytes, SHA-256
`e75935b20094ea50c88d99e6965c2d3bdfa1978ddd7ae4902055aaf4ab4119d8`.
The independently verified bytes were saved with read-only permissions at
`docs/__pycache__/t1357/license_polarity.py`, an ignored diagnostic overlay.
Custody ACKs: 5038 to T-1375, 5039 to lead. No unowned tracked source was written.

The diagnostic verifies the original helper hash, loads it only into
`sys.modules["search.license_polarity"]`, then calls pytest for this dedicated
test file. It does not inject substitute rank/API code. The command was:

```
.venv/bin/python docs/__pycache__/t1357/diagnostic.py
53 passed, 1 warning in 0.31s
```

Actual runtime: Python **3.15.0** (the earlier progress note's `a1` suffix was
incorrect), Clang 21.0.0, existing venv, hostname `nagimov-timur-x`.
The existing warning concerns Starlette's httpx TestClient deprecation.
The first harness invocation exited 3 before test collection because its Tee
wrapper lacked `isatty`; original error and manifest are retained below. Adding
attribute delegation to the wrapper fixed the harness. No product or test change
was made between these invocations.

All ten pinned runtime/config/test/query file hashes matched before and after
the successful run (full values in the retained manifest), including frozen
`data/eval/queries.csv` SHA-256
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`.
No full-feed/source-entitlement witness or official metric comparison was run.
Scoped Ruff and `git diff --check origin/main` passed.

* A1: isolated mixed-polarity/inverse RU/EN query interpretation and positive
  selected SKU/price/URL controls pass in memory, fresh FTS and real HTTP.
  Unknown metadata remains unknown in search and direct/cached selection.
  Final negative-only eligibility and merged-runtime acceptance remain unverified.
* A2: isolated disjunction/contradiction/negative-only interpretation reaches
  understanding and API without an invented positive type. Complete SKU
  enforcement, full backend agreement for those cases and 466 DEV are unverified.
* A3: **not verified or implemented in this phase**; source evidence evaluation
  in rank is outside current ownership. Existing T-1404 strict oracles remain required.

### Lossless diagnostic records

Each entry below is the exact original file encoded with gzip then base64.
To recover a file: base64-decode `gzip_base64`, gzip-decompress, then verify its
byte count and SHA-256. The runner expects the independently verified helper
overlay above. It is not a helper source distribution or an ordinary-runtime
acceptance command; after reviewed merge, use normal pytest without injection.


```json
{
  "diagnostic.py": {
    "bytes": 2368,
    "sha256": "1169466c108c75f082b5a9e5a21c800049579852db2b24ad83cd4dffd9feaf89",
    "gzip_base64": "H4sIAAAAAAAA/41WS2/jNhC+61cQOkmoQuflJE6hQ4Eu0GOB5pYGAk2OIm4okktSjtWi/71DUXLsPID1QRJnht+8Z5zn+cPF1fqWSG8UCyCIA6vYSIxW4z2BPeOBGCefpWaKdKAsuIpoQ4Jj/AXFzQ4cytM8zzPZW+MC6ZjvlNwux/RCAh2CVAv1uzd6+bYsHF9A/aE1rl/OfthaZzh4f6CMPjtIjwF8yDJnTCD1gkX/xHfRNK1U0DQldYD+7aAoqWUOdPCPV09ZcufrS68ydI1mPRS5khy0h8ZilJwMI7VjXmaWjcowgQgJCtUw0WyjRUWZMe8BDVSgi1mwJHVNbjDcC28OFfUdu1zfHMRoB3shn9GvYrqSw+16c7XeXp6fb66Brc/53Z3YbOBmc7Pml+JqK1p2sbm9E0LcMrjenF+er9eMtddse31xsRF3eRZd9GjoY0bwl3vHVx6Y491q0AKcD0yL6FR1wnNMv3ykMisn4geo3ghQ/uMFjdlkSv4Dn2gAbvoeZuUJMSbUr+KzWeIeRnsafESxI5bFd+CBBtOrSBl2VBn+suAIFtgKdkytfgzgJHjK/Q6ZT5mAdop9zNP9JOwgDE6Tf+39+6QUU2WtiC1P0nuaJKxXYonUUyn5/7ItIAViYcxaMm+B4/m0G2ikNq0zfSo6tJ4FaXSRp/DQ93WHXqZSKzMM9qDgI2SiJ9AIX8QH6h/9zPKPkUJjYT/h9USc7KOx+rCMYY9WJXqRXmXGFdYseQBI8YoRbBqpZWiawoNqKxKYe4ZQER8wTv0c1/iLbHrgxkMSQeWnd46QkcpCcAfwaO0R5JyuWao4Ap1FD1CvGDaYQbAUBvjcMJrkksR7NUfwH+WiklYNvpuUfIGeBMpT3oy48OK4WQbJ0ehhbUBC2Ie8pMbiMMlf85IwT8wQ7BCSPqNE44NAUrV8g4ujLaZ9YczfyJjufM7CO5jkIoFXR8Bl9RkDbySvghvfXIc91gXHaRCH6zSgac+kLh5/trfPfkzPs7CtfYfVnT8lLW3cQ+pI05dOfB6RbIrmcV/2TMsWzUGakDwUE3LahtiIdZ5W4KB7wESKOT/Y6XHw4Dm2fFpOv+JaDMlApAZ4dtM+ZZyDxenKYR5LHQ6R+m2nUd4Bf2lSWDFAzzJE1x3sznBVeYiHP7799nv+hB0G+1A/OKy8WDvSFmWCxBB3aGv0H9exR7srEnt4CGyrYKK/HXGCGB9ibdXLpqUaU7WAJQ/TmKuPl9cyepo0GOufWF4JMQ3DOr0qMqWgnp4VBpZ3TGNk62Vk1mRmHYqoPnxVWZl90SFnSyJp/GuBvTI1ahNDVkQKFUNvfbFIVZgjgX8E6suS/ELyv/HGspTfGZI5Jj2Qv0YfoP+GlhQHc8rsf1OlSQBACQAA"
  },
  "after.txt": {
    "bytes": 650,
    "sha256": "3feb645e7772e5f967db1a7b819f7e78b342d418fe4277759738f6419ea5ac69",
    "gzip_base64": "H4sIAAAAAAAA/51Sy07DMBC85ytWQtywtyGURxAn+AOKOCCkmGSTWHVs49029O9JgAoOFUjMxdqRZ3bWa63/ATiAp3yxOH7Obn4HjCZ56zsG3gyDSTv4Q5DpLfktOvuCcSd98IXOl8hWSEVTr01HjK1hMdGiEEvtLHnRcVfmGQA+MCVGbzo7hK0SO2wSatO1Low4hrTGfjaZfRWHVpz1pHjKJersanFWtOf15TmuVF4sLxSdKpPj//OUcC8mORKhO4qJaiM2+MfPBynhgacDql4kvlUwWumh4r1Af3tVYBmaLwNqrsH66ZpzX9LT6oMg0+hs3kubwgCHfMAOMSSB1cTcfjKGf1ZwBD68mixTCu5CzSXMDbhEbKZqGmn20iF1SB6nDi+OsA+jkoC1ibJJpPbb1r0MLlsWEA0zNSeQ7z/CFBYWusg5ewfHS8tzigIAAA=="
  },
  "after-manifest.json": {
    "bytes": 2498,
    "sha256": "3de99564ac2275556f24a9c8d5ec9f6b1444c5e0281c698eca3dafc00c390e72",
    "gzip_base64": "H4sIAAAAAAAA/+1Wy47cNhC8+yuEPcWAZ8T3wznmA3JJTkGwaPZjR1mNNJE0a28M/3ta+zBiYL8g8EAYgARZ1ayqJvjlXdfdDOs8wjbM083H7oY/A27ddTrzcsfUnXi88NIN01+Mm46HqbssM/K6/txN89bJMMGosxvfLbAvAES+bDAh33zYwU8MtOM2kJJTjqEJSMoZBA1QNFFyjIEZMjXybJ93XR6303M9/mjj0XQ/nWGYPnS/am1d7Zxx6UNn7UebPgb7vvvjlxGmu87Zo9nX4j46OGvM0R99OLr3fz7D8mfG6wZt5B26/33lZe0nuBvO88NhG87XpT/CnYzzp/7TvNz3J8B72Cs5rLNs4zDxYT3Dsh1CNcFLwpL63w7Wx3xgdwDbHx94eujbMPUvJ3jWYF63Cc5PpN+xHT6/irSrfNseN151UVLA/86vJ3AxPbmTY/WxOWNqYIgGS6FaOdUU0ZFvJGBrLkSUgbVIZ2IEkAAtWFupPNM1lnnZq/miIx2vC/Yrw4Kn/jqRaqL+0fHyuDOaVBub5hMDgmexvqaQTKFSSzRUIqfAyJxLEIqobMVzjYnFqL8+PTF+z7HAdP+CnpBAGqEoZrLNxBT2o1nP2AqJDy1DpJadZ0/NE5YQbLaumpayY/8GOlyGV3CnpZDNqhZWyNFp1MB7Ex3q54KzrSYMzaB4lOghsygFNEBBT/QG+HkmHtcXfPRaF8WSaw2t2FJQz2Cs10AnSVQRbCZDKktuRcPtJNiiZpRMNTlqb+BP83KGcfiHXyhcbjkYJBUXuehmbRVVA5wXy64knxW/BgyWnFQxjnJCB5BzU9tCeUt9xvl85m8GS7LWqJdFy1QjmyocmDQ3TppkCVFhQi1cq7HNW8muWvGZQiYLXL9ZoNHd1n7/vx0H5Gnl2+3xwrcXvVyWYXt8oaviiwABQKAsDYVTzDEVB8VG7zVAxkoqVvGzFYKogXDeUcAWksv1le7yqPfQfikdt/k8Ph0EG2pUg4EYa+bKVtAl9SZ6qaA2heQBS7NtN7oWUpXIJUFAGwrAK/L14TjOeL9DxpKK0ufaoIYcGazLSYvCoA5YsfveSCLcYraFUAU0pSTno1Mx4VuCCDbo+QHG/u8rLwOvR1wfniJUJGMUnyoY0WZFI9aFuh++Rv2xE20x1OaOVhNaPDSk6moqJThf8Ubxvz71NMjGy4+W/tHSP1r6/9LS1wlP+pDh/f20LVd+ecIM2y1qZnXSvPv67l9gNwlwwgkAAA=="
  },
  "harness-error.txt": {
    "bytes": 2491,
    "sha256": "b4f48a7b046b9be8824d69b9ddcd9e48ce12092befcbf652d500be268115fbb1",
    "gzip_base64": "H4sIAAAAAAAA/9WVX2/aMBTF3/sprvpCmIjdAP0rdVO3UanS1EmIvTYy5iZ4OHZkO9C87LPPJkGFLd26N+anJL6+8fnp+PjhcTaZPt59mUynX6fvYWYYxznjK4gKbR0Y5KgccCYlSGZd/+bk4XAFwL2QCKf0m0VjqWK5KPQ6dqKoDCUsz6Te0I02K7r0bZlbahVbnTkpFMa2YMbF4+uz8Si74FcXdBYno/PLGIcxSyhZo1pTKea0rMO6EUnOqRUO4zK0ytHS1M+gdbRgQpGyPh1A6Auj4fUAhIKNYWVq0Vqh1e8bB+BaZSIn6UKnzWNlMOp3Vf7oGE9PxwmjkULTVCjh0nSPSzK6PNuCOVDcpdeizMhS6xVpmr5Uk2CGdCms00bwaLVhJre3C8Fd1NTchrX9N1PsJvvaOC7ipazyvKZpQIJmD/RwONxyPmDVRcSghduGdhpw4zPyaPuqWIGDvRlRlNISrss66g+gwT6AeyYtdrA+BioF8z8+wJJcjRr77aR2I3GVUa1yoRSaFzLhIW3IFOh/v7AvKDJhrPM8K+k6zdeOf/Pbf2G/gKZyPuP2UV+fN6gLz0MEH3ayZsIi4DPH0nVm5NHKG1++Rd72dG1NE44PySrFQ6PoXbDMkR2bXXw7NIVQTO7fZ2fJVu2vWdytudTG9/DCZ22nafupDWifKrUl1i101XVSjpTBOGkY7K61V28tYZlztZfPdVEyRz55c7C5xI9ayyjz4tqKqPuO+vv4Qx7cOWfEvHI4MUabG+jNEHug59+RO1gyC0oD29VAr9lIj8BnsYBaVz7UmIIeCTnGinafPa/aOmQL0Jmfaz9+OPkJ5aacX7sJAAA="
  },
  "harness-error-manifest.json": {
    "bytes": 2498,
    "sha256": "6520c696368176242d6677598c84041c2278002f9a67867ee1db297437a8a995",
    "gzip_base64": "H4sIAAAAAAAA/+1Wy47cNhC8+yuEPcWAZ8T3wznmA3JJTkGwaPZjR1mNNJE0a28M/3ta+zBiYL8g8EAYgARZ1ayqJvjlXdfdDOs8wjbM083H7oY/A27ddTrzcsfUnXi88NIN01+Mm46HqbssM/K6/txN89bJMMGosxvfLbAvAES+bDAh33zYwU8MtOM2kJJTjqEJSMoZBA1QNFFyjIEZMjXybJ93XR6303M9/mjj0XQ/nWGYPnS/am1d7Zxx6UNn7UebPgb7vvvjlxGmu87Zo9nX4j46OGvM0R99OLr3fz7D8mfG6wZt5B26/33lZe0nuBvO88NhG87XpT/CnYzzp/7TvNz3J8B72Cs5rLNs4zDxYT3Dsh1CNcFLwpL63w7Wx3xgdwDbHx94eujbMPUvJ3jWYF63Cc5PpN+xHT6/irSrfNseN151UVLA/86vJ3AxPbmTY/WxOWNqYIgGS6FaOdUU0ZFvJGBrLkSUgbVIZ2IEkAAtWFupPNM1lnnZq/miIx2vC/Yrw4Kn/jqRaqL+0fHyuDOaVBub5hMDgmexvqaQTKFSSzRUIqfAyJxLEIqobMVzjYnFqL8+PTF+z7HAdP+CnpBAGqEoZrLNxBT2o1nP2AqJDy1DpJadZ0/NE5YQbLaumpayY/8GOlyGV3CnpZDNqhZWyNFp1MB7Ex3q54KzrSYMzaB4lOghsygFNEBBT/QG+HkmHtcXfPRaF8WSaw2t2FJQz2Cs10AnSVQRbCZDKktuRcPtJNiiZpRMNTlqb+BP83KGcfiHXyhcbjkYJBUXuehmbRVVA5wXy64knxW/BgyWnFQxjnJCB5BzU9tCeUt9xvl85m8GS7LWqJdFy1QjmyocmDQ3TppkCVFhQi1cq7HNW8muWvGZQiYLXL9ZoNHd1n7/vx0H5Gnl2+3xwrcXvVyWYXt8oaviiwABQKAsDYVTzDEVB8VG7zVAxkoqVvGzFYKogXDeUcAWksv1le7yqPfQfikdt/k8Ph0EG2pUg4EYa+bKVtAl9SZ6qaA2heQBS7NtN7oWUpXIJUFAGwrAK/L14TjOeL9DxpKK0ufaoIYcGazLSYvCoA5YsfveSCLcYraFUAU0pSTno1Mx4VuCCDbo+QHG/u8rLwOvR1wfniJUJGMUnyoY0WZFI9aFuh++Rv2xE20x1OaOVhNaPDSk6moqJThf8Ubxvz71NMjGy4+W/tHSP1r6/9LS1wlP+pDh/f20LVd+ecIM2y1qZnXSv/v67l+OmLxiwgkAAA=="
  }
}
```
