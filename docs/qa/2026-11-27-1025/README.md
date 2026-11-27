# Demo check T-1522 (after 185 tasks), 2026-11-27

Clean main `5da6138`, then main `ec53bc9` merged as `75699b5`. The served demo files are
identical between the two (see [STATUS](../../STATUS.md) E10), so the walks below describe
both. Requirement statuses live in [docs/STATUS.md](../../STATUS.md).

## Screens (231 JPEG captures)

| Group | Files | What they show |
| --- | --- | --- |
| Fixture walk | `fixture-001…100-*.jpg`, [observations](fixture-observations.json) | Landing 1280/390 px, keyboard focus, the «Агентский подбор» 404 target, empty and whitespace submits, 10 organiser, 10 intent, 14 phenomenon, 5 constraint, 6 AC-18, 9 task and 13 own queries, Enter submit, licence change before/after, site mode and restore, 11 suggestion prefixes, keyboard choice, Escape, mobile results/suggestions, deliberate search and suggestion transport errors and recovery, raw 404/422 pages. |
| Full walk | `full-001…100-*.jpg`, [observations](full-observations.json) | The same flows on our own hash-verified full index. |
| Reports | `report-01…23-*.jpg`, [observations](report-observations.json) | Analytics sections 1–5 and the business-agents section without events, with mock events, with a missing events path; standalone business report; published report; each at 390 px too. |
| Genuine site toggle | `site-01…04-{site,smart}.jpg`, [observations](site-observations.json) | Site/our-search for «astra linux», «антивирь», «max patrol», «сервер» over the restored T-1036 captures. |

No capture had page errors or horizontal overflow; every demo server was reaped and its
port refused afterwards.

## How it was run

All commands from the checkout root, offline after the feed download.

```sh
bash scripts/install.sh
sh docs/qa/2026-11-27-1025/build_and_smoke.sh          # README fixture build + smoke
uv run --offline --no-sync --with playwright python docs/qa/2026-11-27-1025/capture_walk.py fixture
bash scripts/fetch_data.sh                             # then compare SHA-256, feed-verification.json
sh docs/qa/2026-11-27-1025/build_full.sh               # README full build + smoke
uv run --offline --no-sync --with playwright python docs/qa/2026-11-27-1025/capture_walk.py full
uv run --offline --no-sync python docs/qa/2026-11-27-1025/probe_api.py full-probes.json QUERY...
uv run --offline --no-sync python docs/qa/2026-11-27-1025/make_events.py   # mock-labelled
sh docs/qa/2026-11-27-1025/reports.sh && sh docs/qa/2026-11-27-1025/bench.sh
uv run --offline --no-sync --with playwright python docs/qa/2026-11-27-1025/capture_reports.py
uv run --offline --no-sync python docs/qa/2026-11-27-1025/exercise_agent.py
uv run --offline --no-sync python docs/qa/2026-11-27-1025/exercise_agent_edges.py
uv run --offline --no-sync python docs/qa/2026-11-27-1025/exercise_verify.py
uv run --offline --no-sync --with playwright python docs/qa/2026-11-27-1025/capture_site.py
sh docs/qa/2026-11-27-1025/run_check.sh
```

`capture_site.py` needs `data/site-mapping/products.json` (an ordinary copy of the full
`products.json`, SHA `f59dc02c…`), `tests/fixtures/genuine_site/restore.py` and `finalize.py`.
`finalize.py` rewrote the tracked `docs/evidence/site_results_manifest.json`; that change was
reverted and is not part of this branch. [summarize_walk.py](summarize_walk.py) prints a
per-flow table from an observation file; [fixture-defect-repro.json](fixture-defect-repro.json)
reproduces most defects on the README fixture index.

## New defects (not covered by an open task)

Most severe first; each was reproduced through the real API or page.

1. «windows 10 pro» / «windows 10»: Windows 11 Home and Windows 11 Pro rank first as
   «По намерению», Windows 10 Pro third; the parse record has no version, and the merged
   verifier passes Windows 11 as exact.
2. «dr.web на 1 год», «dr.web на 1 год 5 устройств», «drweb», «др веб»: no relevant card,
   ten «Популярное» paddings, although «dr.web» alone returns ten Dr.Web products.
3. «kasperski» finds nothing; «kaspersky» and «касперский» are not vendor intents (services
   and Traffic Inspector first), so «антивирус, не касперский» keeps Kaspersky first and
   `parse_task` sets no excluded vendor.
4. The site toggle shows «Выдача сайта недоступна» for every query on the README path although
   155 genuine captures are committed; they need undocumented test-fixture scripts and
   `SEARCH_BASELINE_DIR`, `finalize.py` rewrites a tracked manifest, and «сервер» has no
   imported ranking even then.
5. `CatalogTools.search_catalog` with selective filters takes 12–27 s and fills the limit with
   unrelated items (Dell fans for «ноутбук» + Dell; RAM for «антивирус» + hardware).
6. Rules-fallback `parse_task` calls «рецепт торта» and «kasperski» tasks (clarify asks OS and
   users) and «нужно защитить ПК», «drweb» nonsense (no questions).
7. «сервер dell» / «сервер hp»: hardware intent, but ten software cards («Отдел Кадров Плюс»…)
   as «Популярное в категории», no server alternatives or absence note.
8. «аналог teamviewer», «удалённый доступ вместо teamviewer», «замена microsoft office» label
   the named product «Точное совпадение» first.
9. «МойОфис или Р7-Офис» returns only padding and says the requested product is absent.
10. Two independent synthetic profile systems (`search.context` vs `search.agent.profiles`).
11. «межсетевой экран» is "typo-corrected" to the single product «Межсетевой экран ИКС» and
    «vpn» finds one product; both then pad with unrelated cards instead of the category.
12. «офис»: Microsoft Project and Visio offered as «Альтернатива» to an unavailable Office.
13. Raw internals in visible text: «devices (unknown)», «license_type (conflict)»,
    «1 наблюдений», source URL glued to the count, ISO timestamp with microseconds.
14. Analytics F6.5 money table prints raw floats (404346.8391133385 …).
15. Content-manager alias proposals suggest whole constrained queries as aliases.
16. A query over 1000 characters ends in «HTTP 422 … Попробуйте ещё раз».
