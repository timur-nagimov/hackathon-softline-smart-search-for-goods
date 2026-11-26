# 136,040 offers → approximately 12,538 product groups

**127,915 software SKUs (94.03%); 8,125 electronics/physical-goods SKUs (5.97%); 4,413 explicit software products; 1,232 vendors; 9,311 categories; 387 parameter names.** The catalogue contains 63,960 fewer offers than the organisers’ approximate 200,000 figure (31.98% fewer).

Source: `data/feed.xml`, **291,988,701 bytes (291.99 MB; 278.46 MiB)**; `yml_catalog date="2026-11-25 14:12"`; shop/company `store.softline.ru`. Measured from the complete file, using `lxml.etree.iterparse`, clearing each offer/category and preceding siblings. No live-site requests or API calls were made; the live-search count of 414 is supplied context, not a reproduced measurement. Percentages use all offers unless a different denominator is stated.

## 1. Size and the product key

| Measure | Count / interpretation |
| --- | --- |
| Offers / unique offer IDs | 136,040 / 136,040 |
| Available / unavailable | 44,601 (32.79%) / 91,439 (67.21%) |
| Available software / electronics | 36,984 / 7,617 |
| Unique complete offer URLs / URL paths | 136,040 / 136,040; no duplicates |
| Nonempty group_id attribute and child | 127,915 each; identical in every software offer |
| Software group IDs / ungrouped electronics offers | 4,413 / 8,125 |
| Estimated products with conservative hardware fallback | 12,538 = 4,413 + 8,125 |
| Software SKUs/product: median / p90 / p99 / max | 7 / 65 / 385.56 / 2,952 |
| Software groups with more than one SKU | 3,583 of 4,413 (81.19%) |
| Groups spanning multiple vendors / categoryId values | 0 / 0 |

**Use `product_key = group:<group_id>` for software; otherwise `url:<decoded path without trailing slash>`.** Every software group ID is the ID of a leaf category, whose `parentId` equals the offer’s `categoryId`. Thus `categoryId` is the functional category, while `group_id` identifies the product name. For example, group `121231` = Astra Linux Special Edition, 803 SKUs; the largest group is `4069` = Dr.Web Desktop Security Suite, 2,952 SKUs.

The feed does **not** contain a repeated product-page URL: paths such as `/anydesk/-402265/` and `/anydesk/-402266/` identify different SKUs. Stripping the numeric suffix is unsafe: some paths have no meaningful slug at all. A simple name stem (casefold, take text before the first `(` or comma) yields **20,193 stems**; **1,010 stems span multiple product keys**, and **1,082 product keys contain multiple stems**. Names are not a reliable primary grouping key. The 12,538 estimate preserves hardware configurations as separate products; merging hardware model families or software editions further requires entity resolution, so this is not a proven count of canonical website pages.

## 2. Complete observed XML structure

The table lists every element/attribute path observed under `<shop>`; `—` means shop/category metadata, not an offer-level field. No namespaces or additional offer fields were observed. Currency is `<currency id="RUR" rate="1"/>`; `<shop>`, `<categories>` and `<offers>` have no attributes. Presence is distinct from nonempty content: `vendorCode` is nonempty in 44,978 offers (33.06%); `description` in 134,628 (98.96%). Parameters repeat and must remain a list/multimap.

| Path relative to shop | Occurrences | Offers carrying it |
| --- | --- | --- |
| (shop) | 1 | — |
| /categories | 1 | — |
| /categories/category | 9,311 | — |
| /categories/category/@id | 9,311 | — |
| /categories/category/@parentId | 9,257 | — |
| /company | 1 | — |
| /currencies | 1 | — |
| /currencies/currency | 1 | — |
| /currencies/currency/@id | 1 | — |
| /currencies/currency/@rate | 1 | — |
| /name | 1 | — |
| /offers | 1 | — |
| /offers/offer | 136,040 | 136,040 |
| /offers/offer/@available | 136,040 | 136,040 |
| /offers/offer/@group_id | 127,915 | 127,915 |
| /offers/offer/@id | 136,040 | 136,040 |
| /offers/offer/categoryId | 136,040 | 136,040 |
| /offers/offer/currencyId | 136,040 | 136,040 |
| /offers/offer/delivery | 136,040 | 136,040 |
| /offers/offer/description | 136,040 | 136,040 |
| /offers/offer/group_id | 127,915 | 127,915 |
| /offers/offer/name | 136,040 | 136,040 |
| /offers/offer/oldprice | 80,301 | 80,301 |
| /offers/offer/param | 1,903,038 | 136,040 |
| /offers/offer/param/@name | 1,903,038 | 136,040 |
| /offers/offer/param/@unit | 7,648 | 3,419 |
| /offers/offer/pickup | 136,040 | 136,040 |
| /offers/offer/picture | 136,040 | 136,040 |
| /offers/offer/price | 136,040 | 136,040 |
| /offers/offer/sales_notes | 28,096 | 28,096 |
| /offers/offer/url | 136,040 | 136,040 |
| /offers/offer/vendor | 136,040 | 136,040 |
| /offers/offer/vendorCode | 136,040 | 136,040 |
| /offers/offer/vendorUrl | 136,040 | 136,040 |
| /url | 1 | — |

