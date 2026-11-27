Interface: none.

Demo audit of clean main b48db30, rechecked after merging main b4cad61 (T-1443, T-1347, T-1447,
T-1396, T-1446, T-1367, T-1465). The ledger has 114 SPEC requirement rows (67 working, 18 broken,
29 missing), including the new F9 and AC-14…AC-19. Evidence: 229 real screenshots and 154 nonempty browser searches on the
genuine fixture and the full feed. All 10 organiser identities pass. The downloaded full feed
and the built products.json match independently supplied hashes. Full v1/test results:
Hit@1=Recall@4=.958084, intent=.946746, empty 0, ≥4 keys 100%. Website comparison is 0/169
(still unavailable); challenge intent .857143.

On the final HEAD, a fresh fixture build and the demo smoke exit 0. A real browser walk covered
the four changed runtime files: the landing page with the «Агентский подбор» link, the /agent
target (HTTP 404, owned by T-1458) and site mode. It also covered the AC-18 queries. The
unfiltered canonical bash scripts/check.sh exited 0 after each merge: 5271, 5322 and finally
5496/5496 in 471.1s wall. Existing failures were deduplicated against the current list_tasks.
The inspector overflow this audit reported is T-1445; the check-runtime margin is T-1470.
Product, tests, wiring and scripts/demo.sh are unchanged; all servers were reaped.

A1: verify_artifacts.py checks 114 unique working/broken/missing rows, including AC-1…AC-19, F1–F8 and F9.1–F9.11. Normative SPEC §§0–7 of the merged SPEC, organiser amendments included, crosswalked by hand.
A2: 186 demo, 27 standalone, 2 inspector and 14 post-merge screenshots; all 229 PNG hashes match. Each smart search has ≥4 distinct explained keys. No page errors or overflow; servers reaped and listeners refused.
A3: list_tasks was re-read on the final HEAD. Cancelled owners were re-mapped to open tasks; every observed failure has an open owner (T-1445, T-1470, T-1458, T-1462, T-1436, T-1244, T-1453, among others).
A4: git diff --name-only origin/main lists only docs/STATUS.md and docs/qa/** files; verify_artifacts.py asserts this.

DEFECTS: none
