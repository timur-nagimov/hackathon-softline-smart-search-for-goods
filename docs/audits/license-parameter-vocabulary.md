# Licence parameter inventory: provenance and review

This is a **dated research snapshot, 2026-11-26**, covering SPEC F1/F2/F3,
AC5/AC7. The generated census below comes directly from the original XML, without
calling `search.feed`, models, query understanding, ranking or badge parsers.
It describes source vocabulary, not runtime search quality or commercial eligibility.

The source is the catalogue dated 2026-11-25, originally obtained through the
SPEC Google Drive feed URL (file ID `1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E`).
Before measurement, A-1139 copied the ordinary feed from the then-active lead's
`.review/full-data/feed.xml` into consumer-owned `data/license-vocabulary/feed.xml`.
Expected SHA-256 was independently supplied in lead message #1577 and
`docs/data-handoff.md`, before computing the consumer hash:
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
The observed hash matched. Size: 291,988,701 bytes. No generated index is used.
Lead A-1145 subsequently copied this ordinary file and independently confirmed
the same hash in message #1620, preserving a backup after the old lead disappeared.
Raw data and generated JSON stay ignored; frozen evaluation files are unchanged.

Reproduce from a durable copy of that source (output directories must exist):

```bash
uv run --offline --no-sync python scripts/audit_license_parameter_vocabulary.py \
  --feed data/license-vocabulary/feed.xml \
  --expected-sha256 27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148 \
  --output data/license-vocabulary/inventory.json \
  --markdown data/license-vocabulary/inventory.md
uv run --offline --no-sync pytest -q tests/test_license_vocabulary_audit.py
```

The Markdown output regenerates the census only. This introductory manual review
is historical and must be reviewed again against a different source or runtime
revision; it is not injected into rerun conclusions. An empty source reports zero
offers/no witnesses; malformed XML or a wrong hash fails without writing reports.
The CLI checks the source hash both before and after streaming. Aggregation uses
exact parsed XML strings: no strip/case conversion, unit conversion or parameter
deduplication in counter keys. XML entity decoding follows XML parsing semantics;
this is not a byte-level XML lexical inventory. A missing unit is `null`, distinct
from an explicitly empty unit. Review buckets use casefolded/trimmed text only
for descriptive labels; the original value remains separately counted.

Full JSON includes **every** exact value and its first genuine SKU witness,
parameter index, title, vendor, URL and raw group ID; repeated-name witnesses
include the complete original ordered parameter array. The Markdown prints all
398 name/unit combinations, all small axis vocabularies and the ten most frequent
values for large capacity vocabularies. Large value lists remain reproducible in
the JSON, rather than being silently truncated in the underlying inventory.
Witnesses are feed records, not verified live website pages or invented fixtures.
The tests use explicitly synthetic records and never stand in for full-feed counts.

## Historical interpretation of the census (2026-11-26)

The population is 136,040 offers, including 127,915 with literal
`Тип продукта=софт`, and 1,903,038 parameter elements. There are 387 distinct raw
names, 398 name/unit combinations and 49 unit values including absent units.
All constraint candidate fields here have absent XML units; their term unit is
embedded in the value. Software coverage is printed separately, so absence is
not inferred by subtracting from a hardware-inclusive denominator.

| Axis | Observed evidence and limits |
| --- | --- |
| Version | `Версия` occurs on 127,828 software offers. All 17 values are placeholders or labels; none is a numeric version. `другое или отсутствует` occurs 125,699 times; `Другое` another 36. Labels such as Standard/Enterprise/Смоленск are not proof of a numbered release. Numeric evidence can instead be in SKU titles. |
| Year | No dedicated software release-year parameter was observed. `Год выпуска модели=2020` belongs to hardware SKU356199 (Samsung smartphone), not a software release. Title year hits below are lexical evidence requiring product-context review. |
| Duration | `Срок действия` occurs on 126,968 software offers: 69,689 explicit positive integer month forms, 42,160 placeholders, 14,728 perpetual forms and 391 other/ambiguous terms. The latter include 335 `мес.` with no count, 53 fractional-month values and 3 day values. There is no actual `Срок действия (мес.)` field in this source. `Срок техподдержки` is a separate field on 1,444 offers, not automatically the licence term. |
| Users | `К-во пользователей до` occurs on 21,996 offers: 21,628 positive integers and 368 raw `000` values. A numeric upper bound and exact purchased seat configuration are different semantics. `Пользователь` describes customer type (`Юрлицо`, `Физлицо`, `НКО`, placeholder), not seat count. |
| Devices | `К-во узлов` has 26,305 elements on only 5,835 offers. All elements are positive integers; 721 offers repeat the name with distinct values. These may encode allowed ranges/options, so repeated distinct values are not automatically contradictory exact counts. `Тип устройства` is hardware classification; `Модель лицензирования=ПК` does not give a device count. |
| New/renewal | `Тип лицензии` has 119,003 elements on 111,470 offers, with 33 raw values. `Полная версия`/`Full` account for 49,299 elements and `Продление` for 14,260. Other statuses include subscription/support/upgrade/module/migration and remain separate. `Лицензионная программа=CSP` is a programme, not proof of new/renewal status. |

Repeated names are counted separately from distinct raw value/unit repetitions.
Within these scopes, `Версия`, `Срок действия`, `Срок техподдержки` and
`К-во пользователей до` have no repeated names. `Тип лицензии` repeats on 7,422
offers (all have distinct raw values); `Пользователь` on 3,474; `К-во узлов` on
721. A subscription plus renewal can be consistent, and customer types can be
multi-valued. In particular, 156 offers combine `Полная версия` and `Продление`:
SKU334750's title explicitly says renewal. This is ambiguity to resolve using
all evidence, not permission to discard either original parameter or automatically
certify both licence statuses. Unknown, unsupported, ambiguous, absent and
semantically contradictory evidence must remain different concepts.

## Historical runtime comparison and deduplication (2026-11-26)

Read-only baseline: main `0bdaa86` merged locally as `94049e8`.
`src/search/rank.py` SHA-256:
`c77dd7410285df5a81e05a4cb82b831b7e164a436ab3c8cde81048c5823fe00f`.
`src/search/badges.py` SHA-256:
`d6bcf97199537eefe2ef58171063b528a4f9d512cbb7da98169dd937d1d80739`.
This comparison is source inspection, not a claim of public-runtime reproduction.

Rank recognizes version/year through version/year-labelled parameters and SKU
titles; duration through normalized exact `срок действия`, otherwise title;
users/devices through parameter-name patterns, description ranges and title
fallback; licence status through `тип лиценз` and new/full/renewal/upgrade terms.
Badges recognizes exact `Срок действия`, `Срок действия (мес.)`, `К-во узлов`,
`К-во пользователей до`, `Версия`, `Тип лицензии` plus configured bindings.
Its duration reader requires a complete positive integer count and known units,
so unsupported fractional/day/perpetual terms cannot certify a finite comparison.
Badge version/status identity comparisons are conservative exact comparisons;
the inventory does not establish that a commercial comparison is valid.

Already covered, **not new extraction gaps**:

- T-1123's committed fix `071439c` unions numeric SKU-name and ordered parameter
  evidence for version/year; its task notes already document generic version labels
  suppressing CSP5/Office2021 titles. The observed 125,699 placeholders substantiate
  its generality; this task does not propose another fix or edit rank.
- Merged T-1117 correction `c20ace9` recognizes genuine `Срок действия=12 мес.`
  and rejects contradictory term overrides. The missing synthetic field suffix
  is closed work. Explicit integer month forms need no further synonym patch.
- Day values, perpetual values, unit-only `мес.`, support durations, `Upg`, ESD
  and licence programmes are unsupported/ambiguous evidence, not automatically
  aliases of integer months, new licences or renewals. No broad synonym patch
  follows from their presence.

Two concrete source forms warrant owner review beyond those fixes:

1. **Fractional-month suffix matching in rank.** Genuine SKU159142,
   group110618, `Targetprocess (лицензия), On-Site workshop на 1 день`, has
   `Срок действия="0.0329 мес."`, unit absent; SKU369662, group302483,
   `ИП Зеркалий BotMek (лицензионный ключ), на 30 дней`, has `"0.9856 мес."`.
   Rank's unanchored integer-month regex can start after the decimal point and
   interpret suffixes as 329/9856 months. These raw values do not prove those
   integer terms. There are 53 fractional-month offers, not 53 proven search
   failures. Badge's full-value parser already refuses these values safely.
   No rounding/conversion policy is inferred from the source.
2. **Customer-type field suppressing users-title fallback in rank.** Genuine
   SKU59983, group60728, `EB Strada Pty Ltd. FormReturn (лицензия на 1 пользователя),`
   has `Пользователь="не определено"` and no `К-во пользователей до`.
   Rank's broad `пользовател` name match includes this nonnumeric customer-type
   field; its truthy value blocks the title fallback, leaving a clear title count
   unexamined. The source signal finds 4,822 offers with positive user-title hints
   and no dedicated count, not 4,822 proven failures: titles still require context.
   A separate witness SKU509958/group325675 says `21 пользователь`, has
   `Пользователь="Юрлицо"`, no user-count parameter, and `К-во узлов="21"`.
   This is distinct from T-1123's scoped version/year placeholder correction.

The minimal genuine witnesses and exact raw fields above were sent to the lead;
no runtime, model, knowledge, feed, source-data or evaluation changes are made.
Subsequent independent validation on 2026-11-26: lead A-1145 reported in message
#1641 that public `rank.search` on independently SHA-verified full products selected
Targetprocess SKU159142 as a 329-month match and BotMek SKU369662 as a 9,856-month
match. FormReturn SKU59983 remained unknown for one user despite its title;
PRO32's 21-user query selected SKU509942 as unknown despite an available explicitly
21-user variant. These are the lead's runtime observations, separate from this
script's source-only census. The lead assigned the general duration/capacity fix
to T-1148 after T-1123; this report does not claim that fix is complete.
The following generated snapshot is the observation record for this review.

---

# Genuine licence parameter vocabulary