Complete examples below retain every original field/attribute/parameter. These two descriptions are already short; the renderer would shorten only descriptions longer than 500 characters.

**Software licence — offer 504:**

```xml
<offer id="504" group_id="556" available="false">
	<name>Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес.</name>
	<vendor>Adobe Systems</vendor>
	<vendorUrl>https://store.softline.ru/adobe/</vendorUrl>
	<vendorCode/>
	<url>https://store.softline.ru/adobe/65272676ba01a12-504/</url>
	<price>0.00</price>
	<oldprice>0.00</oldprice>
	<currencyId>RUR</currencyId>
	<categoryId>127</categoryId>
	<picture>https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png</picture>
	<delivery>false</delivery>
	<pickup>false</pickup>
	<description>Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт.</description>
	<group_id>556</group_id>
<param name="Версия">другое или отсутствует</param>
<param name="Совместимая архитектура/платформа">другое или отсутствует</param>
<param name="Срок действия">12 мес.</param>
<param name="Способ доставки">Электронный</param>
<param name="Номер записи в реестре отечественного ПО">другое или отсутствует</param>
<param name="Компоненты пакетов">другое или отсутствует</param>
<param name="Тип лицензии">Подписка</param>
<param name="Лицензионная программа">VIP</param>
<param name="Модель лицензирования">другое или отсутствует</param>
<param name="Тип организации">Коммерческая</param>
<param name="Язык интерфейса">Русская версия</param>
<param name="Язык интерфейса">Мультиязычный</param>
<param name="Пользователь">Физлицо</param>
<param name="Сертификаты и стандарты">другое или отсутствует</param>
<param name="Тип продукта">софт</param>
<param name="Тип поставки">электронная</param>
</offer>
```

**Hardware — offer 68844 (desktop PC):**

```xml
<offer id="68844" available="false">
	<name>ПК IRU City 519 MT, 400899</name>
	<vendor>IRU</vendor>
	<vendorUrl>https://store.softline.ru/iru/</vendorUrl>
	<vendorCode/>
	<url>https://store.softline.ru/iru/400899-68844/</url>
	<price>0.00</price>
	<oldprice>0.00</oldprice>
	<currencyId>RUR</currencyId>
	<categoryId>70187</categoryId>
	<picture>https://img.softline.com/mcf/75ec92751ed832cddbf0127c188f106e/275715d31e1672757501/scale-dec-168x168.jpg</picture>
	<delivery>true</delivery>
	<pickup>false</pickup>
	<description>1 × Intel Core i5-6400 (4 ядер) • 8 ГБ DDR4 • HDD 1 ТБ • NVIDIA GeForce GTX 950  2 ГБ • DOS • 7 кг</description>
<param name="Назначение ПК">Игровой</param>
<param name="Операционная система">DOS</param>
<param name="Форм-фактор">MidiTower</param>
<param name="Архитектура процессора">Skylake</param>
<param name="Частота процессора" unit="ГГц">2.7</param>
<param name="Серия процессора">Core i5 Gen6</param>
<param name="Тип установленной ОЗУ">DDR4</param>
<param name="Оперативная память" unit="ГБ">8</param>
<param name="Объем установленного HDD" unit="smart">1 ТБ</param>
<param name="Объем дискретной видеопамяти" unit="Гибибайт">2</param>
<param name="Видеопроцессор">NVIDIA GeForce GTX 950</param>
<param name="Разъемы USB 3.0">2</param>
<param name="Разъемы USB 2.0">4</param>
<param name="Разъемы DVI">1</param>
<param name="Разъемы VGA">1</param>
<param name="Разъемы PS/2">2</param>
<param name="Audio mini-jack">2</param>
<param name="Наличие БП в комплекте">с БП</param>
<param name="Мощность блока питания" unit="Вт">400</param>
<param name="Вес нетто" unit="кг">7</param>
<param name="Производитель процессора">Intel</param>
<param name="Емкость накопителя">1 ТБ</param>
<param name="Цвет корпуса">Черный</param>
<param name="Товары для геймзоны">Нет</param>
<param name="Тип продукта">электроника</param>
<param name="Тип поставки">физическая</param>
</offer>
```

## 3. Categories and hardware

**54 roots; 497 categories at depth 1; 8,760 at depth 2; maximum depth 2** (roots = depth 0). **9,070 leaves**: 8,760 at depth 2, 309 at depth 1, one root-only leaf. **4,413 leaves are proven active software product names** through `group_id` (48.65% of leaves). The 8,760 depth-2 leaves in populated software branches are structurally product-name candidates (96.58% of all leaves); this broader number includes dormant entries, not verified active products. Examples: AnyDesk, Kaspersky Small Office Security, Microsoft 365 Family (для семьи).

