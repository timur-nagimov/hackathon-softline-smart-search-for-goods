"""T-1300: public request boundaries on five unchanged genuine fixture families.

Set T1300_RECORD_REPORT=1 when running this module to refresh its owned report.
Only query strings and deliberately corrupted response copies are synthetic.
"""

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import unicodedata
from copy import deepcopy
from datetime import UTC, datetime
from importlib.metadata import version

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed

FEED = project_path("tests/fixtures/feed_sample.xml")
REPORT = project_path("docs/parallel-audits/audit-request-values.md")
KEY = "group:22268"
SKU = "197894"
OTHER_SKU = "197905"
QUERY = "КриптоПро CSP 5.0"
SELECTION = {"product_key": KEY, "sku": SKU}
KEYS = {KEY, "group:306539", "group:391338", "group:344604", "group:414853"}
FORBIDDEN = [*range(9), 11, 12, *range(14, 32)]
PATTERN = r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]*$"


def _hashes(paths):
    return {str(p.relative_to(project_path("."))): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths}


def _bound(data, sku=SKU, status="match"):
    assert data == {
        "product_key": KEY, "sku": sku, "badges": [], "query": QUERY,
        "constraint_status": {"version": status},
    }


def _request(client, path, params):
    response = client.get(path, params=params)
    assert response.status_code in {200, 404, 422}, response.text
    assert response.headers["content-type"] == "application/json"
    assert "Traceback" not in response.text
    return response


def _validation(response, field, value, kind):
    assert response.status_code == 422
    context = {"max_length": 1000} if kind == "string_too_long" else {"pattern": PATTERN}
    message = ("String should have at most 1000 characters" if kind == "string_too_long"
               else f"String should match pattern '{PATTERN}'")
    assert response.json() == {"detail": [{
        "type": kind, "loc": ["query", field], "msg": message,
        "input": value, "ctx": context,
    }]}


@pytest.fixture(scope="module")
def audit(tmp_path_factory):
    started = time.perf_counter()
    files = [FEED, *sorted(p for p in project_path("knowledge").rglob("*") if p.is_file())]
    hashes = _hashes(files)
    # Whole families only: no SKU, aggregate, source parameter or knowledge edits.
    products = [p for p in parse_feed(FEED) if p.product_key in KEYS]
    assert {p.product_key for p in products} == KEYS
    before = deepcopy([p.to_dict() for p in products])
    observations = []
    with TestClient(create_app(products=products,
                               baseline_dir=tmp_path_factory.mktemp("request-values-baseline")),
                    raise_server_exceptions=False) as client:
        snapshot = deepcopy([p.to_dict() for p in client.app.state.products])
        yield client, observations
        assert [p.to_dict() for p in client.app.state.products] == snapshot
    assert [p.to_dict() for p in products] == before
    assert _hashes(files) == hashes
    if os.environ.get("T1300_RECORD_REPORT") == "1":
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        source = next(p for p in products if p.product_key == KEY)
        witnesses = [v.to_dict() for v in source.variants if v.sku in {SKU, OTHER_SKU}]
        metadata = {
            "revision": revision, "observed_at": datetime.now(UTC).isoformat(),
            "python": sys.version, "platform": platform.platform(),
            "packages": {p: version(p) for p in ["fastapi", "starlette", "pydantic", "httpx"]},
            "elapsed_seconds": round(time.perf_counter() - started, 3),
            "fixture_families": sorted(KEYS), "source_hashes": hashes,
            "source_witnesses": witnesses,
        }
        heading = """# T-1300 public request value audit

This bounded audit covers SPEC F7 / AC-11 / AC-13 through FastAPI TestClient.
The application receives five complete, unchanged product families parsed from
the committed genuine fixture. It exercises the actual smart search, suggestions,
offline site replay and selected-SKU routes. It does not certify the full catalogue,
FTS, performance, genuine website coverage, or the separately assigned T-1253,
T-1233 and T-1291 work. No network acquisition or listening server is used.

Expected policy comes from `src/search/api.py::QueryText` and the selected-SKU
contract in `docs/architecture.md`: at most 1,000 Unicode code points; reject
U+0000–0008, U+000B/C and U+000E–001F; permit tab/LF/CR. Identifier lookup is exact
and confined to its product; a missing pair is 404. Missing required parameters
are 422. Optional q omitted differs from q empty. There is no new input limit.
Repeated scalar parameters use the final value in the pinned FastAPI stack;
this is observed transport behavior, not a new security or catalogue policy.
An invalid earlier duplicate is ignored; an invalid final duplicate is rejected.

Independent oracles include literal source SKU/URL/version checks, hand-written
complete selection/error responses, expected status/validation bodies, and equality
of complete public responses after changing only the raw query echo where required.
Error controls change the selected version, family, SKU, final duplicate or one
boundary code point. Corrupted response copies must fail the binding oracle.
Caller products, loaded snapshot, fixture and knowledge hashes must remain intact;
valid requests after rejected requests must equal their earlier complete responses.

Reproduce from a fresh checkout with installed locked dependencies:

```sh
uv run --offline --no-sync pytest -q tests/test_audit_request_values.py
T1300_RECORD_REPORT=1 uv run --offline --no-sync pytest -q tests/test_audit_request_values.py
bash scripts/check.sh
```

The second command regenerates this report. Each observation below states its
expected behavior before listing the full parsed HTTP output and exact ordered
parameters. Unicode/control characters are JSON escaped; no fields are elided.
Synthetic inputs are test controls, never catalogue or website observations.
The site-mode cases use an empty disposable cache: `unavailable_missing` describes
absent evidence and does not assert that the website returned zero results.

## Pinned runtime and source witnesses

"""
        report = (heading + "```json\n"
                  + json.dumps(metadata, ensure_ascii=True, indent=2) + "\n```\n")
        for observation in observations:
            report += (f"\n## {observation['case']}\n\n{observation['expected']}\n\n```json\n"
                       + json.dumps(observation, ensure_ascii=True, indent=2) + "\n```\n")
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(report, encoding="utf-8")


