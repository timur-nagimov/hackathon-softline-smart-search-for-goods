# Complete-router source evidence

`search.router_scope.router_evidence(product: Product) -> dict` is a pure public helper
for T-1236 integration. It returns detached JSON values:

```python
{"complete": True, "evidence": [{"field": "name", "value": "…", "reason": ""}],
 "exclusions": []}
```

`complete=False` means the supplied source does not confirm a complete physical router.
It does not remove or rename products, assert availability, prove query relevance or check
compatibility. T-1236 owns the semantic query scope and rank/FTS/API integration; exact module
search must continue to retrieve the original module. There is no shared wiring in this task.

The caller passes original catalogue Product/Variant fields. An explicit electronics
`product_type`, an explicit router noun in the complete title, and a router functional leaf
or a router device-type parameter are required. Router identities may appear after arbitrary
vendor/model prefixes. There is no vendor allowlist and no query argument. The known noun
forms cover Russian маршрутизатор/роутер and English router, including Wi-Fi, wired and LTE
source leaves. Router ancestors, numeric category IDs, descriptions, price, availability,
WAN protocols and compatibility mentions do not independently prove completeness.

Every supplied SKU title and original `Variant.raw_fields.fields.name` entry is checked.
Different normalized original titles leave identity unconfirmed, including different model
numbers. Explicit model parameters (`Модель`, `Модель устройства`, `model`) must occur as a
whole normalized span in that SKU title. Missing model parameters are not invented. Repeated
source type/device-type/delivery/model parameters are checked individually; a good value
cannot override a conflicting or unknown one. Missing optional SKU params may be supported
by explicit Product type/category fields; a missing Product type never is.

Accessory, option, chassis, service, licence/software and other-device nouns are checked
before positive router words, anywhere in the title or functional leaf. An explicit
for/compatible reference also stays unconfirmed. This deliberately conservative helper can
reject mixed modem/router identities, descriptions in titles, or unfamiliar leaves until
source evidence is reviewed. A broad `Сетевое оборудование` leaf needs an explicit router
device-type parameter; missing category paths can also use that parameter. Unknown or
conflicting supplied leaves cannot be overridden by a positive device-type parameter.
It is not a general networking taxonomy and does not infer identity from model-number lists.

Evidence entries identify the exact input field, its original string value and an optional
reason. `exclusions` contains unique machine-readable reason codes in encounter order:

| Code | Meaning |
| --- | --- |
| `type_unconfirmed` | Product type is missing, unknown or not electronics |
| `type_conflict` | A supplied SKU product-type parameter is not electronics |
| `delivery_unconfirmed` | A supplied delivery-type parameter is not physical |
| `device_type_unconfirmed` | A supplied device-type parameter is unknown or not a router |
| `model_unconfirmed` | An explicit model parameter is absent from the original SKU title |
| `accessory_or_service` | Component, option, software or service identity evidence |
| `other_device_identity` | Another device identity appears in a title |
| `incidental_router_reference` | The title describes a for/compatible relationship |
| `router_identity_missing` | A supplied complete title has no explicit router identity |
| `source_identity_conflict` | Original Product/SKU titles disagree |
| `category_conflict` | The functional leaf identifies another device |
| `category_unconfirmed` | A supplied functional leaf is unfamiliar/unconfirmed |
| `router_kind_unconfirmed` | Neither functional leaf nor device-type param corroborates router |

Callers should depend on `complete` for scope membership and use evidence for diagnosis;
these reason codes are not localized customer explanations. Calls do not mutate source
fields, cache mutable Product objects, read files, access the network or retain output aliases.

## Source and verification

[router-scope-source.json](router-scope-source.json) is the **exact original** source-only
XML title inventory from commit `4348fb85b44ba7ff01519339e203943f3085db18`, original path
`docs/qa/2026-11-26-1636/router-source-witness.json`. The lead supplied a lossless compressed
handoff with independently pinned size **283063 bytes** and SHA-256
`9cde5d0a13a7df84533724c5c130d1ced05bcd83db8407ee3412ce34dffe0f7c`, both verified before writing.
The original method, rows and feed SHA
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` remain unchanged.

The witness has 166 matching-title rows. Tests reconstruct **derived Product wrappers**
using only recorded title, URL, SKU, type params, stock and categories. Vendor is absent,
prices remain unknown, and unrecorded parameter units are `None`; these are not claimed to
be full parser output. The versioned feed sample contains one genuine complete router,
TL-MR3020 SKU84937, and no expansion-module witness. Its 348 products provide actual
`parse_feed()` output for that positive and other-product/immutability controls.

All nine available LTE witnesses (84937, 371481, 372541, 424281, 462209, 490422, 535738,
535739, 535745) confirm completeness. The original modules 473263/473262 remain false
with their exact original identities. Extra genuine Wi-Fi/wired and unavailable router
controls avoid treating those nine as an exhaustive catalogue inventory or tying identity
to stock. All invented vendor/accessory/ambiguity controls are explicitly synthetic tests,
not knowledge records, source products or evaluation-label changes.

Focused verification using existing dependencies:

```sh
.venv/bin/ruff check src/search/router_scope.py tests/test_router_scope.py
.venv/bin/pytest -q tests/test_router_scope.py
```

### Author canonical verification, 2026-11-27

One admitted, unfiltered `bash scripts/check.sh` passed on actual R1002
(`10.211.59.139-vpn.dhcp.yndx.net`, existing CPython 3.14.7 environment).
Frozen HEAD `6601c7fdea979c4ed3072760eea659ea1f7931d8` normally merges original helper
commit `7a1ece8239660e68c395d586016e9cbc7066f139` with pinned green main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. Ruff passed; **5377 tests passed**
(including all 108 router tests), with one existing dependency deprecation warning,
in 572.96 s. Command exit was 0; guard elapsed was 585.488149 s, finishing
at `2026-11-27T05:31:40.987120Z`. Historical focused verification was not repeated separately.

The exact committed T-1427 appendix guard was 4842 bytes, SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`,
with 7e9-byte job and 8e9-byte runner-union thresholds. Independent complete numeric
host preflight at `05:21:44.720925Z` found no heavy job and PID-deduplicated runner
RSS 635666432 bytes; the guard's immediate preflight also passed. Across 1068 snapshots,
**sampled** job/runner-union RSS maxima were 6134677504/6699368448 bytes.
No guard threshold fired. Configured polling was 0.5 s; 1067 observed gaps had
min/median/p95/p99/max 0.535150/0.545791/0.550036/0.591835/2.209133 s.
Exactly one gap exceeded 1 s; bins <=0.55, (0.55,0.6], (0.6,1], >1 s contained
1012, 54, 0, 1 gaps. These samples establish no continuous RSS bound; the late sample
is retained, and no retry was performed.

