"""Generic category aliases preserve ambiguous hardware/software prefixes."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed
from search.suggest import suggest

ROOT = Path(__file__).resolve().parents[1]
HARDWARE = "url:https://store.softline.ru/honeywell/1472g2d-2usb-5-r-320795/"


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def client(products):
    with TestClient(create_app(products=products)) as connection:
        yield connection


@pytest.mark.parametrize("query", ["Ска", "сканер", "Сканеры", "«СКАНЕР-", "Сканер уяз"])
def test_scanner_prefix_defers_scope_until_a_qualifier(client, query):
    payload = client.get("/suggest", params={"q": query}).json()
    keys = {p["product_key"] for p in payload["products"]}
    assert "group:46421" in keys
    if "уяз" in query.casefold():
        assert keys == {"group:46421"}
    else:
        assert HARDWARE in keys


def test_empty_category_target_keeps_layout_suggestions(products, tmp_path):
    # A control catalogue uses the real names and exactly the old knowledge.
    import yaml

    for name in ("aliases.yaml", "intents.yaml"):
        source = yaml.safe_load((ROOT / "knowledge" / name).read_text())
        source["entries"] = [r for r in source["entries"] if not r["id"].startswith("b2b-")]
        (tmp_path / name).write_text(yaml.safe_dump(source, allow_unicode=True))
    before = suggest("U", products, knowledge_dir=tmp_path)
    after = suggest("U", products)
    assert after == before
    assert {p["product_key"] for p in after["products"]} == {
        "url:https://store.softline.ru/graviton/149700-539400/",
        "url:https://store.softline.ru/suvenirnaia-produkciia/mug-003-539626/",
        "group:121231",
    }
