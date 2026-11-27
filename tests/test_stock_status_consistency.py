"""One stock status string for the selected SKU in the web card and the export."""

import json
import re
import shutil
import subprocess

from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.export_session import _card
from search.feed import parse_feed

IN_STOCK = "В наличии (по данным фида)"
OUT_OF_STOCK = "Нет в наличии по данным фида"
UNKNOWN = "Наличие уточняется"
APP_JS = project_path("web/app.js").read_text(encoding="utf-8")


def js_status(variants):
    """Run the shipped stockStatus() from app.js in Node."""
    match = re.search(r"  function stockStatus\(variant\) \{.*?\n  \}\n", APP_JS, re.S)
    assert match
    script = match.group(0) + (
        "\nconsole.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8'))"
        ".map(stockStatus)));")
    result = subprocess.run([shutil.which("node"), "-e", script], input=json.dumps(variants),
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def variant(attrs, available=False):
    return {"sku": "1", "name": "v", "available": available, "raw_fields": {"attributes": attrs}}


def export_status(v):
    html = _card({"name": "n", "selected_sku": "1", "variants": [v], "price": None})
    return re.findall(r"<p>([^<]*аличи[^<]*)</p>", html)


CASES = [
    (variant({"available": "true"}, True), IN_STOCK),
    (variant({"available": "false"}), OUT_OF_STOCK),
    (variant({"available": " TRUE "}, True), IN_STOCK),
    (variant({}), UNKNOWN),
    ({"sku": "1", "available": False}, UNKNOWN),
    (variant({"available": "maybe"}), UNKNOWN),
]


def test_a1_web_and_export_agree_on_synthetic_variants():
    assert js_status([c[0] for c in CASES]) == [c[1] for c in CASES]
    for v, expected in CASES:
        assert export_status(v) == [expected]


def test_a1_app_js_uses_the_helper_for_the_card():
    assert "${stockStatus(variant)}" in APP_JS


def test_a1_fixture_sku_504_is_out_of_stock_per_feed():
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    with TestClient(create_app(products=products)) as client:
        cards = client.get("/search", params={"q": "adobe incopy"}).json()["results"]
    card = next(c for c in cards if c["product_key"] == "group:556")
    selected = next(v for v in card["variants"] if v["sku"] == "504")
    card["selected_sku"] = "504"
    assert selected["raw_fields"]["attributes"]["available"] == "false"
    assert js_status([selected]) == [OUT_OF_STOCK]
    assert f"<p>{OUT_OF_STOCK}</p>" in _card(card)
