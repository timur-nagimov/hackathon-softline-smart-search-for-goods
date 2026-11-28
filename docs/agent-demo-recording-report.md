# Qwen pitch recording: all fifteen queries retained

The manifest is `complete=true`: fifteen usable rows and fourteen reviewed provider
responses. Owner #7257 (lead #7259/#7261) authorized only the final two missing
rows. That continuation completed with exit 0, preserving the thirteen completed
rows and ten existing response files byte-for-byte. Notion row 13 still returns
zero cards. This records the actual product behavior, including the disagreements
below; it is not evidence that every search-quality or latency target passes.

## Offline revalidation on final main, 2026-11-28

Attempt A-2056 recovered and read the exact historical timeout-report commit
`0f52f3cb`, then merged final main `72b7405f` at `f508f6ef`. No live call,
credential access, historical row or provider response change occurred.
The old ignored catalogue and terminal logs were absent in this checkout;
their earlier results below are retained reports, not recovered local artifacts.

A regular-file feed was copied from retained T-1193 after independently checking
the feed hash above. Rebuilding with original `78f491ec` code and knowledge took
30.30 seconds, peak RSS 1,613,283,328 bytes. Products and SQLite hashes match the
original independent pins above; SQLite integrity is `ok`, FTS has 12,538 rows.
New metadata hash is
`8677482967c1db064b0a27623b5c5ec2e6b2b9ffa92df91f38a1ccb5b3c3fca3`:
paths/timing describe this build, so the previous producer's metadata hash is
not claimed for this rebuilt file.

Fresh actual `record_agent_demo.py --mode replay` at pinned `78f491ec` exits 0,
prints all 15 outcomes, and has empty stderr. All `SEARCH_LLM_*` settings were
removed; socket connect/connect_ex/create_connection and DNS were blocked.
The same actual CLI on merged final main exits 1 before any query (zero outcomes):

```text
Поле catalogue отличается от исходной записи. Проверьте входные данные или выберите другой --out-dir.
```

The exact provenance drift is `catalogue.knowledge_sha256.intents.yaml`:
`3258d5f54a00311df62911a4e4409af8ca539a38695663b86748a8274055df9e`
became `5e7a60f4054fc12c4d7ec2beed50461d4754c752a82a450da15b9df4e52df452`.
The aliases and agent-vendor-aliases hashes, feed, products, counts and catalogue
date remain identical. Main added six proposed vendor spelling aliases for
Dr.Web/Kaspersky. The guard was not bypassed. Thus the older row-level drift
below applies only to `bb4ea4de`; final-main buyer outcomes/request keys were
not reached and are not asserted equal. T-1699 freshness remains unfinished
under owner #8135; this artifact must not be presented as a final-main replay.

Merged-head affected validation: 42 tests passed in 23.10 seconds
(`test_agent_pitch_replay`, `test_agent_demo_recording`,
`test_agent_deterministic_replay`); ruff and diff whitespace checks pass.
The single authorized `bash scripts/check.sh -x -v --tb=short` completed with
exit 0: ruff clean, **10,367 passed**, three existing Starlette deprecation
warnings, 422.23 seconds. It ran at `1658babf` after owner #8169 raised the
concurrent memory envelope to 16 GB and lead #8177 admitted it. Start/end
manifests match all 3,851 tracked file hashes, HEAD and clean worktree status.
No duplicate full check was started.

Fresh full terminal/replay logs, start/end input manifests, public result
captures and offline wrapper are committed in
[`offline-validation.tar.gz`](../knowledge/agent_replay/pitch/validation/offline-validation.tar.gz),
SHA-256 `4a59211673e286a3082c068656d94926c7973c44ad460308117f054998cdb065`.
Every archive member was read back and verified against its embedded
`validation-inventory.json` hashes. No historical timeout log is claimed
locally available. All original recording JSON bytes remain identical to
`9416121c`; the evidence archive adds no provider recording or live spend.

