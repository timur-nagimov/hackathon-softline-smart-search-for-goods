"""Checks for genuine, source-attributed website evidence; no network requests."""

import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from lxml import html

FIXTURES = Path(__file__).parent / "fixtures/genuine_site"


def test_genuine_probe_sources_and_original_anchor_bytes():
    sources = json.loads((FIXTURES / "sources.json").read_text())
    assert {s["query"] for s in sources} == {"сервер", "astra linux", "qzxvplm123"}
    for source in sources:
        assert source["http_status"] == 200
        assert source["saved_by"] == "agent:A-1355"
        assert datetime.fromisoformat(source["fetched_at"]).utcoffset() is not None
        assert len(source["sha256"]) == 64 and source["raw_size"] > 400_000
        url = urlsplit(source["source_url"])
        assert url.netloc == "store.softline.ru" and url.path == "/search/"
        assert parse_qs(url.query)["query"] == [source["query"]]
        raw = (FIXTURES / source["snippet_path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source["snippet_sha256"]
        anchors = html.fragments_fromstring(raw.decode("utf-8"))
        assert len(anchors) == (5 if source["query"] == "qzxvplm123" else 10)
        assert all("b-product-item__description" in a.get("class") for a in anchors)
    server = html.fragments_fromstring((FIXTURES / "server-anchors.html").read_text())
    assert [a.text_content() for a in server[:4]] == [
        "Альт СП 10", "РЕД Виртуализация", "«Альт Домен»", "Wondershare PDFelement"
    ]


def test_widget_reference_is_attributed_nonchallenge_source_span():
    raw = (FIXTURES / "server-widget-reference.html").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "34b972910218b3df36e520bb03aeae2542e750112e8efd98686c0b7ea3eec370"
    )
    fragment = html.fromstring(raw).xpath("//link")[0]
    assert fragment.tag == "link" and fragment.get("rel") == "preconnect"
    assert fragment.get("href") == "//smartcaptcha.yandexcloud.net"


def test_captured_frozen_cohort_has_attributed_unchanged_source_spans():
    snapshot = json.loads((FIXTURES / "cohort_sources.json").read_text())
    corpus = FIXTURES.parents[2] / "data/eval/queries.csv"
    frozen = {r["query"]: r["query_id"] for r in csv.DictReader(corpus.open())
              if r["split"] == "test"}
    assert hashlib.sha256(corpus.read_bytes()).hexdigest() == snapshot["corpus_sha256"]
    sources = snapshot["original_responses"]
    assert len(sources) == len({s["query"] for s in sources}) >= 100
    for source in sources:
        assert source["query_id"] == frozen[source["query"]]
        assert source["http_status"] == 200
        assert source["saved_by"] == "agent:A-1355"
        assert datetime.fromisoformat(source["fetched_at"]).utcoffset() is not None
        assert parse_qs(urlsplit(source["source_url"]).query)["query"] == [source["query"]]
        raw = (FIXTURES.parents[2] / source["snippet_path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source["snippet_sha256"]
    excluded = snapshot["unavailable_redirects"]
    assert all(s["http_status"] == 302 for s in excluded)
    assert {s["query"] for s in sources}.isdisjoint(s["query"] for s in excluded)
    assert {s["query"] for s in sources + excluded} == set(frozen)
