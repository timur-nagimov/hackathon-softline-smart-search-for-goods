# Frozen dev intent audit

This is interpreter diagnostic evidence for T-1073, not the final AC-9 evaluation.
Only rows with `split == "dev"` from frozen `data/eval/queries.csv` are passed to
the merged public `search.understand.understand(query, products)` entry point.
No heldout labels, challenge rows, unmerged interpreter implementation, ranking,
or dataset changes are used.

## Reproduction

Use Python/uv with the committed lock. Copy the genuine feed into this checkout
(copy bytes, not a symlink to a worker workspace), independently check its SHA,
then build and replay:

```sh
shasum -a 256 data/feed.xml
uv run --offline --no-sync python -m search.build data/feed.xml
uv run --offline --no-sync python tests/test_dev_intent_boundaries.py > data/dev-intent-audit.json
uv run --offline --no-sync pytest -q tests/test_dev_intent_boundaries.py
```

The required source SHA256 is
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
The owned copy is 291,988,701 bytes. Its real build produced 12,538 products
(4,413 software, 8,125 hardware), 136,040 variants in 28.721740 seconds.
The index belongs to this workspace and all generation targets resolve within it.
Timing and path fields make metadata hashes local to this build.

The replay emits exact mismatch queries, labels, rationales, mechanisms,
constraints, full returned entities, and the actual product scope with raw
category IDs/paths. It also emits expected/actual counts, a confusion matrix,
and source, canonical index, corpus, dev-row and code hashes. The dev-row digest
is SHA256 of `json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()` in
original CSV order. Full-corpus hashing reads bytes for provenance; heldout
rows are filtered before any interpreter call or label analysis.

## Label interpretation

`docs/architecture.md` defines six canonical intents: `product`, `vendor`,
`hardware_category`, `software_category`, `task`, `unknown`.
`scripts/generate_queries.py` labels catalog names, their purchase-prefixed forms,
and deterministic typo/layout/transliteration variants as `product` (lines
1045–1071). A product name equal to its vendor can therefore have a defensible
vendor reading; an explicit purchase qualifier strengthens the product reading.
Dev category/task rows include a natural-language rationale and an expected raw
catalog category. Raw ancestry and inferred semantic membership are distinct.

`search.metrics` defines intent accuracy as literal expected/predicted string
equality, including no-answer rows. It does not collapse software/product/task
labels into a binary hardware/software score. This audit follows that contract
without relabeling. The denominator is all 466 dev rows: 448 product, 4 hardware
category, 3 software category, 4 task, 1 vendor, and 6 unknown. Relevance metrics
have different eligibility rules and are outside this audit.

## Result and diagnosis

The final run includes merged `origin/main` **fa65a38**, including T-1051 and
T-1071, at audit merge commit `b9ccabd5f40f6395639786cc1f662c384301f0b1`.
The initial merged implementation was replayed twice before that merge; the final
replay keeps the same 48 mismatched queries and the same intent confusion matrix.
T-1051 correctly narrows four Windows Server mismatch payloads from 36 products
to four OS products in raw category `2050`; that scope improvement does not change
their literal intent labels. The exact mismatch table below uses the final scopes.

Public replay matches **418/466 = 0.8969957081545065**, with **48 mismatches**.
At least 420 correct predictions would be needed for 0.90 on this denominator.
That arithmetic does not justify turning two ambiguous labels into product fixes.
All six unknown/no-answer dev rows are correctly unknown; all four hardware
category rows and all three software category rows match their literal labels.
No row is dropped for missing catalog coverage or an unknown prediction.

| Intent | Expected | Actual | Correct |
| --- | ---: | ---: | ---: |
| product | 448 | 405 | 404 |
| vendor | 1 | 17 | 1 |
| hardware_category | 4 | 8 | 4 |
| software_category | 3 | 15 | 3 |
| task | 4 | 0 | 0 |
| unknown | 6 | 21 | 6 |

The product errors split into vendor 16, software category 12, hardware category
3, and unknown 13. Task labels become hardware category 1, product 1, unknown 2.

The table below assigns one primary diagnostic group to each mismatch so counts
remain additive. Groups can share underlying causes; they are not independent
impact estimates and do not predict the result after a fix.

