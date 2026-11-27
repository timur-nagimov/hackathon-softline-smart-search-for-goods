# Synthetic profiles in the demo API

`GET /search?q=<same query>&context=<profile_id>` optionally applies the existing
[`apply_context` contract](context-contract.md) to the completed smart-search
response. The web search page has no profile selector yet (T-1598), so its search
box, keyboard and IME handling are unchanged. The request parameter for the search
text remains `q`.

The default is **«Без контекста»**: omit `context` entirely. The response then
follows the original assembly path, with no context fields and no context-engine
call. An empty `context=` is an invalid ID, not a default selection.

## One registry

The profiles are the agent's synthetic B2B profiles (SPEC F9.7):
`knowledge/agent_profiles.yaml` is the single source. The agent page's switcher
(`GET /agent/profiles`), `agent_search(profile=...)` and `/search?context=` all read
it, so they share ids, labels and defaults.

| Profile ID | Label | Defaults applied by both |
| --- | --- | --- |
| `gov` | Госсектор / импортозамещение (синтетика) | none |
| `smb` | Малый бизнес (синтетика) | 10 users |
| `enterprise` | Крупная компания (синтетика) | 250 users |

`search.context.load_profiles(path=None)` maps each registry entry to an
`apply_context` profile: `id`, `label` and `synthetic: true` are copied, and the
profile's `defaults` become context preferences with the same meaning. `users` and
`devices` keep their names, and `os` becomes `preferred_os: [value]`. These are the
constraints the agent fills in through `apply_profile` when the query does not state
them, so `context.applied_preferences` on `/search` equals what the agent assumes.

The agent's ordering `preferences` (Russian vendors and families, registry and FSTEC
flags, seat ranges, lower price) stay agent-only. The context engine evaluates only
OS, users and devices of the selected SKU, so on `/search` the `gov` profile labels
and annotates the results but leaves their order unchanged. A default without context
semantics (for example `budget_rub`, `duration_months` or `license_type`) is not
dropped: selecting that profile fails with 503 until the context engine supports it.

The earlier Windows/Linux/devices demo scenarios (`smallwindowsbusiness`,
`linuxprocurement`, `manageddevices`) and their separate JSON registry are retired;
those ids now return 404.

`create_app(context_profiles_path=None)` reads the agent's registry. A path selects
another YAML file of the same shape for tests or deployment; relative paths use
`search.project_path`, independently of cwd. The registry is read once during
application startup and stays pinned for that application's lifetime. The agent
reads the same file per request, so restart the application after editing it to keep
the two views identical.

## Requests

For an already running demo, the first four requests compare identical `q`; the
fifth checks explicit query override:

```text
/search?q=антивирус
/search?q=антивирус&context=gov
/search?q=антивирус&context=smb
/search?q=антивирус&context=enterprise
/search?q=антивирус%20на%2025%20пользователей&context=enterprise
/agent/search?q=антивирус&profile=smb
```

Profile responses include `context.notice` with the exact label
**«Демонстрационный профиль, синтетические данные»**, plus the engine's
`profile_id`, the registry `label` (ending in «(синтетика)»), `synthetic: true`,
`applied_preferences`, `ignored_preferences` and `limits`. Each existing result and
recommendation gets `context_status`, `context_explanation` (naming the label) and
selected-SKU `context_evidence` as specified by the engine contract. Applied
preferences were evaluated; they are not an assertion of suitability or certified
compatibility.

Explicit query constraints override profile defaults independently for OS, users
and devices, in both places: `/search` lists them in `ignored_preferences` with
reason `explicit_query`, and the agent keeps the query's value and records no
synthetic assumption for it. The agent can also take a segment stated in the query
from its LLM parse. The rules behind `/search` do not parse segments, so there the
selected profile always applies.

A profile only orders existing adjacent query-equivalent peers; it does not retrieve
candidates or select another SKU. Some queries therefore retain their ordering.
Missing selected-SKU evidence remains unknown; evidence from a sibling SKU cannot
confirm the displayed licence. Existing product/SKU identity, price, URL, badge,
relationship and source/date fields remain intact. No customer history,
click/order observations, popularity or uplift are inferred.

The integration calls `apply_context` exactly once after recommendations, selected
badges and catalogue metadata have been assembled. It does not cache profiles in
the original-query constraint cache or issue per-variant requests. When the separate
event-logging API phase is integrated, its event must be built **after this step**
from the same post-context response that the endpoint returns.

## Errors

| Request/data problem | Response |
| --- | --- |
| Unknown profile ID, including empty, wrong-case or retired ID | 404 `Неизвестный демонстрационный профиль. Доступны: gov, smb, enterprise` (the pinned registry's ids, in file order) |
| Unreadable or malformed registry: not a nonempty mapping, an entry whose `id` differs from its key, no label, `synthetic` not `true`, or `defaults` missing or without `value` | 503 on profile requests; default searches stay usable |
| Selected profile's mapped values violate the engine's schema, such as a non-positive user count, an unknown OS or a default without context semantics | 503 with explicit synthetic-data diagnostic, for that profile only |
| `mode=site` together with any `context` | 400; cached website observations cannot be personalized |
| Query parameter violates existing text bounds/control-character validation | 422 |

Registry structure checks belong to `load_profiles`. Preference value validation
remains exclusively in the context engine when a profile is selected; the API does
not duplicate that validator. Broken optional data never silently becomes a
no-context response. No profile registry or request writes are persisted.

## Checks

Run the focused real HTTP controls without a listener or network acquisition:

```bash
uv run --offline --no-sync pytest -q tests/test_single_profile_registry.py tests/test_api_context.py
```

`tests/test_single_profile_registry.py` checks on the genuine fixture feed that
`/search?context=` and `/agent/search?profile=` apply the same defaults and labels
for every registry profile. It also checks that retired ids get a 404 listing the
valid ids, that the old registry file is gone and unreferenced, that searches
without a profile are unchanged, and that explicit query terms win in both places.
`tests/test_api_context.py` uses five explicitly synthetic products, plus five
genuine fixture product families for real recommendation assembly. It covers
same-query profiles and default, explicit and partial overrides, OS and device
defaults from a custom registry, and invalid profile and registry diagnostics. It
also covers concurrent switches, registry pinning, cwd independence, exactly-once
post-assembly use, catalogue and response nonmutation, sibling-SKU unknown/conflict
and the actual selected-variant endpoint. These tests do not measure full-feed
quality or latency, and they do not show a measured personalization uplift: the
profiles are fictional.

A web profile selector (T-1598) can list the profiles from `GET /agent/profiles`
(the same ids and labels). It must send the same `context` parameter, show the
`context.notice` and `context.label` next to the results, and discard responses
from an earlier query/profile pair, as the UI already does for queries.
