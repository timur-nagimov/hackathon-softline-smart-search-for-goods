# Agent router and rules floor

`search.agent.route` decides, before any LLM call, whether the rules pipeline or the agent
answers a query. It is deterministic and needs no provider: the same query, catalogue and
knowledge give the same route. `search.agent.loop.agent_search` calls it first; behind the
agent path a rules floor keeps what the rules found. Tasks: T-1696 (built), T-1748 (finished).

## Route

`route(query, understanding, record) -> Route` reads the query, the rules pipeline's
`understanding` (`search.rank.search`) and the rules' own task record (`parse_task` without a
provider). `Route` has `kind` (`SIMPLE` or `COMPLEX`), `reason`, `signs`, `recognised`,
`simple`, `note()` and `to_dict()`.

A query is **simple** when the rules recognised a product, family, category or vendor (typo,
keyboard-layout, transliteration, slang and alias corrections included) and no complexity
sign is present. The rules answer it and the agent makes no LLM call, whatever provider is
connected. Any sign makes it **complex**, and the agent answers it with the LLM:

| Sign | Meaning |
|---|---|
| `exclusion` | «кроме», «не», «без», «исключая» |
| `count` | a number of users or devices |
| `duration` | a licence term |
| `budget` | a budget or a price limit |
| `comparison` | «или», «vs», «сравни», «что лучше» |
| `task` | task wording: «нужно», «подберите», «защитить», «для офиса», «аналог», «вместо» |
| `absent` | a named product the catalogue lacks |
| `unknown` | the rules recognised no product, family, category or vendor |
| `leftover` | meaningful words left over after the recognised names (a platform, «продление»…) |

A sign written inside a recognised name ('Microsoft Office для дома и бизнеса',
'Dr.Web Security Space') belongs to that name and does not count.

## Trace

Every `agent_search` trace has one route note, first after the deterministic-mode note:

- 'антивирус': `Маршрут: простой запрос — правила узнали категория «antivirus» (синоним);
  отвечают правила, LLM не нужна.` The provider is never called (`llm_calls == 0`,
  `fast_path` is true, the record's source is `rules`).
- 'антивирус для офиса': `Маршрут: сложный запрос — формулировка задачи («нужно», «для офиса»,
  «защитить»): «для офиса»; правила узнали категория «antivirus» (синоним); запрос разбирает
  агент.` The parse goes to the LLM.

## Rules floor

When the agent path runs, `_rules_floor` in `search.agent.loop` compares the agent's cards with
the rules' relevant cards for the same query:

- the LLM read the query as nonsense, or the agent found nothing: the rules' cards are the
  answer;
- otherwise an analog the rules found relevant becomes an exact match (unless the LLM judge
  answered), the rules' cards fill exact places the agent left short, and on a simple route,
  or when the rules named one product, the rules' first card leads.

The floor never restores a card the verifier rejected or the judge vetoed, a card of an
excluded vendor (the rules' and the LLM's exclusions united), a card conflicting with a stated
constraint, or a stand-in found as another product's analog or kit item. An exclusion no
reading resolved keeps the floor off. What the floor did is one trace note starting
`Страховка правилами` and one `rules_search` tool call.

## Measurement

Measured once at c2afe7be (T-1696, 2026-11-27 23:52 UTC) on the verified full catalogue
(feed.xml SHA-256 27eaec9e…cb148, 2026-11-25; products.json SHA-256
e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8) and the frozen splits in
`data/eval/queries.csv` and `data/eval/agent_b2b`:

```
python -m search.agent.route --index INDEX --split all --final
```

The signs were chosen on dev only (main dev and B2B dev); test was only counted, never read
query by query (`--details` is refused on test).

| Population | Queries | Simple (rules) | Complex (agent, LLM) | To the LLM | To the agent | Target |
|---|---:|---:|---:|---:|---:|---|
| Main dev | 466 | 435 | 31 | 6.65% | — | tuning |
| Main test | 169 | 159 | 10 | 5.92% | — | ≤ 10% to the LLM |
| B2B dev | 25 | 1 | 24 | — | 96.0% | tuning |
| B2B test | 35 | 1 | 34 | — | 97.1% | ≥ 90% to the agent |

Both test targets hold. With a fake provider that answers `intent='nonsense'` for every query,
the main dev sample of 51 queries gave agent Hit@1 0.896 against the rules' 0.917; the one
difference is 'продление AnyDesk', where the verifier rejects AnyDesk for a licence-type
(renewal) conflict, which the floor deliberately does not restore. The full main-test
fake-nonsense evaluation started at c2afe7be; its numbers were not retained, so this document
does not report them.

The tree that merges these counts (T-1748) also carries main up to 72b7405f, whose rules changes
came after c2afe7be. Routing was not re-measured on that tree; the router-and-agent versus rules
measurement on it is T-1749.

## Tests

- `tests/test_agent_router.py`: determinism, every sign, signs inside a recognised name, the
  trace notes, zero provider calls on simple routes, the frozen-split guards of the CLI and the
  figures above.
- `tests/test_agent_rules_floor.py`: the floor with a fake nonsense provider on the fixture
  catalogue plus two full-catalogue records; exclusions, verifier rejections and cached-token
  economics.