| Group | Rows | Assessment |
| --- | ---: | --- |
| A | 12 | Label/scope ambiguity: defensible vendor/category reading or exact generic-named catalog product. Keep frozen score unchanged. |
| P | 4 | Named platform phrase stripped from genuine product identity. Confirmed new defect. |
| L | 11 | Keyboard letters encoded as punctuation are discarded before layout recovery. Confirmed new defect; some rows also mix scripts. |
| M | 6 | Generated bilingual names swap both alphabets; one-direction layout transforms cannot reconstruct the entire identity. Synthetic coverage limitation; partial vendor/category winners also occur. |
| T | 2 | Generator uses `щ -> sch`; interpreter compares `щ -> shch`. Valid transliteration-convention coverage gap. |
| F | 11 | Short category/vendor match prevents full-name correction, including named software misclassified as server hardware. Confirmed new priority defect; some transliteration/typo forms also expose P. |
| G | 2 | Natural task has no recognized sourced scope. Coverage gap; requires knowledge/product design, not a query-specific patch. |

### New actionable defects and minimal controls

**F: corrected specific identity versus incidental generic scope.** Genuine full
catalog inputs `MDeamon Messaging Server` and `OPC Server Simualtor` (novel typos,
not the frozen dev strings) both return `hardware_category`. The primary entity
is `{target: "category:servers", matched: "сервер", mechanism: "translit"}`,
with 20 hardware keys and raw category IDs `86563,87268`. Expected identities
are `group:16940` MDaemon Messaging Server and `group:436119` OPC Server Simulator.
The unchanged token `server` creates a candidate, so `_fuzzy()` is never reached.
The three dev product-to-hardware rows are genuine identity/type failures.

Isolated synthetic reproduction: with product `Acme Messaging Server`, query
`Amce Messaging Server` returns hardware category; exact `Acme Messaging Server`
and the *more misspelled* `Amce Messaging Servre` both return the named product.
The latter removes the incidental category match, letting full-name fuzzy
correction run. A fix must validate the whole identity without letting arbitrary
fuzzy matches override exact complete product identities or bare hardware scope.

**P: purchase prefix loses a catalog name containing a platform clause.** Genuine
`купить Технософт ПВ-Безопасность для Windows 3.X на 2 года` returns only vendor
`Технософт`, despite `group:64086` having exactly the requested product name.
Constraints correctly remain `{duration_months: 24, os: ["Windows"]}`.
`цена Технософт ПВ-Безопасность для Windows 3.X 2024` similarly returns vendor
with `{year: 2024, os: ["Windows"]}`. The bare exact catalog name works because
of its full-name exception; purchase-prefixed matching uses `_entity_text()` and
deletes `для Windows` from the identity. This differs from removing an external
platform requirement such as `антивирус для Windows`.

Synthetic reproduction: product `Acme Editor для Windows`, vendor `Acme`;
the exact full name returns product, but `купить Acme Editor для Windows`
returns vendor. Preserve catalog identity and external constraints together.

**L: normalize-before-layout loses meaningful physical keys.** With synthetic
product `Ребус`, `understand("ht,ec", products)` returns unknown. The public
`correct_layout("ht,ec", "en_to_ru")` returns `ребус`, which public `understand()`
correctly resolves. The comma is a Russian `б` key, not expendable punctuation
before correction. Genuine dev `ht,ec-cjd` misses `group:415928` РЕБУС-СОВ;
novel shortened `ht,ec` also returns unknown on the full catalog. This is
different from T-1051's guard preserving an edition after successful correction.

**T/M: convention and synthetic bilingual-layout coverage.** Synthetic `Защита`
resolves from `zashchita` but not `zaschita`; dev's two `sch` transliterations
lose the whole identity, rather than selecting a contradictory product. Support
alternative comparison forms if desired; do not add these generated strings as
verified aliases. Synthetic `Почта Mail` is an exact product; the generator-style
both-alphabet swap `gjxnf ьфшд` returns unknown. This generator models a swap of
each character's alphabet, not one physical input-layout direction for the entire
mixed-script name. Keep this distinction visible when interpreting generated
layout accuracy. The probe is evidence of coverage, not a claim of observed usage.

Run all isolated reproductions without a feed:

```sh
uv run --offline --no-sync python tests/test_dev_intent_boundaries.py --synthetic-probes
```

The same file has passing controls for exact identity, full-name fuzzy matching
without an incidental category match, explicit layout recovery, supported
transliteration, and the native mixed name. These controls do not assert that
current faulty results are correct. There are no intentionally failing/xfail tests.

### Existing ownership, ambiguity and coverage

T-1051 already owns absent-edition preservation, Office365 incidental membership,
and Windows Server source/prefix scope. Its owner confirmed in message #1446
that P, F and punctuation loss L are outside the current correction/edition fix.
The baseline Windows Server rows showed its already-open scope pollution
(36 Microsoft products from five functional categories); the final merged replay
confirms that scope is fixed. Request no duplicate fix for it. An explicit
corrected Standard identity remains a separate F/M
diagnostic from the broad category's membership. Office365/Common Edition is not
a new error family found by this dev audit.