Source SHA-256: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`; bytes: 291988701.

Population: {"offers": 136040, "parameter_occurrences": 1903038, "software_offers": 127915}.

Exact XML names/units follow. null means absent; empty strings remain distinct.
Occurrences count elements; offers count each field once per offer; families use
raw group_id, otherwise raw URL. Values and witnesses are in the JSON output.

| Raw name | Raw unit | Occurrences | Offers | Software offers | Families | Values |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `"Audio mini-jack"` | `null` | 73 | 73 | 0 | 73 | 4 |
| `"Bluetooth"` | `null` | 22 | 22 | 0 | 22 | 4 |
| `"IOPS"` | `"IOPS"` | 97 | 97 | 0 | 97 | 42 |
| `"LAN"` | `null` | 15 | 15 | 0 | 15 | 1 |
| `"SoC"` | `null` | 22 | 22 | 0 | 22 | 8 |
| `"VoIP кодеки"` | `null` | 567 | 101 | 0 | 101 | 13 |
| `"Warning"` | `null` | 46 | 44 | 0 | 44 | 3 |
| `"Ёмкость"` | `"ГБ"` | 48 | 48 | 0 | 48 | 14 |
| `"Ёмкость"` | `"мА·ч"` | 3 | 3 | 0 | 3 | 2 |
| `"Ёмкость аккумулятора"` | `"мА·ч"` | 21 | 21 | 0 | 21 | 9 |
| `"Ёмкость батареи"` | `"А·ч"` | 369 | 369 | 0 | 369 | 16 |
| `"Ёмкость диска"` | `"ГБ"` | 273 | 273 | 0 | 273 | 31 |
| `"Ёмкость дискретной видеопамяти"` | `"ГБ"` | 7 | 7 | 0 | 7 | 3 |
| `"Ёмкость одного модуля"` | `"ГБ"` | 169 | 169 | 0 | 169 | 8 |
| `"Ёмкость флеш-памяти"` | `"Гибибайт"` | 1 | 1 | 0 | 1 | 1 |
| `"Архитектура процессора"` | `null` | 125 | 125 | 0 | 125 | 21 |
| `"Аудиокодек"` | `null` | 228 | 228 | 0 | 228 | 10 |
| `"Беспроводное соединение"` | `null` | 121 | 121 | 0 | 121 | 7 |
| `"Буферизация"` | `null` | 177 | 177 | 0 | 177 | 3 |
| `"Быстрый выбор"` | `null` | 326 | 50 | 0 | 50 | 19 |
| `"Валюты"` | `null` | 39 | 15 | 0 | 15 | 3 |
| `"Варианты проекции"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Вентилятор"` | `null` | 321 | 315 | 0 | 315 | 14 |
| `"Версия"` | `null` | 127828 | 127828 | 127828 | 4411 | 17 |
| `"Вес нетто"` | `"г"` | 3 | 3 | 0 | 3 | 2 |
| `"Вес нетто"` | `"кг"` | 72 | 72 | 0 | 72 | 39 |
| `"Вид сканера"` | `null` | 44 | 44 | 0 | 44 | 4 |
| `"Видеоинтерфейс"` | `null` | 39 | 38 | 0 | 38 | 4 |
| `"Видеопроцессор"` | `null` | 178 | 178 | 0 | 178 | 28 |
| `"Виды напитков"` | `null` | 6 | 3 | 0 | 3 | 4 |
| `"Внешние отделения"` | `null` | 14 | 14 | 0 | 14 | 1 |
| `"Внутренние отделения"` | `null` | 14 | 14 | 0 | 14 | 2 |
| `"Воздушный поток"` | `"CFM"` | 173 | 173 | 0 | 173 | 103 |
| `"Возможности"` | `null` | 1034 | 415 | 0 | 415 | 6 |
| `"Время отклика"` | `"мс"` | 247 | 247 | 0 | 247 | 15 |
| `"Время работы"` | `"ч"` | 2 | 2 | 0 | 2 | 2 |
| `"Вход питания"` | `null` | 558 | 478 | 0 | 478 | 11 |
| `"Входной интерфейс"` | `null` | 36 | 34 | 0 | 34 | 16 |
| `"Входной разъем"` | `null` | 33 | 32 | 0 | 32 | 13 |
| `"Высота Rackmount"` | `null` | 15 | 15 | 0 | 15 | 3 |
| `"Высота Rackmount"` | `"U"` | 36 | 36 | 0 | 36 | 5 |
| `"Выходная мощность"` | `"В·А"` | 469 | 469 | 0 | 469 | 42 |
| `"Выходной интерфейс"` | `null` | 39 | 35 | 0 | 35 | 15 |
| `"Выходной разъем"` | `null` | 636 | 505 | 0 | 505 | 27 |
| `"Год выпуска модели"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Графический процессор"` | `null` | 61 | 61 | 0 | 61 | 22 |
| `"Графическое ядро"` | `null` | 228 | 228 | 0 | 228 | 5 |
| `"Дальность передачи"` | `"км"` | 147 | 147 | 0 | 147 | 18 |
| `"Дальность сканирования"` | `"м"` | 31 | 31 | 0 | 31 | 16 |
| `"Детекция"` | `null` | 22 | 15 | 0 | 15 | 7 |
| `"Диагональ"` | `"дюйм"` | 256 | 256 | 0 | 256 | 25 |
| `"Диагональ экрана"` | `"дюйм"` | 55 | 55 | 0 | 55 | 7 |
| `"Диапазоны частот"` | `null` | 617 | 384 | 0 | 384 | 5 |
| `"Длина волны лазера"` | `null` | 245 | 179 | 0 | 179 | 6 |
| `"Длина кабеля"` | `"см"` | 45 | 45 | 0 | 45 | 11 |
| `"Для серверов"` | `null` | 125 | 125 | 0 | 125 | 1 |
| `"Допустимая нагрузка"` | `"кг"` | 44 | 44 | 0 | 44 | 13 |
| `"Емкость аккумулятора"` | `"Вт·ч"` | 41 | 40 | 0 | 40 | 16 |
| `"Емкость накопителя"` | `null` | 18 | 18 | 0 | 18 | 5 |
| `"Емкость накопителя"` | `"ГБ"` | 1 | 1 | 0 | 1 | 1 |
| `"Звуковое оформление"` | `null` | 121 | 121 | 0 | 121 | 4 |
| `"Интегрированные устройства"` | `null` | 141 | 60 | 0 | 60 | 8 |
| `"Интерфейс"` | `null` | 994 | 744 | 0 | 744 | 14 |
| `"Интерфейс LAN"` | `null` | 190 | 180 | 0 | 180 | 6 |
| `"Интерфейс подключения"` | `null` | 699 | 362 | 0 | 362 | 21 |
| `"Интерфейсы"` | `null` | 1245 | 335 | 0 | 335 | 64 |
| `"Интерфейсы Client"` | `null` | 403 | 400 | 0 | 400 | 6 |
| `"Интерфейсы Uplink"` | `null` | 324 | 272 | 0 | 272 | 8 |
| `"Используемый кофе"` | `null` | 5 | 3 | 0 | 3 | 2 |
| `"Источник питания"` | `null` | 8 | 5 | 0 | 5 | 3 |
| `"К-во занимаемых слотов"` | `null` | 20 | 20 | 0 | 20 | 5 |
| `"К-во модулей БП"` | `null` | 12 | 12 | 0 | 12 | 1 |
| `"К-во пользователей до"` | `null` | 21996 | 21996 | 21996 | 588 | 328 |
| `"К-во слотов памяти"` | `null` | 262 | 262 | 0 | 262 | 7 |
| `"К-во узлов"` | `null` | 26305 | 5835 | 5835 | 58 | 287 |
| `"К-воSIP-аккаунтов"` | `null` | 92 | 92 | 0 | 92 | 9 |
| `"КПД"` | `"%"` | 178 | 178 | 0 | 178 | 20 |
| `"КСВ(VSWR)"` | `":1"` | 2 | 2 | 0 | 2 | 2 |
| `"Категория кабеля"` | `null` | 52 | 52 | 0 | 52 | 3 |
| `"Кеш"` | `"Мебибайт"` | 83 | 83 | 0 | 83 | 6 |
| `"Кеш-память"` | `"МБ"` | 249 | 249 | 0 | 249 | 29 |
| `"Класс"` | `null` | 21 | 21 | 0 | 21 | 1 |
| `"Класс защиты IP"` | `null` | 22 | 22 | 0 | 22 | 4 |
| `"Класс точности"` | `null` | 24 | 24 | 0 | 24 | 2 |
| `"Кодеки"` | `null` | 68 | 23 | 0 | 23 | 9 |
| `"Кодовое обозначение ядра"` | `null` | 116 | 116 | 0 | 116 | 24 |
| `"Кол-во каналов"` | `null` | 13 | 13 | 0 | 13 | 4 |
| `"Кол-во комплектов"` | `null` | 31 | 31 | 0 | 31 | 5 |
| `"Кол-во модулей БП"` | `null` | 32 | 32 | 0 | 32 | 3 |
| `"Кол-во отсеков"` | `null` | 3 | 3 | 0 | 3 | 1 |
| `"Кол-во программ"` | `null` | 60 | 60 | 0 | 60 | 11 |
| `"Кол-во скоростей"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Кол-во уровней мощности"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Количество USB-портов"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Количество батарей"` | `null` | 389 | 389 | 0 | 389 | 11 |
| `"Количество в комплекте"` | `null` | 169 | 169 | 0 | 169 | 3 |
| `"Количество выходов"` | `null` | 478 | 478 | 0 | 478 | 13 |
| `"Количество клавиш клавиатуры"` | `null` | 130 | 130 | 0 | 130 | 22 |
| `"Количество клавиш мыши"` | `null` | 331 | 331 | 0 | 331 | 12 |
| `"Количество конфорок"` | `null` | 29 | 29 | 0 | 29 | 4 |
| `"Количество накопителей"` | `null` | 5 | 5 | 0 | 5 | 1 |
| `"Количество отсеков"` | `null` | 33 | 33 | 0 | 33 | 8 |
| `"Количество процессоров в ките"` | `null` | 116 | 116 | 0 | 116 | 1 |
| `"Количество розеток"` | `null` | 140 | 140 | 0 | 140 | 8 |
| `"Количество строчек"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Количество трубок"` | `null` | 19 | 19 | 0 | 19 | 2 |
| `"Количество цветов"` | `null` | 251 | 251 | 0 | 251 | 4 |
| `"Количество ядер"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Комплектация"` | `null` | 115 | 115 | 0 | 115 | 1 |
| `"Компоненты пакетов"` | `null` | 127828 | 127828 | 127828 | 4411 | 1 |
| `"Коннектор антенны"` | `null` | 3 | 3 | 0 | 3 | 1 |
| `"Консольный порт"` | `null` | 166 | 149 | 0 | 149 | 2 |
| `"Конструкция"` | `null` | 121 | 121 | 0 | 121 | 6 |
| `"Контрастность"` | `":1"` | 246 | 246 | 0 | 246 | 17 |
| `"Контроллер дисков"` | `null` | 52 | 52 | 0 | 52 | 4 |
| `"Контроллер сис. хранения"` | `null` | 411 | 228 | 0 | 228 | 27 |
| `"КонтроллерLAN"` | `null` | 284 | 265 | 0 | 265 | 28 |
| `"Контроль ошибок"` | `null` | 202 | 177 | 0 | 177 | 4 |
| `"Конфигурация"` | `null` | 64 | 64 | 0 | 64 | 5 |
| `"Корзина дисков"` | `null` | 149 | 145 | 0 | 145 | 3 |
| `"Коррекция трапеций"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Коррекция фактора мощности"` | `null` | 125 | 125 | 0 | 125 | 3 |
| `"Крепежные отверстия"` | `null` | 164 | 44 | 0 | 44 | 11 |
| `"Крепление"` | `null` | 195 | 121 | 0 | 121 | 7 |
| `"Крепление микрофона"` | `null` | 107 | 107 | 0 | 107 | 6 |
| `"Литография (техпроцесс)"` | `null` | 115 | 115 | 0 | 115 | 8 |
| `"Лицензионная программа"` | `null` | 127828 | 127828 | 127828 | 4411 | 7 |
| `"Макс. кол-во накопителей"` | `null` | 14 | 14 | 0 | 14 | 3 |
| `"Макс. количество оборотов"` | `"об/мин"` | 45 | 45 | 0 | 45 | 19 |
| `"Макс. количество ударов, уд/мин"` | `null` | 16 | 16 | 0 | 16 | 9 |
| `"Макс. объем памяти"` | `"ГБ"` | 256 | 256 | 0 | 256 | 15 |
| `"Макс. температура"` | `"°C"` | 33 | 33 | 0 | 33 | 4 |
| `"Макс. температура нагрева"` | `"°C"` | 11 | 11 | 0 | 11 | 1 |
| `"Макс. ёмкость накопителя"` | `"ГБ"` | 14 | 14 | 0 | 14 | 6 |
| `"Макс.вес"` | `"кг"` | 24 | 24 | 0 | 24 | 5 |
| `"Макс.длина стрижки"` | `"мм"` | 3 | 3 | 0 | 3 | 3 |
| `"Макс.частота движения пилки"` | `null` | 7 | 7 | 0 | 7 | 3 |
| `"Максимальная диагональ"` | `"дюйм"` | 69 | 69 | 0 | 69 | 18 |
| `"Максимальная частота"` | `"кГц"` | 109 | 109 | 0 | 109 | 7 |
| `"Максимальная частота памяти"` | `null` | 113 | 113 | 0 | 113 | 10 |
| `"Максимальный поддерживаемый объем ОЗУ"` | `null` | 101 | 101 | 0 | 101 | 9 |
| `"Маркетинговые теги процессора"` | `null` | 116 | 116 | 0 | 116 | 2 |
| `"Материал"` | `null` | 306 | 205 | 0 | 205 | 6 |
| `"Мин. температура нагрева"` | `"°C"` | 9 | 9 | 0 | 9 | 2 |
| `"Мин.вес"` | `"г"` | 24 | 24 | 0 | 24 | 7 |
| `"Мин.длина стрижки"` | `"мм"` | 4 | 4 | 0 | 4 | 2 |
| `"Минимальная контрастность штрих-кода"` | `"процент"` | 37 | 37 | 0 | 37 | 3 |
| `"Минимальная частота"` | `"Гц"` | 109 | 109 | 0 | 109 | 8 |
| `"Многоканальность"` | `null` | 177 | 177 | 0 | 177 | 2 |
| `"Модель"` | `null` | 4 | 4 | 0 | 4 | 4 |
| `"Модель лицензирования"` | `null` | 127828 | 127828 | 127828 | 4411 | 7 |
| `"Модель принтера"` | `null` | 320 | 320 | 0 | 320 | 176 |
| `"Модель процессора"` | `null` | 48 | 48 | 0 | 48 | 23 |
| `"Модель сервера"` | `null` | 116 | 116 | 0 | 116 | 1 |
| `"Модулятор(матрица)"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Мощность"` | `null` | 121 | 121 | 0 | 121 | 20 |
| `"Мощность"` | `"Ватт"` | 16 | 16 | 0 | 16 | 10 |
| `"Мощность"` | `"Вт"` | 118 | 118 | 0 | 118 | 42 |
| `"Мощность БП"` | `"Вт"` | 27 | 27 | 0 | 27 | 7 |
| `"Мощность СВЧ"` | `"Вт"` | 1 | 1 | 0 | 1 | 1 |
| `"Мощность блока питания"` | `"Вт"` | 41 | 41 | 0 | 41 | 19 |
| `"Нагрузка"` | `"В·А"` | 25 | 25 | 0 | 25 | 14 |
| `"Нагрузка в Ваттах"` | `"Вт"` | 128 | 128 | 0 | 128 | 17 |
| `"Назначение"` | `null` | 7573 | 6351 | 5867 | 562 | 28 |
| `"Назначение ПК"` | `null` | 33 | 16 | 0 | 16 | 7 |
| `"Назначение памяти"` | `null` | 213 | 177 | 0 | 177 | 5 |
| `"Наличие БП в комплекте"` | `null` | 9 | 9 | 0 | 9 | 2 |
| `"Наличие БП в корпусе"` | `null` | 37 | 37 | 0 | 37 | 3 |
| `"Напряжение питания"` | `"В"` | 169 | 169 | 0 | 169 | 6 |
| `"Нитевдеватель"` | `null` | 3 | 3 | 0 | 3 | 1 |
| `"Номер записи в реестре отечественного ПО"` | `null` | 127849 | 127828 | 127828 | 4411 | 18 |
| `"Номинальное выходное напряжение"` | `"В"` | 463 | 463 | 0 | 463 | 5 |
| `"ОС смартфона"` | `null` | 6 | 3 | 0 | 3 | 2 |
| `"Общая мощность"` | `null` | 52 | 52 | 0 | 52 | 20 |
| `"Объем"` | `"л"` | 47 | 47 | 0 | 47 | 11 |
| `"Объем дискретной видеопамяти"` | `"Гибибайт"` | 5 | 5 | 0 | 5 | 4 |
| `"Объем емкости"` | `"л"` | 5 | 5 | 0 | 5 | 3 |
| `"Объем емкости"` | `"мл"` | 21 | 21 | 0 | 21 | 6 |
| `"Объем памяти"` | `"ГБ"` | 51 | 51 | 0 | 51 | 10 |
| `"Объем памяти"` | `"Гибибайт"` | 21 | 21 | 0 | 21 | 5 |
| `"Объем пылесборника"` | `"л"` | 10 | 10 | 0 | 10 | 8 |
| `"Объем установленного HDD"` | `null` | 59 | 59 | 0 | 59 | 2 |
| `"Объем установленного HDD"` | `"smart"` | 5 | 5 | 0 | 5 | 2 |
| `"Объем установленного SSD"` | `null` | 59 | 59 | 0 | 59 | 6 |
| `"Объем установленного SSD"` | `"smart"` | 5 | 5 | 0 | 5 | 4 |
| `"Объем установленного eMMC"` | `null` | 49 | 49 | 0 | 49 | 1 |
| `"Объем установленногоSSD"` | `"Гигабайт"` | 8 | 8 | 0 | 8 | 3 |
| `"Объем установленной ОЗУ"` | `"ГБ"` | 59 | 59 | 0 | 59 | 9 |
| `"Ограничение по весу"` | `"кг"` | 197 | 197 | 0 | 197 | 6 |
| `"Оперативная память"` | `"ГБ"` | 19 | 19 | 0 | 19 | 5 |
| `"Операционная система"` | `null` | 101 | 101 | 0 | 101 | 16 |
| `"Оптический накопитель"` | `null` | 103 | 103 | 0 | 103 | 3 |
| `"Освещение"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Основная камера"` | `"Мпикс."` | 1 | 1 | 0 | 1 | 1 |
| `"Основной цвет"` | `null` | 14 | 14 | 0 | 14 | 2 |
| `"Особенности"` | `null` | 2814 | 1050 | 0 | 1050 | 99 |
| `"Особенности варочной панели"` | `null` | 94 | 29 | 0 | 29 | 11 |
| `"Особенности конструкции экрана"` | `null` | 5 | 1 | 0 | 1 | 5 |
| `"Особенности кофемашины"` | `null` | 10 | 3 | 0 | 3 | 7 |
| `"Особенности кресла"` | `null` | 532 | 197 | 0 | 197 | 8 |
| `"Особенности перфоратора"` | `null` | 75 | 34 | 0 | 34 | 8 |
| `"Особенности пылесоса"` | `null` | 25 | 13 | 0 | 13 | 8 |
| `"Особенности смартфона"` | `null` | 4 | 1 | 0 | 1 | 4 |
| `"Особенности чайника"` | `null` | 26 | 13 | 0 | 13 | 5 |
| `"Особенности шлиф.машинки"` | `null` | 20 | 14 | 0 | 14 | 6 |
| `"Особенности шуруповерта"` | `null` | 28 | 11 | 0 | 11 | 4 |
| `"Особенности электролобзика"` | `null` | 12 | 7 | 0 | 7 | 7 |
| `"Особенности электропилы"` | `null` | 26 | 16 | 0 | 16 | 13 |
| `"Отсеки2.5\""` | `null` | 6 | 6 | 0 | 6 | 3 |
| `"Отсеки3.5\""` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Отсеки5.25\""` | `null` | 2 | 2 | 0 | 2 | 1 |
| `"Печать"` | `null` | 303 | 303 | 0 | 303 | 3 |
| `"Подача бумаги"` | `null` | 19 | 10 | 0 | 10 | 2 |
| `"Поддерживаемая буферизация памяти"` | `null` | 116 | 116 | 0 | 116 | 1 |
| `"Поддерживаемые платежные системы"` | `null` | 5 | 5 | 0 | 5 | 1 |
| `"Поддерживаемые штрих-коды"` | `null` | 444 | 66 | 0 | 66 | 18 |
| `"Поддерживаемый метод контроля ошибок"` | `null` | 116 | 116 | 0 | 116 | 3 |
| `"Поддерживается CPU"` | `null` | 12 | 12 | 0 | 12 | 1 |
| `"ПоддерживаетсяCPU"` | `null` | 24 | 24 | 0 | 24 | 2 |
| `"Поддержка RAID"` | `null` | 172 | 35 | 0 | 35 | 8 |
| `"Поддержка карт памяти"` | `null` | 77 | 72 | 0 | 72 | 5 |
| `"ПоддержкаWi-Fi"` | `null` | 29 | 29 | 0 | 29 | 1 |
| `"Подключение"` | `null` | 121 | 121 | 0 | 121 | 3 |
| `"Подсветка"` | `null` | 145 | 145 | 0 | 145 | 2 |
| `"Пользователь"` | `null` | 131314 | 127828 | 127828 | 4411 | 4 |
| `"Потребляемая мощность"` | `"Вт"` | 22 | 22 | 0 | 22 | 17 |
| `"Предоставление PoE"` | `null` | 17 | 14 | 0 | 14 | 3 |
| `"ПредоставлениеPoE"` | `null` | 608 | 415 | 0 | 415 | 5 |
| `"Программируемые клавиши"` | `null` | 17 | 17 | 0 | 17 | 7 |
| `"Программы"` | `null` | 172 | 31 | 0 | 31 | 16 |
| `"Программы блюд"` | `null` | 2 | 2 | 0 | 2 | 1 |
| `"Производитель CPU"` | `null` | 228 | 228 | 0 | 228 | 2 |
| `"Производитель видео"` | `null` | 49 | 49 | 0 | 49 | 3 |
| `"Производитель принтера"` | `null` | 523 | 522 | 0 | 522 | 18 |
| `"Производитель процессора"` | `null` | 228 | 228 | 0 | 228 | 3 |
| `"Протоколы Wi-Fi"` | `null` | 537 | 537 | 0 | 537 | 4 |
| `"Процессор"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Пылесборник"` | `null` | 13 | 13 | 0 | 13 | 3 |
| `"Рабочее разрешение"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Размер ФС, до"` | `"ТБ"` | 22 | 22 | 0 | 22 | 17 |
| `"Размер видеокарты"` | `null` | 145 | 145 | 0 | 145 | 2 |
| `"Размер организации"` | `null` | 1176 | 608 | 608 | 1 | 2 |
| `"Размещение"` | `null` | 478 | 478 | 0 | 478 | 3 |
| `"Разрешение"` | `null` | 2 | 1 | 0 | 1 | 2 |
| `"Разрешение экрана"` | `null` | 310 | 310 | 0 | 310 | 6 |
| `"Разрядность"` | `"bit"` | 289 | 229 | 229 | 51 | 3 |
| `"Разъемы"` | `null` | 9 | 9 | 0 | 9 | 2 |
| `"Разъемы DVI"` | `null` | 3 | 3 | 0 | 3 | 1 |
| `"Разъемы DisplayPort"` | `null` | 41 | 41 | 0 | 41 | 3 |
| `"Разъемы HDMI"` | `null` | 60 | 60 | 0 | 60 | 2 |
| `"Разъемы PS/2"` | `null` | 4 | 4 | 0 | 4 | 2 |
| `"Разъемы RJ45"` | `null` | 51 | 51 | 0 | 51 | 2 |
| `"Разъемы Type-C"` | `null` | 45 | 45 | 0 | 45 | 2 |
| `"Разъемы USB 2.0"` | `null` | 28 | 28 | 0 | 28 | 5 |
| `"Разъемы USB 3.0"` | `null` | 7 | 7 | 0 | 7 | 2 |
| `"Разъемы VGA"` | `null` | 7 | 7 | 0 | 7 | 1 |
| `"РазъемыDisplayPort"` | `null` | 7 | 7 | 0 | 7 | 3 |
| `"РазъемыHDMI"` | `null` | 8 | 8 | 0 | 8 | 2 |
| `"РазъемыRJ45"` | `null` | 8 | 8 | 0 | 8 | 1 |
| `"РазъемыRS-232"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"РазъемыUSB 2.0"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"РазъемыUSB 3.0"` | `null` | 5 | 5 | 0 | 5 | 4 |
| `"Рассеиваемая мощность (TDP)"` | `null` | 115 | 115 | 0 | 115 | 29 |
| `"Расход воды"` | `"л"` | 28 | 28 | 0 | 28 | 5 |
| `"Регулировки"` | `null` | 84 | 64 | 0 | 64 | 7 |
| `"Редакция"` | `null` | 150 | 150 | 150 | 1 | 3 |
| `"Режим"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Режимы работы"` | `null` | 461 | 107 | 0 | 107 | 34 |
| `"Резервирование"` | `null` | 94 | 35 | 0 | 35 | 9 |
| `"Световой поток"` | `"лм"` | 1 | 1 | 0 | 1 | 1 |
| `"Семейство"` | `null` | 474 | 474 | 0 | 474 | 68 |
| `"Семейство процессоров"` | `null` | 833 | 228 | 0 | 228 | 26 |
| `"Серия"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Серия ноутбука"` | `null` | 44 | 44 | 0 | 44 | 24 |
| `"Серия процессора"` | `null` | 240 | 240 | 0 | 240 | 37 |
| `"Серия сервера"` | `null` | 15 | 15 | 0 | 15 | 4 |
| `"Сертификаты"` | `null` | 250 | 125 | 0 | 125 | 23 |
| `"Сертификаты и стандарты"` | `null` | 127829 | 127828 | 127828 | 4411 | 5 |
| `"Сетевые сервирсы"` | `null` | 424 | 34 | 0 | 34 | 24 |
| `"Сетевые стандарты связи"` | `null` | 506 | 381 | 0 | 381 | 35 |
| `"Системная шина"` | `null` | 116 | 116 | 0 | 116 | 4 |
| `"Сканирование цв."` | `null` | 2 | 2 | 0 | 2 | 2 |
| `"Сканирование ч/б"` | `null` | 2 | 2 | 0 | 2 | 2 |
| `"Скорость"` | `"МБ/с"` | 247 | 247 | 0 | 247 | 44 |
| `"Скорость вращения"` | `"об/мин"` | 255 | 255 | 0 | 255 | 37 |
| `"Скорость записи"` | `"МБ/с"` | 3 | 3 | 0 | 3 | 1 |
| `"Скорость пересчета"` | `null` | 15 | 15 | 0 | 15 | 6 |
| `"Скорость чтения"` | `"МБ/с"` | 19 | 19 | 0 | 19 | 3 |
| `"СкоростьPL"` | `"Мбит/с"` | 1 | 1 | 0 | 1 | 1 |
| `"Совместимая архитектура/платформа"` | `null` | 127850 | 127828 | 127828 | 4411 | 4 |
| `"Совместимая батарея"` | `null` | 478 | 478 | 0 | 478 | 10 |
| `"Совместимость"` | `null` | 16 | 16 | 0 | 16 | 1 |
| `"Совместимые платформы"` | `null` | 18 | 9 | 0 | 9 | 6 |
| `"Совместимый сокет"` | `null` | 1224 | 196 | 0 | 196 | 27 |
| `"Соединение WAN"` | `null` | 841 | 379 | 0 | 379 | 13 |
| `"Сокет"` | `null` | 396 | 396 | 0 | 396 | 17 |
| `"Соотношение сторон"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Сопротивление"` | `"Ом"` | 89 | 89 | 0 | 89 | 9 |
| `"Состав МФУ"` | `null` | 648 | 293 | 0 | 293 | 5 |
| `"Состав комбайна"` | `null` | 8 | 5 | 0 | 5 | 2 |
| `"Способ доставки"` | `null` | 127829 | 127828 | 127828 | 4411 | 2 |
| `"Способы оплаты"` | `null` | 8 | 5 | 0 | 5 | 5 |
| `"Срок действия"` | `null` | 126968 | 126968 | 126968 | 4398 | 60 |
| `"Срок техподдержки"` | `null` | 1444 | 1444 | 1444 | 15 | 14 |
| `"Стандарт"` | `null` | 77 | 77 | 0 | 77 | 7 |
| `"Стандарт мобильной связи"` | `null` | 3 | 1 | 0 | 1 | 3 |
| `"СтандартWi-Fi"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Стандарты связи"` | `null` | 1597 | 415 | 0 | 415 | 18 |
| `"Станина"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Степени обжарки"` | `null` | 3 | 3 | 0 | 3 | 1 |
| `"Тип"` | `null` | 432 | 432 | 0 | 432 | 15 |
| `"Тип АОН"` | `null` | 77 | 56 | 0 | 56 | 3 |
| `"Тип ИБП"` | `null` | 478 | 478 | 0 | 478 | 4 |
| `"Тип батареи"` | `null` | 477 | 477 | 0 | 477 | 2 |
| `"Тип блендера"` | `null` | 23 | 23 | 0 | 23 | 3 |
| `"Тип варочной панели"` | `null` | 29 | 29 | 0 | 29 | 3 |
| `"Тип входного разъема"` | `null` | 40 | 39 | 0 | 39 | 2 |
| `"Тип выходного разъема"` | `null` | 41 | 41 | 0 | 41 | 2 |
| `"Тип датчика"` | `null` | 453 | 453 | 0 | 453 | 5 |
| `"Тип духового шкафа"` | `null` | 34 | 34 | 0 | 34 | 1 |
| `"Тип кабеля"` | `null` | 52 | 52 | 0 | 52 | 8 |
| `"Тип клавиш клавиатуры"` | `null` | 453 | 453 | 0 | 453 | 5 |
| `"Тип колонок"` | `null` | 78 | 64 | 0 | 64 | 9 |
| `"Тип колонок в комплекте"` | `null` | 56 | 53 | 0 | 53 | 3 |
| `"Тип комплектации"` | `null` | 144 | 144 | 0 | 144 | 3 |
| `"Тип конструкции"` | `null` | 11 | 11 | 0 | 11 | 2 |
| `"Тип кофемашины"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Тип кресла"` | `null` | 197 | 197 | 0 | 197 | 5 |
| `"Тип лицензии"` | `null` | 119003 | 111470 | 111470 | 3513 | 33 |
| `"Тип матрицы"` | `null` | 252 | 252 | 0 | 252 | 4 |
| `"Тип механизма качания"` | `null` | 197 | 197 | 0 | 197 | 5 |
| `"Тип микроволновой печи"` | `null` | 8 | 8 | 0 | 8 | 2 |
| `"Тип носителя"` | `null` | 49 | 49 | 0 | 49 | 2 |
| `"Тип опотволокна"` | `null` | 186 | 179 | 0 | 179 | 4 |
| `"Тип организации"` | `null` | 89908 | 87549 | 87549 | 2689 | 5 |
| `"Тип памяти"` | `null` | 638 | 624 | 0 | 624 | 11 |
| `"Тип покрытия экрана"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Тип поляризации волны"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Тип поставки"` | `null` | 136040 | 136040 | 127915 | 12538 | 2 |
| `"Тип посудомоечной машины"` | `null` | 31 | 31 | 0 | 31 | 2 |
| `"Тип принтера"` | `null` | 303 | 303 | 0 | 303 | 4 |
| `"Тип продукта"` | `null` | 136040 | 136040 | 127915 | 12538 | 2 |
| `"Тип проектора"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Тип пылесоса"` | `null` | 13 | 13 | 0 | 13 | 4 |
| `"Тип стабилизатора"` | `null` | 147 | 147 | 0 | 147 | 4 |
| `"Тип сумки"` | `null` | 14 | 14 | 0 | 14 | 4 |
| `"Тип сушки"` | `null` | 31 | 31 | 0 | 31 | 4 |
| `"Тип техподдержки"` | `null` | 1429 | 1429 | 1429 | 14 | 4 |
| `"Тип товара"` | `null` | 522 | 522 | 0 | 522 | 19 |
| `"Тип уборки"` | `null` | 15 | 13 | 0 | 13 | 3 |
| `"Тип установленной ОЗУ"` | `null` | 14 | 14 | 0 | 14 | 2 |
| `"Тип устройства"` | `null` | 951 | 951 | 0 | 951 | 28 |
| `"Тип холодильника"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Тип челнока"` | `null` | 3 | 3 | 0 | 3 | 2 |
| `"Тип шины"` | `null` | 51 | 51 | 0 | 51 | 4 |
| `"Тип экрана"` | `null` | 252 | 252 | 0 | 252 | 10 |
| `"Тип экрана для проектора"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"ТипBIOS"` | `null` | 228 | 228 | 0 | 228 | 2 |
| `"ТипSIM-карты"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Товар для геймеров"` | `null` | 3216 | 3216 | 0 | 3216 | 2 |
| `"Товары для геймзоны"` | `null` | 14 | 14 | 0 | 14 | 2 |
| `"Ток на выходе"` | `"А"` | 3 | 3 | 0 | 3 | 1 |
| `"Толщина металла"` | `"мм"` | 42 | 42 | 0 | 42 | 11 |
| `"Турбочастота"` | `null` | 115 | 115 | 0 | 115 | 27 |
| `"Угол обзора"` | `"°"` | 1 | 1 | 0 | 1 | 1 |
| `"УправлениеVLAN"` | `null` | 1449 | 415 | 0 | 415 | 13 |
| `"Уровень коммутатора"` | `null` | 415 | 415 | 0 | 415 | 4 |
| `"Уровень шума"` | `"дБА"` | 35 | 35 | 0 | 35 | 14 |
| `"Установлено CPU"` | `null` | 15 | 15 | 0 | 15 | 2 |
| `"ФФ мат.платы"` | `null` | 417 | 145 | 0 | 145 | 9 |
| `"Форм-фактор"` | `null` | 895 | 895 | 0 | 895 | 34 |
| `"Форм-фактор БП"` | `null` | 145 | 145 | 0 | 145 | 5 |
| `"Форм-фактор корпуса"` | `null` | 37 | 37 | 0 | 37 | 2 |
| `"Форм-фактор накопителей"` | `null` | 35 | 35 | 0 | 35 | 5 |
| `"Форма сигнала"` | `null` | 625 | 625 | 0 | 625 | 4 |
| `"Формат сжатия"` | `null` | 48 | 14 | 0 | 14 | 6 |
| `"Форматы настроек"` | `null` | 129 | 101 | 0 | 101 | 3 |
| `"Функции"` | `null` | 9 | 5 | 0 | 5 | 3 |
| `"Ход пилки"` | `"мм"` | 7 | 7 | 0 | 7 | 3 |
| `"Цвет"` | `null` | 723 | 684 | 0 | 684 | 18 |
| `"Цвет корпуса"` | `null` | 947 | 947 | 0 | 947 | 13 |
| `"Центр управления"` | `null` | 3035 | 3035 | 3035 | 2 | 2 |
| `"Частота"` | `null` | 116 | 116 | 0 | 116 | 31 |
| `"Частота памяти"` | `"МГц"` | 221 | 221 | 0 | 221 | 25 |
| `"Частота процессора"` | `"ГГц"` | 34 | 34 | 0 | 34 | 17 |
| `"Частота процессора"` | `"МГц"` | 1 | 1 | 0 | 1 | 1 |
| `"Частоты"` | `null` | 56 | 56 | 0 | 56 | 2 |
| `"Чипсет"` | `null` | 222 | 222 | 0 | 222 | 25 |
| `"Число каналов памяти"` | `null` | 109 | 109 | 0 | 109 | 6 |
| `"Число ядер процессора"` | `null` | 116 | 116 | 0 | 116 | 20 |
| `"Шина подключения"` | `null` | 49 | 49 | 0 | 49 | 4 |
| `"Шина расширения"` | `null` | 1 | 1 | 0 | 1 | 1 |
| `"Ширина ножа"` | `"мм"` | 2 | 2 | 0 | 2 | 2 |
| `"Ширина шины памяти"` | `"бит"` | 51 | 51 | 0 | 51 | 9 |
| `"Экспл. свойства"` | `null` | 3 | 3 | 0 | 3 | 1 |
| `"Эффективная мощность"` | `"Вт"` | 471 | 471 | 0 | 471 | 68 |
| `"Язык интерфейса"` | `null` | 17983 | 15094 | 15094 | 431 | 14 |
| `"Яркость"` | `"кд/м²"` | 247 | 247 | 0 | 247 | 15 |