UTC recording date: 2026-11-27T22:39:17.430163+00:00; final continuation
2026-11-27T23:04:00–23:04:16 UTC. Runner R-1001, Codex. Original recording revision
`78f491ecf9add87be3159707081087d02f32abcc` remains pinned in the manifest.
Model: `gpt://b1gior9ks9q2nh5h1vgg/qwen3.6-35b-a3b/latest` in Yandex AI Studio;
`SEARCH_LLM_REASONING_EFFORT=none` asserted, provider timeout 30 s. Authorization
bearer succeeded at https://ai.api.cloud.yandex.net/v1; credentials stayed only
in the environment and were never printed or committed.

Feed SHA-256: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
products.json SHA-256: `e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8`.
Full pinned catalogue: 12,538 products / 136,040 SKUs, date 2026-11-25 14:12.
The consumer-owned regular-file copy from T-1681's completed generation matches
all four supplied hashes, including SQLite
`7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74`
and metadata `5dc7266a413f44010e7b90d3736dcc68bada2f03009e6fd56507047b4ba29276`.
SQLite integrity is ok; FTS contains 12,538 rows. Vocabulary content is unchanged;
its products pin matches. There is no dependence on the producer workspace's lifetime.

## Authorization and call evidence

The initial recording stopped under #7169/#7170 after judge responses of 567/582
output tokens exceeded the then-current approximately-200-token stop. They are
schema-conforming relevance arrays, not separate reasoning text; that alone
cannot prove absence of hidden reasoning. Owner #7193 authorized five missing
rows with a replacement 3 s / parse 300 / judge 1500 output-token limit.
That continuation saved four responses and stopped at row 13's judge:
3338.347 ms (HTTP 3330.889 ms), 552 output tokens, exit 86. Offline-only settlement
then finished row 13 without live calls. `continuation.json` preserves that event.

Owner #7257 explicitly resolved that second stop: parse stops above 3 s, judge
above 6 s, positive reported reasoning tokens, parse above 300 output tokens,
or judge above 1500 output tokens. Final calls (parse / judge) were:

| Row | Provider latency, ms | Output tokens |
| --- | --- | --- |
| 14 | 1808.856 / 2246.793 | 115 / 736 |
| 15 | 1638.719 / 1167.252 | 141 / 94 |

All four passed. Raw usage contains no reasoning-token field; absence means
no positive count was reported, not proof of no hidden reasoning. The ignored
invocation guard forbade live calls for completed queries and retained keys,
checked completed buyer outcomes, captured usage without credential headers,
and saved each successful response before checking stop conditions.
`final-continuation.json` retains raw usage/date/latency and hashes of all thirteen
prior rows and ten prior responses. Boundary controls checked parse 3000/3001 ms,
judge 6000/6001 ms, parse 300/301 tokens, judge 1500/1501 tokens and positive
reasoning counts in both supported usage locations. No tracked CLI/provider changes.

## Spend across all live passes

Tariffs per 1K tokens: input 0.2 RUB; cached input 0.05 RUB; output 0.3 RUB.
Every saved live response is included, across all recording passes and interrupted
queries. `accounting.json` retains exact Decimal calculations, model/date/tariffs
and per-response counters. Formula:
((input − cached input) × 0.2 + cached input × 0.05 + output × 0.3) / 1000.

- `new_successful_cost_rub`: 6.6680
- `historical_successful_cost_rub`: 15.464
- `total_successful_cost_rub`: 22.1320

Qwen successful live usage: input 30709, provider-cached input 4224, output 3866
tokens; fourteen responses. Initial Qwen run 2.8658 RUB + first continuation
2.1088 RUB + final continuation 1.6934 RUB = **6.6680 RUB**. The last four calls
used 8950 input / 2816 cached / 1086 output tokens. Historical YandexGPT
15.464 RUB is separate; combined known successful spend is **22.1320 RUB**.
Both are below 25 RUB. These are usage-derived successful-response costs,
not a reconciled provider invoice. Prior in-flight or otherwise unreturned
provider billing remains unknown. Global budget remains 300 RUB.