def _observe(audit, case, path, params, expected, status):
    client, observations = audit
    response = _request(client, path, params)
    assert response.status_code == status
    assert _request(client, path, params).json() == response.json()
    observations.append({"case": case, "expected": expected, "path": path,
                         "parameters": params, "status": response.status_code,
                         "actual": response.json()})
    return response


def test_a1_source_witness_and_version_error_controls(audit):
    client, _ = audit
    # The hand-written witness is checked directly against source XML, not ranking.
    from xml.etree import ElementTree

    root = ElementTree.parse(FEED)
    for sku, version_text in [(SKU, "5.0"), (OTHER_SKU, "4.0")]:
        offer = root.find(f".//offer[@id='{sku}']")
        assert offer is not None and offer.attrib["group_id"] == "22268"
        assert offer.findtext("url") == f"https://store.softline.ru/kripto-pro/-{sku}/"
        assert version_text in offer.findtext("name")
    for sku, verdict in [(SKU, "match"), (OTHER_SKU, "conflict")]:
        response = _observe(audit, f"genuine-{sku}-{verdict}", "/variant-badges",
                            {**SELECTION, "sku": sku, "q": QUERY},
                            f"200; exact SKU {sku}, version {verdict}, no feed discount.", 200)
        _bound(response.json(), sku, verdict)
    data = _request(client, "/variant-badges", {**SELECTION, "q": QUERY}).json()
    for field, corrupted in [("sku", OTHER_SKU), ("product_key", "group:306539"),
                             ("constraint_status", {"version": "conflict"})]:
        altered = deepcopy(data)
        altered[field] = corrupted
        with pytest.raises(AssertionError):
            _bound(altered)


@pytest.mark.parametrize("path", ["/search", "/suggest", "/variant-badges"])
@pytest.mark.parametrize("values", [
    ("\x00", QUERY), (QUERY, "\x00"), (QUERY, ""), ("", QUERY),
    ("КриптоПро CSP 4.0", QUERY), (QUERY, "КриптоПро CSP 4.0"),
])
def test_a1_repeated_q_is_final_value_including_validation(audit, path, values):
    client, _ = audit
    base = list(SELECTION.items()) if path == "/variant-badges" else []
    params = base + [("q", v) for v in values]
    original = deepcopy(params)
    actual = _request(client, path, params)
    expected = _request(client, path, base + [("q", values[-1])])
    assert (actual.status_code, actual.json()) == (expected.status_code, expected.json())
    assert actual.status_code == (422 if values[-1] == "\x00" else 200)
    assert params == original