## Review scope: version

Scope includes contextual/ambiguous fields; membership does not certify a constraint.

`"Версия"`, unit `null`: {"edition-or-other-label": 2093, "empty-or-placeholder": 125735}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"другое или отсутствует"` | 125699 | 504 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."` |
| `"Standard"` | 485 | 140688 | 28532 | `"Softinventive Lab Inc. Total Network Inventory 3.5.0 (лицензия Стандартной версии), 25 устройств"` |
| `"Enterprise"` | 439 | 104976 | 507 | `"Adobe Systems Adobe Creative Cloud – All Apps (лицензии Government Enterprise), годовая подписка Enterprise"` |
| `"Смоленск"` | 318 | 482133 | 121231 | `"Сертификат техподдержки на ОС Astra Linux Special Edition для 64-х разрядной платформы на базе п/а x86-64, уровень"` |
| `"Воронеж"` | 287 | 482109 | 121231 | `"Сертификат техподдержки на ОС Astra Linux Special Edition для 64-х разрядной платформы на базе п/а x86-64, уровень"` |
| `"Орел"` | 168 | 491290 | 406074 | `"Группа Астра Программный комплекс RuBackup OneClick, бессрочные лицензии, Лицензия на ПК RuBackup OneClick, в составе:"` |
| `"Full"` | 134 | 484 | 507 | `"Adobe Systems Adobe Creative Cloud – All Apps (лицензии для организаций и частных пользователей), лицензия, 12 мес."` |
| `"Максимальная"` | 66 | 405054 | 319139 | `"ООО «ЭсМат» Для государственных учреждений, Максимальная версия. Плавающая лицензия, бессрочная"` |
| `"Professional"` | 65 | 140700 | 28532 | `"Softinventive Lab Inc. Total Network Inventory 3.5.0 (лицензия Профессиональной версии), 25 устройств"` |
| `"Plus"` | 61 | 3180 | 168655 | `"Microsoft Skype for Business Server Plus CAL 2019 (для академических организаций: Продление Software Assurance), Single"` |
| `"Другое"` | 36 | 482151 | 121231 | `"Сертификат техподдержки на ОС Astra Linux Special Edition для ЭВМ на базе п/а Эльбрус, для аппаратных платформ"` |
| `"Advanced"` | 33 | 348510 | 284190 | `"F-Secure Business Support Service (лицензия Advanced License, International + перекрестное обновление), на 1 год."` |
| `"Premium"` | 22 | 348529 | 284190 | `"F-Secure Business Support Service (лицензия Premium License, International + перекрестное обновление), на 1 год."` |
| `"Расширенная"` | 6 | 392172 | 319139 | `"ООО «ЭсМат» Для физических лиц, Расширенная версия, 1 мес."` |
| `"без ограничения рабочих мест"` | 4 | 117497 | 114850 | `"Сетевая лицензия без ограничения рабочих мест (включает 1 год обновлений)"` |
| `"на 1 рабочее место"` | 4 | 270480 | 114850 | `"Сетевая лицензия на 1 рабочее место (включает 1 год обновлений)"` |
| `"Lite"` | 1 | 333093 | 225470 | `"TeamViewer GmbH TeamViewer Assist AR (лицензия), Lite"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

Title lexical hints: 5942 offers (not certified identities).
- SKU 125279, group 120677: `"Elecgeste Braille Reader Lite 3.20 (лицензия),"`
- SKU 446519, group 236064: `"Icecream Apps Icecream PDF Editor PRO (лицензия на 1 ПК), версия  3.14"`
- SKU 446521, group 69805: `"Icecream Apps Icecream Ebook Reader PRO (лицензия на 1 пользователя, 1 ПК), версия 6.40"`

## Review scope: year

Scope includes contextual/ambiguous fields; membership does not certify a constraint.

`"Версия"`, unit `null`: {"edition-or-other-label": 2093, "empty-or-placeholder": 125735}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"другое или отсутствует"` | 125699 | 504 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."` |
| `"Standard"` | 485 | 140688 | 28532 | `"Softinventive Lab Inc. Total Network Inventory 3.5.0 (лицензия Стандартной версии), 25 устройств"` |
| `"Enterprise"` | 439 | 104976 | 507 | `"Adobe Systems Adobe Creative Cloud – All Apps (лицензии Government Enterprise), годовая подписка Enterprise"` |
| `"Смоленск"` | 318 | 482133 | 121231 | `"Сертификат техподдержки на ОС Astra Linux Special Edition для 64-х разрядной платформы на базе п/а x86-64, уровень"` |
| `"Воронеж"` | 287 | 482109 | 121231 | `"Сертификат техподдержки на ОС Astra Linux Special Edition для 64-х разрядной платформы на базе п/а x86-64, уровень"` |
| `"Орел"` | 168 | 491290 | 406074 | `"Группа Астра Программный комплекс RuBackup OneClick, бессрочные лицензии, Лицензия на ПК RuBackup OneClick, в составе:"` |
| `"Full"` | 134 | 484 | 507 | `"Adobe Systems Adobe Creative Cloud – All Apps (лицензии для организаций и частных пользователей), лицензия, 12 мес."` |
| `"Максимальная"` | 66 | 405054 | 319139 | `"ООО «ЭсМат» Для государственных учреждений, Максимальная версия. Плавающая лицензия, бессрочная"` |
| `"Professional"` | 65 | 140700 | 28532 | `"Softinventive Lab Inc. Total Network Inventory 3.5.0 (лицензия Профессиональной версии), 25 устройств"` |
| `"Plus"` | 61 | 3180 | 168655 | `"Microsoft Skype for Business Server Plus CAL 2019 (для академических организаций: Продление Software Assurance), Single"` |
| `"Другое"` | 36 | 482151 | 121231 | `"Сертификат техподдержки на ОС Astra Linux Special Edition для ЭВМ на базе п/а Эльбрус, для аппаратных платформ"` |
| `"Advanced"` | 33 | 348510 | 284190 | `"F-Secure Business Support Service (лицензия Advanced License, International + перекрестное обновление), на 1 год."` |
| `"Premium"` | 22 | 348529 | 284190 | `"F-Secure Business Support Service (лицензия Premium License, International + перекрестное обновление), на 1 год."` |
| `"Расширенная"` | 6 | 392172 | 319139 | `"ООО «ЭсМат» Для физических лиц, Расширенная версия, 1 мес."` |
| `"без ограничения рабочих мест"` | 4 | 117497 | 114850 | `"Сетевая лицензия без ограничения рабочих мест (включает 1 год обновлений)"` |
| `"на 1 рабочее место"` | 4 | 270480 | 114850 | `"Сетевая лицензия на 1 рабочее место (включает 1 год обновлений)"` |
| `"Lite"` | 1 | 333093 | 225470 | `"TeamViewer GmbH TeamViewer Assist AR (лицензия), Lite"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

`"Год выпуска модели"`, unit `null`: {"context-only": 1}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"2020"` | 1 | 356199 | None | `"Смартфон Samsung Galaxy S20 FE SM-G780G 128 ΓБ светло-зеленый"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

Title lexical hints: 9823 offers (not certified identities).
- SKU 448, group 437: `"Adobe Systems Acrobat Standard 2017 Commercial Upgrade, Acrobat Standard 2017 Windows Russian Upgrade License TLP (1 -"`
- SKU 1917, group 168757: `"Microsoft Project Server 2019 (лицензия Open License + Software Assurance, LicSAPk), Single Level C"`
- SKU 1947, group 168771: `"Microsoft Project Server CAL 2019 (лицензия Open License + Software Assurance, LicSAPk), Single level C Device"`

## Review scope: duration

Scope includes contextual/ambiguous fields; membership does not certify a constraint.

`"Срок действия"`, unit `null`: {"empty-or-placeholder": 42160, "explicit-month-count": 69689, "other-or-ambiguous-term": 391, "perpetual": 14728}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"Не определено"` | 42160 | 19161 | 16500 | `"Irislink IRISReadiris (пакет лицензий Pro 14 для Windows), 25 лицензий"` |
| `"12 мес."` | 37949 | 504 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."` |
| `"бессрочная"` | 14726 | 64217 | 66081 | `"Орфограмматика Litera5 (лицензия), 3000 Страниц"` |
| `"36 мес."` | 12432 | 324032 | 205517 | `"ContentReader PDF 15 Standard 1 Standalone 3 года"` |
| `"24 мес."` | 11179 | 441222 | 299526 | `"Wondershare PDFelement (коммерческие лицензии), Professional for Windows Individual 2-Year Plan"` |
| `"1 мес."` | 3189 | 64208 | 66081 | `"Орфограмматика Litera5 (лицензия на 1 месяц), 10 человек"` |
| `"60 мес."` | 1297 | 483117 | 68160 | `"Palex Verifika (командная, неисключительная лицензия, подписка на 1 пользователя), на 5 лет"` |
| `"3 мес."` | 799 | 64210 | 66081 | `"Орфограмматика Litera5 (лицензия на 3 месяца), 10 человек"` |
| `"48 мес."` | 608 | 38349 | 34715 | `"Faronics Corporation Faronics Insight (техподдержка), на 4 года"` |
| `"6 мес."` | 510 | 64212 | 66081 | `"Орфограмматика Litera5 (лицензия на 6 месяцев), 10 человек"` |
| `"мес."` | 335 | 10312 | 8224 | `"Alloy Software Alloy Navigator (лицензия Named Technician),"` |
| `"4 мес."` | 132 | 261724 | 309803 | `"Dropbox Inc. Dropbox Bus Advanced (подписка upsell co-term), на 4 месяца"` |
| `"2 мес."` | 129 | 64638 | 66543 | `"Cybertronix КиберДИПЛОМ (лицензия на 2 месяца), ВПО"` |
| `"9 мес."` | 128 | 261719 | 309803 | `"Dropbox Inc. Dropbox Bus Advanced (подписка upsell co-term), на 9 месяцев"` |
| `"11 мес."` | 125 | 261717 | 309803 | `"Dropbox Inc. Dropbox Bus Advanced (подписка upsell co-term), на 11 месяцев"` |
| `"5 мес."` | 125 | 261723 | 309803 | `"Dropbox Inc. Dropbox Bus Advanced (подписка upsell co-term), на 5 месяцев"` |
| `"7 мес."` | 124 | 261721 | 309803 | `"Dropbox Inc. Dropbox Bus Advanced (подписка upsell co-term), на 7 месяцев"` |
| `"10 мес."` | 123 | 261718 | 309803 | `"Dropbox Inc. Dropbox Bus Advanced (подписка upsell co-term), на 10 месяцев"` |
| `"8 мес."` | 122 | 261720 | 309803 | `"Dropbox Inc. Dropbox Bus Advanced (подписка upsell co-term), на 8 месяцев"` |
| `"15 мес."` | 65 | 186973 | 156727 | `"«ОФД.ру» Код активации услуги ОФД (лицензия), на 15 месяцев"` |
| `"13 мес."` | 64 | 186972 | 156727 | `"«ОФД.ру» Код активации услуги ОФД (лицензия), на 13 месяцев"` |
| `"14 мес."` | 63 | 21232 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 14 Month, Количество"` |
| `"16 мес."` | 63 | 21258 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 16 Month, Количество"` |
| `"17 мес."` | 63 | 21271 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 17 Month, Количество"` |
| `"18 мес."` | 63 | 21284 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 18 Month, Количество"` |
| `"19 мес."` | 63 | 21297 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 19 Month, Количество"` |
| `"20 мес."` | 63 | 21310 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 20 Month, Количество"` |
| `"21 мес."` | 63 | 21323 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 21 Month, Количество"` |
| `"22 мес."` | 63 | 21336 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 22 Month, Количество"` |
| `"23 мес."` | 63 | 21349 | 18592 | `"RSA The Security Division of EMC Enterprise Edition SecurCare Extended Maintenance for 23 Month, Количество"` |
| `"372 мес."` | 13 | 476822 | 28862 | `"Pointdev Ideal Migration (продление техподдержки Over на 3 года), до 50 пользователей"` |
| `"0.0329 мес."` | 7 | 159142 | 110618 | `"Targetprocess (лицензия), On-Site workshop на 1 день"` |
| `"0.0055 мес."` | 6 | 175724 | 62820 | `"Smartsheet Connector Quick Start Package (лицензия, 4 часа),"` |
| `"0.4600 мес."` | 6 | 31545 | 27433 | `"StorageCraft Technology Corporation ShadowProtect IT Edition (лицензия), Лицензия на 14 дней"` |
| `"120 мес."` | 6 | 8769 | 6338 | `"Аладдин Р.Д. Secret Disk 5 (обновление с предыдущей версии 4), Лицензия на право использования  5 на 10 лет при"` |
| `"0.0219 мес."` | 5 | 499937 | 364090 | `"APPIUS BIM &amp; PLM (дистанционные курсы), Специализированный курс для конструктора по работе с системой управления"` |
| `"0.0014 мес."` | 3 | 159143 | 110618 | `"Targetprocess (лицензия), Online workshop на 1 час"` |
| `"0.0110 мес."` | 3 | 499946 | 364090 | `"APPIUS BIM &amp; PLM (дистанционные курсы), Курс по работе с системой. Ведение электронного архива. 8 ак. часов, до 5"` |
| `"4106.7762 мес."` | 3 | 335908 | 274033 | `"Adobe Systems Adobe Dreamweaver Pro (подписка for enterprise Multiple Platforms Multi European Languages Enterprise VIP"` |
| `"0.0082 мес."` | 2 | 499757 | 412457 | `"Ознакомительный курс по настройкам и работе с системой Appius-Конфигуратор (курс администратора, 6 академических"` |
| `"0.0287 мес."` | 2 | 175722 | 62820 | `"Smartsheet Connector Implementation (лицензия, до 21 часа),"` |
| `"0.2300 мес."` | 2 | 197090 | 165746 | `"TargetInvention Solving Mill (лицензия), на 1 неделю"` |
| `"0.9856 мес."` | 2 | 369662 | 302483 | `"ИП Зеркалий BotMek (лицензионный ключ), на 30 дней"` |
| `"11.8275 мес."` | 2 | 369664 | 302483 | `"ИП Зеркалий BotMek (лицензионный ключ), на 360 дней"` |
| `"5.9138 мес."` | 2 | 369663 | 302483 | `"ИП Зеркалий BotMek (лицензионный ключ), на 180 дней"` |
| `"бессрочная (ФСБ/ФСТЭК)"` | 2 | 4844 | 3935 | `"Kaspersky Certified media Pack Customized Russian Edition Media Pack - Установочный комплект Дистрибутив. Русская"` |
| `"0.0007 мес."` | 1 | 521732 | 272371 | `"Parental Control Kroha Sp. z o. o Parental Control Kroha (дополнительный пакет), 30 минут"` |
| `"0.0041 мес."` | 1 | 521733 | 272371 | `"Parental Control Kroha Sp. z o. o Parental Control Kroha (дополнительный пакет), 3 часа"` |
| `"0.0342 мес."` | 1 | 329000 | 268642 | `"Фабрика Цифровых Моделей almaGRID (сертификат на техническую поддержку, настройка баз данных и моделей), 25 часов"` |
| `"0.0657 мес."` | 1 | 287346 | 62820 | `"Smartsheet (лицензия Smartsheet Academy, 2 days live),"` |
| `"0.0684 мес."` | 1 | 329001 | 268642 | `"Фабрика Цифровых Моделей almaGRID (сертификат на техническую поддержку, настройка баз данных и моделей), 50 часов"` |
| `"0.0986 мес."` | 1 | 314061 | 244223 | `"Zoho Corporation Pvt. Ltd. Zoho ManageEngine Network Configuration Manager (сертификат), Standard Onboarding assistance"` |
| `"0.1971 мес."` | 1 | 314062 | 244223 | `"Zoho Corporation Pvt. Ltd. Zoho ManageEngine Network Configuration Manager (сертификат), Premium Onboarding assistance"` |
| `"10 дн."` | 1 | 539471 | 444835 | `"«Софтлайн Сервисные Решения» Ваучер ЦК Базовая Инфраструктура, 10 дней"` |
| `"11.9918 мес."` | 1 | 485620 | 50800 | `"Sitni Sati FumeFX (лицензия  6 [C4D] Rental), 365 days"` |
| `"15 дн."` | 1 | 539472 | 444835 | `"«Софтлайн Сервисные Решения» Ваучер ЦК Базовая Инфраструктура, 15 дней"` |
| `"26 мес."` | 1 | 40603 | 38220 | `"EMS SQL Query for IB/FB (техподдержка для коммерческой лицензии Business), 2 года"` |
| `"5 дн."` | 1 | 539470 | 444835 | `"«Софтлайн Сервисные Решения» Ваучер ЦК Базовая Инфраструктура, 5 дней"` |
| `"84 мес."` | 1 | 517132 | 395050 | `"АСКОН Pilot-ICE Enterprise (лицензионный платеж), Pilot-ICE Enterprise (на 7 месяцев для 1 подключения)"` |
| `"96 мес."` | 1 | 517133 | 395050 | `"АСКОН Pilot-ICE Enterprise (лицензионный платеж), Pilot-ICE Enterprise (на 8 месяцев для 1 подключения)"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

`"Срок техподдержки"`, unit `null`: {"explicit-month-count": 1444}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"12 мес."` | 478 | 463224 | 377090 | `"Группа Астра ПК ACM (сертификаты на техподдержку), Сертификат техподдержки на ПК ACM РДЦП.10301-01 редакция Standard,"` |
| `"36 мес."` | 448 | 463226 | 377090 | `"Группа Астра ПК ACM (сертификаты на техподдержку), Сертификат техподдержки на ПК ACM РДЦП.10301-01 редакция Standard,"` |
| `"24 мес."` | 430 | 463225 | 377090 | `"Группа Астра ПК ACM (сертификаты на техподдержку), Сертификат техподдержки на ПК ACM РДЦП.10301-01 редакция Standard,"` |
| `"1 мес."` | 8 | 541133 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"10 мес."` | 8 | 541144 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"11 мес."` | 8 | 541145 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"2 мес."` | 8 | 541134 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"3 мес."` | 8 | 541136 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"4 мес."` | 8 | 541137 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"5 мес."` | 8 | 541138 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"6 мес."` | 8 | 541139 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"7 мес."` | 8 | 541140 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"8 мес."` | 8 | 541141 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |
| `"9 мес."` | 8 | 541142 | 446661 | `"Группа Астра Программные продукты Clouden, срочные лицензии (расширение лицензии), Расширение лицензии Clouden на 1"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

