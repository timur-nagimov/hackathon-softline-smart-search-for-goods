# T-1181 demo audit, 2026-11-26

Scope: SPEC.md §§0–7, audit contract `.agflow/run/task.md`. Only STATUS and
this QA directory are authored; product source, tests, frozen inputs and shared
reports are preserved. The preceding ledger is explicitly historical in
[STATUS-before-T1181.txt](STATUS-before-T1181.txt).

Started from clean main `e72694f`. [Locked install](install.log) succeeded.
The first [real demo replay](clean/live-observations.json) used the genuine
348-product fixture before any ignored index was installed: 81 screenshots,
60 nonempty UI searches, at least four distinct explained cards each, zero
JavaScript errors or horizontal overflow. This is a structural walkthrough,
not a claim that every card satisfies every query constraint.

Playwright uses existing host tooling, outside the project dependency lock.
macOS sandbox denied Chromium's Mach-port registration; approved browser
execution was used. The bounded script starts actual `scripts/demo.sh`, captures
screens, closes Chromium, terminates/reaps its server and verifies the port is
closed (errno 61). External image requests are blocked by QA to exercise the
offline placeholder; successful external loading or linked store pages are not
claimed. No store search acquisition or robots/captcha bypass is performed.

The clean walkthrough covers all ten organiser queries, fourteen AC-3 forms,
hardware/software server intents, laptop/switch/task inputs, novel explicit
identities and constraints, wrong/empty/whitespace/HTML-like input, licence
changes, same-query site-unavailable/smart restoration, six required prefixes,
first character, keyboard selection, mobile/Escape, forced transport error and
recovery. Merged promotion badges now render readable text with source/date.

Full-data measurements use the independent manifest supplied by lead message
1967; `copy_data.py` records its four expected hashes before any use. The source
is the active lead's ordinary durable full-data backup; owned dereferenced
copies remove dependence on that workspace's lifetime. The original feed is
dated 2026-11-25. Raw files/index remain ignored under data/.

Audit scripts are one-shot observation tools, not project tests. `run_cli.py`
directs new evaluator/analytics/benchmark outputs here instead of overwriting
shared reports. Historical published report provenance remains distinct from
new runtime observations.
