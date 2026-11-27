# Synthetic profiles in the demo API

`GET /search?q=<same query>&context=<profile_id>` optionally applies the existing
[`apply_context` contract](context-contract.md) to the completed smart-search
response. This bounded implementation uses direct API demonstration; no browser
selector or web assets were changed. The request parameter for the search text
remains `q`.

The default is **«Без контекста»**: omit `context` entirely. The response then
follows the original assembly path, with no context fields and no context-engine
call. An empty `context=` is an invalid ID, not a default selection.

| Profile ID | Fictional procurement preferences |
| --- | --- |
| `smallwindowsbusiness` | Windows, 10 users |
| `linuxprocurement` | Linux, 25 users |
| `manageddevices` | 50 devices |

The profiles come from the provided `data/demo_context_profiles.json`, a JSON array.
`create_app(context_profiles_path=...)` may select another local file for tests or
deployment; relative paths use `search.project_path`, independently of cwd.
The registry is read once during application startup and stays pinned for that
application lifetime. File edits require a new application instance.

For an already running demo, the first three requests compare identical `q`;
the fourth checks explicit query override:

```text
/search?q=антивирус
/search?q=антивирус&context=smallwindowsbusiness
/search?q=антивирус&context=linuxprocurement
/search?q=антивирус%20на%20Linux%20на%2025%20пользователей&context=smallwindowsbusiness
```

Profile responses include `context.notice` with the exact label
**«Демонстрационный профиль, синтетические данные»**, plus the engine's
`profile_id`, `label`, `synthetic: true`, `applied_preferences`,
`ignored_preferences` and `limits`. Each existing result and recommendation gets
`context_status`, `context_explanation` and selected-SKU `context_evidence` as
specified by the engine contract. Applied preferences were evaluated; they are not
an assertion of suitability or certified compatibility.

Explicit query constraints override profile preferences independently for OS,
users and devices. A profile only orders existing adjacent query-equivalent peers;
it does not retrieve candidates or select another SKU. Some queries therefore
retain their ordering. Missing selected-SKU evidence remains unknown; evidence
from a sibling SKU cannot confirm the displayed licence. Existing product/SKU
identity, price, URL, badge, relationship and source/date fields remain intact.
No customer history, click/order observations, popularity or uplift are inferred.

The integration calls `apply_context` exactly once after recommendations, selected
badges and catalogue metadata have been assembled. It does not cache profiles in
the original-query constraint cache or issue per-variant requests. When the separate
event-logging API phase is integrated, its event must be built **after this step**
from the same post-context response that the endpoint returns.

| Request/data problem | Response |
| --- | --- |
| Unknown profile ID, including empty or wrong-case ID | 404 with explicit Russian diagnostic |
| Unreadable/malformed registry, non-array/empty array, invalid or duplicate IDs | 503 on profile requests; default searches stay usable |
| Selected profile violates the engine's schema, including nonsynthetic/history fields | 503 with explicit synthetic-data diagnostic |
| `mode=site` together with any `context` | 400; cached website observations cannot be personalized |
| Query parameter violates existing text bounds/control-character validation | 422 |

File structure/ID checks belong to registry loading. Profile preference/schema
validation remains exclusively in the context engine when a profile is selected;
the API does not duplicate that validator. Broken optional data never silently
becomes a no-context response. No profile registry or request writes are persisted.

Run the focused real HTTP controls without a listener or network acquisition:

```bash
uv run --offline --no-sync pytest -q tests/test_api_context.py
```

The dedicated controls use five explicitly synthetic products plus five genuine
fixture product families for real recommendation assembly. They exercise same-query
profiles/default, explicit and partial overrides, invalid profile/file diagnostics,
concurrent switches, file pinning/cwd independence, exact-once post-assembly use,
catalogue/response nonmutation, sibling-SKU unknown/conflict and the actual selected
variant endpoint. They do not measure full-feed quality or latency.

This is a bounded branch checkpoint, not final acceptance. The base checkout lacks
the completed API phases from T-1398/T-1221/T-1233/T-1291; their fixes must survive
authorized final integration. The final reviewed T-1216/T-1205/T-1252/T-1397 gates,
actual API/browser rapid-switch and keyboard/IME acceptance, canonical
`scripts/check.sh`, any required 466-query dev validation, native/publication and
runtime-verified independent other-vendor review remain required. This phase does
not run or claim those gates, merge main or submit for publication. The additive
interface is documented here pending formally assigned architecture/UI integration.