Title lexical hints: 52706 offers (not certified identities).
- SKU 504, group 556: `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."`
- SKU 48037, group 46899: `"Лицензия TranslateIt! для Mac сроком использования 1 год,"`
- SKU 48095, group 46956: `"Iceni Technology Iceni Infix (обновление на 1 год),"`

## Review scope: users

Scope includes contextual/ambiguous fields; membership does not certify a constraint.

`"К-во пользователей до"`, unit `null`: {"other-or-ambiguous-count": 368, "positive-integer": 21628}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"1"` | 2859 | 282302 | 69794 | `"Icecream Apps Icecream PDF Split &amp; Merge PRO (лицензия на 1 пользователя, 1 ПК),"` |
| `"5"` | 1104 | 10144 | 8046 | `"4D View Expansion 15 (лицензия), 5 пользователей"` |
| `"10"` | 920 | 10145 | 8046 | `"4D View Expansion 15 (лицензия), 10 пользователей"` |
| `"100"` | 680 | 60317 | 61194 | `"SOA Software, Inc SOA Community Manager (лицензия), 100 пользователей"` |
| `"50"` | 665 | 59893 | 60554 | `"Donaubauer AG Donaubauer AD-Synchronization for Microsoft Dynamics (лицензия Enterprise с техподдержкой на 2 года), 50"` |
| `"2"` | 648 | 59910 | 60581 | `"ABS Consulting THESIS 6.2 (лицензия Standalone), 2 пользователя"` |
| `"9"` | 645 | 10273 | 8224 | `"Alloy Software Alloy Navigator (лицензия, Service &amp; Asset Management), количество лицензий Named User"` |
| `"500"` | 532 | 59891 | 60554 | `"Donaubauer AG Donaubauer AD-Synchronization for Microsoft Dynamics (лицензия Standard с техподдержкой на 2 года), 500"` |
| `"1000"` | 447 | 60315 | 61194 | `"SOA Software, Inc SOA Community Manager (лицензия), 1000 пользователей"` |
| `"4"` | 446 | 10272 | 8224 | `"Alloy Software Alloy Navigator (лицензия, Service &amp; Asset Management), количество лицензий Named User"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

