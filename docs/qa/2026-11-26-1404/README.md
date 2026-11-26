# Demo check T-1140, 2026-11-26

Started clean at main `0bdaa86f129c5139c23282986764baec3106e1bd`.
The directory name is contractual; actual UTC timestamps and revisions are in
the observations. QA changes only: docs/STATUS.md and docs/qa/**. No product fix,
test, dependency, wiring or demo-script change is authored.

## Current result

The integrated real demo now works: search, grouped live suggestions, licence
selection, sourced recommendations, feed promotion badges, keyboard/mobile
controls, same-query site toggle and transport-error recovery were exercised.
Literal CSP5.0 version selection is repaired by merged T1123; the major-only5
query still selects4.0 and is recorded as a new defect. Fractional term/user-count
and Microsoft suite specificity failures remain explicitly broken.
Evaluation/analytics/pitch/README and genuine website evidence remain
missing. The [ledger](../../STATUS.md) covers86requirement rows, including all13ACs:
58working /7broken /21missing. Optional missing features are distinguished.

Reviewed T1151 is merged. The ordinary [post-isolation check](check-after1151.log)
passed ruff+1649tests/220.50s with the full default index present. The final-tree
[check](check-final.log) after two additional audit-only tasks also passes:
ruff+1679tests/171.22s, one upstream deprecation warning. [Provenance](final-project-check.json)
records exit0, log hash and all four unchanged post-check full-data hashes. The initial
[check](check-initial.log) passed ruff+1351tests/95.37s. The historical
[mid-merge check](check-during-merge.log) failed an obsolete already-collected
pre-API test and an ambient-full-index smoke subprocess. The
[isolated reproduction](isolated-smoke-test.json) on the final integrated code
confirmed the latter: the unchanged30s forwarding test times out, exit1 after
30.9512s, with genuine full data/index present and no concurrent QA cold startup.
The lead assigned T1151, now fixed; no timeout was raised. Resume restored ordinary
full feed/index files from the active lead's complete backup because ignored data
did not survive workspace recreation. All four independently supplied hashes match
[before use](resumed-data-verification.json) and [after check](resumed-check.json).
Earlier integrated [API/web checks](api-web-check.log) pass64existing tests
in34.91s; those are separate historical observations.
[Artifact verification](artifact-verification.json) checks structure separately
from project-check readiness; empty/failing observation controls cannot report
success. It includes the twelve dated follow-up screenshots and checks cleanup.

## Evidence populations and revisions

- Initial landing/404 capture: main0bdaa86, actual scripts/demo.sh on ephemeral
  loopback,12PNGs/59requests. These screenshots remain historical after API merge.
- Full build: checkedfbbe8d7, own durable ordinary feed copied from active lead
  message1622. Independent expected source SHA
  `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`
  verified before build. [Build](full-build-observations.json):
  33.6199seconds/1612152832peakRSSbytes,12538products/136040variants/12538FTSrows.
- Owned index expected canonical products SHA
  `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`
  and SQLite SHA
  `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74`
  match [observed hashes](index-sha256.txt) before use. Expected hashes were
  independently recorded in prior source handoff; lead message1631 also confirms
  recovered productsJSON. Feed/index remain ignored and owned here.
- Pre-T1123 [rank](ranked-observations.json), [identity](final-plan-identity.json),
  [suggest](suggestion-observations.json) and [benchmark](full-bench.json):
  dated public entry points, own full index, manual queries, no frozen-test
  tuning or quality evaluation. Rank67queries: all4distinct explained real cards
  and selected price/URL agreement. That structural agreement does **not** prove
  selected-SKU constraint compliance: then CSP5/5.0 selected explicit4.0 SKU197905.
  Then Office2021HomeBusiness broadened to2024. The dated refresh below supersedes
  those observations for the same queries, without rewriting the original files.
  Genuine punctuation-layout ht,ec-cjd now resolves group415928 РЕБУС-СОВ.
- Full component benchmark:60warmed suggestion calls p9515.867459ms,
  cold28530.354667ms;70warmed search calls p951741.056416ms,
  first724.670292ms after suggestion startup. Complete calls on shared runner;
  these are not HTTP latency or heldout quality scores.
- [Live browser](live-observations.json): actual reviewed API merged at8278a5d,
  real scripts/demo.sh/full index,65screens/44nonempty UIsearches/10HTTPedgeprobes,
  zeroJSerrors/zerohorizontaloverflow. [Commercial supplement](commercial-browser-observations.json):
 2screens on the same owned active service; no injected response.
- [Smoke](live-smoke.log) runs actual root/search/suggest once and exits0.
  Both initial and integrated demo process groups are reaped; later connections
  to both listeners return connection-refused errno61.
- [CLI](cli-observations.json) records successful locked install, fixture build,
  fixture validation/bench and safe baseline help; eval/analytics exit1 because
  modules are absent. Corpus635rows(dev466/test169), SHAc8f7c5f3…239c unchanged;
  genuine fixture2263offers/337categories/4213999bytes,SHA33f98a92…f678 unchanged.
- [Components](components.json): genuine fixture Astra4complements/3categories,
  Office required two alternatives, all five task templates, unavailable-product
  controls and20feed discounts. Catalogue/effect commands exit0. Model boundary
  cases and pure metric controls are explicitly synthetic, not demand/revenue data.
  [Current inventory](integration-audit.json) and
  [initial inventory](initial-integration-audit.json) preserve the API transition.
- [Dated browser refresh](version-refresh.json) at3858813 (same runtime as final
  mergefde8ab3):12new screenshots/12actual UI searches on the restored full index.
  Literal CSP5.0 now selects197894/versionmatch; CSP4.0 selects197905/versionmatch.
  Major-only “КриптоПро CSP версии 5” still selects197905/4.0 with versionconflict,
  displayed under “Требует проверки ограничений”. Available5.0 does not win.
  Office2024/2019 SKU years match. Absent Office2021HomeBusiness now yields
  Outlook2021/yearmatch; year selection improved but suite identity remains wrong.
  Targetprocess329months/BotMek9856months falsely match fractional terms;
  FormReturn1user/PRO32 21users are unknown (known T1148). Each search returned
  ten distinct real cards with selected price/URL agreement, no JS errors/overflow.
  Demo process reaped, listener errno61; no performance numbers inferred.
- [Pre-resume ledger](STATUS-at-56d3be7.txt) preserves the earlier requirement
  conclusions. Full cold/warm timings above remain original dated measurements.

Chromium requires the approved outside-sandbox launch on this macOS host because
Mach-port IPC is denied by the sandbox. Browser blocks external image requests
to exercise honest offline placeholders; real catalogue image fields are retained.
No Softline /search/ automation, genuine site response or website screenshot is
fabricated. Product links are inspected as real SKU URLs, not followed externally.
Missing site cache produces an explicit unavailable screen, with no zero-quality
baseline substitution. A deliberately aborted browser request exercises transport
error UI; all successful search responses come from the real running product.

N11 suggestion/recommendation counts count retained DOM nodes even if containers
are hidden. Visibility follows screenshots and actual Escape/keyboard behavior;
hidden retained nodes are not claimed as visible suggestions. All listed PNGs
were validated; desktop, mobile, suggestions, upsell, badges and error/toggle
screens were visually inspected.

## Screen manifest

| Screen | Query / path | Observed state |
| --- | --- | --- |
| [01-landing-desktop.png](01-landing-desktop.png) | `/` | Historical initial HTTP200. |
| [02-root-query-ignored.png](02-root-query-ignored.png) | `/?q=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80` | Historical initial HTTP200. |
| [03-search-server-404.png](03-search-server-404.png) | `/search?q=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80` | Historical initial HTTP404. |
| [04-suggest-prefix-404.png](04-suggest-prefix-404.png) | `/suggest?q=%D0%B0%D1%81%D1%82` | Historical initial HTTP404. |
| [05-search-empty-404.png](05-search-empty-404.png) | `/search?q=` | Historical initial HTTP404. |
| [06-search-invalid-404.png](06-search-invalid-404.png) | `/search?q=%D0%B1%D0%B1%D0%B1-60473%3F%21` | Historical initial HTTP404. |
| [07-unknown-route-404.png](07-unknown-route-404.png) | `/not-a-real-route` | Historical initial HTTP404. |
| [08-landing-mobile.png](08-landing-mobile.png) | `/` | Historical initial HTTP200. |
| [09-analytics-route-404.png](09-analytics-route-404.png) | `/reports/analytics.html` | Historical initial HTTP404. |
| [10-static-ui-route-404.png](10-static-ui-route-404.png) | `/web/index.html` | Historical initial HTTP404. |
| [11-suggest-empty-404.png](11-suggest-empty-404.png) | `/suggest?q=` | Historical initial HTTP404. |
| [12-search-licence-404.png](12-search-licence-404.png) | `/search?q=CSP+5.0+%D0%BF%D1%80%D0%BE%D0%B4%D0%BB%D0%B5%D0%BD%D0%B8%D0%B5+%D0%BD%D0%B0+19+%D1%83%D1%81%D1%82%D1%80%D0%BE%D0%B9%D1%81%D1%82%D0%B2+%D0%BD%D0%B0+4+%D0%B3%D0%BE%D0%B4%D0%B0` | Historical initial HTTP404. |
| [live-01-landing-desktop.png](live-01-landing-desktop.png) | (empty) | smart; Введите запрос — покажем продукты и объясним выбор. |
| [live-02-official-01.png](live-02-official-01.png) | astra linux | smart; «astra linux» · 10 продуктов |
| [live-03-official-02.png](live-03-official-02.png) | Microsoft Office для дома и бизнеса | smart; «Microsoft Office для дома и бизнеса» · 10 продуктов |
| [live-04-official-03.png](live-04-official-03.png) | kaspersky small office security | smart; «kaspersky small office security» · 10 продуктов |
| [live-05-official-04.png](live-05-official-04.png) | крипто про csp 5.0 | smart; «крипто про csp 5.0» · 10 продуктов |
| [live-06-official-05.png](live-06-official-05.png) | anydesk | smart; «anydesk» · 10 продуктов |
| [live-07-official-06.png](live-07-official-06.png) | кибер бэкап | smart; «кибер бэкап» · 10 продуктов |
| [live-08-official-07.png](live-08-official-07.png) | сканер-вс | smart; «сканер-вс» · 10 продуктов |
| [live-09-official-08.png](live-09-official-08.png) | мтс | smart; «мтс» · 10 продуктов |
| [live-10-official-09.png](live-10-official-09.png) | max patrol | smart; «max patrol» · 10 продуктов |
| [live-11-official-10.png](live-11-official-10.png) | 365 | smart; «365» · 10 продуктов |
| [live-12-phenomenon-01.png](live-12-phenomenon-01.png) | антивирь | smart; «антивирь» · 10 продуктов |
| [live-13-phenomenon-02.png](live-13-phenomenon-02.png) | винда | smart; «винда» · 10 продуктов |
| [live-14-phenomenon-03.png](live-14-phenomenon-03.png) | офис | smart; «офис» · 10 продуктов |
| [live-15-phenomenon-04.png](live-15-phenomenon-04.png) | мдаемон | smart; «мдаемон» · 10 продуктов |
| [live-16-phenomenon-05.png](live-16-phenomenon-05.png) | астра линукс | smart; «астра линукс» · 10 продуктов |
| [live-17-phenomenon-06.png](live-17-phenomenon-06.png) | фыекф дштгч | smart; «фыекф дштгч» · 10 продуктов |
| [live-18-phenomenon-07.png](live-18-phenomenon-07.png) | каспер | smart; «каспер» · 10 продуктов |
| [live-19-phenomenon-08.png](live-19-phenomenon-08.png) | крипто про | smart; «крипто про» · 10 продуктов |
| [live-20-phenomenon-09.png](live-20-phenomenon-09.png) | макс патрол | smart; «макс патрол» · 10 продуктов |
| [live-21-phenomenon-10.png](live-21-phenomenon-10.png) | кибербэкап | smart; «кибербэкап» · 10 продуктов |
| [live-22-phenomenon-11.png](live-22-phenomenon-11.png) | анидеск | smart; «анидеск» · 10 продуктов |
| [live-23-phenomenon-12.png](live-23-phenomenon-12.png) | офис 365 | smart; «офис 365» · 10 продуктов |
| [live-24-phenomenon-13.png](live-24-phenomenon-13.png) | р7 офис | smart; «р7 офис» · 10 продуктов |
| [live-25-phenomenon-14.png](live-25-phenomenon-14.png) | мой офис | smart; «мой офис» · 10 продуктов |
| [live-26-intent-01.png](live-26-intent-01.png) | сервер | smart; «сервер» · 10 продуктов |
| [live-27-intent-02.png](live-27-intent-02.png) | серверы | smart; «серверы» · 10 продуктов |
| [live-28-intent-03.png](live-28-intent-03.png) | купить сервер | smart; «купить сервер» · 10 продуктов |
| [live-29-intent-04.png](live-29-intent-04.png) | ПО для сервера | smart; «ПО для сервера» · 10 продуктов |
| [live-30-intent-05.png](live-30-intent-05.png) | windows server | smart; «windows server» · 10 продуктов |
| [live-31-intent-06.png](live-31-intent-06.png) | серверная лицензия | smart; «серверная лицензия» · 10 продуктов |
| [live-32-intent-07.png](live-32-intent-07.png) | альт сервер | smart; «альт сервер» · 10 продуктов |
| [live-33-intent-08.png](live-33-intent-08.png) | ноутбук | smart; «ноутбук» · 10 продуктов |
| [live-34-intent-09.png](live-34-intent-09.png) | коммутатор | smart; «коммутатор» · 10 продуктов |
| [live-35-intent-10.png](live-35-intent-10.png) | офис на 10 человек на линуксе | smart; «офис на 10 человек на линуксе» · 10 продуктов |
| [live-36-novel-01.png](live-36-novel-01.png) | Продление КриптоПро CSP 5.0 на 19 устройств на 4 года | smart; «Продление КриптоПро CSP 5.0 на 19 устройств на 4 года» · 10 продуктов |
| [live-37-novel-02.png](live-37-novel-02.png) | Microsoft Office 2024 для 3 пользователей | smart; «Microsoft Office 2024 для 3 пользователей» · 10 продуктов |
| [live-38-novel-03.png](live-38-novel-03.png) | мicrosoft office | smart; «мicrosoft office» · 10 продуктов |
| [live-39-novel-04.png](live-39-novel-04.png) | коммутатор на 48 портов | smart; «коммутатор на 48 портов» · 10 продуктов |
| [live-40-novel-05.png](live-40-novel-05.png) | Astra Linux Common Edition на 17 устройств | smart; «Astra Linux Common Edition на 17 устройств» · 10 продуктов |
| [live-41-novel-06.png](live-41-novel-06.png) | zzqx-72819?! | smart; «zzqx-72819?!» · 10 продуктов |
| [live-42-novel-07.png](live-42-novel-07.png) | рецепт торта | smart; «рецепт торта» · 10 продуктов |
| [live-43-novel-08.png](live-43-novel-08.png) | (empty) | smart; Введите запрос для поиска. |
| [live-44-novel-09.png](live-44-novel-09.png) |     | smart; Введите запрос для поиска. |
| [live-45-novel-10.png](live-45-novel-10.png) | <script>alert(1)</script> | smart; «<script>alert(1)</script>» · 10 продуктов |
| [live-46-licence-before.png](live-46-licence-before.png) | astra linux | smart; «astra linux» · 10 продуктов |
| [live-47-licence-after.png](live-47-licence-after.png) | astra linux | smart; «astra linux» · 10 продуктов |
| [live-48-site-unavailable-same-query.png](live-48-site-unavailable-same-query.png) | astra linux | site; Выдача сайта недоступна: Нет сохранённого снимка для этого запроса. |
| [live-49-smart-restored-same-query.png](live-49-smart-restored-same-query.png) | astra linux | smart; «astra linux» · 10 продуктов |
| [live-50-prefix-01.png](live-50-prefix-01.png) | аст | smart; Нажмите «Найти» или выберите подсказку. |
| [live-51-prefix-02.png](live-51-prefix-02.png) | фыек | smart; Нажмите «Найти» или выберите подсказку. |
| [live-52-prefix-03.png](live-52-prefix-03.png) | каспер | smart; Нажмите «Найти» или выберите подсказку. |
| [live-53-prefix-04.png](live-53-prefix-04.png) | криптоп | smart; Нажмите «Найти» или выберите подсказку. |
| [live-54-prefix-05.png](live-54-prefix-05.png) | мдае | smart; Нажмите «Найти» или выберите подсказку. |
| [live-55-prefix-06.png](live-55-prefix-06.png) | серв | smart; Нажмите «Найти» или выберите подсказку. |
| [live-56-prefix-07.png](live-56-prefix-07.png) | а | smart; Нажмите «Найти» или выберите подсказку. |
| [live-57-prefix-08.png](live-57-prefix-08.png) | (empty) | smart; Введите запрос для поиска. |
| [live-58-prefix-09.png](live-58-prefix-09.png) | ☃?? | smart; Нажмите «Найти» или выберите подсказку. |
| [live-59-keyboard-active-suggestion.png](live-59-keyboard-active-suggestion.png) | аст | smart; Нажмите «Найти» или выберите подсказку. |
| [live-60-keyboard-selected-result.png](live-60-keyboard-selected-result.png) | астра линукс | smart; «астра линукс» · 10 продуктов |
| [live-61-mobile-results.png](live-61-mobile-results.png) | астра линукс | smart; «астра линукс» · 10 продуктов |
| [live-62-mobile-suggestions.png](live-62-mobile-suggestions.png) | серв | smart; Нажмите «Найти» или выберите подсказку. |
| [live-63-mobile-suggestions-dismissed.png](live-63-mobile-suggestions-dismissed.png) | серв | smart; Нажмите «Найти» или выберите подсказку. |
| [live-64-deliberate-transport-error.png](live-64-deliberate-transport-error.png) | сервер | smart; Не удалось выполнить поиск (Failed to fetch). Попробуйте ещё раз. |
| [live-65-recovered-after-error.png](live-65-recovered-after-error.png) | сервер | smart; «сервер» · 10 продуктов |
| [live-commercial-office-alternatives.png](live-commercial-office-alternatives.png) | microsoft office | Real catalogue commercial flow. |
| [live-commercial-feed-promotion.png](live-commercial-feed-promotion.png) | Интегрированная система безопасности «Интеллект» | Real catalogue commercial flow. |


### Dated version/year and constraint refresh screens

| Screen | Query | Observed state |
| --- | --- | --- |
| [refresh-01.png](refresh-01.png) | крипто про csp 5.0 | SKU197894 explicitly5.0, match. |
| [refresh-02.png](refresh-02.png) | КриптоПро CSP версии 5 | SKU197905 explicitly4.0, conflict; new major-version defect. |
| [refresh-03.png](refresh-03.png) | КриптоПро CSP 4.0 | SKU197905 explicitly4.0, match. |
| [refresh-04.png](refresh-04.png) | CSP5.0 renewal,19devices,4years | Versionmatch; durationconflict, devices/licenceunknown. |
| [refresh-05.png](refresh-05.png) | Office2024 HomeBusiness | SKU473582/yearmatch. |
| [refresh-06.png](refresh-06.png) | Office2021 HomeBusiness | Outlook2021, yearmatch; wrong suite identity. |
| [refresh-07.png](refresh-07.png) | Microsoft Office2019 | Standard2019/yearmatch. |
| [refresh-08.png](refresh-08.png) | Targetprocess329months | SKU159142/1day falsely durationmatch. |
| [refresh-09.png](refresh-09.png) | BotMek9856months | SKU369662/30days falsely durationmatch. |
| [refresh-10.png](refresh-10.png) | EB Strada FormReturn1user | Explicit1user SKU59983, usersunknown. |
| [refresh-11.png](refresh-11.png) | PRO32 21users | Selects5user SKU509942, usersunknown. |
| [refresh-12.png](refresh-12.png) | zzqx-62837?! | Honest popular fallback. |

## Merges, defect deduplication and reproduction

Read first-parent merges since previous QA and their production diffs:
canonical badge capacity/unit checks T1117, raw punctuation layout T1085,
native focus T1083, cache row validation T1108/explicit audit outcome T1118,
optional knowledge diagnostics T1111, independent SKU/suggestion/fidelity audits
T1035/T1121/T1120, and actual API/shared provenance T1014. Latest main also
brings concise CLI diagnostics T1112 and XML boundary audit T1134.
Resume merges reviewed T1123 version/year evidence, T1151 fixture-isolated smoke,
T1133 independent raw vocabulary census and T1158 timestamp-independent test oracle.
Final mergefde8ab3 includes T1135 genuine browser evidence/harness and T1146 seeded
identity-order tests. These latter merges change no production module. The
[resumed history](merged-history-resumed.txt) records these integrations.
[Final history](merged-history-final.txt) distinguishes upstream merges from this
task's documentation. Interfaces extend the existing engines; no duplicate
search or UI implementation is introduced.

Called list_tasks; saved [initial](task-board-initial.txt)/[earlier final](task-board-final.txt)
and [resume](task-board-resumed-final.txt)/[submission](task-board-submit.txt) boards. Remaining assigned failures are covered by
T1105 suite identity, T1107 switch scope, T1153 unavailable qualified identity,
T1148 fractional term/user counts, T1149 translated suite suggestions,
T1132 warmed search latency,
T1012 evaluation, T1013 analytics, T1015 README/pitch, T1036 genuine site cohort,
and downstream refreshes T1155/T1156/T1157. T1123, T1135, T1142 and T1151 are now
merged. No duplicate assigned defect is submitted. Major-only numeric version
matching has no open owner after the literal5.0 fix and is reported below.

DEFECT: With the genuine full index, start scripts/demo.sh and search “КриптоПро CSP версии 5”: group22268 selects explicit4.0 SKU197905/versionconflict ahead available5.0. Search “крипто про csp 5.0” on the same index selects explicit5.0 SKU197894/versionmatch. Prefer matching major5.x over4.x for a major-only5 request; retain honest uncertainty about unspecified minor releases. Evidence: refresh-02.png/version-refresh.json.

Reproduction uses the committed scripts and actual public entry points:

```sh
bash scripts/install.sh
# Before building the full index:
uv run --offline --no-sync python docs/qa/2026-11-26-1404/probe_cli.py
# Only after acquiring and independently verifying the genuine full source:
uv run --offline --no-sync python docs/qa/2026-11-26-1404/probe_full_build.py
uv run --offline --no-sync python docs/qa/2026-11-26-1404/probe_rank.py
uv run --offline --no-sync python docs/qa/2026-11-26-1404/probe_plan_identity.py
uv run --offline --no-sync python docs/qa/2026-11-26-1404/probe_suggestions.py
uv run --offline --no-sync python -m search.bench --iterations 5 --warmup 1 --output docs/qa/2026-11-26-1404/full-bench.json
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1404/capture_live.py
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1404/capture_version_refresh.py
bash scripts/check.sh
uv run --offline --no-sync python docs/qa/2026-11-26-1404/verify_evidence.py
```

Commercial helper takes the actual printed base URL while the owned demo is
active. Use a matching host Playwright installation elsewhere. Capture helpers
write their own observation manifests; a later rerun may have different counts
and must be reviewed anew. The artifact verifier derives its conclusions from
current observations and refuses empty/failing evidence or a missing/failed
final check. Initial capture helper describes the historical pre-API entry point
and is not the integrated-demo reproduction. CLI helper builds fixture at
data/index, so never run it over an owned full index needed for measurement.