Group A includes `винда`, `каспер`, `крипто про`, `кибер бэкап`, `кибербэкап`,
`windows server`, `МТС Линк`, `Акронис-Инфозащита`, `Webinar`, `Webinar.ru`,
`ноутбук для работы`, and `резервное копирование`. Vendor-only company names,
broad categories and a short server-OS family phrase do not necessarily identify
one product. SPEC explicitly gives vendor/category destinations for some of
these; therefore a product-only intent label can overstate specificity. The
backup query is also exactly the genuine product `group:434126`, in expected
category `1033`. Laptop work-task scope correctly selects category `70824` despite
its literal task/category mismatch. None of this changes the frozen labels or score.

Group G's network-storage and domestic-OS requests return unknown. Novel
`нужен сетевой диск для архива` and `операционная система российского производства
для рабочего места` also return unknown on full products. These are F2 coverage
gaps with expected dev raw categories `98190` and `222320`, but this audit has no
new independently sourced knowledge record to authorize a semantic mapping.
Do not infer certification, compatibility, or a particular edition from these
requests, and do not patch only the frozen sentences. The bare backup task label
belongs in ambiguity A because a genuinely identically named product exists.

Lead was sent confirmed genuine-key P/F repros in #1455 and L plus T/M convention
evidence in #1456 for a separately owned follow-up after T-1051. This task changes
no production modules, shared wiring, knowledge YAML, or frozen data.
Lead confirmed those two sequential follow-up assignments in #1460: P/F identity
preservation, then L punctuation-key recovery after T-1051/T-1071. No speculative
NAS/domestic-OS/transliteration-convention change was assigned.

## Exact mismatches

IDs and queries below are emitted in original frozen dev order. Expected scope
lists product keys or raw category; actual scope lists returned vendor/product or
semantic scope, raw category IDs and product count. `—` means no entity/scope.
Full key lists and raw category paths are emitted by the replay JSON.