For `categories.csv`, **`offers` is a subtree count**, assigning software to its `group_id` leaf and hardware to its `categoryId`, then rolling up. This resolves the catalogue’s dual hierarchy without losing leaf products. Root totals sum to 136,040; summing every hierarchy level would double-count. Original `categoryId` direct/subtree counts and explicit group counts are retained separately in `category_counts.csv`. 4,516 categories still have zero offers after this assignment.

| Top-level category | Offers |
| --- | --- |
| Программы для работы с текстом | 786 |
| Управление бизнесом, CRM/ERP | 15,797 |
| Программное обеспечение для графики и дизайна | 5,692 |
| Мультимедиа | 2,563 |
| Сеть и интернет | 21,021 |
| Программы для программирования | 13,907 |
| Облачные решения (SaaS) | 989 |
| Программы для macOS | 8 |
| Антивирусы и безопасность | 35,260 |
| Программное обеспечение для работы с файлами и дисками | 5,337 |
| Офисные программы | 2,319 |
| Операционные системы | 2,230 |
| Системные программы | 5,232 |
| Программы для смартфонов | 263 |
| Программы для образования и науки | 1,825 |
| Программы САПР и ГИС | 13,147 |
| Программное обеспечение для дистанционного обучения | 287 |
| Бухгалтерия. Склад. Кадры | 249 |
| Карты, навигация, путешествия | 525 |
| Электронные книги | 19 |
| Облачные решения (IaaS) | 172 |
| Цифровые сертификаты | 0 |
| Программы для удаленного доступа | 180 |
| Искусственный интеллект | 0 |
| Сервисные решения | 44 |
| ИИ | 63 |
| Компьютеры | 76 |
| 3D Оборудование | 25 |
| Комплектующие | 1,573 |
| Компьютерная периферия | 1,913 |
| Аксессуары к компьютерной технике | 206 |
| Телефония | 279 |
| Сетевое оборудование | 1,041 |
| Серверы и опции | 78 |
| Смартфоны и гаджеты | 352 |
| Портативные носители информации | 120 |
| Портативные компьютеры | 22 |
| Торговое оборудование | 279 |
| Фото-, видео-, аудиотехника | 138 |
| Офисная техника | 1,234 |
| Системы хранения данных | 51 |
| Распродажа | 0 |
| Системы безопасности | 132 |
| Спорт и активный отдых | 6 |
| Мебель, товары для офиса | 214 |
| Бытовая техника | 239 |
| Здоровье | 9 |
| Автотовары | 0 |
| Товары для туризма | 0 |
| Электроинструменты | 104 |
| Дом и дача | 28 |
| Восстановленная техника | 0 |
| Техника из реестра Минпромторга | 0 |
| Рекламные материалы | 6 |

Hardware is a minority and includes goods beyond IT: tools, home appliances and office furniture are also labelled `электроника`. Important subtrees (counts overlap their parent totals):

| Category ID | Hardware category | Offers |
| --- | --- | --- |
| 86562 | Серверы и опции | 78 |
| 86563 | Rack-серверы | 21 |
| 87268 | Микросерверы | 1 |
| 87317 | Стойки серверные | 1 |
| 87324 | Монтажные комплекты, ЗИП | 4 |
| 87417 | Шасси и платформы | 41 |
| 87956 | Серверные опции | 10 |
| 98189 | Системы хранения данных | 51 |
| 98190 | Сетевые хранилища (NAS) | 34 |
| 98412 | Сетевые системы хранения данных | 9 |
| 98448 | Опции к системам хранения | 8 |
| 70186 | Компьютеры | 76 |
| 70187 | Десктопы | 8 |
| 70824 | Ноутбуки | 49 |
| 73062 | МиниПК | 9 |
| 73180 | Моноблоки | 10 |
| 90950 | Портативные компьютеры | 22 |
| 91451 | Внешние аккумуляторы | 21 |
| 91552 | Аксессуары для планшетов | 1 |
| 85224 | Сетевое оборудование | 1,041 |
| 85741 | Коммутаторы | 415 |
| 85353 | Wi-Fi роутеры | 99 |
| 86348 | Точки доступа | 144 |
| 86456 | Медиаконвертеры, трансиверы | 163 |
| 74231 | Комплектующие | 1,573 |
| 80842 | Компьютерная периферия | 1,913 |
| 93994 | Офисная техника | 1,234 |

**Actual complete server categories contain 22 offers** (21 Rack-серверы + 1 Микросерверы); the 78-offer parent includes chassis, parts and racks. **Laptops are under `Компьютеры > Ноутбуки` (49)**; the misleading `Портативные компьютеры` branch has only 21 power banks and one tablet accessory. A category-label-only heuristic would get both intents wrong.