Sums over **all `recording_passes` of all fifteen manifest rows**, including
settling passes:

- `live_calls`: 10
- `prompt_tokens`: 52438
- `completion_tokens`: 6378
- `cost_rub`: 5.0994

Manifest cost 5.0994 RUB uses legacy trace pricing: it overprices the final
parse calls' 2816 cached input tokens by 0.4224 RUB. It also omits original
interrupted row-11 responses (0.8961 RUB) and row-13 responses (1.0949 RUB),
which were later reused from disk. Thus **5.0994 − 0.4224 + 0.8961 + 1.0949
= 6.6680 RUB**. Manifest token counters also include disk-cache passes and
are not live usage totals. First-pass latency is separate below; rows 11 and 13
retain disk-only first passes because their initial live queries never finished.

## Per-query outcomes

Up to four actual returned titles are listed, without filling missing cards.
The model, catalogue hash and recording date above apply to every row.

| # | Query | Path | First pass, ms | Returned top-4 titles |
| --- | --- | --- | ---: | --- |
| 1 | astra linux | rules_fast_path | 1287.75 | Astra Linux Special Edition; МойОфис Стандартный 3; «Р7-Офис» для юридических лиц; RuDesktop |
| 2 | Microsoft Office для дома и бизнеса | rules_fast_path | 810.42 | Microsoft Office 2024 для дома и бизнеса |
| 3 | kaspersky small office security | rules_fast_path | 937.95 | Kaspersky Small Office Security |
| 4 | крипто про csp 5.0 | rules_fast_path | 588.15 | Программа КриптоПро CSP 5.0; Рутокен ЭЦП (Rutoken) |
| 5 | anydesk | rules_fast_path | 1558.54 | AnyDesk |
| 6 | кибер бэкап | llm | 5953.65 | Кибер Бэкап Стандартная редакция; Кибер Бэкап Расширенная редакция; Кибер Бэкап Облачный; Кибер Бэкап Старт |
| 7 | сканер-вс | rules_fast_path | 1820.08 | Эшелон «СКАНЕР-ВС»; MaxPatrol Endpoint Protection Platform |
| 8 | мтс | llm | 3649.42 | МТС Линк Optimum 30; МТС Линк Стандарт; МТС Линк Про |
| 9 | max patrol | rules_fast_path | 979.84 | MaxPatrol Endpoint Protection Platform |
| 10 | 365 | rules_fast_path | 467.84 | Microsoft 365 Family (для семьи) |
| 11 | антивирус кроме Kaspersky | llm, disk-only settlement | 10658.79 | MaxPatrol Endpoint Protection Platform; NetPolice для Traffic Inspector Next Generation; Dr.Web Mobile Security Suite; Dr.Web Security Space |
| 12 | нужно защитить 10 ПК на Astra Linux | llm | 14253.25 | Dr.Web Gateway Security Suite; Traffic Inspector Anti-Virus powered by Kaspersky; Kaspersky Endpoint Security для бизнеса Расширенный; UserGate Stream Antivirus |
| 13 | Notion Enterprise для корпоративной базы знаний | llm, disk-only settlement | 2906.19 | No cards returned |
| 14 | офис на 10 человек на линуксе | llm | 6565.44 | МойОфис Стандартный 3; МойОфис Стандартный. Сертифицированный; «Р7-Офис» для юридических лиц |
| 15 | kaspersky или dr.web для 50 пользователей | llm | 6404.88 | Dr.Web Desktop Security Suite |

## Catalogue absence and disagreements

Notion Enterprise row 13 is `absent` in this pinned full feed:
matching_keys=[], confirmed_keys=[], aliases=[], alias_error=null. The check
covered family, vendor, SKU names and sourced aliases. This is catalogue-snapshot
absence, not a market claim. Its judge rejected all twelve candidates; zero cards
are retained. The judge prompt uses users=250 although the query has no count:
the trace labels it as the synthetic enterprise profile's demonstration assumption,
not the buyer's input.

