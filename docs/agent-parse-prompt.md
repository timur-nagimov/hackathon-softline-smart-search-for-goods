# LLM parse prompt: tuning on the B2B dev split

`search.agent.parse` sends one system prompt (`_SYSTEM_PROMPT`, followed by the catalogue
vocabulary) to the LLM for every query the rules fast path does not answer. T-1545 tuned that
prompt so YandexGPT 5.1 gets the intent (product / category / task / comparison / nonsense),
the excluded vendors, the counts and the platform right. Tuning used only the 25 **dev** rows of
the frozen set `data/eval/agent_b2b` (25 dev / 35 test). Test rows were never parsed or recorded.

## Before and after

One live run per prompt revision on runner R-1001, YandexGPT 5.1 (`yandexgpt-5.1`) through
the OpenAI-compatible endpoint, 27 November 2026, fixture catalogue
`tests/fixtures/feed_sample.xml`. All 25 dev rows reached the model in every run; none took the
fast path and none failed.

| Revision | Dev intent | Dev fields | p95 latency | Cost of the dev run |
|---|---|---|---|---|
| `baseline` (main c9e0537) | 20/25 = 0.80 | 139/150 = 0.93 | 2398 ms | 49.85 ₽ |
| `r1` | 22/25 = 0.88 | 149/150 = 0.99 | 3466 ms | 60.28 ₽ |
| `r2` (withdrawn) | 24/25 = 0.96 | 149/150 = 0.99 | 2873 ms | 61.71 ₽ |
| `r3` (committed) | 24/25 = 0.96 | 149/150 = 0.99 | 2457 ms | 61.17 ₽ |

Replaying the same 25 `r3` dev responses with the parser from `1c192c2` gave
146 correct fields out of 150. With T-1658 it gives 149/150. Both runs classified
24/25 intents correctly. The three corrected fields were operating systems in
`b2b-012`, `b2b-034` and `b2b-043`. Both runs used the stored model answers offline.

- **Dev intent**: the parsed intent equals the row's label. Comparison rows count as
  `comparison`, both catalogue-category intents as `category`.
- **Dev fields**: six fields per row, compared with the row's machine-readable rules:
  `vendors_exclude`, `users`, `devices`, `duration_months`, `license_type`, `os`. A labelled
  vendor must be excluded and not included. A labelled platform must be named in `os`. An
  unlabelled field must stay empty. The value checked is the record `parse_task` returns, i.e.
  after the rules' explicit numbers and platform are merged in.
- **p95 latency**: nearest-rank 95th percentile of the 25 recorded call latencies, from one
  sequential run. It is noisy: an earlier, lost recording of the same baseline prompt
  measured 3530 ms.
- **Cost**: prompt plus completion tokens of the 25 calls × 0.8 ₽ per 1000 tokens. That is the
  price configured on R-1001 (`SEARCH_LLM_PRICE_IN/OUT_RUB_PER_1K`), not a tariff claim. The
  final prompt is about 3,060 tokens per call (≈2.45 ₽), against 2,490 (≈1.99 ₽) before.
  Repeated queries are answered from the response cache and cost nothing.

Twelve own check queries, outside dev and test, are also recorded. The final prompt gets all
12 intents and labelled fields right. The baseline got 4 of the 5 it was run on: it called
«ноутбук для бухгалтера до 70 тысяч рублей» a task. The owner's failing example
«антивирус кроме касперского на 10 компов под астру» now parses as intent `category`, with
Kaspersky excluded, devices 10 and os Astra Linux. The model reads «10 компов» itself; the
rules on main at the time of recording found no count there.

## What changed in the prompt

- **Intent decision order**: nonsense, comparison, product, category, task; the first that
  fits wins.
  - **Comparison** needs two or more named alternatives.
  - **Product**: one named product, family or vendor, including a misspelt one, one in a
    nonexistent version, or one the buyer wants to replace («X чем заменить», «аналог X»).
    The baseline called all five such dev rows comparisons.
  - **Category** needs the kind of goods named literally. Exclusions, counts, OS, budget and
    purpose do not change it.
  - **Task**: when the goods must be inferred from a goal («защитить», «хранить», «перейти»),
    the intent stays task, even when a category is obvious. r1 lacked this rule and turned
    three task rows into categories.
