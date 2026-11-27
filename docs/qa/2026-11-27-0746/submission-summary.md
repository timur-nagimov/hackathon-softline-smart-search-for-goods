Interface: none.

Audit checkpoint: clean-main install/build/demo walkthrough;96 SPEC requirement rows,
215 real screenshots and144 nonempty browser searches across genuine fixture/full feed.
All10 organiser identities pass. Own downloaded full feed/products match independent
hashes. Full v1/test Hit@1=Recall@4=.958084, intent=.946746, empty0, ≥4keys100%;
website0/169 remains unavailable and challenge intent=.857143. Existing failures
deduplicated against list_tasks. Product/tests/wiring/scripts unchanged. All servers reaped.

Canonical check pending T-1443 per lead#5525; this checkpoint is blocked, not submitted.
After T-1443 merges, merge current origin/main, run bash scripts/check.sh once and
replace this pending-check statement with the actual result before submission.

A1: verify_artifacts.py verifies96 unique working/broken/missing rows, all13ACs and F1–F8; manually crosswalked normative SPEC0–7 including organizer amendments.
A2: scripts/demo.sh real browser replay captured186 demo screens plus27 standalone and2 focused inspector screenshots;215 PNG hashes match;144 nonempty searches have≥4 distinct explained keys; servers reaped/listeners refused.
A3: list_tasks and scoped searches deduplicate existing constraints/families/integration/site gaps; one new inspector-layout defect remains, with paired390px/1280px reproduction.
A4: git diff --name-only origin/main and artifact verification show only docs/STATUS.md and docs/qa/** authored; no tests/product/demo-script edits.

DEFECT: Low — standalone product licence evidence HTML overflows390px screens: build the fixture; run uv run --offline --no-sync python -m search.inspect_product --index data/index --product-key group:22268 --format html --limit 6 --output data/csp-inspection.html; open the file at390px width. The unwrapped products.json SHA256 is clipped and document width becomes603px; desktop1280px fits. Reproduction and screenshots: docs/qa/2026-11-27-0746/inspector-mobile.json and inspector-mobile-viewport.png. No open task covers inspector layout.
