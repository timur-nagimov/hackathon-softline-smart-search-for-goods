# Complete-router source evidence

`search.router_scope.router_evidence(product: Product) -> dict` is a pure public helper.
It returns detached JSON values with the same keys and reason codes on every call:

```python
{"complete": True, "evidence": [{"field": "name", "value": "…", "reason": ""}],
 "exclusions": []}
```

`complete=False` means the supplied source does not confirm a complete physical router.
Callers use `complete` for scope membership and evidence for diagnosis. The helper does
not remove products, assert availability, prove query relevance or check compatibility.
Exact component searches must still retrieve components. T-1436 owns query understanding,
ranking/FTS/API integration and complete current-feed coverage verification.

## Source inputs and gates

Pass original catalogue `Product`/`Variant` objects, including ordered, repeated SKU
parameters. Do not replace the original title with a query, category label or generated
description. A positive verdict requires all of the following:

- `Product.product_type` explicitly normalizes to `электроника`.
- Every supplied Product/SKU title has an explicit router noun: English `router` or
  Russian `маршрутизатор`/`роутер`. Vendor/model prefixes are allowed; there is no vendor
  allowlist. Descriptions and router category membership cannot supply a missing noun.
- A router functional leaf or an explicit router device-type parameter corroborates the
  title. Only `category_path[-1]` counts; router ancestors and numeric IDs prove nothing.
- No supplied type, delivery, device-type, model, title or functional leaf conflicts.
  Unknown supplied values also leave completeness unconfirmed.

Every `Variant.name` and original `Variant.raw_fields["fields"]["name"]` entry is checked.
All titles must agree after Unicode/case/punctuation normalization, including model numbers.
Recognizing a harmless feature clause does not relax this agreement or rewrite evidence.
Availability, price, descriptions, WAN protocols and compatible-device mentions are not
complete-device identity evidence.

The helper reads these SKU parameters from **`Variant.params`**, each shaped as
`{name: str, value: str, unit: str | None}`. Names and values are normalized for matching;
units do not participate. Repeated entries are checked individually.

| Parameter name | Accepted evidence |
| --- | --- |
| `Тип продукта` | Exactly `электроника`; another or empty value conflicts |
| `Тип поставки` | Exactly `физическая`; another or empty value is unconfirmed |
| `Тип устройства`, `Тип оборудования`, `Тип`, `device type` | A complete router kind, including `беспроводной маршрутизатор`, `Маршрутизатор Wi-Fi`, `Wireless router` and `Router Wi-Fi` |
| `Модель`, `Модель устройства`, `model` | Nonempty value occurring as a whole normalized span in that SKU's title |

Existing router kind forms include router/routers, маршрутизатор/маршрутизаторы,
роутер/роутеры with known Wi-Fi, wired, wireless, VPN and cellular modifiers. Singular
device types also accept `беспроводной`/`проводной` or `wireless`/`wired` before the noun,
and Wi-Fi after it. Values must match the whole supported form: `Wi-Fi`, an arbitrary
device label, `router compatible` or `router module` cannot corroborate identity.

Missing optional SKU parameters may be supported by Product type and functional leaf;
a missing Product type never is. A missing category path or the broad leaf
`Сетевое оборудование` needs an explicit router device-type parameter. Unknown or
conflicting supplied leaves cannot be overridden by that parameter. Functional leaves
retain their existing router-category grammar; accepting a singular device-type spelling
does not automatically add it as an accepted leaf. `Способ доставки`, other parameters,
and arbitrary `Product.raw_fields` contents do not replace the fields above.

## Title boundaries and recall limits

Accessory, option, chassis, service, licence/software and other-device identities take
precedence over router words. This includes activation keys, care packs/SmartNet, memory
upgrades, PoE injectors, cases, repeaters, printers, laptops, notebooks and storage.
Standalone SFP/DRAM/NIM/HWIC/EHWIC/WIC/AIM/PVDM labels also leave the title unconfirmed;
hyphenated router model suffixes such as `ER-X-SFP` are preserved.

The following narrow descriptive clauses after a router noun do not count as accessory
or incidental identity:

- `с поддержкой Wi-Fi6`, `with Wi-Fi 7 support`, `with support for Wi-Fi6` and the
  corresponding Wi-Fi forms (optionally versions 4–7 or E suffix).
- Terminal home-use text: `для дома`, `для дома и офиса`, `for home`, `for home use`.
- Whole parenthesized antenna or bundle counts: `(антенны 4 шт)`, `(3 внешние антенны)`,
  `(4 external antennas)`, `(комплект 3 шт)`, `(bundle of 2)`, `(2-pack)`.

These clauses supply no positive identity or corroboration by themselves. Support/service
words elsewhere, an antenna sold separately, a mounting kit, or additional negative text
inside or outside parentheses still leave completeness unconfirmed. Other for/compatible
references remain unconfirmed. Category leaves receive no descriptive-clause exceptions.

This is a conservative source predicate, not a general networking taxonomy or accessory
language model. Unfamiliar leaves, nounless router-leaf products, mixed modem/router
identities and unrecognized descriptive phrasing can remain false. Standalone module
labels can also reject specifications embedded in titles. Do not force ambiguous rows
true or report full-catalogue recall from the retained title witness alone; the consumer
must verify scope against its actual source snapshot.

## Evidence and reasons

Each entry identifies an exact input field, its original string value and an optional
reason. `exclusions` contains unique machine-readable codes in encounter order. These
codes are diagnostic metadata, not localized customer explanations.

| Code | Meaning |
| --- | --- |
| `type_unconfirmed` | Product type is missing, unknown or not electronics |
| `type_conflict` | A supplied SKU product-type parameter is not electronics |
| `delivery_unconfirmed` | A supplied delivery-type parameter is not physical |
| `device_type_unconfirmed` | A supplied device-type parameter is unknown or not a router |
| `model_unconfirmed` | An explicit model parameter is absent from the original SKU title |
| `accessory_or_service` | Component, option, software or service identity evidence |
| `other_device_identity` | Another device identity appears in a title |
| `incidental_router_reference` | The title describes a for/compatible relationship |
| `router_identity_missing` | A supplied complete title has no explicit router identity |
| `source_identity_conflict` | Original Product/SKU titles disagree |
| `category_conflict` | The functional leaf identifies another device |
| `category_unconfirmed` | A supplied functional leaf is unfamiliar/unconfirmed |
| `router_kind_unconfirmed` | Neither functional leaf nor device-type param corroborates router |

Calls do not mutate source fields, cache mutable Product objects, read files, access the
network or retain output aliases. Mutating returned evidence does not affect later calls.

## Retained source and verification

[router-scope-source.json](router-scope-source.json) is the unchanged original source-only
XML title inventory from commit `4348fb85b44ba7ff01519339e203943f3085db18`, original path
`docs/qa/2026-11-26-1636/router-source-witness.json`. Its pinned size is **283063 bytes**,
SHA-256 `9cde5d0a13a7df84533724c5c130d1ced05bcd83db8407ee3412ce34dffe0f7c`;
the recorded feed SHA is
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.

Tests preserve every historical classification: **145 positive and 21 negative** rows,
including the S-Terra keys, VAS DPI options, ZyXEL modem and modules 473262/473263.
They reconstruct derived Product wrappers using recorded title, URL, SKU, stock,
categories and **all recorded parameters**. Vendor is absent, prices remain unknown,
and unrecorded parameter units are `None`; these wrappers are not full parser output.
The versioned feed sample provides actual `parse_feed()` output for genuine router
TL-MR3020 SKU84937 and other-product controls. Newly authored RU/EN boundary examples
and their parsed XML feed are explicitly synthetic; they are not catalogue evidence
or changes to frozen evaluation labels.

Run focused verification and the full offline project check:

```sh
uv run --offline --no-sync pytest -q tests/test_router_scope.py
bash scripts/check.sh
```

Historical T-1379 submission/check reports remain in agflow. These helper tests establish
source decisions and interface stability; they do not certify current-feed completeness,
search relevance, full-catalogue recall or HTTP/FTS behavior.