`"Пользователь"`, unit `null`: {"context-only": 24899, "empty-or-placeholder": 106415}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"не определено"` | 106415 | 505 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии Named license для образовательных организаций),"` |
| `"Юрлицо"` | 18926 | 483094 | 65667 | `"RosreestrXML RosreestrPDF, Конвертер XML-файлов, предоставляемых Росреестром, в печатное представление (обновление"` |
| `"Физлицо"` | 5661 | 504 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."` |
| `"НКО"` | 312 | 470900 | 389106 | `"ООО «ВидеоСофт» Мовавика Фото, Образовательная лицензия (подписка на 1 год), образовательная лицензия"` |

Repeated-name offers: 3474; distinct raw value/unit offers: 3474.
- SKU 483115: `[{"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Пользователь", "unit": null, "value": "Юрлицо"}]`
- SKU 64638: `[{"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Пользователь", "unit": null, "value": "Юрлицо"}]`
- SKU 64639: `[{"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Пользователь", "unit": null, "value": "Юрлицо"}]`

Title lexical hints: 14982 offers (not certified identities).
- SKU 59983, group 60728: `"EB Strada Pty Ltd. FormReturn (лицензия на 1 пользователя),"`
- SKU 282302, group 69794: `"Icecream Apps Icecream PDF Split &amp; Merge PRO (лицензия на 1 пользователя, 1 ПК),"`
- SKU 282306, group 69809: `"Icecream Apps Icecream PDF Converter PRO (лицензия на 1 пользователя, 1 ПК),"`