The best split is **`param[name="Тип продукта"]`**, present and meaningful on 100% of offers: `софт` versus `электроника`; populated root branches agree with this split. `group_id` is also present only on software. Licence type/term/organisation parameters distinguish software; CPU, RAM, form factor, power and interface distinguish hardware when populated. `Тип поставки=физическая` is insufficient: 18,921 offers have it, including 10,796 software SKUs. An OS/Windows mention on hardware describes its configuration; a server mention on software describes its licence scope.

## 4. Vendors

**1,232 distinct nonempty raw vendor strings**: 971 Latin-only (99,165 offers), 251 Cyrillic-only (29,000), 10 mixed-script (7,875). Case, punctuation and legal suffixes are retained. Examples requiring aliases/normalisation: `Программы и лицензии Microsoft Corporation`, `«Лаборатория Касперского»`, `НПО «Эшелон»`, `Zoho Corporation Pvt. Ltd.`, `Content AI (ООО «Контент ИИ», ранее ABBYY Россия)`, `МТС Линк`. ООО/АО/НПО and Inc./Ltd./LLC/Corporation/GmbH are mixed with brand and descriptive names; the count is strings, not verified corporate entities.

| Top 50 vendors | Offers | Share |
| --- | --- | --- |
| Zoho Corporation Pvt. Ltd. | 13,959 | 10.26% |
| Программы и лицензии Microsoft Corporation | 7,407 | 5.44% |
| Red Gate Software | 4,098 | 3.01% |
| Доктор Веб | 3,767 | 2.77% |
| PRO32 | 3,533 | 2.60% |
| F-Secure | 3,479 | 2.56% |
| Altova | 2,587 | 1.90% |
| Tripwire, Inc. | 2,278 | 1.67% |
| «Лаборатория Касперского» | 2,240 | 1.65% |
| Ipswitch, Inc. | 2,226 | 1.64% |
| RSA The Security Division of EMC | 1,756 | 1.29% |
| Группа Астра | 1,711 | 1.26% |
| Adobe Systems | 1,571 | 1.15% |
| Arcserve | 1,538 | 1.13% |
| АРОС | 1,498 | 1.10% |
| Нанософт Разработка | 1,382 | 1.02% |
| Aspose Pty Ltd. | 1,375 | 1.01% |
| SolarWinds | 1,348 | 0.99% |
| Telerik | 1,275 | 0.94% |
| НТП Трубопровод | 1,224 | 0.90% |
| CSoft Development | 1,099 | 0.81% |
| DIRECTUM | 1,087 | 0.80% |
| АСКОН | 920 | 0.68% |
| Palo Alto Networks, Inc. | 897 | 0.66% |
| Киберпротект | 894 | 0.66% |
| НТЦ «АПМ» | 894 | 0.66% |
| С-Терра СиЭсПи | 868 | 0.64% |
| EMS | 802 | 0.59% |
| Аладдин Р.Д. | 797 | 0.59% |
| ORPALIS | 787 | 0.58% |
| TechSmith Corporation | 785 | 0.58% |
| Faronics Corporation | 768 | 0.56% |
| Гранд | 755 | 0.55% |
| MicroWorld Technologies Inc. | 722 | 0.53% |
| Clearswift Ltd. | 709 | 0.52% |
| Код безопасности | 709 | 0.52% |
| Pointdev | 689 | 0.51% |
| NortonLifeLock | 650 | 0.48% |
| КриптоПро | 631 | 0.46% |
| IMSI/Design, LLC | 612 | 0.45% |
| EgoSecure | 607 | 0.45% |
| IPKozhemyakin | 589 | 0.43% |
| Norman | 588 | 0.43% |
| Панорама КБ | 587 | 0.43% |
| O&amp;O Software GmbH | 580 | 0.43% |
| Boris FX | 579 | 0.43% |
| Autodesk | 575 | 0.42% |
| AdRem Software | 572 | 0.42% |
| SWiSHzone.com Pty | 538 | 0.40% |
| НПО «Эшелон» | 524 | 0.39% |

## 5. Prices, availability and promotions

**80,269 prices are zero (59.00%); 55,771 are positive (41.00%); none are missing or negative.** Treat zero as a missing usable price / “price on request” proxy, not free inventory: the feed has no explicit “price on request” flag. Software has 79,951 zero prices; electronics 318. All prices use `RUR`; currency rate is 1.

| Price population (RUR) | Min | Median | p90 | p99 | Max |
| --- | --- | --- | --- | --- | --- |
| All offers | 0 | 0 | 272,964.15 | 3,762,516 | 15,000,000 |
| Positive only | 1 | 63,100 | 836,389 | 6,388,734 | 15,000,000 |
| Positive software | 1 | 91,447 | 1,003,276.1 | 6,795,237.78 | 15,000,000 |
| Positive electronics | 28 | 8,914 | 74,353.2 | 640,146.2 | 8,017,840 |

| Price / available flag | true | false |
| --- | --- | --- |
| Zero | 0 | 80,269 |
| Positive | 44,601 | 11,170 |

