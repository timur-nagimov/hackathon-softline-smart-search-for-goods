# Qwen pitch recording: partial, missing-row continuation authorized

**A1 is not complete. Do not use this partial set as the final demo.** Owner stop condition #7169/#7170 arrived during the one authorized recording. The process was interrupted (exit 130); no live restart was made. The manifest remains `complete=false`, with 10 completed rows and six saved provider responses. Rows 11–15 have no completed recording.

Owner #7193 subsequently authorized continuation of only rows 11–15, reusing the ten completed rows and all six saved responses. The old approximately-200-token stop is superseded: stop further live calls if any call exceeds 3 seconds, reported reasoning tokens exceed zero, parse output exceeds 300 tokens, or judge output exceeds 1500 tokens. The Qwen task cap remains 25 RUB including the partial run; the global cap is 300 RUB. No continuation call has yet been made in this attempt.

Continuation preparation uses a detached worktree at the original revision `78f491ec`, with a consumer-owned copy of the committed partial output directory. An ignored invocation guard forbids live requests for completed queries, verifies their buyer outcomes, inspects raw usage without logging headers, and preserves a successful response before stopping on a threshold. Offline controls verified completed-query denial, the exact parse/judge token boundaries, positive reasoning usage and a call over 3 seconds. The existing recorder/deterministic suite passed all 33 tests. Restoring and verifying the full pinned catalogue remains the next prerequisite.

UTC date: 2026-11-27T22:39:17.430163+00:00. Runner R-1001, Codex; recording revision `78f491ecf9add87be3159707081087d02f32abcc`. Model: `gpt://b1gior9ks9q2nh5h1vgg/qwen3.6-35b-a3b/latest`. `SEARCH_LLM_REASONING_EFFORT=none` was asserted before recording; provider timeout 30 s. Authorization bearer succeeded; credential stayed environment-only. Endpoint https://ai.api.cloud.yandex.net/v1.

Feed SHA-256: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`. products.json SHA-256: `e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8`. Full pinned catalogue: 12,538 products / 136,040 SKUs, date 2026-11-25 14:12. Consumer-owned feed independently verified; local build took 44.65 s. Vocabulary contents unchanged; the existing pin matches.

## Stop evidence

The 567- and 582-output-token responses exceeded the then-current owner threshold of about 200. Their measured provider latencies were 2065.68 and 2187.84 ms. Each saved response is a schema-conforming `items` array for 13 judge candidates, with `product_key`, `relevant` and a short `reason` per item. No separate chain-of-thought is present in the saved JSON. These fields do not establish whether hidden provider reasoning occurred. Owner #7193 later replaced that threshold as described above. Other saved calls took 1187–1941 ms with 108–134 output tokens.

## Spend across all live passes

Configured RUB per 1K tokens: input 0.2; cached input 0.05; output 0.3. Usage-based successful spend sums EVERY saved live response, including the two row-11 responses written before interruption. It is not taken from legacy trace cost. Raw per-response counters, model, date and tariffs are preserved in `knowledge/agent_replay/pitch/accounting.json`.

- `new_successful_cost_rub`: 2.8658
- `historical_successful_cost_rub`: 15.464
- `total_successful_cost_rub`: 18.3298

New successful live usage: input 12946, provider-cached input 1408, output 1626 tokens; six responses. Formula: ((input − cached input) × 0.2 + cached input × 0.05 + output × 0.3) / 1000. New spend is below the authorized 25 RUB cap. These are usage-derived successful-response charges, not a reconciled provider invoice. In-flight or otherwise unreturned provider billing is unknown.

The incomplete manifest contains these sums over **all `recording_passes` of its completed rows**, including settling passes:

- `live_calls`: 4
- `prompt_tokens`: 16904
- `completion_tokens`: 1862
- `cost_rub`: 1.9697

Those manifest sums cover only rows 1–10. They omit two successful calls from interrupted row 11; their additional actual cost is 0.8961 RUB. Token counters also include disk-cache passes. Therefore manifest totals alone are not the total live spend for this interrupted run. First-pass latency below is reported separately.

## Per-query Qwen recording status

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
| 11 | антивирус кроме Kaspersky | not completed | — | not recorded; no live outcome claimed |
| 12 | нужно защитить 10 ПК на Astra Linux | not completed | — | not recorded; no live outcome claimed |
| 13 | Notion Enterprise для корпоративной базы знаний | not completed | — | not recorded; no live outcome claimed |
| 14 | офис на 10 человек на линуксе | not completed | — | not recorded; no live outcome claimed |
| 15 | kaspersky или dr.web для 50 пользователей | not completed | — | not recorded; no live outcome claimed |

## Catalogue absence and disagreements

Row 13 Notion Enterprise: `absent` in the pinned full feed; matching_keys=[], confirmed_keys=[], aliases=[], alias_error=null. This metadata check completed before the queries; the Qwen row-13 search did not complete.

Rows 6 and 8 used LLM, while the draft expects the fast path. Row 6 returns four Cyber Backup editions as analogs with explicit non-equivalence warnings. Row 8 returns three MTS families. Rows 2, 3, 5, 9 and 10 return one card; rows 4 and 7 return two. Row 1 returns Astra plus MyOffice, R7 and RuDesktop with OS compatibility unknown on upsells, rather than a verified security/backup kit. Rows 1, 5 and 7 exceed 1 s; row 6 exceeds 4 s. These are individual first-pass observations in deterministic mode, not a p95 test. No Qwen conclusion can be drawn for unfinished rows 11–15. Historical YandexGPT disagreements are retained below and are not Qwen results.

## Replay and review

Live command: `uv run --offline --no-sync python scripts/record_agent_demo.py --mode record --index data/index --out-dir data/agent-demo-replay-qwen` with the external env file loaded and timeout 30. Interrupted by owner gate; never resumed live.

Offline command: `uv run --offline --no-sync python data/replay_pitch_offline.py data/agent-demo-replay-qwen`. The wrapper deletes all SEARCH_LLM_* and blocks socket connect/connect_ex/create_connection/DNS before invoking the real CLI. Replay exits 1; missing/uncompleted rows are reported honestly. It printed all 15 JSON outcomes and exited 1: row 11 has no completed record; rows 12–15 need missing responses. Rows 1–10 reported no mismatch. Missing files and stderr are retained under ignored data/ and enumerated in the handoff.

Reviewed every saved request and response: three approved query parses (Cyber Backup, MTS, exclusion), three relevance judgments over public catalogue candidates; shared system prompts, vocabulary sample and schemas reviewed. No customer data. Exact-key and authorization-marker scan is clear across all eight JSON files; no key printed. This is the task recording, not the owner’s separate model-benchmark recordings.

33 offline recording/deterministic tests passed before the live run. Focused pitch tests: 4 passed, A1 completeness test fails on complete=false as required; no assertion was weakened. Ruff and git diff --check pass. Full check is deferred because A1 is blocked by the owner stop; no completed submission is claimed.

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
