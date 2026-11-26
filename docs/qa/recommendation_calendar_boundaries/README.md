# Recommendation calendar boundary audit — T-1389

All 28 focused tests passed, covering 64 calls to `search.recommend.recommend`.
No production defect was observed. This is a bounded synthetic audit, not a
full-catalogue quality measurement or a current-main certificate.

All products, prices, relations, certificate-shaped rows and `example.org` URLs
are explicitly synthetic. No external source was acquired, full feed loaded,
dependency installed, server started or frozen evaluation data changed.

## Reproduction and retained evidence

From the repository root, with the existing environment:

```bash
CALENDAR_AUDIT_OUTPUT=docs/qa/recommendation_calendar_boundaries/cases.json.gz .venv/bin/pytest -q tests/test_recommendation_calendar_boundaries.py
.venv/bin/ruff check tests/test_recommendation_calendar_boundaries.py
```

Results: `28 passed in 0.17s`; `All checks passed!`.
The ordinary pytest invocation also works without the optional capture variable.

[`cases.json.gz`](cases.json.gz) contains every complete input catalogue,
relationship row, commercial snapshot, query, matched key and request clock,
alongside explicit expected fields and the complete actual response. The
uncompressed JSON contains `synthetic: true` and a `calls` array. No HTTP service
or mocked recommendation implementation is involved. Assertions also check
catalogue immutability, exact selected-variant serialization, source/provenance,
caveats, price/URL, compatibility eligibility and independent badge provenance.

[`manifest.json`](manifest.json) binds the evidence and relevant source files
with SHA-256, the test commit, Python version and actual runner hostname.
The product baseline is `ab5141a4559901e5c89a83eb837e9988637c30d8`;
the test commit is `d4e27d060d38075ddb88e745d454cd364893cc18`.
`git merge origin/main` reported `Already up to date.` against that baseline.

## Acceptance evidence

| Criterion | Novel input and expected result | Actual result |
| --- | --- | --- |
| A1 | At leap-day midnight (`2032-02-29`) and New Year (`2033-01-01`), future evidence is rejected one microsecond before activation. Complement, alternative and scoped-matrix rows become usable on the source day and keep exactly that source date on the next day. | All six parameter combinations passed; first and next-day responses are identical. |
| A1 | At leap-day exit (`2032-03-01`) and New Year, a promotion ends inclusively at midnight. The relationship remains available immediately afterward with its original source/date; its promotion badge disappears. | Both transitions passed with the badge source/date kept separate from the relationship source/date. |
| A1 | A matrix expires at the end of its final calendar day while a commercial snapshot is still active. | Both transitions passed: the certified recommendation disappears at midnight. A task-relation control at the same instant still displays the promotion, demonstrating that commercial evidence cannot renew a matrix. |
| A1 | Impossible leap day `2100-02-29`, impossible month days `2032-02-30` / `2032-12-32`, and null relationship evidence, despite a live commercial snapshot. | All four inputs return no recommendation; the request date is never substituted. |
| A2 | Fresh matrix evidence at both activation boundaries, with missing architecture or contradictory repeated architecture on either the source or target selected SKU. | All eight combinations passed: the complete positive control is certified; the changed configuration is suppressed. A caveated task relation preserves the actual selected SKU, EUR price, URL and original relationship provenance. |
| A2 | A fresh alternative at both activation boundaries with a 30-month request and an unknown price; term metadata is missing, conflicting (24 months), or contradictory (30 and 24 months). | All six combinations passed: price stays null, selected SKU/URL/source/date stay truthful, and the response explicitly reports `unknown` or `conflict`, without compatibility or commercial badges. |

## Scope and handoff

Existing coverage was read first: `test_recommend.py`,
`test_recommend_observation_dates.py`, `test_recommend_alternative_terms.py`,
`test_recommend_noninterference.py`, and `test_badge_timezone_overflow.py`.
This audit adds interacting calendar transitions through recommendation output;
it does not repeat the standalone badge timezone/overflow audit (T-1318/T-1324)
or claim that a fresh source date proves suitability.

The first focused run passed all 28 test bodies but could not save evidence
because the capture directory did not exist. The optional recorder now creates
its parent directory; the final retained run passed including capture teardown.
No assertion was weakened, skipped or deleted. An optional documentation
generation heredoc could not create a shell temporary file; direct Python
invocation generated the manifest successfully without changing the environment.

Only the new test file and this evidence directory changed. No shared wiring or
production change is required: pytest discovers the new file automatically.

`bash scripts/check.sh` has **not run**: explicit actual-runner serial admission
is still pending under the T-1355 recovery gate. Do not publish this task until
the admitted canonical check passes. The manifest deliberately records this
limitation. Next owner should obtain admission for the ready SHA on
`10.211.59.139-vpn.dhcp.yndx.net`, merge any newly available `origin/main`, run the
canonical check once, retain its outcome separately, and submit only on success.