`oldprice` exists on **80,301 offers (59.03%)**, but **80,269 values are zero**. **Only 32 offers (0.024%) have a positive old price**, and all 32 satisfy `oldprice > price > 0`. `sales_notes` exists on **28,096 offers (20.65%)**; every value is a quantity condition beginning `Кол-во от …`, not a sale label (e.g. `Кол-во от 1 до 1 шт.`: 4,108 offers). A bounded keyword check (`акци…`, `скидк…`, `распрод…`, `promo…`, `sale…` at a word start) finds 465 names, 0 parameter-name offers and 0 parameter-value offers with promo-like text. This is a lexical signal, not a discount flag; the root `Распродажа` has zero offers.

## 6. Text and useful parameters

| Field length (Unicode characters) | Min | Median | p90 | p99 | Max | Mean |
| --- | --- | --- | --- | --- | --- | --- |
| name | 9 | 102 | 118 | 119 | 119 | 93.19 |
| description (including empty) | 0 | 91 | 137 | 259 | 2,695 | 94.97 |

Names are always nonempty but only **89,632 are distinct** (46,408 repeated-name occurrences beyond the first). **7,786 names have length 119**, the observed maximum; many end mid-phrase, so names appear export-truncated. Descriptions are present in every offer, **1,412 are empty**, and only **16,088 distinct description strings** exist. **120,471 (88.56%)** contain the `•` separator: these are usually compact licence/configuration attributes, not rich product explanations. Example: `Срок действия: 12 мес. • Тип лицензии: подписка` coexist with hardware summaries such as `8 ГБ DDR4 • HDD 1 ТБ`.

Language estimate is a **script-count heuristic**, not semantic language detection: compare Russian Cyrillic letters with A–Z letters after XML decoding. RU/EN branding and technical terms make mixed text common.

| Description script / language proxy | Offers | Share |
| --- | --- | --- |
| RU_dominant_mixed | 53,198 | 39.10% |
| Cyrillic_only | 78,210 | 57.49% |
| Latin_dominant_mixed | 2,940 | 2.16% |
| no_letters | 1,412 | 1.04% |
| Latin_only | 280 | 0.21% |

**0 descriptions contain HTML tags; 0 have nested XML children**; **1,043 (0.77%) retain entity-looking text**, such as `&amp;`, after XML decoding. Entity decoding and whitespace normalisation are useful; a heavy HTML extractor is unnecessary for this snapshot. Latin-only text is not automatically English prose; mixed descriptions often contain CPU/OS names.

Top 50 parameter names, counted once per offer even when repeated. “Meaningful” excludes empty values and `другое или отсутствует`, `не определено`, `не определен`, `не определена`, `не указано` (case-insensitive). Presence alone overstates usefulness: `Компоненты пакетов` occurs in 127,828 offers but supplies no meaningful value.

| Parameter | Offers | Coverage | Meaningful offers |
| --- | --- | --- | --- |
| Тип продукта | 136,040 | 100.00% | 136,040 |
| Тип поставки | 136,040 | 100.00% | 136,040 |
| Версия | 127,828 | 93.96% | 2,129 |
| Совместимая архитектура/платформа | 127,828 | 93.96% | 1,029 |
| Способ доставки | 127,828 | 93.96% | 127,828 |
| Номер записи в реестре отечественного ПО | 127,828 | 93.96% | 1,208 |
| Компоненты пакетов | 127,828 | 93.96% | 0 |
| Лицензионная программа | 127,828 | 93.96% | 1,863 |
| Модель лицензирования | 127,828 | 93.96% | 298 |
| Пользователь | 127,828 | 93.96% | 21,413 |
| Сертификаты и стандарты | 127,828 | 93.96% | 1,108 |
| Срок действия | 126,968 | 93.33% | 84,808 |
| Тип лицензии | 111,470 | 81.94% | 111,470 |
| Тип организации | 87,549 | 64.36% | 87,549 |
| К-во пользователей до | 21,996 | 16.17% | 21,996 |
| Язык интерфейса | 15,094 | 11.10% | 15,094 |
| Назначение | 6,351 | 4.67% | 6,348 |
| К-во узлов | 5,835 | 4.29% | 5,835 |
| Товар для геймеров | 3,216 | 2.36% | 3,216 |
| Центр управления | 3,035 | 2.23% | 3,035 |
| Срок техподдержки | 1,444 | 1.06% | 1,444 |
| Тип техподдержки | 1,429 | 1.05% | 1,429 |
| Особенности | 1,050 | 0.77% | 832 |
| Тип устройства | 951 | 0.70% | 903 |
| Цвет корпуса | 947 | 0.70% | 838 |
| Форм-фактор | 895 | 0.66% | 879 |
| Интерфейс | 744 | 0.55% | 744 |
| Цвет | 684 | 0.50% | 651 |
| Форма сигнала | 625 | 0.46% | 473 |
| Тип памяти | 624 | 0.46% | 601 |
| Размер организации | 608 | 0.45% | 608 |
| Протоколы Wi-Fi | 537 | 0.39% | 537 |
| Тип товара | 522 | 0.38% | 511 |
| Производитель принтера | 522 | 0.38% | 442 |
| Выходной разъем | 505 | 0.37% | 505 |
| Тип ИБП | 478 | 0.35% | 475 |
| Размещение | 478 | 0.35% | 471 |
| Вход питания | 478 | 0.35% | 466 |
| Количество выходов | 478 | 0.35% | 478 |
| Совместимая батарея | 478 | 0.35% | 12 |
| Тип батареи | 477 | 0.35% | 274 |
| Семейство | 474 | 0.35% | 474 |
| Эффективная мощность | 471 | 0.35% | 471 |
| Выходная мощность | 469 | 0.34% | 469 |
| Номинальное выходное напряжение | 463 | 0.34% | 463 |
| Тип датчика | 453 | 0.33% | 332 |
| Тип клавиш клавиатуры | 453 | 0.33% | 111 |
| Тип | 432 | 0.32% | 429 |
| Уровень коммутатора | 415 | 0.31% | 227 |
| Возможности | 415 | 0.31% | 229 |