@pytest.mark.parametrize("field,wrong", [
    ("product_key", "group:306539"), ("sku", "402265"),
    ("product_key", ""), ("sku", "\x00"),
])
@pytest.mark.parametrize("wrong_last", [False, True])
def test_a1_repeated_identifiers_never_fall_back_to_earlier_pair(audit, field, wrong, wrong_last):
    client, _ = audit
    values = [SELECTION[field], wrong] if wrong_last else [wrong, SELECTION[field]]
    params = [(k, v) for k, v in SELECTION.items() if k != field]
    params += [(field, value) for value in values]
    response = _request(client, "/variant-badges", params)
    single = _request(client, "/variant-badges", {**SELECTION, field: values[-1]})
    assert (response.status_code, response.json()) == (single.status_code, single.json())
    expected = 422 if wrong == "\x00" else 404
    assert response.status_code == (expected if wrong_last else 200)
    if wrong_last and expected == 404:
        assert response.json() == {"detail": "Product or SKU not found"}


@pytest.mark.parametrize("path", ["/search", "/suggest", "/variant-badges"])
@pytest.mark.parametrize("query", ["", " \t\r\n\u00a0\u2003 ", "\x7f"])
def test_a1_empty_whitespace_and_permitted_del(audit, path, query):
    client, _ = audit
    params = {**SELECTION, "q": query} if path == "/variant-badges" else {"q": query}
    response = _request(client, path, params)
    assert response.status_code == 200
    if path == "/variant-badges":
        assert response.json() == {**SELECTION, "badges": [], "query": query,
                                   "constraint_status": {}}
        assert _request(client, path, SELECTION).json() == {**SELECTION, "badges": []}
    elif path == "/suggest":
        assert response.json() == {"queries": [], "categories": [], "products": []}
    else:
        assert response.json()["query"] == query
        assert response.json()["understanding"]["normalized"] == ""


@pytest.mark.parametrize("path", ["/search", "/suggest", "/variant-badges"])
@pytest.mark.parametrize("count", [999, 1000, 1001])
def test_a1_lengths_count_code_points_not_utf8_bytes(audit, path, count):
    client, _ = audit
    query = "🧪" * count
    params = {**SELECTION, "q": query} if path == "/variant-badges" else {"q": query}
    response = _request(client, path, params)
    if count == 1001:
        _validation(response, "q", query, "string_too_long")
    else:
        assert response.status_code == 200
        if path in {"/search", "/variant-badges"}:
            assert response.json()["query"] == query


@pytest.mark.parametrize("field", ["q", "product_key", "sku"])
@pytest.mark.parametrize("count", [1000, 1001])
def test_a1_combining_code_points_are_counted_before_normalization(audit, field, count):
    client, _ = audit
    value = ("и\u0306" * 501)[:count]
    response = _request(client, "/variant-badges", {**SELECTION, field: value})
    if count == 1001:
        _validation(response, field, value, "string_too_long")
    else:
        assert response.status_code == (200 if field == "q" else 404)


@pytest.mark.parametrize("field", ["q", "product_key", "sku"])
@pytest.mark.parametrize("codepoint", FORBIDDEN)
def test_a1_each_forbidden_control_rejects_selected_request(audit, field, codepoint):
    client, _ = audit
    value = chr(codepoint)
    response = _request(client, "/variant-badges", {**SELECTION, field: value})
    _validation(response, field, value, "string_pattern_mismatch")


@pytest.mark.parametrize("path", ["/search", "/suggest"])
def test_a1_canonical_combining_forms_preserve_semantics_and_raw_echo(audit, path):
    client, _ = audit
    nfc = "мой офис"
    nfd = unicodedata.normalize("NFD", nfc)
    assert nfc != nfd
    first = _request(client, path, {"q": nfc})
    second = _request(client, path, {"q": nfd})
    assert first.status_code == second.status_code == 200
    expected = first.json()
    if path == "/search":
        assert expected["query"] == nfc
        expected["query"] = nfd
        assert expected["results"][0]["product_key"] in {"group:344604", "group:414853"}
    else:
        assert {p["product_key"] for p in expected["products"]} == {
            "group:344604", "group:414853"}
    assert second.json() == expected


@pytest.mark.parametrize("field", ["product_key", "sku"])
@pytest.mark.parametrize("transform", [
    lambda value: " " + value, lambda value: value + "\t", lambda value: "",
    lambda value: "%" + value, lambda value: value + "\u0301",
])
def test_a1_identifiers_are_opaque_and_not_trimmed_or_normalized(audit, field, transform):
    client, _ = audit
    response = _request(client, "/variant-badges",
                        {**SELECTION, field: transform(SELECTION[field])})
    assert response.status_code == 404
    assert response.json() == {"detail": "Product or SKU not found"}


