# Response ordering audit — 2026-11-26

Interface: `tests/test_web_response_ordering.py --browser` serves the unchanged
`web/index.html`, `app.js` and `style.css` on an ephemeral IPv4 loopback port.
It checks the real input, form, radio controls and visible DOM in Chromium.
No application files, shared contracts or runtime dependencies were changed.

Result: eight result-based ordering scenarios passed; no new actionable ordering
defect was observed. This is bounded UI evidence, not proof of all possible races.
After merging `origin/main` at `e72a99c`, the browser rerun passed all eight cases,
and `bash scripts/check.sh` passed ruff plus **605 pytest tests** in 20.49 seconds.

## Existing coverage and scope

Read SPEC §§0–7 (especially F7/AC11), AGENTS.md, models, architecture,
`tests/test_web_ui.py`, and the T-1054 accessibility audit before adding cases.
Existing browser coverage already checks a slow search superseded by another
submission, delayed suggestions after Escape, basic errors, and unavailable site
snapshots. Those findings are not duplicated here. T-1057 was notified before
work; its Escape, stale error class after editing, and licence-label fixes remain
outside this audit's ownership.

All HTTP search/suggestion bodies here are **explicitly synthetic controls**.
They are not rows from the genuine `tests/fixtures/feed_sample.xml`, catalog
measurements, imported website snapshots, or relevance/latency evidence. The
synthetic site `available` flag exercises rendering context only. No requests go
to store.softline.ru or any external evidence source.

The transport adds per-request IDs, disables cache coalescing, and deliberately
ignores AbortController cancellation. Server-side events hold actual HTTP replies
until explicitly released. This forces the serial guards to handle late replies
even when cancellation cannot stop dispatched work. The body is fully received
before it is returned to the unchanged application. Separate delayed JSON parsing,
real network failures, other browser engines and production API acquisition are
outside this audit. Responses are settled using completion signals and animation
frames rather than fixed delay assumptions.

## Public one-shot reproduction

Use an existing Python with Playwright and Chromium. This checkout's environment:

```sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 tests/test_web_response_ordering.py --browser
uv run --offline --no-sync pytest -q tests/test_web_response_ordering.py
bash scripts/demo.sh --smoke
bash scripts/check.sh
```

The browser command prints the exact request log and DOM observations as JSON.
It closes Chromium and shuts down/joins/closes the HTTP server in `finally`, then
prints `Browser and temporary loopback server closed.` The pytest test verifies
byte-identical served assets and synthetic `/search` and `/suggest` response
contracts over actual loopback HTTP. Browser checks are opt-in because Playwright
is not a locked project dependency. On this macOS runner Chromium required
execution outside the filesystem sandbox for Mach port registration.

`bash scripts/demo.sh --smoke` returned HTTP 200 and exited, but its landing
response is still the skeleton page saying search/catalog integration comes next.
Consequently this audit verifies the unchanged static UI through the loopback
entry, not integrated demo API behavior. This existing integration gap was reported
to the lead for T-1014; it is not a new response-order defect.

## Exact browser outcomes

Each request ID below is from the successful run. `SYNTHETIC ... #N / 0` is the
first of four cards whose other suffixes are `/ 1`, `/ 2`, `/ 3`. Each result check
asserts query text, checked mode, card identities, full status, suggestion closure,
and current understanding visibility/content. No browser page errors occurred.

| Novel case and release sequence | Exact visible outcome after late completion |
| --- | --- |
| Query ABA: submit `хранилище Ω` #1, `сеть β` #2, `хранилище Ω` #3; release #3, #2, #1 | Input `хранилище Ω`; smart checked; status `«хранилище Ω» · 4 продуктов`; first card `SYNTHETIC smart хранилище Ω #3 / 0`; suggestions hidden. Same query text cannot let #1 replace #3. |
| Mode ABA: submit `режим Ω` smart #4, switch site #5, switch smart #6; release #6, #5, #4 | Smart checked; status `«режим Ω» · 4 продуктов`; first card `SYNTHETIC smart режим Ω #6 / 0`; current smart understanding visible; suggestions hidden. |
| Latest site: submit `снимок β` smart #7, switch site #8; release #8 then #7 | Site checked; status `«снимок β» · Сохранённая выдача сайта: 4 наблюдений`; first card `SYNTHETIC site снимок β #8 / 0`; smart understanding hidden. Switch back smart #9 is then completed for setup. |
| Competing suggestions: type `резерв α` #10, then `резерв β` #11; release #11 then #10 | Input `резерв β`; one visible option `SYNTHETIC smart резерв β #11`; status `Нажмите «Найти» или выберите подсказку.`; no result cards. |
| Clear both channels without submit: submit `очистить Ω` #12, edit `очистить β` suggestion #13, clear; release #13 then #12 | Empty input; status `Введите запрос для поиска.`; zero result cards; suggestions hidden. Old hidden suggestion DOM may remain, but cannot become visible. |
| Old HTTP503 after success: submit `failure-old` #14, submit `восстановление Ω` #15; release #15 then #14 | Status `«восстановление Ω» · 4 продуктов`; first card `SYNTHETIC smart восстановление Ω #15 / 0`; suggestions hidden. |
| Old suggestion HTTP503 after edit: type `failure-suggest` #16, edit `только правка Ω` without submit; release #16 | Input `только правка Ω`; status `Нажмите «Найти» или выберите подсказку.`; zero cards; suggestions hidden; obsolete error does not replace edit prompt. |
| Current error then retry: submit `failure-current` #17 and release; submit `повтор после сбоя β` #18 and release | #17 shows `Не удалось выполнить поиск (HTTP 503). Попробуйте ещё раз.`; #18 shows `«повтор после сбоя β» · 4 продуктов`, first card `SYNTHETIC smart повтор после сбоя β #18 / 0`, no error class, suggestions hidden. |

No new defect needs a separate fix or minimal failure reproduction. The one-shot
command is the full deterministic reproduction of all tested event sequences.
Previously reported keyboard/error-reset issues remain tracked by T-1057.
