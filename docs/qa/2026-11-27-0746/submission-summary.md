Interface: none.

Demo audit of clean main b48db30, rechecked after merging main fccfcd5 (T-1443 parallel
check, T-1347 site parser). The ledger has 96 SPEC requirement rows: 64 working, 16 broken,
16 missing. Evidence: 215 real screenshots and 144 nonempty browser searches on the genuine
fixture and the full feed. All 10 organiser identities pass. The downloaded full feed and the
built products.json match independently supplied hashes. Full v1/test results:
Hit@1=Recall@4=.958084, intent=.946746, empty 0, ≥4 keys 100%. Website comparison is 0/169
(still unavailable); challenge intent .857143. The post-merge runner repeated the fixture
build and the demo smoke, which match the recorded output apart from paths. The 43 hashed
runtime files are unchanged, so the replay stands. Unfiltered canonical bash scripts/check.sh
exited 0 twice: 5271/5271 in 597.0s wall, then 5322/5322 in 361.0s wall. Existing failures
were deduplicated against the current list_tasks. The inspector overflow this audit reported
is now T-1445. Product, tests, wiring and scripts/demo.sh are unchanged; all servers were reaped.

A1: verify_artifacts.py checks 96 unique working/broken/missing rows, all 13 ACs and F1–F8; normative SPEC §§0–7, organiser amendments included, crosswalked by hand. SPEC.md is unchanged on merged main.
A2: scripts/demo.sh browser replay captured 186 demo screens, plus 27 standalone and 2 focused inspector screenshots; all 215 PNG hashes match. Each of the 144 nonempty searches has ≥4 distinct explained keys. Runtime is unchanged after the merges, so no new screen exists.
A3: list_tasks was re-read after the merges; cancelled owners T-1218/1246/1275/1433 were re-mapped to open T-1436/1233/1253/1435/1155–1157. One uncovered defect remains, shown below.
A4: git diff --name-only origin/main lists only docs/STATUS.md and docs/qa/** files; verify_artifacts.py asserts this.

DEFECT: Medium — canonical check can come within seconds of the hub's 600 s timeout: on the shared runner, merge current main, run bash scripts/check.sh while other agents are working, and read the final pytest line and the slowest-40 list. Here one run took 597.0 s wall (3.0 s margin), with tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes at 460.07 s. A second run took 361.0 s, with that test at 257.30 s; T-1443 recorded 259.27 s and 162.74 s. Evidence: docs/qa/2026-11-27-0746/check-after-T1443.json and check-after-T1347.json. No open task covers check runtime.