def test_a1_named_complete_observations(audit):
    cases = [
        ("duplicate-invalid-first", [("product_key", KEY), ("sku", SKU),
                                     ("q", "\x00"), ("q", QUERY)],
         "200; final valid q selects genuine 5.0 SKU and version match.", 200),
        ("duplicate-invalid-last", [("product_key", KEY), ("sku", SKU),
                                    ("q", QUERY), ("q", "\x00")],
         "422; final NUL q fails the existing pattern; no SKU response.", 422),
        ("duplicate-cross-product-last", [("product_key", KEY), ("sku", SKU),
                                          ("product_key", "group:306539")],
         "404; CSP SKU cannot resolve under the final AnyDesk family.", 404),
        ("empty-explicit-q", {**SELECTION, "q": ""},
         "200; empty query echo and empty constraints are present.", 200),
        ("optional-q-omitted", SELECTION,
         "200; only product_key, sku and empty badges are returned.", 200),
        ("literal-percent-control", {**SELECTION, "q": "%00%26sku%3D197905"},
         "200; percent text remains literal; selected SKU remains 197894.", 200),
        ("identifier-at-limit", {**SELECTION, "sku": "🧪" * 1000},
         "404; 1000 code points pass validation but do not identify a SKU.", 404),
        ("identifier-over-limit", {**SELECTION, "sku": "🧪" * 1001},
         "422; 1001 code points fail length validation before lookup.", 422),
    ]
    for case, params, expectation, status in cases:
        _observe(audit, case, "/variant-badges", params, expectation, status)
    for query in [" \t\r\n\u00a0\u2003 ", unicodedata.normalize("NFD", "мой офис")]:
        _observe(audit, f"suggest-{query!r}", "/suggest", {"q": query},
                 "200; whitespace has empty groups; decomposed МойОфис finds its two families.",
                 200)
    response = _observe(audit, "smart-combining-form", "/search",
                        {"q": unicodedata.normalize("NFD", "мой офис")},
                        "200; raw decomposed query retained, normalized identity мой офис; "
                        "first result is genuine МойОфис, at least four real families.", 200)
    assert len({p["product_key"] for p in response.json()["results"]}) >= 4
    for query in ["%00%26sku%3D197905", "🧪" * 1000]:
        response = _observe(audit, f"site-literal-or-boundary-{len(query)}", "/search",
                            {"q": query, "mode": "site"},
                            "200; exact query echoed; unavailable_missing with no source/date "
                            "or observed rows in this empty temporary cache.", 200)
        assert response.json() == {
            "query": query, "understanding": {}, "results": [], "recommendations": [],
            "baseline": {"status": "unavailable_missing",
                         "reason": "Нет сохранённого снимка для этого запроса",
                         "source": None, "date": None, "original_status": None},
        }


def test_a2_once_decoded_sku_and_later_valid_requests_remain_intact(audit):
    client, _ = audit
    initial = {path: _request(client, path, {"q": QUERY}).json()
               for path in ["/search", "/suggest"]}
    bound = _request(client, "/variant-badges", {**SELECTION, "q": QUERY}).json()
    _bound(bound)
    prefix = "/variant-badges?product_key=group%3A22268&sku="
    encoded = "%31%39%37%38%39%34"
    once = client.get(prefix + encoded + "&q=%2500%26sku%3D197905")
    assert once.status_code == 200
    assert once.json() == {**SELECTION, "badges": [], "query": "%00&sku=197905",
                           "constraint_status": {}}
    twice = client.get(prefix + encoded.replace("%", "%25"))
    assert twice.status_code == 404
    assert twice.json() == {"detail": "Product or SKU not found"}
    for path in ["/search", "/suggest", "/variant-badges"]:
        params = {**SELECTION, "q": "\x1f"} if path == "/variant-badges" else {"q": "\x1f"}
        _validation(_request(client, path, params), "q", "\x1f", "string_pattern_mismatch")
    for field in ["product_key", "sku"]:
        params = {k: v for k, v in SELECTION.items() if k != field}
        missing = _request(client, "/variant-badges", params)
        assert missing.status_code == 422
        assert missing.json() == {"detail": [{"type": "missing", "loc": ["query", field],
                                               "msg": "Field required", "input": None}]}
    bound["constraint_status"]["version"] = "synthetic caller mutation"
    for path, expected in initial.items():
        assert _request(client, path, {"q": QUERY}).json() == expected
    _bound(_request(client, "/variant-badges", {**SELECTION, "q": QUERY}).json())