Useful software facets are licence type, term, renewal/support, organisation type, seats/nodes and language. Hardware has much sparser parameters; retain units and repeated values (e.g. `unit="ГГц"`, `unit="ГБ"`, multiple interfaces). `param_details.csv` gives type-specific coverage and top values for all 387 names.

| Name pattern (overlapping regex counts) | Offers | Share |
| --- | --- | --- |
| licence | 70,592 | 51.89% |
| term | 63,017 | 46.32% |
| edition | 39,577 | 29.09% |
| renewal | 15,189 | 11.17% |
| subscription | 17,181 | 12.63% |
| support | 25,476 | 18.73% |
| seats_devices | 22,260 | 16.36% |

Typical variant dimensions: `лицензия на 1 год` vs perpetual; 5/10/50 users or devices; `Standard`/`Enterprise`; commercial/academic organisation; new licence/renewal/support; volume tiers. For example, Kaspersky Small Office Security varies seats and term; Astra uses edition/platform and support certificates; Dr.Web Desktop Security Suite expands to 2,952 SKUs. Identical/truncated names can conceal distinct parameters and prices.

## 7. Search checks

Baseline: literal, contiguous **Unicode `casefold()` substring** in `name`, then in `name + "\n" + description`; no tokenisation, transliteration, spelling correction, category/vendor/param expansion, availability filtering or ranking. **First five means XML order**, not relevance. All counts include unavailable SKUs. Full first-five records with IDs, unshortened names, types and clickable URLs are in [search_first_five.md](derived/search_first_five.md); machine-readable results are in [search_checks.json](derived/search_checks.json).

**Target membership:** none of the ten target URLs or paths equals an offer’s `<url>` (**0/10**). Membership below is inferred from the exact product-name category and its `group_id`, or from the supplied vendor/category scope. The feed cannot independently verify a canonical product-page route. `/webinar/` does exist as a `vendorUrl` (3 offers); `/cyberprotect/` exists as a vendor path (894 offers), but the category filter URL is absent. Other target product paths do not occur in offer/vendor URL fields.

| Query | Supplied target path | Inferred grouping / membership | SKUs |
| --- | --- | --- | --- |
| astra linux | /astralinux/astra-linux-special-edition/ | 121231 — Astra Linux Special Edition | 803 |
| Microsoft Office для дома и бизнеса | /microsoft/microsoft-office-dlya-doma-i-biznesa-2024/ | 391338 — Microsoft Office 2024 для дома и бизнеса | 1 |
| kaspersky small office security | /kaspersky/kaspersky-small-office-security/ | 3761 — Kaspersky Small Office Security | 31 |
| крипто про csp 5.0 | /kripto-pro/cryptopro-csp/ | 22268 — Программа КриптоПро CSP 5.0 (contains 4.0 SKUs too) | 42 |
| anydesk | /anydesk/anydesk/ | 306539 — AnyDesk | 11 |
| кибер бэкап | /cyberprotect/?filter%5Bcategory%5D%5B%5D=1033 | Vendor /cyberprotect/ + category 1033 subtree: 173614:48; 173615:450; 442025:6; 444870:56 | 560 |
| сканер-вс | /npo-echelon/eshelon-skaner-vs/ | 46421 — Эшелон «СКАНЕР-ВС» | 472 |
| мтс | /webinar/ | Vendor /webinar/: 414326, 447242, 447243 (one SKU each) | 3 |
| max patrol | /positive-technologies/maxpatrol-endpoint-protection-platform/ | 437421 — MaxPatrol Endpoint Protection Platform | 6 |
| 365 | /microsoft/microsoft-365-for-family/ | 165034 — Microsoft 365 Family (для семьи) | 1 |