Rows 6 and 8 use LLM although the draft expects the fast path. Row 6 returns
four Cyber Backup editions as analogs with non-equivalence warnings; row 8 returns
three MTS families. Rows 2, 3, 5, 9 and 10 have one card; rows 4 and 7 have two.
Row 1 offers Astra plus MyOffice, R7 and RuDesktop with unknown compatibility
on upsells, rather than a verified security/backup kit. Rows 1, 5 and 7 exceed
1 s; row 6 exceeds 4 s. Expected organizer top-1 identities match.

Row 11 excludes Kaspersky and has no automated draft difference, but gateway/mobile
security products still require review for the intended endpoint need.
Row 12 returns a gateway suite first, with three other security families and
unknown constraints. Its conditional bundle is Dr.Web Desktop Security Suite,
CSP 5.0 and СКАНЕР-ВС; Desktop retains a platform caveat and no compatibility
badge. Judge claims about Astra support are model judgments, not independently
verified SKU evidence. The 14.25 s first pass exceeds the four-second expectation.

Row 14 recognizes users=10 and Linux, returns MyOffice Standard 3, certified
MyOffice and R7 Office, and rejects VoIP hardware. All three cards retain
users/os=unknown with explicit compatibility warnings. This is three cards,
not four verified solutions. The conditional Astra/CSP/RuDesktop bundle is not
a verified ten-seat office kit. Its parse emits the unexplained search string
`Moyis Office` and leaves kind/category null. First-pass latency is 6.57 s.

Row 15 recognizes comparison and users=50, rejects Hexamail, but returns only
Dr.Web Desktop Security Suite, SKU 279381, users=match. There is no Kaspersky
comparison partner. First pass is 6.40 s, exceeding four seconds. These are
individual observations, not p95 evidence. Historical outcomes below are separate.

Automated draft differences in the committed manifest:

- 6, `кибер бэкап`: Путь отличается от ожидаемого: быстрый.
- 8, `мтс`: Путь отличается от ожидаемого: быстрый.
- 13, `Notion Enterprise для корпоративной базы знаний`: Агент не вернул карточек для демонстрации.
- 15, `kaspersky или dr.web для 50 пользователей`: Ожидалось сравнение хотя бы двух семейств.

## Replay and review

Initial CLI: `uv run --offline --no-sync python scripts/record_agent_demo.py --mode record --index data/index --out-dir data/agent-demo-replay-qwen`.
Both authorized continuations used the real CLI at detached revision `78f491ec`
with the copied existing out-dir and ignored invocation guards. Only missing
rows used live calls. No manifest provenance was rewritten.

Independent replay command:
`uv run --offline --no-sync python data/replay_pitch_offline.py data/recording-revision knowledge/agent_replay/pitch`.
The wrapper deletes every SEARCH_LLM_* variable and blocks socket connect,
connect_ex, create_connection and DNS before running the actual CLI in replay mode.
Final replay exited 0, printed fifteen JSON outcomes and produced empty stderr:
no missing-response message or buyer-outcome mismatch. The retained
revision is essential for historical behavior. Under amended contract #7285 and
lead #7286/#7290, this is historical delivery. T-1699 must refresh on final main
before T-1689/T-1157 or publication; current-main success is not claimed.

All fourteen requests/responses were reviewed: seven approved query parses and
seven judgments over public catalogue candidates. The four new requests reuse
the previously reviewed system prompts and JSON schemas byte-for-byte. No
customer queries or private data were included. Judge claims remain recorded
model outputs, not promoted to verified compatibility evidence. Exact-key and
authorization-marker scanning passed across all eighteen JSON files without
printing the credential. These are task recordings,
not the owner's separate model-benchmark recordings.