| # / query_id | Exact query | Expected intent / scope | Actual intent / scope | Group |
| --- | --- | --- | --- | --- |
| 1 / q-02c23a1151e3fb09 | `rb,th ,'rfg hfcibhtyyfz htlfrwbz` | product; group:173615 | unknown; — | L |
| 2 / q-181088b4b1b68a8b | `ьшскщыщае цштвщцы 11 зкщ (ghjatccbjyfkmyfz)` | product; group:286676 | software_category; category:windows-os; raw 2050,445047; 11 keys | M |
| 3 / q-1e5ef27f8a3d7b82 | `винда` | product; group:286676 | software_category; category:windows-os; raw 2050,445047; 11 keys | A |
| 4 / q-2196f88ccc48120b | `sike. elektronnyy kurs dorozhnaya tekhnika: avtotoplivozapravschik` | product; group:406539 | unknown; — | T |
| 5 / q-225c81f4a7d20a79 | `ноутбук для работы` | task; raw 70824 | hardware_category; category:notebooks; raw 70824; 48 keys | A |
| 6 / q-22e3b83d772f5d9c | `tekhnosoft pv-bezopasnost dlya windows 3.x` | product; group:64086 | software_category; category:windows-os; raw 2050,445047; 11 keys | F |
| 7 / q-2a682801fc6698ab | `нужно хранить резервные копии на сетевом диске` | task; raw 98190 | unknown; — | G |
| 8 / q-2c362685dc6480e8 | `rb,th ,'rfg j,kfxysq` | product; group:442025 | unknown; — | L |
| 9 / q-2d2e273047f1a917 | `етхнософт пв-безопасность для windows 3.x` | product; group:64086 | unknown; — | P |
| 10 / q-2f3af117bb3a9308 | `dbhnefkmyfz kf,jhfnjhbz j,otq abpbrb: nthvjlbyfvbrf b vjktrekzhyfz abpbrf` | product; group:436801 | unknown; — | L |
| 11 / q-31381925da0b6ea0 | `'ktrnhjyyst dbpbnrb lkz ,bpytcf ьнйксфквы` | product; group:354056 | unknown; — | L |
| 12 / q-4338e0419ce90e66 | `резервное копирование` | task; raw 1033 | product; group:434126; raw 1033 | A |
| 13 / q-4c14e4b78da4a019 | `autosoft normyvremeni` | product; group:426879 | vendor; vendor:AutoSoft | F |
| 14 / q-4f17267bf664dec3 | `купить Технософт ПВ-Безопасность для Windows 3.X` | product; group:64086 | vendor; vendor:Технософт | P |
| 15 / q-5b9c3ab3745f51c0 | `rb,th ,'rfg cnfhn` | product; group:444870 | unknown; — | L |
| 16 / q-5cb3df0276b4e412 | `rjl ,tpjgfcyjcnb: оштт-сдшуте lkz gjlrk.xtybz r afe «ukfdujc'rcgthnbpf»` | product; group:100033 | unknown; — | L |
| 17 / q-620ad521df123d52 | `virtualnaya laboratoriya obschey fiziki: termodinamika i molekulyarnaya fizika` | product; group:436801 | unknown; — | T |
| 18 / q-637b72b69243a23a | `поерационная система microsoft windows server standard` | product; group:161664 | software_category; category:server-software; raw 2050; 4 keys | F |
| 19 / q-6608167fd131ae77 | `operatsionnaya sistema microsoft windows server standard` | product; group:161664 | software_category; category:server-software; raw 2050; 4 keys | F |
| 20 / q-6db2ad34fbb190fd | `каспер` | product; group:3761 | vendor; vendor:Лаборатория Касперского | A |
| 21 / q-7433aa089b89b238 | `microsoft windows 11 pro (professionalnaya)` | product; group:286676 | software_category; category:windows-os; raw 2050,445047; 11 keys | F |
| 22 / q-750b6314a6ad0f87 | `цена Технософт ПВ-Безопасность для Windows 3.X` | product; group:64086 | vendor; vendor:Технософт | P |
| 23 / q-7c2a02d1abb9074e | `windows server` | product; group:161664 | software_category; category:server-software; raw 2050; 4 keys | A |
| 24 / q-817b396c0580149b | `дб «гранд-стройматериалы»` | product; group:413851 | vendor; vendor:Гранд | F |
| 25 / q-820cc58495be201b | `зщыепкуы зкщ сукешашув (acn'r)` | product; group:69455 | unknown; — | L |
| 26 / q-883c0915e7c7ed07 | `крипто про` | product; group:22268 | vendor; vendor:КриптоПро | A |
| 27 / q-9ef4488faf05b706 | `кибер бэкап` | product; group:173614, group:173615, group:442025, group:444870 | software_category; category:cyber-backup; raw 1033; 4 keys | A |
| 28 / q-a3077dec46e50b12 | `операционная система российского производства` | task; raw 222320 | unknown; — | G |
| 29 / q-a383671ece87ac59 | `imcrosoft windows 11 pro (профессиональная)` | product; group:286676 | software_category; category:windows-os; raw 2050,445047; 11 keys | F |
| 30 / q-b075d6e40ccc96f2 | `фгещыщае yjhvsdhtvtyb` | product; group:426879 | vendor; vendor:AutoSoft | M |
| 31 / q-b7cda69caea34876 | `ышлу. 'ktrnhjyysq rehc ljhj;yfz nt[ybrf: fdnjnjgkbdjpfghfdobr` | product; group:406539 | unknown; — | L |
| 32 / q-b9a3452e548299ad | `ghjuhfvvf rhbgnjghj сыз 5.0` | product; group:22268 | vendor; vendor:КриптоПро | M |
| 33 / q-cb4ba6e61bda9610 | `rd.web server security suite base price` | product; group:409060 | vendor; vendor:WebServer | F |
| 34 / q-cfa9f4cd56c6acf1 | `МТС Линк` | product; group:414326, group:447242, group:447243 | vendor; vendor:МТС Линк | A |
| 35 / q-d0de8ae5fba48cfc | `oslarwinds server & application monitor 6` | product; group:17176 | hardware_category; category:servers; raw 86563,87268; 20 keys | F |
| 36 / q-d33c8ed4d25c5434 | `Акронис-Инфозащита` | product; group:173614, group:173615, group:442025, group:444870 | vendor; vendor:Киберпротект | A |
| 37 / q-d541a1a07f8cee89 | `лицензия Технософт ПВ-Безопасность для Windows 3.X` | product; group:64086 | vendor; vendor:Технософт | P |
| 38 / q-d7fa585e1441cec2 | `jgthfwbjyyfz cbcntvf ьшскщыщае цштвщцы ыукмук ыефтвфкв` | product; group:161664 | software_category; category:server-software; raw 2050; 4 keys | M |
| 39 / q-da0ef5dcf6c62181 | `Webinar` | product; group:414326, group:447242, group:447243 | vendor; vendor:МТС Линк | A |
| 40 / q-db5666741d742588 | `rb,th ,'rfg cnfylfhnyfz htlfrwbz` | product; group:173614 | unknown; — | L |
| 41 / q-e30908c39edd6815 | `vnc kbyr щзешьгь 30` | product; group:414326 | vendor; vendor:МТС Линк | M |
| 42 / q-e736c5cebd168877 | `,l «uhfyl-cnhjqvfnthbfks»` | product; group:413851 | vendor; vendor:Гранд | L |
| 43 / q-e7bd6113b0f9bc1e | `кибербэкап` | product; group:173614, group:173615, group:442025, group:444870 | software_category; category:cyber-backup; raw 1033; 4 keys | A |
| 44 / q-eebe98f83404f3a6 | `dmaemon messaging server` | product; group:16940 | hardware_category; category:servers; raw 86563,87268; 20 keys | F |
| 45 / q-f3b26df7466becd5 | `poc server simulator` | product; group:436119 | hardware_category; category:servers; raw 86563,87268; 20 keys | F |
| 46 / q-f4b38650ac1ccd60 | `ht,ec-cjd` | product; group:415928 | unknown; — | L |
| 47 / q-fbea65d031a5f243 | `nt[yjcjan gd-,tpjgfcyjcnm lkz цштвщцы 3.ч` | product; group:64086 | software_category; category:windows-os; raw 2050,445047; 11 keys | M |
| 48 / q-fd894732cb323d00 | `Webinar.ru` | product; group:414326, group:447242, group:447243 | vendor; vendor:МТС Линк | A |