All 1638 tracked hashes and HEAD matched across independent and guard before/after
freezes, SHA-256 `1679429f10f5276305845050de3b5f398390f63b44d77f632d349e1b4e38359e`.
The original source witness retained its exact size and hash above. Independent full-host
numeric cleanup at `05:31:44.738977Z` found all 175 observed job PIDs, descendants,
job PGID 50680 and guard PID/PGID 50676 absent. Cleanup evidence SHA-256:
`1fe4ab717cfca158f2843a14cf406e6deb9f70907892b78cf943a9b5c290cf0b`.
Ignored local artifacts are under `data/router-scope-check/author-a1517/`;
`summary.json` records the gap distribution and artifact sizes/hashes. Check log SHA-256:
`bdbeb1c89d68d273f910fa504f7d2c42b205deed4679dd60cacc7f323e866e58`;
memory trace SHA-256: `0f0a14f9645823605973f9fafe8e9ebab674e7ab9b4720b65f819f728b243f10`.

The publication holds recorded with this historical author pass were superseded by
lead reset #5424 and the current T-1379 contract: merge current `origin/main`, run
one plain `bash scripts/check.sh`, then submit for the hub's check and review.
T-1236 still owns search integration, real full-catalogue HTTP/FTS behavior
and the fixed 466 DEV quality comparison; this helper check does not certify those.

### Submission check timeout, 2026-11-27

After fetching and merging current `origin/main` (`b48db30`, already an ancestor),
one plain `bash scripts/check.sh` on `7cf1f29` exited 0: Ruff passed and all
5377 tests passed, including the 108 router tests, in 660.67 s. There was one
Starlette/httpx dependency deprecation warning. The working tree was clean.

Submission S-1336 was subsequently refused by the hub's R-1002 check because its
600-second limit expired at 75%, after all router tests had passed. This is a
suite runtime failure; the local pass does not establish compliance with that
limit. No tests were skipped or weakened. The router-only suite historically
took 0.83 s. Shared suite/runtime changes require separately assigned ownership;
the lead was asked to arrange that fix or adjust the runner limit in message
#5522. A successful hub check remains required before acceptance.

### Resumed validation after T-1443, 2026-11-27

Merged current available `origin/main` (`cc4bcfe`) in
`dc2e51e5a638f3315817cd7940b79fcee309f10e` and installed its committed lock with
`bash scripts/install.sh`. One plain `bash scripts/check.sh` exited 0: Ruff passed
and **5834 tests passed**, including all 108 router tests, in **562.02 s** with
three existing Starlette/httpx deprecation warnings. This was below the hub's
600-second check limit. The original witness retained its exact size and SHA above.
Local log: `data/router-scope-check/attempt-a6/check.log`, SHA-256
`c5f7ce96a028251ce55386ce0ba829651203c79e589b067ed8e7c8ec7de41f5a`.

During this check the lead announced accepted T-1470 archive-work reuse. The local
vault's main ref lagged that merge; messages #5819/#5820 authorize a dependency
merge of exact accepted head `54e1af7df74a2dc8fe60f79dd978f62d21e002fa` before
final validation. The pass above predates that dependency and does not claim to
validate it. No router implementation, source witness or test assertions changed.

### Final dependency-integrated validation, 2026-11-27

Fetched the accepted T-1470 branch and verified its head equals the exact SHA
above. Merged available `origin/main` (`07af805`) in `5f3c1ab`, then merged that
accepted dependency in `e29c8566a8c8ea6c3bf25bc230ed2d7517b03521`, following
the lead's vault-sync correction. These are dependency merges, with no edits to
their shared files. `bash scripts/install.sh` succeeded with the committed lock.

One plain `bash scripts/check.sh` on `e29c856` exited 0: Ruff passed and
**5971 tests passed**, including all 108 router tests, in **364.20 s** with
three existing Starlette/httpx deprecation warnings. No tests were skipped,
weakened or deleted. This validates A1's genuine and novel router controls and
module/accessory/service/software exclusions, plus A2's unknown/conflicting
evidence, other-device rejection, source immutability and detached results.
The original witness remains exactly 283063 bytes with its pinned SHA above.

Local final log: `data/router-scope-check/attempt-a6/check-final.log`, SHA-256
`e508a2cac69c37f02396520dd64eafd4d0d667ab1ffad34a5ee55646b6688083`.
The hub's independent check and review remain the submission gates. T-1236
continues to own full-catalogue query/rank/FTS/API integration and the fixed
466 DEV comparison; this task provides only the pure helper and its evidence.