## Review scope: devices

Scope includes contextual/ambiguous fields; membership does not certify a constraint.

`"К-во узлов"`, unit `null`: {"positive-integer": 26305}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"100"` | 238 | 31170 | 26966 | `"MIS Utilities Network Asset Tracker (лицензии), 100 узлов"` |
| `"1"` | 205 | 53905 | 54467 | `"Puppet Labs Puppet Enterprise (техподдержка Standard),"` |
| `"50"` | 202 | 31169 | 26966 | `"MIS Utilities Network Asset Tracker (лицензии), 50 узлов"` |
| `"250"` | 201 | 31172 | 26966 | `"MIS Utilities Network Asset Tracker (лицензии), 250 узлов"` |
| `"1000"` | 174 | 53909 | 54467 | `"Puppet Labs Puppet Enterprise (техподдержка Standard),"` |
| `"500"` | 171 | 31173 | 26966 | `"MIS Utilities Network Asset Tracker (лицензии), 500 узлов"` |
| `"25"` | 150 | 31168 | 26966 | `"MIS Utilities Network Asset Tracker (лицензии), 25 узлов"` |
| `"200"` | 132 | 185139 | 44198 | `"Nagios Enterprises, LLC. Nagios XI (лицензия XI Enterprise Edition с техподдержкой на 5 лет ), 200 Node License 3 Year "` |
| `"20"` | 131 | 53905 | 54467 | `"Puppet Labs Puppet Enterprise (техподдержка Standard),"` |
| `"10"` | 130 | 53905 | 54467 | `"Puppet Labs Puppet Enterprise (техподдержка Standard),"` |

Repeated-name offers: 721; distinct raw value/unit offers: 721.
- SKU 53905: `[{"name": "К-во узлов", "unit": null, "value": "1"}, {"name": "К-во узлов", "unit": null, "value": "2"}, {"name": "К-во узлов", "unit": null, "value": "3"}, {"name": "К-во узлов", "unit": null, "value": "4"}, {"name": "К-во узлов", "unit": null, "value": "5"}, {"name": "К-во узлов", "unit": null, "value": "6"}, {"name": "К-во узлов", "unit": null, "value": "7"}, {"name": "К-во узлов", "unit": null, "value": "8"}, {"name": "К-во узлов", "unit": null, "value": "9"}, {"name": "К-во узлов", "unit": null, "value": "10"}, {"name": "К-во узлов", "unit": null, "value": "11"}, {"name": "К-во узлов", "unit": null, "value": "12"}, {"name": "К-во узлов", "unit": null, "value": "13"}, {"name": "К-во узлов", "unit": null, "value": "14"}, {"name": "К-во узлов", "unit": null, "value": "15"}, {"name": "К-во узлов", "unit": null, "value": "16"}, {"name": "К-во узлов", "unit": null, "value": "17"}, {"name": "К-во узлов", "unit": null, "value": "18"}, {"name": "К-во узлов", "unit": null, "value": "19"}, {"name": "К-во узлов", "unit": null, "value": "20"}, {"name": "К-во узлов", "unit": null, "value": "21"}, {"name": "К-во узлов", "unit": null, "value": "22"}, {"name": "К-во узлов", "unit": null, "value": "23"}, {"name": "К-во узлов", "unit": null, "value": "24"}, {"name": "К-во узлов", "unit": null, "value": "25"}, {"name": "К-во узлов", "unit": null, "value": "26"}, {"name": "К-во узлов", "unit": null, "value": "27"}, {"name": "К-во узлов", "unit": null, "value": "28"}, {"name": "К-во узлов", "unit": null, "value": "29"}, {"name": "К-во узлов", "unit": null, "value": "30"}, {"name": "К-во узлов", "unit": null, "value": "31"}, {"name": "К-во узлов", "unit": null, "value": "32"}, {"name": "К-во узлов", "unit": null, "value": "33"}, {"name": "К-во узлов", "unit": null, "value": "34"}, {"name": "К-во узлов", "unit": null, "value": "35"}, {"name": "К-во узлов", "unit": null, "value": "36"}, {"name": "К-во узлов", "unit": null, "value": "37"}, {"name": "К-во узлов", "unit": null, "value": "38"}, {"name": "К-во узлов", "unit": null, "value": "39"}, {"name": "К-во узлов", "unit": null, "value": "40"}, {"name": "К-во узлов", "unit": null, "value": "41"}, {"name": "К-во узлов", "unit": null, "value": "42"}, {"name": "К-во узлов", "unit": null, "value": "43"}, {"name": "К-во узлов", "unit": null, "value": "44"}, {"name": "К-во узлов", "unit": null, "value": "45"}, {"name": "К-во узлов", "unit": null, "value": "46"}, {"name": "К-во узлов", "unit": null, "value": "47"}, {"name": "К-во узлов", "unit": null, "value": "48"}, {"name": "К-во узлов", "unit": null, "value": "49"}, {"name": "К-во узлов", "unit": null, "value": "50"}, {"name": "К-во узлов", "unit": null, "value": "51"}, {"name": "К-во узлов", "unit": null, "value": "52"}, {"name": "К-во узлов", "unit": null, "value": "53"}, {"name": "К-во узлов", "unit": null, "value": "54"}, {"name": "К-во узлов", "unit": null, "value": "55"}, {"name": "К-во узлов", "unit": null, "value": "56"}, {"name": "К-во узлов", "unit": null, "value": "57"}, {"name": "К-во узлов", "unit": null, "value": "58"}, {"name": "К-во узлов", "unit": null, "value": "59"}, {"name": "К-во узлов", "unit": null, "value": "60"}, {"name": "К-во узлов", "unit": null, "value": "61"}, {"name": "К-во узлов", "unit": null, "value": "62"}, {"name": "К-во узлов", "unit": null, "value": "63"}, {"name": "К-во узлов", "unit": null, "value": "64"}, {"name": "К-во узлов", "unit": null, "value": "65"}, {"name": "К-во узлов", "unit": null, "value": "66"}, {"name": "К-во узлов", "unit": null, "value": "67"}, {"name": "К-во узлов", "unit": null, "value": "68"}, {"name": "К-во узлов", "unit": null, "value": "69"}, {"name": "К-во узлов", "unit": null, "value": "70"}, {"name": "К-во узлов", "unit": null, "value": "71"}, {"name": "К-во узлов", "unit": null, "value": "72"}, {"name": "К-во узлов", "unit": null, "value": "73"}, {"name": "К-во узлов", "unit": null, "value": "74"}, {"name": "К-во узлов", "unit": null, "value": "75"}, {"name": "К-во узлов", "unit": null, "value": "76"}, {"name": "К-во узлов", "unit": null, "value": "77"}, {"name": "К-во узлов", "unit": null, "value": "78"}, {"name": "К-во узлов", "unit": null, "value": "79"}, {"name": "К-во узлов", "unit": null, "value": "80"}, {"name": "К-во узлов", "unit": null, "value": "81"}, {"name": "К-во узлов", "unit": null, "value": "82"}, {"name": "К-во узлов", "unit": null, "value": "83"}, {"name": "К-во узлов", "unit": null, "value": "84"}, {"name": "К-во узлов", "unit": null, "value": "85"}, {"name": "К-во узлов", "unit": null, "value": "86"}, {"name": "К-во узлов", "unit": null, "value": "87"}, {"name": "К-во узлов", "unit": null, "value": "88"}, {"name": "К-во узлов", "unit": null, "value": "89"}, {"name": "К-во узлов", "unit": null, "value": "90"}, {"name": "К-во узлов", "unit": null, "value": "91"}, {"name": "К-во узлов", "unit": null, "value": "92"}, {"name": "К-во узлов", "unit": null, "value": "93"}, {"name": "К-во узлов", "unit": null, "value": "94"}, {"name": "К-во узлов", "unit": null, "value": "95"}, {"name": "К-во узлов", "unit": null, "value": "96"}, {"name": "К-во узлов", "unit": null, "value": "97"}, {"name": "К-во узлов", "unit": null, "value": "98"}, {"name": "К-во узлов", "unit": null, "value": "99"}]`
- SKU 53906: `[{"name": "К-во узлов", "unit": null, "value": "100"}, {"name": "К-во узлов", "unit": null, "value": "249"}]`
- SKU 53907: `[{"name": "К-во узлов", "unit": null, "value": "250"}, {"name": "К-во узлов", "unit": null, "value": "499"}]`

`"Модель лицензирования"`, unit `null`: {"context-only": 298, "empty-or-placeholder": 127530}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"другое или отсутствует"` | 127530 | 504 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."` |
| `"Сетевая"` | 137 | 516377 | 268540 | `"Нанософт Платформа nanoCAD 26 (лицензия на 1 год), Платформа nanoCAD 26 (конфигурация Standart Mech) сетевая лицензия,"` |
| `"Локальная"` | 68 | 516375 | 268540 | `"Нанософт Платформа nanoCAD 26 (лицензия на 1 год), Платформа nanoCAD 26 (основной модуль) локальная лицензия"` |
| `"ПК"` | 34 | 231538 | 193420 | `"Доктор Веб Dr.Web Security Space (лицензия Комплексная защита на 1 год), 1 ПК"` |
| `"Мобильное устройство"` | 29 | 332611 | 193420 | `"Доктор Веб Dr.Web Security Space (лицензия для мобильных устройств на 1 год), на 4 устройства"` |
| `"Персональная"` | 26 | 519842 | 62214 | `"Directum RX, Персональная лицензия (мобильное приложение Solo), Basic"` |
| `"Конечный пользователь"` | 4 | 315203 | 128213 | `"Avocode, Inc. Avocode (версия Solo), лицензия на 1 год 1 пользователя"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

`"Тип устройства"`, unit `null`: {"context-only": 903, "empty-or-placeholder": 48}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"Мышь"` | 270 | 82631 | None | `"Мышь ASUS WT425 90XB0280-BMU000, цвет черный"` |
| `"МФУ"` | 158 | 93858 | None | `"Canon i-Sensys MF3010"` |
| `"IP-телефон"` | 94 | 191991 | None | `"IP-телефон Yealink SIP-T19"` |
| `"Клавиатура"` | 86 | 82799 | None | `"Клавиатура A4tech Bloody Q100 USB, цвет черный"` |
| `"Принтер"` | 76 | 93625 | None | `"HP Inc. OfficeJet 202"` |
| `"Клавиатура+мышь"` | 63 | 83257 | None | `"Клавиатура+мышь Logitech MK235 920-007948, цвет черный"` |
| `"другое или отсутствует"` | 48 | 350057 | None | `"HP Inc. Wireless Silent Mouse 19U64AA#ABB"` |
| `"SIP-DECT телефон"` | 33 | 402394 | None | `"SIP-DECT телефон Yealink W73H, 1 трубка"` |
| `"Сканер"` | 30 | 130269 | None | `"Сканер HP Inc. ScanJet Enterprise 7000"` |
| `"Плоттер"` | 17 | 146599 | None | `"HP Inc. Designjet T1700"` |
| `"Система для видеоконференций"` | 14 | 468071 | None | `"Конференц-связь Yealink MeetingBar A10-010-VCS Edition"` |
| `"Радиотелефон"` | 12 | 84676 | None | `"Радиотелефон Panasonic TG1611, 1 трубка"` |
| `"Очки виртуальной реальности"` | 9 | 403585 | None | `"Очки дополненной реальности Rokid Glass 2 (WiFi)"` |
| `"Базовый блок"` | 7 | 466716 | None | `"Базовый блок Yealink W70B"` |
| `"Презентер"` | 7 | 115096 | None | `"Презентер Logitech Presenter R400 910-001356, цвет черный"` |
| `"Дополнительная трубка"` | 6 | 192896 | None | `"Дополнительная трубка Yealink W56H"` |
| `"Конференц-телефон"` | 6 | 192011 | None | `"Конференц-связь Yealink CP920"` |
| `"IP-телефон для Call-центра"` | 2 | 411721 | None | `"IP-телефон для Call-центра FANVIL V64"` |
| `"IP-телефон с Gigabit Ethernet"` | 2 | 394965 | None | `"IP-телефон с Gigabit Ethernet FANVIL X4U"` |
| `"Датчик разбития"` | 2 | 479573 | None | `"Умный дом Dahua Датчик разбития стекла DHI-ARD512-W2(868)"` |
| `"Контроллер дистанционного управления"` | 2 | 530670 | None | `"Умный дом Dahua Контроллер DHI-ARC3800H-FW2(868)"` |
| `"Wi-Fi телефон"` | 1 | 466555 | None | `"Wi-Fi телефон FANVIL W611W"` |
| `"Датчик дыма"` | 1 | 530660 | None | `"Умный дом Dahua Датчик задымления DHI-HY-SA21A-W2(868)"` |
| `"Камера"` | 1 | 466691 | None | `"Конференц-связь FANVIL CM60"` |
| `"Коврик"` | 1 | 384787 | None | `"Коврик A4tech Bloody ES9 Plus ES9 PLUS, цвет черный"` |
| `"Микрофон"` | 1 | 288692 | None | `"Конференц-связь Logitech Microphone for MeetUp"` |
| `"Модуль интеграции"` | 1 | 530657 | None | `"Умный дом Dahua Модуль расширения DHI-ARM320-W2(868)"` |
| `"Панель управления"` | 1 | 475277 | None | `"Конференц-связь Yealink Collaboration Touch Panel PTC25"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

Title lexical hints: 5397 offers (not certified identities).
- SKU 61557, group 62592: `"SunRav Software BookOffice (лицензии), Лицензия на 1 ПК"`
- SKU 282302, group 69794: `"Icecream Apps Icecream PDF Split &amp; Merge PRO (лицензия на 1 пользователя, 1 ПК),"`
- SKU 282306, group 69809: `"Icecream Apps Icecream PDF Converter PRO (лицензия на 1 пользователя, 1 ПК),"`

## Review scope: new-renewal

Scope includes contextual/ambiguous fields; membership does not certify a constraint.

`"Лицензионная программа"`, unit `null`: {"context-only": 1863, "empty-or-placeholder": 125965}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"другое или отсутствует"` | 125965 | 19161 | 16500 | `"Irislink IRISReadiris (пакет лицензий Pro 14 для Windows), 25 лицензий"` |
| `"VIP"` | 1444 | 504 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."` |
| `"OLV"` | 190 | 235298 | 166810 | `"Microsoft SharePoint Standard CAL (бессрочная лицензия), Single NL Each Additional Product Device"` |
| `"CSP"` | 125 | 263844 | 168757 | `"Microsoft Project Server 2019 (лицензия ), ALNG OLVS NL Each Additional Product"` |
| `"TLP"` | 94 | 426 | 402 | `"Adobe Systems Adobe Photoshop Elements (бессрочная лицензия для коммерческих организаций), 1 User  TLP Level"` |
| `"CLT"` | 9 | 218808 | 265116 | `"Corel Corporation CorelDRAW Graphics Suite 2021 (продление 365-day subscription на 1 год), количество лицензий"` |
| `"Electronic License Delivery"` | 1 | 380385 | 286676 | `"Microsoft Windows 11 Pro FQC-10572, электронный ключ"` |