All **1,930 target-associated offers**, with complete fields/parameters and `target_queries`, are in [target_offers.jsonl](derived/target_offers.jsonl); `products.csv` also contains every member under the keys above. The Cyber Backup target is a category, not one product: its scope even contains offer 536461, `Хранение данных в ДЦ Киберпротект (лицензия),`. The MTS target is a vendor landing page. Group names do not guarantee version purity: CryptoPro’s “5.0” group includes “4.0”.

| Query | Name count | Name+description count | First five IDs: name / name+description |
| --- | --- | --- | --- |
| astra linux | 609 | 1,081 | 365830, 365831, 365879, 365880, 365884 |
| Microsoft Office для дома и бизнеса | 1 | 1 | 473582 |
| kaspersky small office security | 43 | 43 | 248970, 248971, 248972, 311065, 311066 |
| крипто про csp 5.0 | 0 | 0 | — |
| anydesk | 11 | 11 | 402265, 402266, 402267, 404142, 404143 |
| кибер бэкап | 559 | 559 | 418697, 418698, 419096, 419181, 419184 |
| сканер-вс | 472 | 472 | 486957, 486958, 486959, 486960, 486961 |
| мтс | 3 | 3 | 535950, 541589, 541591 |
| max patrol | 0 | 0 | — |
| 365 | 1,184 | 1,188 | 103886, 103968, 103992, 104061, 104204 |
| сервер | 3,958 | 4,007 | 19276, 19277, 40984, 40985, 49091 |
| ноутбук | 77 | 181 | 125344, 170339, 254677, 257778, 432851 |
| антивирус | 594 | 594 | 536399, 536400, 536401, 536402, 536403 |
| офис | 519 | 649 | 331177, 359665, 359666, 359667, 359668 |
| винда | 0 | 0 | — |
| антивирь | 0 | 0 | — |
| мдаемон | 0 | 0 | — |
| астра линукс | 0 | 0 | — |

A single ID list means both fields return the same first five; fewer than five means that is the full result set.

| Query | Why the baseline succeeds/fails |
| --- | --- |
| astra linux | Finds 518/803 target SKUs; 285 use names such as ALSE. First five are CryptoPro support for Astra, not the OS. Descriptions add compatible software and increase noise (609 → 1,081). |
| Microsoft Office для дома и бизнеса | Exact phrase finds the single intended 2024 SKU (473582); succeeds for this wording. |
| kaspersky small office security | Finds all 31 target SKUs plus 12 subscription-product SKUs; first five are on target, but grouping is needed. |
| крипто про csp 5.0 | Zero: brand is concatenated КриптоПро; names also insert “версии” before the number. Requires brand alias + token/attribute matching; preserve requested version. |
| anydesk | All 11 hits belong to the target; succeeds lexically, but returns licence variants as separate results. |
| кибер бэкап | Finds 559/560 category-scope SKUs; the remaining item is storage service 536461. Literal spacing works, but the target is a category spanning four groups. |
| сканер-вс | All 472 target SKUs match; casefold handles uppercase СКАНЕР-ВС. Hundreds of licence tiers overwhelm a SKU-level result page. |
| мтс | All three MTS Link offers match; names retain “МТС Линк (Webinar Group)” and URL vendor remains /webinar/. Rename/legacy aliases are explicit in the data. |
| max patrol | Zero because names use MaxPatrol without a space; concatenation-aware aliasing recovers the six target SKUs. |
| 365 | Finds the intended one SKU, but among 1,184/1,188 hits. First five are Dynamics 365, not Microsoft 365 Family; 3/7 hits are electronics. Short numeric tokens require product-family priors and whole-token handling. |
| сервер | Name hits: 3,933 software + 25 electronics (99.37% software). Name+description: 3,933 + 74. First five are DocsVision/Nintex/Pcounter software. Route bare server intent to complete hardware categories, with an option to refine; retain explicit “server licence” intent. |
| ноутбук | 77/181 hits, all electronics. First five are laptops, but later matches include accessories/compatibility; the actual laptop category has 49 SKUs. Prefer the category over raw word matches. |
| антивирус | 594 hits, all software; first five are Softline Universe OS+office+antivirus bundles. Misses product names that use Security instead of антивирус; use category expansion. |
| офис | 519/649 hits: 516 software plus 3/133 electronics. First five are Фрегат/Directum-МойОфис integrations; Latin Office is not matched. Needs офис ↔ Office aliases and intent disambiguation. |
| винда | Zero; slang alias should map to Windows. Names containing Windows exist (2,332), but also include software compatible with Windows, so OS intent still matters. |
| антивирь | Zero; colloquial alias should map to antivirus intent/category, not merely inject one literal spelling. |
| мдаемон | Zero; feed uses Latin MDaemon (510 name hits). Needs a Cyrillic phonetic/transliteration alias, not a no-results fallback. |
| астра линукс | Zero; feed uses Astra Linux or ALSE. Needs Cyrillic/Latin brand and product aliases plus the explicit product-group mapping. |

