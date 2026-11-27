# Rules fallback intent parsing

T-1580 changes `parse_task(..., provider=None)` and the same fallback used on provider errors.
The public TaskRecord and provider interfaces are unchanged. Literal product fast paths and
existing `understand()` product/vendor entities retain priority. Category entities are
disambiguated for office workplaces as described below. Unresolved whole
brands use catalogue vocabulary labels, transliteration and the core spelling threshold
(RapidFuzz ratio ≥84, minimum five characters). Competing spellings within three points are
not repaired. Dotted brand prefixes in actual product titles support `drweb` → `Доктор Веб`.
These repairs do not enable the literal fast path or claim a particular product family.

Explicit needs such as protecting PCs, choosing an antivirus or equipping a workplace become
tasks when they contain a catalogue category or a software/hardware domain. Numbers, budgets
and licence constraints alone do not turn unrelated text into a task. Catalogue word overlap
uses whole lemmas rather than six-character prefixes, preventing `рецепт` from matching
`Рецептор`. Unrecognized text becomes nonsense, with no search queries or clarification.

## Offline B2B DEV comparison

Measured on 2026-11-27, with provider=None, using the committed
`tests/fixtures/feed_sample.xml` catalogue for both runs. Before: parser at `e74117a`;
after: T-1580. No full feed/index is installed in this checkout. This is a fixture-catalogue
intent regression measurement, **not full-catalogue search quality or held-out accuracy**.
The unrelated capacity-evidence merge at `7a6cdfc` does not change the parser or fixture.

The active v2 `data/eval/agent_b2b/manifest.json` selects exactly 25 DEV IDs. Only those rows
are evaluated; frozen test rows are never run. Labels `software_category`/`hardware_category`
map to TaskRecord `category`, and `vendor` maps to `product`; other labels are unchanged.
Comparison rows retain their authored category label. No labels, splits or evaluation data
were edited.

| Measurement | Correct / DEV rows | Intent accuracy |
| --- | --- | --- |
| Before | 12 / 25 | 48% |
| After | 17 / 25 | 68% |

Only two predictions change: b2b-008 becomes task (label category, regression), and b2b-034
becomes task (label task, correction). The former describes a need for remote access with
an excluded vendor; it now gets task clarification. Overall accuracy does not drop.
The unchanged low absolute score includes unresolved qualified/absent product identities
and comparisons; this task makes no claim that the rules replace an LLM on those cases.

Reproduce the after measurement and its baseline floor:

```sh
uv run --offline --no-sync pytest -q -s tests/test_agent_parse_rules_intent.py
uv run --offline --no-sync pytest -q tests/test_agent_parse_rules_intent.py tests/test_agent_parse.py
```

The first command prints `B2B DEV fixture intent accuracy: 17/25 (68%); before 12/25 (48%)`.
The new tests also exercise all five contract examples through `parse_task` and
`clarifying_questions`, provider errors, transliterated brands, absent catalogue vocabulary,
unrelated queries with budgets/device counts and the recipe/receptor prefix collision.
On this fixture the original `рецепт торта` was already nonsense; the new test protects that
behavior and reproduces its accidental-prefix risk with an explicitly synthetic catalogue.

## Office workplace versus office suite (T-1641)

The rules fallback distinguishes `для офиса`, `в офисе` and inflected workplace forms
from a request for office software. A place alone no longer selects `офисный пакет`.
Protection words (`защита`, `защитить`, `защищать`, `антивирус`, `безопасность`) select
`антивирус` when the otherwise recognized category is office software or the office is a
place, unless another non-office category is already recognized. Explicit server,
notebook and backup requests retain their category, product type and retrieval text even
when protection words describe their purpose. Existing named products/vendors and
unavailable product identities retain priority.
An explicit suite phrase (`офисный пакет`, `офисные программы`, `Microsoft Office`,
`ворд и эксель`) selects office software; bare `офис` keeps its existing suite meaning.
These rules require a nonempty catalogue, preserving the empty-catalogue behavior.

For disambiguated categories the fallback search query uses the category name, so the
place word cannot retrieve Office suites again. The original query and its explicit
users/devices, OS, budget and other constraints remain in the task record. The LLM prompt
and `understand()` are unchanged; provider errors use the same fallback.

The XML fixture agent entry point for `нужна защита для офиса` returns protection cards,
including Kaspersky Small Office Security and MaxPatrol Endpoint Protection Platform,
without Microsoft Office suite cards. The frozen DEV intent result remains **17/25 (68%)**,
with no prediction changes from T-1580. This remains a fixture-only measurement.

Reproduce both criteria and the DEV floor:

```sh
uv run --offline --no-sync pytest -q -s tests/test_agent_parse_office_place.py tests/test_agent_parse_rules_intent.py
```