## Baseline provenance

Replay commit: `52f885ca15e06d0f8b99d6cead0a20be012b1fd6`. Interpreter/knowledge hashes
below identify the exact merged implementation; the audit commits only add
diagnostic code and controls. Two independent replays had identical counts
and all 48 mismatch payloads.

| Artifact | SHA256 |
| --- | --- |
| feed | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| frozen corpus | `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c` |
| dev rows | `199d36f8f54ee63209513874bff9763e1ed47b58408c7e5a4181d03e5181fb58` |
| index/products.json | `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab` |
| index/search.sqlite3 | `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74` |
| index/metadata.json | `94663db5dddb76f4dff1fb338e5a17470979a890131754c11d879fcc1d66720a` |
| src/search/understand.py | `95c97886ec34bf7136aa119fed57bd6aa8c4d5a85c5717081938236c475712ad` |
| src/search/normalize.py | `0bf6a2210a351487465572529b14b0a09389967412df8c3c44251a5f921ee7d1` |
| src/search/knowledge.py | `7f892295097e7f6fae0a2121f3ae7565729bd4c9d73105b3eee8b9a95b32801d` |
| src/search/models.py | `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db` |
| src/search/build.py | `27725f98be8e52d33edd307d1e9c96bc9a19496d4be4c05b270ed3af208824a4` |
| knowledge/aliases.yaml | `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf` |
| knowledge/intents.yaml | `0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92` |
| knowledge/relations.yaml | `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3` |
| uv.lock | `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead` |
| tests/test_dev_intent_boundaries.py | `d49513c8187bc86005d0ca2e0e1c20058923f49d46f905f5350b46e4b0ac4039` |

## Final merged verification

Final replay: `uv run --offline --no-sync python tests/test_dev_intent_boundaries.py`,
at commit `b9ccabd5f40f6395639786cc1f662c384301f0b1`.
It independently reverified the owned feed and index and ran all 466 frozen dev
rows through public `understand()`: 418 correct, 48 mismatches, accuracy
0.8969957081545065. No mismatch was added or removed compared with baseline.
Source/index/corpus/dev-row/knowledge/lock/audit-runner hashes remain exactly as
in the baseline provenance table. The two changed implementation hashes are:

| Artifact | Final SHA256 |
| --- | --- |
| src/search/understand.py | `673d87268a5b4c66f86675ace89076bf7a2d812cc3b3b51bfff681d3facbc63c` |
| src/search/normalize.py | `158ff1fe255339bbc3e517c82f772dc1cb66d99b15110d2efb1522f6041a224c` |

The final Windows Server scope, shared by table rows 18, 19, 23 and 38, is
`group:161826, group:161664, group:281974, group:294539`, raw category `2050`.
The other 44 mismatch payloads are unchanged. All eleven isolated synthetic
probe payloads are unchanged, including the three confirmed faulty boundaries
and their passing controls.

Validation after the required main merge: `bash scripts/check.sh` passed Ruff
and **711 tests** in 21.99 seconds, including all ten owned tests.
Read the whole two-file diff against the contract and `origin/main`;
`git diff --check` passed. No shared wiring was necessary.

Remaining product work belongs to the separately assigned identity/layout
follow-ups. T-1012 owns final integrated metrics and heldout reporting; this dev
audit provides neither a heldout score nor a revised-label score.