The existing recorder/deterministic suite passes 33 tests; all nine focused
pitch tests pass, including unchanged completeness/publicity/accounting checks,
thirteen-row/ten-response preservation and replacement-limit/cached-usage checks.
The novel unrecorded query control refuses live access. After merging origin/main
`bb4ea4de` into `a395409d`, the affected suite passed all 42 tests. The single
full `bash scripts/check.sh` run passed ruff, collected 9,867 tests with three
workers, then hit the 1,200-second process timeout at approximately 45%.
One failure marker appeared near 44%; no failure traceback or final summary
was emitted before termination, so its test identity is unavailable. No full
check pass is claimed and no duplicate full run was started. Process inspection
after the timeout found no remaining worker from this task. Full validation
must be resolved before submission; all recordings and exact drift evidence
are committed independently of that blocker.

## Exact current-main drift (historical replay boundary)

Merged origin/main `bb4ea4de`, merge commit `a395409d`: the actual CLI with
all SEARCH_LLM_* removed and sockets/DNS blocked prints fifteen outcomes,
**exit 1**, with buyer-outcome mismatch messages only for rows **1, 4, 7**.
There are **zero missing-record messages**. All fifteen card/SKU/role/bundle/path
selections equal the historical manifest. A separate offline CLI diagnostic
compares every buyer-outcome field and confirms only the five reasons arrays
below differ; no request-key/response-hash mismatch occurs. Rows 2, 3, 5, 6,
8–15 have no buyer-outcome drift. Current-main replay does not pass.

T-1716's `_sourced_upsell` change replaces the generic first explanation with
the sourced reason, source URL and checked date. Paths below use zero-based card
indices in result.cards; every quoted array is exact recorded/current text.
No historical result or response was rewritten to hide these differences.

Row 1, `astra linux`, `result.cards[1].reasons`:

```json
{
  "recorded": [
    "Может понадобиться для задачи; совместимость требует проверки.",
    "Не проверены условия: операционная система.",
    "Совместимость с Astra Linux не подтверждена; совместимость требует проверки."
  ],
  "current_main": [
    "Для работы с документами на рабочем месте рассмотрите МойОфис. Общие требования упоминают Astra; для МойОфис Стандартный 3 проверьте точную редакцию ОС и руководство версии. Сертификат этой пары не проверен.",
    "Источник: https://support.myoffice.ru/docs/getting-started/system-requirements/",
    "Проверено: 2026-11-26",
    "Не проверены условия: операционная система.",
    "Совместимость с Astra Linux не подтверждена; совместимость требует проверки."
  ]
}
```

Row 1, `astra linux`, `result.cards[2].reasons`:

```json
{
  "recorded": [
    "Может понадобиться для задачи; совместимость требует проверки.",
    "Не проверены условия: операционная система.",
    "Совместимость с Astra Linux не подтверждена; совместимость требует проверки."
  ],
  "current_main": [
    "Для документов и таблиц рассмотрите Р7-Офис. Платформы Linux указаны вендором; поддержку вашей версии Р7 и Astra, архитектуры и макросов нужно проверить.",
    "Источник: https://r7-office.ru/",
    "Проверено: 2026-11-26",
    "Не проверены условия: операционная система.",
    "Совместимость с Astra Linux не подтверждена; совместимость требует проверки."
  ]
}
```

Row 1, `astra linux`, `result.cards[3].reasons`:

```json
{
  "recorded": [
    "Может понадобиться для задачи; совместимость требует проверки.",
    "Не проверены условия: операционная система.",
    "Совместимость с Astra Linux не подтверждена; совместимость требует проверки."
  ],
  "current_main": [
    "Для удаленной поддержки рабочего места рассмотрите RuDesktop. Проверьте версии Astra и клиента, права доступа, аудит и единицы лицензирования; точная конфигурация не сертифицирована этой записью.",
    "Источник: https://rudesktop.ru/",
    "Проверено: 2026-11-26",
    "Не проверены условия: операционная система.",
    "Совместимость с Astra Linux не подтверждена; совместимость требует проверки."
  ]
}
```

Row 4, `крипто про csp 5.0`, `result.cards[1].reasons`:

```json
{
  "recorded": [
    "Может понадобиться для задачи; совместимость требует проверки.",
    "Не проверены условия: версия."
  ],
  "current_main": [
    "Для хранения ключей электронной подписи рассмотрите Рутокен ЭЦП. Уточните модель токена, драйвер, версию CSP и ОС. Токен не означает наличие сертификата подписи или права на CSP.",
    "Источник: https://cryptopro.ru/products/equipment/usbtokens/rutoken",
    "Проверено: 2026-11-26",
    "Не проверены условия: версия."
  ]
}
```

Row 7, `сканер-вс`, `result.cards[1].reasons`:

```json
{
  "recorded": [
    "Может понадобиться для задачи; совместимость требует проверки."
  ],
  "current_main": [
    "После выявления уязвимостей отдельно спланируйте защиту рабочих мест. Сканер-ВС выявляет уязвимости, а EPP выполняет другую роль. Проверьте ОС, агенты и политики; автоматическая интеграция не подтверждена.",
    "Источник: https://npo-echelon.ru/scaner_vs/",
    "Проверено: 2026-11-26"
  ]
}
```

---

## Historical YandexGPT attempt (unchanged evidence; not current Qwen outcomes)


# Живая запись агентского питча: первый проход, повтор заблокирован

Статус: **не готово для офлайн-показа; A1 не выполнен, ожидание T-1672**. Команда record завершилась с кодом 0 и 15 usable-строками, но независимый replay завершился с кодом 1. Поле complete в исходном манифесте не доказывает воспроизводимость. По решению лида #6646 записи пока не коммитим; после T-1672 требуется новая живая запись.

Дата UTC: 2026-11-27T17:48:34.747023+00:00. Runner: R-1001, Codex. Ревизия записи: `b17718169cfd55d9def13caca367e1b412a9c5ea`.
Модель: `gpt://b1gior9ks9q2nh5h1vgg/yandexgpt-5.1`. Провайдер: `openai`; endpoint: `https://ai.api.cloud.yandex.net/v1`. Сработала схема авторизации bearer (заголовок Authorization); OpenAI-Project взят из окружения. Ключ загружен из внешнего env-файла только внутри команды, не напечатан и не скопирован.

