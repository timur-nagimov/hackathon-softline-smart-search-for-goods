"""Checks for genuine, source-attributed website evidence; no network requests."""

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