Repeated-name offers: 0; distinct raw value/unit offers: 0.

`"Тип лицензии"`, unit `null`: {"explicit-full": 49299, "explicit-renewal": 14260, "other-license-status": 55444}.

| Raw value | Occurrences | First genuine SKU | Group | SKU title |
| --- | ---: | --- | --- | --- |
| `"Полная версия"` | 47795 | 505 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии Named license для образовательных организаций),"` |
| `"Техподдержка"` | 17256 | 48096 | 46963 | `"Iceni Technology Техподдержка и обновление Industrial strength PDF text and image extraction,"` |
| `"Подписка"` | 14528 | 504 | 556 | `"Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."` |
| `"Продление"` | 14260 | 40940 | 38711 | `"Objectif Lune inc. Objectif Print Shop Mail Connect (продление), для базовой версии"` |
| `"Обновление"` | 10909 | 29135 | 25351 | `"PDF Tools AG 3-Heights Document Converter Service (лицензия на дополнительные страницы),"` |
| `"Перекрестное обновление"` | 3423 | 60534 | 61432 | `"DeskWork 2015 Q1 (переход на лицензию Enterprise ), для версии Base на 100 пользователей до версии Enterprise на 100"` |
| `"Модуль"` | 2764 | 500781 | 286699 | `"Модуль установки дополнительных языков для PROMT Master NMT, срок лицензии 12 месяцев, Комплектация: Европейский пакет"` |
| `"Базовая"` | 1775 | 5314 | 4062 | `"Доктор Веб Комплект Dr.Web «Малый бизнес», Лицензия на 1 год коробочная версия"` |
| `"Миграция"` | 1515 | 3862 | 3707 | `"Kaspersky Security для почтовых серверов Cross-grade на лицензию на 1 год по количеству почтовых адресов"` |
| `"Full"` | 1504 | 48094 | 46956 | `"Iceni Technology Iceni Infix (лицензия Fast, flexible, flawless PDF editing), версия 7"` |
| `"Расширение лицензии"` | 1132 | 525576 | 68160 | `"Palex Verifika (дополнительный лицензионный слот, подписка на 1 год), цена за 1 лицензию"` |
| `"Подписка CSP"` | 822 | 235682 | 197411 | `"Microsoft Audio Conferencing (подписка на 1 месяц), цена за 1 лицензию"` |
| `"Лицензионный платеж"` | 385 | 362654 | 395052 | `"АСКОН Pilot-BIM (лицензионный платеж за Учебный комплект Pilot-BIM и модулей расширения на 2 года), 20 рабочих мест"` |
| `"Add-on"` | 324 | 191777 | 51950 | `"БИТ Аэро-Софт Аэро-софт ЭКО-Эксперт (методики расчета парниковых газов, только при покупке модуля Расчет парниковых"` |
| `"Дистрибутив"` | 162 | 8803 | 6621 | `"Аладдин Р.Д. JaCarta (дистрибутив), для Management System"` |
| `"Учебный комплект"` | 134 | 473145 | 368937 | `"ЭРЕМЕКС Delta Design (учебный комплект Professional 3.X), на 10 учебных мест"` |
| `"ESD"` | 128 | 172316 | 18342 | `"Embarcadero RAD Server (лицензии), Лицензия Single Client Device or Single Multi-site Back-end Base"` |
| `"Upg"` | 51 | 532633 | 312889 | `"1С-Битрикс24 (лицензия CRM, льготное продление на 12 месяцев), цена за 1 продление"` |
| `"Аренда"` | 26 | 439992 | 362870 | `"Minervasoft Minerva Knowledge Core (лицензии), для контактного центра Enterprise (аренда в год)"` |
| `"Восстановление лицензии"` | 26 | 531633 | 345345 | `"Pixso Enterprise (возобновление подписки на 1 год), Full Seat (Public Cloud)"` |
| `"Web лицензия"` | 19 | 527731 | 51359 | `"НТП Трубопровод Трубопровод «Гидросистема» (коробочная версия на 1 год), локальное рабочее место, Web-лицензия"` |
| `"Лицензия. Временная"` | 15 | 227482 | 51359 | `"НТП Трубопровод Трубопровод «Гидросистема» (коробочная версия на 1 год), Все включено, локальное рабочее место"` |
| `"Maintenance;Support"` | 14 | 472267 | 252513 | `"Zoho Corporation Pvt. Ltd. Zoho ServiceDesk Plus Analytics Plus (техподдержка Add-on Perpetual Model Annual), fee for"` |
| `"Обмен"` | 8 | 527711 | 51359 | `"НТП Трубопровод Трубопровод «Гидросистема» (восстановление ТП), Все включено, локальное рабочее место"` |
| `"Годовые лицензии"` | 6 | 528083 | 51119 | `"НТП Трубопровод Трубопровод «Revit - СТАРТ» (коробочная версия на 1 год), локальное рабочее место"` |
| `"Продление технической поддержки для постоянных лиц"` | 6 | 528085 | 51119 | `"НТП Трубопровод Трубопровод «Revit - СТАРТ» (обновление), локальное рабочее место"` |
| `"Модули"` | 4 | 528107 | 51119 | `"НТП Трубопровод Трубопровод «СТАРТ Нанософт» (коробочная версия на 1 год), БД изделий, локальное рабочее место"` |
| `"Maintenance"` | 3 | 499304 | 411967 | `"Navicat for Snowflake (техподдержка лицензии Non-Commercial Edition), на 1 год"` |
| `"Support"` | 2 | 118056 | 61432 | `"DeskWork (техподдержка лицензии Premium на 1 год), 3000 пользователей"` |
| `"n/a"` | 2 | 405958 | 330309 | `"Актив Комплект документации ФСБ Рутокен ЭЦП 3.0, цена за 1 комплект"` |
| `"Лицензия. Постоянная"` | 2 | 528340 | 51333 | `"НТП Трубопровод Трубопровод «Revit - Изоляция» (коробочная версия), локальное рабочее место"` |
| `"Постоянные лицензии (лицензия на срок действия иск"` | 2 | 528081 | 51119 | `"НТП Трубопровод Трубопровод «Revit - СТАРТ» (коробочная версия), локальное рабочее место"` |
| `"Программы"` | 1 | 528063 | 51359 | `"НТП Трубопровод Трубопровод «Гидросистема» (коробочная версия на 1 год), Гидро + Термо + Выбор диаметров, локальное"` |

