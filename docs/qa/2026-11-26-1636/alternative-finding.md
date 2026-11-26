# Missing Office edition alternatives, 2026-11-26

Interaction on main `8803f7f` after T1153: preserving an absent year/edition
correctly prevents a contradictory strict match, but also removes useful
family alternatives required by SPEC F4.

1. Run `bash scripts/demo.sh` and search `Microsoft Office 2024 для дома и бизнеса`.
   The sourced МойОфис and Р7-Офис alternatives appear.
2. Change only the year to `2021` and submit.
3. The requested identity is correctly reported absent. No alternatives or
   complements appear: the full catalogue displays ten unrelated fallback
   products beginning Отдел Кадров Плюс and Клиент Плюс. The existing Office
   family alternatives disappear exactly when an alternative is needed.

The full-catalogue [actual demo screen](refresh-06.png) ends after its ten
fallback cards; the valid-year control is [refresh-05.png](refresh-05.png).
The independently reproduced [public API controls](alternative-interaction.json)
use the genuine committed fixture and show:

| Request | MyOffice/R7 alternative cards | Strict identity behavior |
| --- | --- | --- |
| microsoft office | both | available family search |
| Microsoft Office 2024 для дома и бизнеса | both | matching available identity |
| Microsoft Office 2021 для дома и бизнеса | neither; recommendations empty | correct unavailable identity guard |

The fix should keep unavailable identity and year constraints. Suitable sourced
family alternatives need their own relation evidence and caveats, without
claiming a different year is a strict match or its SKU satisfies the request.
The finding does not authorize mapping an arbitrary unknown plan to a known one.

Existing T1188 (merged) preserves purchase-clause alternatives for supplied
absent-source families; this observation is a different identity/year
interaction. T1125 audits SKU suitability, T1184 shopper metadata, T1189 hardware
vendors, T1190 selected discounts, and T1155–57 final measured reports. No open
task owns this recommendation loss; the final board is saved beside this note.