Фид SHA-256: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`. Каталог от 2026-11-25 14:12: 12 538 продуктов, 136 040 SKU; scope `pinned_full`.
products.json SHA-256: `e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8`. Полный фид скачан и проверен в собственном workspace; индекс построен локально за 95.24 с. Коммит f864ae11 изменил только source.products_sha256 в agent_vocabulary.json; производители, категории и семейства не изменились. Повторная сборка подтверждает этот pin.

## Расход записи и задержка

Суммы из **всех recording_passes всех 15 запросов**, включая дополнительные проходы с LLM-судьёй; не только из первого прохода:

- `live_calls`: 10
- `prompt_tokens`: 45981
- `completion_tokens`: 2039
- `cost_rub`: 15.464

Успешно сохранены 7 ответов: вход 18483, выход 847 токенов живых ответов. Всего 10 попыток живых вызовов. Манифест считает токены также у cache-hit ответов, поэтому его суммы токенов выше живого расхода. cost_rub обнуляет cache hits: сумма 15.464 ₽ рассчитана по заданным в окружении ставкам 0.8 ₽/1000 входных и 0.8 ₽/1000 выходных токенов. Это учтённая приложением стоимость успешных ответов, не сверка счёта провайдера; таймауты без usage не позволяют установить возможное дополнительное списание.

Поздний проход строки 8 добавил живого судью на 0.44160000000000005 ₽. Сумма только первых проходов пропустила бы этот расход. Задержки ниже взяты исключительно из recording_passes[0].latency_ms; это одиночные наблюдения, не p95.

## Все 15 запросов

Показаны до четырёх реально возвращённых карточек по порядку. Если карточек меньше четырёх, недостающие не выдумываются. Модель, дата и хеш каталога для всех строк указаны выше.

| № | Запрос | Фактический путь | Первый проход, мс | Карточки топ-4 |
| --- | --- | --- | ---: | --- |
| 1 | astra linux | rules_fast_path | 1990.20 | Astra Linux Special Edition; МойОфис Стандартный 3; «Р7-Офис» для юридических лиц; RuDesktop |
| 2 | Microsoft Office для дома и бизнеса | rules_fast_path | 1125.69 | Microsoft Office 2024 для дома и бизнеса |
| 3 | kaspersky small office security | rules_fast_path | 1353.73 | Kaspersky Small Office Security |
| 4 | крипто про csp 5.0 | rules_fast_path | 798.24 | Программа КриптоПро CSP 5.0; Рутокен ЭЦП (Rutoken) |
| 5 | anydesk | rules_fast_path | 2124.88 | AnyDesk |
| 6 | кибер бэкап | llm | 4914.63 | Кибер Бэкап Старт; Кибер Бэкап Облачный; Кибер Бэкап Расширенная редакция; Кибер Бэкап Стандартная редакция |
| 7 | сканер-вс | rules_fast_path | 964.20 | Эшелон «СКАНЕР-ВС»; MaxPatrol Endpoint Protection Platform |
| 8 | мтс | llm | 3759.86 | МТС Линк Optimum 30; МТС Линк Стандарт; МТС Линк Про |
| 9 | max patrol | rules_fast_path | 1963.75 | MaxPatrol Endpoint Protection Platform |
| 10 | 365 | rules_fast_path | 351.81 | Microsoft 365 Family (для семьи) |
| 11 | антивирус кроме Kaspersky | rules_fallback | 7986.57 | MaxPatrol Endpoint Protection Platform; NetPolice для Traffic Inspector Next Generation; Dr.Web Mobile Security Suite; Dr.Web Security Space |
| 12 | нужно защитить 10 ПК на Astra Linux | llm | 4386.87 | Программа КриптоПро CSP 5.0; Эшелон «Пульсар»; Kaspersky Standard; Kaspersky Plus + Who Calls |
| 13 | Notion Enterprise для корпоративной базы знаний | llm | 3953.46 | Сетевая карта D-LINK DGE-562T; Сетевая карта LR-LINK LREC9714HF-4SFP; Сетевая карта LR-LINK LREC9902BF-2QSFP+ |
| 14 | офис на 10 человек на линуксе | llm | 4110.14 | Сетевая система хранения данных Атлас SE; МойОфис Стандартный 3; VoIP-шлюз D-LINK DVG-5008SG; VoIP-шлюз Grandstream HT-812 |
| 15 | kaspersky или dr.web для 50 пользователей | llm | 3743.73 | Hexamail Server |

## Строка 13: проверка отсутствия

Notion Enterprise: absent; matching_keys=[], confirmed_keys=[], aliases=[], alias_error=null. Проверены названия семейств, SKU, производители и источниковые алиасы полного закреплённого снимка. Это отсутствие в конкретном фиде, не утверждение о рынке. Проверка отсутствия прошла, но три предложенные сетевые карты не являются функциональной заменой корпоративной базе знаний.

## Расхождения со сценарием для T-1157

- `Notion Enterprise для корпоративной базы знаний` → D-LINK DGE-562T, LR-LINK LREC9714HF-4SFP, LR-LINK LREC9902BF-2QSFP+ (сетевые карты) → ожидались функциональные аналоги базы знаний и честные различия.
- `офис на 10 человек на линуксе` → Атлас SE (СХД), МойОфис Стандартный 3, D-LINK DVG-5008SG и Grandstream HT-812 (VoIP-шлюзы) → ожидались офисные пакеты с проверкой Linux и 10 мест. У МойОфис оба условия unknown; аппаратные карточки нерелевантны.
- `нужно защитить 10 ПК на Astra Linux` → КриптоПро CSP, Эшелон «Пульсар», Kaspersky Standard, Kaspersky Plus + Who Calls, bundle=[] → ожидался готовый комплект защиты 10 устройств на Astra. Намерение task и devices=10 распознаны, но число устройств у всех карточек unknown; бюджет времени не дал начать комплект. Пригодность потребительских Kaspersky для Astra этим прогоном не подтверждена. Смена профиля в этом запуске не проверялась.
- `kaspersky или dr.web для 50 пользователей` → только Hexamail Server → ожидалось сравнение Kaspersky и Dr.Web с SKU на 50 мест. Намерение comparison распознано, но карточка другого вендора не подтверждает сравнение.
- `кибер бэкап` и `мтс`: фактически llm, хотя в черновике указан быстрый путь. Кибер Бэкап: четыре правильных семейства, но все помечены analog; след ошибочно говорит о ненайденном/непрошедшем проверку семействе. МТС: три семейства, не четыре.
- `антивирус кроме Kaspersky`: rules_fallback без живого LLM-вызова, поскольку бюджет исчерпан ещё до разбора. Исключение Kaspersky соблюдено; NetPolice и мобильный Dr.Web требуют проверки пригодности как антивируса для задачи. Этот кадр не доказывает преимущество LLM над правилами.
- `astra linux`: четыре карточки, но допродажа состоит из двух офисных пакетов и RuDesktop; заявленные СЗИ и резервное копирование не показаны.
- `Microsoft Office для дома и бизнеса`: одна точная карточка Office 2024; заявленные альтернативы МойОфис/Р7 отсутствуют.
- Строки 3, 5, 9, 10 дают по одной карточке; 4 и 7 — по две. Это не демонстрация четырёх семейств. КриптоПро 5.0 прошёл version=match; основная лицензия AnyDesk выбрана SKU 402265. Ожидаемые top-1 в строках 1–5, 7, 9, 10 совпали.
- Первые проходы строк 1, 2, 3, 5, 9 превысили 1 с; строки 6, 11, 12, 14 превысили 4 с. Проверку AC-17 или p95 этот набор не заменяет.

Автоматические draft_differences:

- 6, `кибер бэкап`: Путь отличается от ожидаемого: быстрый.
- 8, `мтс`: Путь отличается от ожидаемого: быстрый.
- 12, `нужно защитить 10 ПК на Astra Linux`: Ожидалась задача на 10 устройств с готовым комплектом.
- 15, `kaspersky или dr.web для 50 пользователей`: Ожидалось сравнение хотя бы двух семейств.

## Воспроизведение и ревью

Команды подготовки: `bash scripts/fetch_data.sh`; `uv run --offline --no-sync python -m search.build data/feed.xml --output data/index`; `uv run --offline --no-sync python scripts/record_agent_demo.py --mode record` (внутри shell с загруженным env-файлом).

Независимый replay запускал тот же CLI через runpy с argv `scripts/record_agent_demo.py --mode replay`, удалив все SEARCH_LLM_* и запретив socket.connect, create_connection и DNS. Выведено 15 JSON-строк, exit 1. Строки 6, 13, 14 запросили отсутствующие ответы судьи; строка 12 изменила подбор/путь/запросы модели. Остальные 11 строк ошибок не сообщили. Причина: после одного прохода с диска record останавливается, но другой wall-clock бюджет при независимом replay запускает ранее пропущенного судью или комплект. Нужен T-1672, затем новая запись; текущий набор не публикуется как готовый replay.

Все семь запросов и ответов прочитаны: шесть разборов утверждённых фраз и один судья по трём публичным товарам МТС. Повторяющиеся системные инструкции, выборка публичного каталога и схемы также проверены. Частных клиентских данных нет. Скан всех восьми JSON (включая manifest) с загруженным ключом подтвердил отсутствие точного значения ключа и строк авторизации Bearer/Api-Key с пробелом. Folder ID в URI модели сохранён как несекретный идентификатор. Записи оставлены в ignored data/agent-demo-replay; в git их нет.

Проверки перед блокировкой: 163 существующих теста recording/vocabulary/parse прошли; ruff для нового теста прошёл. Полный check.sh пока не запускался: критерий A1 не выполнен, публикация набора отложена лидом. После новой записи требуется выполнить тесты pitch replay и полный check.sh с актуальным origin/main.
