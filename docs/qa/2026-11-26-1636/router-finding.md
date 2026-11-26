# Router category observation, 2026-11-26

Observed through actual `bash scripts/demo.sh` on runtime main `8803f7f` with
the independently verified full catalogue (12538 products/136040 variants).
No application or fixture modifications were made.

1. Install with `bash scripts/install.sh`, supply the full index, and run
   `bash scripts/demo.sh`.
2. Enter `маршрутизатор` and submit.
3. The query has `intent: unknown`, no category entity, and the first four
   results are all marked `relevant: true` in `По тексту`. Positions two and
   three are expansion modules for routers, rather than complete routers.

| Position | Genuine SKU | Displayed identity |
| --- | --- | --- |
| 1 | 85003 | ZyXEL Модем P 791R v2 Маршрутизатор SHDSL.bis с резервированием связи |
| 2 | 473263 | Модуль расширения 4x1Гб SFP, для маршрутизаторов серии SFN1800R/2800R |
| 3 | 473262 | Модуль расширения 4x1Гб RJ45, для маршрутизаторов серии SFN1800R/2800R |
| 4 | 84628 | VoIP-шлюз D-LINK DVG-5008SG |

See [actual UI screen](live-70-novel-35.png) and the corresponding `query`
entry in [the captured real response](live-observations.json). The transparent
observer records the JSON actually parsed by the UI and returns it unchanged.

[Independent XML inventory](router-source-witness.json), produced by
[the source-only stream](inspect_router_source.py), verifies the two module
identities directly. It finds 166 source title matches, including nine
available complete `3G/LTE-роутер` products in the original
`Сетевое оборудование > 3G/LTE-роутеры` category:
84937,371481,372541,424281,462209,490422,535738,535739,535745.
This inventory is a direct feed witness, not an expected result list derived
from search or the semantic classifier. Feed SHA256 is independently verified
as `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.

SPEC F2 requires hardware-category intent and §0 requires actual equipment
rather than incidental product mentions. The shopper should receive complete
routers as relevant category matches; modules can be separately explained
complements. The exact module title must remain retrievable.

Deduplication: current open T1107 covers vendor-prefixed complete **switches**
and explicitly excludes taxonomy expansion. T1189 preserves explicit vendors;
T1144 audits literal/corrected identity and SQLite syntax boundaries. Neither
owns a router category. Board search for `маршрутизатор` returned no task;
`router` returned unrelated new feature tasks T1195–98. Check the saved final
board before turning this into a new fix task.