## 8. Derived files, reproducibility and checks

| File | Rows / purpose |
| --- | --- |
| [categories.csv](derived/categories.csv) | 9,311; id,parent_id,name,depth,path,offers; subtree counts include the group leaf |
| [vendors.csv](derived/vendors.csv) | 1,232; vendor,offers; descending count |
| [params.csv](derived/params.csv) | 387; param,offers; offer-level coverage, descending count |
| [products.csv](derived/products.csv) | 136,040; one row per offer, requested columns; category_path follows original categoryId |
| [sample_offers.jsonl](derived/sample_offers.jsonl) | 300 distinct offers: 215 software + 85 electronics; all 47 populated roots; 19 server-family offers |
| [target_offers.jsonl](derived/target_offers.jsonl) | 1,930; all inferred members of the ten target scopes, with full fields and params |
| [product_groups.csv](derived/product_groups.csv) | 12,538; product labels, group sizes, category/vendor and example ID/URL |
| [structure.csv](derived/structure.csv) | 35 paths; element/attribute occurrence counts and offer coverage |
| [category_counts.csv](derived/category_counts.csv) | 9,311; original direct/subtree counts, enriched subtree counts, group/type counts |
| [param_details.csv](derived/param_details.csv) | 387; meaningful/type-specific coverage and top values |
| [search_first_five.md](derived/search_first_five.md), [search_checks.json](derived/search_checks.json) | 18 queries × 2 fields; counts and first-five full records; ten target mappings |
| [profile_stats.json](derived/profile_stats.json), [example_offers.json](derived/example_offers.json) | Aggregate measurements and complete XML examples |

**Necessary deviation:** exactly 300 representative records cannot also contain all 1,930 target offers. The sample is exactly 300; the separate target file is exhaustive. Sampling uses deterministic seed `20261125`, up to 20 records per target scope, explicit server strata, then round-robin sampling across roots. It is intentionally stratified, not a prevalence estimate. Small target groups are fully included; large ones are represented. No commits were made.

Reproduce from this directory (all writes remain here):

```sh
export UV_CACHE_DIR=$PWD/.uv-cache
uv run --no-project --with lxml python profile_feed.py
uv run --no-project --with lxml python render_profile.py
uv run --no-project --with lxml python validate_profile.py
```

**Validation: PASS — 136,040 source rows, 9,311 categories, 1,232 vendors, 387 parameters, 12,538 groups, 35 schema paths, 36 search checks, 10 target scopes, 1,930 target records, 300 sample records, two XML examples and ten implication bullets.** The full output is recorded in [validation.json](derived/validation.json): parsed row counts, unique IDs, root/vendor totals, group mappings, sample/target membership, full source-to-CSV field comparison and independent recomputation of all 36 search counts/first-five lists. Limitations: inferred canonical-page membership; conservative hardware grouping; heuristic language labels; unverified zero-price semantics; one dated snapshot. The catalogue cannot reproduce or explain the live site’s 414-result ranking algorithm.

## Implications for a smart search

- **Collapse software SKUs by `group_id` before ranking.** Keep term, seats, edition, availability and price as selectable variants; do not let one 2,952-SKU product occupy the result page.

- **Build product documents from the product leaf, vendor, functional category and variant text/params.** This recovers ALSE variants and avoids relying on 119-character truncated names or repetitive descriptions.

- **Use `Тип продукта` plus the category tree for hardware/software intent.** A bare «сервер» should prioritise the 22 complete server offers; explicit server-software queries should keep software candidates.

- **Separate products from accessories and services.** Server chassis, support certificates and laptop accessories must not outrank a requested complete device or licence; split misnamed branches by actual children.

- **Add brand, rename and transliteration aliases.** Include Крипто Про ↔ КриптоПро, Max Patrol ↔ MaxPatrol, Астра Линукс ↔ Astra Linux ↔ ALSE, мдаемон ↔ MDaemon, and МТС Линк ↔ Webinar.

- **Add intent-aware colloquial aliases and category expansion.** Map винда to Windows OS, антивирь to antivirus, and офис to Office/office suites; compatibility text alone is weak evidence.

- **Treat short numbers and versions as structured evidence.** “365” needs product-family ranking, while CSP 5.0 must not silently select 4.0 from the same group; parse edition, year, seat count and licence term separately.

- **Preserve unknown prices and availability independently.** Zero is not a free offer; meaningful discounts are the 32 positive oldprice comparisons, and sales_notes expresses quantity conditions.

- **Clean and normalise without discarding raw evidence.** Decode residual entities, normalise whitespace/script aliases, preserve parameter units/multiple values, and turn placeholder values into missing facets.

- **Evaluate at both product and category levels.** Use the ten supplied targets and eight stress queries, full target membership, hardware intent and variant recall; exact target routes require a separately supplied canonical URL map.

