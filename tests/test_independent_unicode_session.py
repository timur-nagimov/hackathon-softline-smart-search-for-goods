"""Synthetic Unicode session audit; no feed, network, index or mocked ranking.

Run this file directly to emit complete public observations for the dated report.
"""

import hashlib
import json
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from lxml import html

from search.api import create_app
from search.export_session import build_session, render_session
from search.models import Product, Variant

CASES = {
    "combining": "SYNTHETIC Cafe\u0301 / Café / и\u0306 / й",
    "astral": "SYNTHETIC 🧪 𐐀 👩\u200d💻 \ufe0f",
    "bidi": "SYNTHETIC left\u202eright\u202c \u2067عربي\u2069",
    "delimiters": 'SYNTHETIC 🧪 </h2><script>alert("&")</script> {"x":"\\n"} &lt;b&gt;',
}
KEYS = ["group:é", "group:e\u0301", "group:🧪", "group:left\u202eright\u202c"]


def catalogue(payload):
    """Duplicate and blank names deliberately do not define product identity."""
    return [Product(key, name, variants=[Variant(
        f"sku:{i}:🧪e\u0301", payload, f"https://example.invalid/{i}?x=1&y=%22",
        raw_fields={"audit": [payload, {"empty": "", "null": None}]},
    )], raw_fields={"synthetic": True, "identity": key})
        for i, (key, name) in enumerate(zip(KEYS, [payload, payload, "", ""], strict=True))]


def assert_identity(response, payload, products):
    """Independent source oracle: no rank/export helper computes expected values."""
    assert response["query"] == payload
    cards = response["results"]
    assert len(cards) == len(products)
    assert {c["product_key"] for c in cards} == set(KEYS)
    by_key = {p.product_key: p for p in products}
    for card in cards:
        product = by_key[card["product_key"]]
        variant = product.variants[0]
        assert card["name"] == product.name
        assert card["selected_sku"] == variant.sku
        assert card["url"] == variant.url
        assert card["variants"] == [variant.to_dict()]


def assert_document(document_text, payload, response):
    document = html.fromstring(document_text.encode("utf-8"))
    assert document.xpath("//h2/text()") == ["Запрос: " + payload]
    articles = document.xpath("//section/div[@class='grid'][1]/article")
    assert len(articles) == len(response["results"])
    for article, card in zip(articles, response["results"], strict=True):
        assert article.xpath("string(h4)") == card["name"]
        assert "Выбранный SKU: " + card["selected_sku"] in article.text_content()
        assert article.xpath(".//a/@href") == [card["url"]]
    assert not document.xpath("//script|//img|//iframe|//object|//embed|//svg|//form")
    assert not document.xpath("//@*[starts-with(translate(name(), 'ON', 'on'), 'on')]")


def observe(case, root):
    payload = CASES[case]
    products = catalogue(payload)
    queries = [payload]
    original = deepcopy([p.to_dict() for p in products])
    knowledge = root / "knowledge"
    knowledge.mkdir()
    evidence_file = knowledge / "audit-source.txt"
    evidence_file.write_text(payload, encoding="utf-8")
    source_before = evidence_file.read_bytes()
    # Public model conversion preserves original code points, including nested data.
    reconstructed = [Product.from_dict(json.loads(json.dumps(p.to_dict()))) for p in products]
    assert [p.to_dict() for p in reconstructed] == original
    session = build_session(queries, reconstructed, knowledge_dir=knowledge)
    snapshot = deepcopy(session)
    # Independent JSON decoder and UTF-8 byte round trip, rather than private _json().
    wire = json.dumps(session, ensure_ascii=False, allow_nan=False).encode("utf-8")
    decoded = json.loads(wire)
    assert decoded == snapshot
    response = decoded["queries"][0]["response"]
    assert decoded["queries"][0]["query"] == payload
    assert_identity(response, payload, products)
    expected_hash = hashlib.sha256(json.dumps(
        original, ensure_ascii=False, sort_keys=True, allow_nan=False,
    ).encode("utf-8")).hexdigest()
    assert session["source"]["catalog_sha256"] == expected_hash
    rendered = render_session(decoded)
    assert_document(rendered, payload, response)
    with TestClient(create_app(products=reconstructed, knowledge_dir=knowledge,
                               baseline_dir=root / "absent-baseline")) as client:
        # Encode all bytes independently from the HTTP library's params encoder.
        encoded = "".join(f"%{byte:02X}" for byte in payload.encode("utf-8"))
        http = client.get("/search?q=" + encoded)
        assert http.status_code == 200
        api = json.loads(http.content)
        assert_identity(api, payload, products)
        equivalent = deepcopy(api)
        equivalent.pop("catalog")
        assert equivalent == response
    assert session == snapshot
    assert decoded == snapshot
    assert queries == [payload]
    assert [p.to_dict() for p in products] == original
    assert [p.to_dict() for p in reconstructed] == original
    assert evidence_file.read_bytes() == source_before
    return {"session": decoded, "http_status": http.status_code, "http_json": api,
            "html": rendered}


@pytest.mark.parametrize("case", CASES)
def test_a1_a2_unicode_public_session_identity(case, tmp_path):
    observe(case, tmp_path)


@pytest.mark.parametrize("case", CASES)
def test_a2_oracle_rejects_corrupted_unicode_identity(case):
    products = catalogue(CASES[case])
    response = {"query": CASES[case], "results": [{
        "product_key": p.product_key, "name": p.name, "selected_sku": p.variants[0].sku,
        "url": p.variants[0].url, "variants": [p.variants[0].to_dict()],
    } for p in products]}
    assert_identity(response, CASES[case], products)
    # Conflating visually similar keys must fail even when names are duplicates.
    corrupted = deepcopy(response)
    corrupted["results"][1]["product_key"] = KEYS[0]
    with pytest.raises(AssertionError):
        assert_identity(corrupted, CASES[case], products)
    # Loss or replacement of a query code point must also fail the source oracle.
    corrupted = deepcopy(response)
    corrupted["query"] = CASES[case][:-1] + "\ufffd"
    with pytest.raises(AssertionError):
        assert_identity(corrupted, CASES[case], products)


@pytest.mark.parametrize("invalid", ["duplicate-key", "nul-query"])
def test_a2_invalid_boundary_rejected_without_input_changes(invalid, tmp_path):
    products = catalogue(CASES["combining"])
    queries = [CASES["combining"]]
    if invalid == "duplicate-key":
        products[1].product_key = products[0].product_key
        message = "product keys must be unique"
    else:
        queries[0] += "\x00"
        message = "without NUL"
    before = deepcopy([p.to_dict() for p in products])
    query_before = queries.copy()
    with pytest.raises(ValueError, match=message):
        build_session(queries, products, knowledge_dir=tmp_path)
    assert [p.to_dict() for p in products] == before
    assert queries == query_before


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="unicode-session-audit-") as temporary:
        observations = {}
        for name in CASES:
            root = Path(temporary) / name
            root.mkdir()
            observations[name] = observe(name, root)
        print(json.dumps(observations, ensure_ascii=True, indent=2, sort_keys=True))