Repeated-name offers: 7422; distinct raw value/unit offers: 7422.
- SKU 184249: `[{"name": "Тип лицензии", "unit": null, "value": "Подписка"}, {"name": "Тип лицензии", "unit": null, "value": "Продление"}]`
- SKU 220553: `[{"name": "Тип лицензии", "unit": null, "value": "Обновление"}, {"name": "Тип лицензии", "unit": null, "value": "Техподдержка"}]`
- SKU 220554: `[{"name": "Тип лицензии", "unit": null, "value": "Обновление"}, {"name": "Тип лицензии", "unit": null, "value": "Техподдержка"}]`

Title lexical hints: 15442 offers (not certified identities).
- SKU 40940, group 38711: `"Objectif Lune inc. Objectif Print Shop Mail Connect (продление), для базовой версии"`
- SKU 104983, group 556: `"Adobe Systems Adobe InCopy CC (продление для государственных организаций), годовая подписка Enterprise"`
- SKU 184249, group 153947: `"Developer Express Office File API (продление подписки, Subscription),"`

## Raw review signals

Signals locate forms for manual review; counts are not extraction-failure counts.

### day-terms: 3 offers

- SKU 539470, group 444835: `"«Софтлайн Сервисные Решения» Ваучер ЦК Базовая Инфраструктура, 5 дней"`
  URL: https://store.softline.ru/sltechnicaldirect/-539470/
  Raw relevant parameters: `[{"name": "Версия", "unit": null, "value": "другое или отсутствует"}, {"name": "Срок действия", "unit": null, "value": "5 дн."}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}]`
- SKU 539471, group 444835: `"«Софтлайн Сервисные Решения» Ваучер ЦК Базовая Инфраструктура, 10 дней"`
  URL: https://store.softline.ru/sltechnicaldirect/-539471/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}, {"name": "Срок действия", "unit": null, "value": "10 дн."}]`
- SKU 539472, group 444835: `"«Софтлайн Сервисные Решения» Ваучер ЦК Базовая Инфраструктура, 15 дней"`
  URL: https://store.softline.ru/sltechnicaldirect/-539472/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}, {"name": "Срок действия", "unit": null, "value": "15 дн."}]`

### fractional-months: 53 offers

- SKU 159142, group 110618: `"Targetprocess (лицензия), On-Site workshop на 1 день"`
  URL: https://store.softline.ru/targetprocess/-159142/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Срок действия", "unit": null, "value": "0.0329 мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 159143, group 110618: `"Targetprocess (лицензия), Online workshop на 1 час"`
  URL: https://store.softline.ru/targetprocess/-159143/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Срок действия", "unit": null, "value": "0.0014 мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 175722, group 62820: `"Smartsheet Connector Implementation (лицензия, до 21 часа),"`
  URL: https://store.softline.ru/smartsheet/-175722/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Срок действия", "unit": null, "value": "0.0287 мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`

### new-and-renewal-labels: 156 offers

- SKU 334750, group 279183: `"MAXON Computer GmbH Maxon One (продление лицензии на 1 год), лицензия Maxon One"`
  URL: https://store.softline.ru/maxon-computer/r-mxo-y-334750/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип лицензии", "unit": null, "value": "Продление"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 334754, group 279183: `"MAXON Computer GmbH Maxon One (продление лицензии на 1 год), лицензия Volume (3 to start)"`
  URL: https://store.softline.ru/maxon-computer/r-mxo-y-vol-334754/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип лицензии", "unit": null, "value": "Продление"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 334761, group 247640: `"MAXON Computer GmbH Redshift  (продление лицензии на 1 год для академических организаций Classroom Cloud-based, 30 to"`
  URL: https://store.softline.ru/maxon-computer/r-rs-y-edu-cl-334761/
  Raw relevant parameters: `[{"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип лицензии", "unit": null, "value": "Продление"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`

### unit-only-duration: 335 offers

- SKU 10312, group 8224: `"Alloy Software Alloy Navigator (лицензия Named Technician),"`
  URL: https://store.softline.ru/alloy-software-inc/-10312/
  Raw relevant parameters: `[{"name": "К-во пользователей до", "unit": null, "value": "1"}, {"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Срок действия", "unit": null, "value": "мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 10313, group 8224: `"Alloy Software Alloy Navigator (лицензия Named Technician),"`
  URL: https://store.softline.ru/alloy-software-inc/-10313/
  Raw relevant parameters: `[{"name": "К-во пользователей до", "unit": null, "value": "4"}, {"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Срок действия", "unit": null, "value": "мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 10314, group 8224: `"Alloy Software Alloy Navigator (лицензия Named Technician),"`
  URL: https://store.softline.ru/alloy-software-inc/-10314/
  Raw relevant parameters: `[{"name": "К-во пользователей до", "unit": null, "value": "9"}, {"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Срок действия", "unit": null, "value": "мес."}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`

### user-title-without-count: 4822 offers

- SKU 59983, group 60728: `"EB Strada Pty Ltd. FormReturn (лицензия на 1 пользователя),"`
  URL: https://store.softline.ru/ebstrada/-59983/
  Raw relevant parameters: `[{"name": "Срок действия", "unit": null, "value": "Не определено"}, {"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 59984, group 60728: `"EB Strada Pty Ltd. FormReturn (лицензия на 1 пользователя для образовательных и некоммерческих организаций),"`
  URL: https://store.softline.ru/ebstrada/-59984/
  Raw relevant parameters: `[{"name": "Срок действия", "unit": null, "value": "Не определено"}, {"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
- SKU 31220, group 27041: `"Qoppa Software jPDFViewer (комплект лицензий), 200 пользователей"`
  URL: https://store.softline.ru/qoppa-software/-31220/
  Raw relevant parameters: `[{"name": "Срок действия", "unit": null, "value": "Не определено"}, {"name": "Лицензионная программа", "unit": null, "value": "другое или отсутствует"}, {"name": "Модель лицензирования", "unit": null, "value": "другое или отсутствует"}, {"name": "Пользователь", "unit": null, "value": "не определено"}, {"name": "Версия", "unit": null, "value": "другое или отсутствует"}]`