- **Exclusions** only follow a refusal word («кроме», «не», «без», «исключая»). The product
  being replaced and the system being migrated from are not exclusions.
- **Counts** only from an explicit number: «на рабочее место» is not one. `license_type` only
  from «новая лицензия» or «продление»; a term such as «на год» is not one. `os` is the
  platform the purchased product runs on, never an OS being bought or migrated from.
- **Few-shot examples**: six compact examples written for this task. None comes from the
  dev or test split or from the own checks. The old prompt's task example
  «защитить 10 ПК на Astra» was part of dev row b2b-026; it was removed.

r2 was withdrawn unused. One of its examples, «Windows Server 2022 Standard», turned out to be
part of a frozen test query, so it could have taught the model a test row's answer. r3 is r2
without that example and with one reworded clause; it was recorded once. A test now checks
that no quoted example of three or more words is part of any test query.

## Remaining misses on dev (r3)

- **«офис на 10 человек на линуксе»**: labelled task, parsed as category. The model reads
  «офис» as an office suite.
- **Three `os` misses came from the rules, not the model** (fixed in T-1658). When the model
  leaves `os` empty, `parse_task` fills it from `search.understand` only if the query states a
  platform requirement («для/под/на X», not a migration «с X на»). Before, «satra linux special
  edition» got Linux, «Astra Linux Special Edition 2099 чем заменить» got Astra Linux (the
  product's own name) and «перевести рабочие станции с Windows на российскую ОС» got Windows
  (the system being left).
- **«перевести рабочие станции с Windows на российскую ОС»**: the model still excludes
  Microsoft. The label has no exclusion.

## Recordings and tests

`knowledge/agent_replay/parse_dev/<revision>/` holds one file per request, in the format of
`search.agent.llm.ReplayProvider`: the request (system prompt, user text, schema) and the
model's answer with token counts and latency. No HTTP headers are stored. The model URI's cloud
folder is replaced with `<folder-id>`. Before committing, every file was checked for the key
value, the folder ID, `Authorization`/`Bearer`/API-key/IAM-token patterns and the model URI.

`tests/test_agent_parse_prompt.py` replays every revision offline, with no `SEARCH_LLM_*`
settings and sockets refused. Each revision goes through `parse_task` with the instructions it
was recorded with. Recordings are matched by user text and by the instructions before
«Каталог магазина:», so a later change to the vocabulary that follows does not make them
stale. Any change to the instructions needs a new recording. The tests check:

- the final revision is the committed prompt and reaches intent ≥ 0.85 on dev;
- the table above matches the replays;
- the owner's example and the own checks parse correctly;
- the files replay through `ReplayProvider` and hold no credential;
- no frozen query is in the prompt, and each revision recorded only dev and own queries.

### Recording a new revision

Record once per revision, never in `scripts/check.sh`:

```sh
set -a; . /absolute/path/to/yandexgpt.env; set +a   # never print or copy the key
uv run --offline --no-sync python tests/test_agent_parse_prompt.py \
  record knowledge/agent_replay/parse_dev/r4 --via-proxy
uv run --offline --no-sync python tests/test_agent_parse_prompt.py \
  measure knowledge/agent_replay/parse_dev/r4
```

`record` refuses a directory that already holds recordings. It parses the 25 dev rows and the
own checks one at a time with a 20 s deadline, then prints the table cells. `--via-proxy` lets
this recording process alone use the `*_proxy` variables. The provider deliberately ignores
them (`trust_env=False`), and in the R-1001 runner sandbox the only route to the endpoint is
the egress proxy. TLS stays end to end. After recording, add the revision and its instruction
hash to `REVISIONS` and a row to the table above.
