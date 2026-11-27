"""T-1683 acceptance and retained one-shot evidence (2026-11-27 23:40 UTC).

Measured implementation: 3a29c57054aec999a26b525be30284fbd66bf4b0,
Python 3.14 on macOS, consumer checkout T-1683-e2-a6. No live LLM calls.
After merging origin/main, ``bash scripts/check.sh`` exited 0:
Ruff passed; 9,960 tests passed, three warnings, 388.54 seconds.
Separate fixture benchmark command:
``uv run --offline --no-sync pytest -n 0 -s -q
tests/test_suggest_categories.py::test_a2_fixture_benchmark_p95``:
one passed; warmed median p95 0.357 ms. The full check also covers the
2,395-input comparison and its 131 predicate-justified intentional changes.

Full feed reacquired with ``bash scripts/fetch_data.sh data/full-suggest/feed.xml``;
SHA-256 matched the independently supplied expectation:
27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148.
``python -m search.build data/full-suggest/feed.xml --output data/full-suggest/index``
via offline uv: 12,538 products / 136,040 SKUs, 30.593 s, peak RSS 1,612,693,504 B.

One-shot protocol from docs/suggest-full-latency.md, outside pytest:
``PYTHONHASHSEED=0 uv run --offline --no-sync python
data/suggest-measurement/measure_typing.py``. The obsolete original-payload
equivalence section was omitted because this task intentionally changes matches.
634 unseen prefixes after vocabulary-only prewarm, with empty resolution cache:
wall p50/p95/p99/max = 1.577/21.826/23.534/44.807 ms, zero calls >=50 ms;
thread CPU p95 = 21.821 ms. Vocabulary startup = 23.914 s, excluded from typing.
Separate 1,500 repeat calls: wall p95 = 1.660 ms. Load before/after = 7.95/9.63/12.73.

Fresh TestClient one-shot probes, with actual application lifespan:
fixture: all nine required/novel probes passed, including endpoi, бека and
qzxvnonexistent. Full index: all nine HTTP 200, eight semantic probes passed.
Full-catalogue limitation: линукс transliterates to Linux, but the top eight are
Linux Mint/CentOS/etc; Astra Linux is absent there. The fixture A1 passes.
The full probe retains this failed assertion; it is not reported as a pass.
Full API startup = 31.329 s; HTTP request times = 2.805..26.060 ms.

Ignored raw artifacts under data/suggest-measurement/ (SHA-256):
check-final.log: 8ed3ce5e2fee95e19f6b1c9c4f0f592186e3058968c3fad583559be69e1cad6b
typing.json: 7908abc02282eef4d32c2ce457d1ca32b0235d9c383e726aad80f3b1aa7dc1f6
api-first-use.json: 27ee8751e91bea033f7d820cf4aa49540054cc9c513f1ffae664d92a421eb10f
api-fixture.json: 61934fccb61076414778f51f679d17c0bc778184689b2421a8da990199e96128
"""

from pathlib import Path

import pytest

from search.feed import parse_feed
from search.suggest import suggest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


def names(result):
    return [p["name"] for p in result["products"]]


@pytest.mark.parametrize(
    ("query", "needle"),
    [
        ("бэкап", "Кибер Бэкап"),
        ("бекап", "Кибер Бэкап"),
        ("endpoint", "Kaspersky Endpoint Security"),
        ("линукс", "Astra Linux"),
    ],
)
def test_prefix_of_inner_word_suggests_product(catalogue, query, needle):
    assert any(needle in name for name in names(suggest(query, catalogue)))


def test_short_cyrillic_prefix_gets_no_invented_layout_fix(catalogue):
    result = suggest("бэк", catalogue)
    assert all(
        item["mechanism"] != "layout" for group in ("queries", "products") for item in result[group]
    )


def test_real_layout_fix_still_works(catalogue):
    result = suggest("fynbdbhec", catalogue)
    assert "антивирус" in [q["query"] for q in result["queries"]]
    assert any(q["mechanism"] == "layout" for q in result["queries"])
