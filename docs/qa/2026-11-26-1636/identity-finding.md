# Existing edition typo falsely declared absent, 2026-11-26

New interaction after T1153 on runtime main `8803f7f`. The unavailable identity
gate prevents recovery of a mistyped brand in an otherwise exact available
edition. This is a general correction boundary,not a request for a query alias
or frozen-label change.

1. Run `bash scripts/demo.sh` with the full supplied catalogue.
2. Search `satra linux special edition` or independently chosen
   `atsra linux special edition`.
3. The API supplies `unavailable_identity` equal to the mistyped entire request,
   empty entities and `relevant_count:0`. The full demo displays ten unrelated
   popular-fallback cards beginning Отдел Кадров Плюс. The existing genuine
   `group:121231` Astra Linux Special Edition is never considered relevant.
4. Controls:`satra linux` recovers the Astra product; exact
   `astra linux special edition` remains available. Truly absent
   `astra linux common edtion` correctly remains nonrelevant fallback.

All five controls run through [actual scripts/demo.sh](identity-regression/version-refresh.json),
with screenshots [satra](identity-regression/refresh-01.png),
[fresh atsra](identity-regression/refresh-02.png),
[no-edition typo](identity-regression/refresh-03.png),
[exact Special](identity-regression/refresh-04.png) and
[absent Common](identity-regression/refresh-05.png).
The data is the independently SHA-verified owned full catalogue; no catalogue
or knowledge was modified to construct the result. The server was reaped.

[Current evaluation](current-metrics.json) independently exposes this as the
only changed primary-test relevance case versus the dated T1181
[previous measured artifact](../2026-11-26-1538/current-metrics.json).
The frozen query and manifest SHA256 values are equal. Query
`q-b36f73ad792ec1c7` was previously Hit@1=Recall@4=1 and now both0;
intent was already incorrect and does not account for the new relevance loss.
The unchanged169-query/167-answerable population falls from
Hit@1/Recall@4 .9640718563 to .9580838323. The supplemental challenge metrics
are unchanged. [Per-query comparison](quality-comparison.json) retains before,
after and current evidence. This is an audit observation,not tuning on test.

The failure comes before lexical/FTS recovery: a qualified mistyped existing
identity is marked missing. Correction must preserve edition constraints while
distinguishing it from a genuinely unavailable edition. Exact identities,
unknown plan labels and Common/Special negative controls must stay protected.

No current open owner covers this new typo/identity interaction. T1144 audits
SQLite boundaries without production ownership;T1149 covers suggestions;
T1107 switches;T1183 fractional terms;T1189 hardware vendors. T1155 owns final
evaluation refresh,not a parser correction. No test,alias or label was changed.
