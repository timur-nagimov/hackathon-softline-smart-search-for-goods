# Actual API with an explicit external asset root (T-1247)

This closes the actual API/web-loading follow-up in the T-1087
[path audit](project-root-boundaries.md). It covers the installed editable checkout
with `SEARCH_PROJECT_ROOT` set before import to an absolute copied asset root.
It does not establish wheel deployment, full-feed relevance/performance, browser
interaction, or complete SPEC AC-11/AC-13 compliance. No application, packaging,
web, build, resolver or shared-interface files change.

Reproduce with:

```bash
uv run --offline --no-sync pytest -q tests/test_deployed_api_root_audit.py
```

The tests use genuine versioned `tests/fixtures/feed_sample.xml`, copied knowledge
and actual unmodified web assets. `python -m search.build` creates the external
root's index; its reported SHA-256 must match the input bytes. This is a
348-product / 2,263-variant fixture, not the full catalogue. A second unrelated
cwd contains a valid copied index and knowledge, plus a deliberately different
HTML decoy. Temporary paths include spaces and Unicode. Inherited index,
baseline and Python-path overrides are removed. No network acquisition occurs.

Fresh subprocesses import `search.api.create_app` and use its real lifespan and
routes through TestClient, with no injected products, index, knowledge or web
arguments. One process runs from the checkout and another from the unrelated cwd;
both select the same external root. Their full asset, search and suggestion
responses must agree exactly. Every subprocess has a 90-second limit. Each
one-shot call reserves a non-listening loopback port and checks that connections
are refused after the process exits; demo smoke receives that port explicitly.
TestClient itself opens no service socket. Temporary roots are removed at teardown.

| Acceptance | Check and observed behavior |
| --- | --- |
| A1 | `/`, `/app.js`, `/style.css` return 200 and expected content types. SHA-256 matches actual copied assets, accounting for the API's escaped catalogue-note insertion into HTML. |
| A1 | Complete responses from checkout cwd and unrelated cwd agree. Catalogue label names the selected external index, count matches the build, and `fixture` is false (meaning an index was loaded, not that this audit used the full feed). |
| A1 | `анидеск` ranks `group:306539` first; `мдаемон` ranks real `group:16940` first. Alias evidence retains source, observation date and verifier from copied knowledge; the catalogue source is correctly rendered as `каталог`. MDaemon evidence points to the official about page. Evidence marked `proposed` remains proposed: this does not validate real user vocabulary. |
| A1 | Own inputs `купить сервер` and `Qzxv 774!? Ω` also return at least four distinct real products. `/suggest?q=мдае` returns products. |
| A2 | Nonexistent root, regular file as root and empty root fail startup with `FileNotFoundError` or `NotADirectoryError` identifying the selected root's fixture path. Valid cwd index/knowledge do not rescue startup. |
| A2 | Root with knowledge/web but no index or fixture fails on its own missing fixture. Corrupt default `products.json` raises `JSONDecodeError`. Explicit missing `SEARCH_INDEX_DIR=data/absent-index` fails even when the selected root's default index is valid. |
| A2 | Malformed selected-root aliases raise `ValueError` naming that file, despite a valid cwd knowledge copy. |
| A2 | Removing each of HTML, JS and CSS separately produces 404 only for that asset. Search still reports the selected root's index; cwd web files do not replace missing assets. |
| A2 | Missing default index with a genuine fixture inside the selected root uses that same-root fixture. API metadata sets `fixture: true`, and HTML displays the explicit demonstration-subset label. This is an observable supported fallback, not cross-root success. |
| A2 | `python -m search.demo --smoke --port <reserved-port>` exits successfully using that same-root fixture, prints actual HTML and search/suggestion HTTP 200 responses, and leaves the reserved port refusing connections. All API probe processes also exit before their refusal check. |

The probe serializes startup exceptions so pytest can check their type and path;
its own exit code is zero when exception capture succeeds. That is not a claim
that the app started successfully. Missing-asset 404 responses are route-level
failures, so the API may still serve search. A root with a valid index and absent
web assets is therefore not diagnosed at startup; the requested asset fails
visibly. These behaviors meet this audit's checkable-failure requirement.

No runtime defect requiring a separate owner was found in these boundaries.
The older audit's optional build-knowledge policy is outside this API audit and
is not claimed resolved. For deployment, supply an absolute root containing
`knowledge/`, `web/` and `data/index/` before Python imports `search`; retaining
`tests/fixtures/feed_sample.xml` intentionally enables the labelled demo fallback.
Relative override values, wheels and a real network server are outside scope.

Validation on 2026-11-26:

- Targeted audit: **12 passed** in 34.20 seconds; ruff passed.
- Merged `origin/main` at `0f45e4e` into audit branch (`a548438`).
- Post-merge `bash scripts/check.sh`: ruff passed; **3,426 passed** in
  456.60 seconds, including all 12 audit cases. One dependency deprecation
  warning concerned Starlette TestClient's use of httpx.
- Reviewed the complete owned diff; only the two assigned audit files differ
  from that merged main. No runtime correction or wiring line was needed.
