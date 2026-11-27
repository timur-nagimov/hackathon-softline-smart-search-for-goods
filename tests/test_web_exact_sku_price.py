"""Exact source prices through /search and the actual app.js DOM event handlers."""

import json
import subprocess
import sys
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from test_web_long_query import DOM_TEST, Elements

from search.api import create_app
from search.models import Product, Variant

QUERY = "Synthetic Nimbus на 2 года"
CASES = [
    (0.000000125, "USD", "0,000000125 USD"),
    (731.125, "CHF", "731,125 CHF"),
    (12345, "RUB", "12 345 ₽"),
    (12345, "RUR", "12 345 ₽"),
    (None, "EUR", "Цена по запросу"),
    (1234567890123.125, "EUR", "1 234 567 890 123,125 EUR"),
    (sys.float_info.max, "USD", None),
    (float.fromhex("0x0.0000000000001p-1022"), "JPY", None),
    (0.12345678901234566, "GBP", "0,12345678901234566 GBP"),
]

HARNESS = DOM_TEST.split("let timer = null;")[0] + r"""
Object.defineProperty(Element.prototype, 'label', {
  get() { return this.textContent.replace(/[\t\n\f\r ]+/g, ' ').trim(); }
});
global.fetch = async url => {
  assert.ok(url.startsWith('/search?'), url);
  return {ok: true, json: async () => data.response};
};
vm.runInThisContext(data.script);
const descendants = node => [node, ...node.children.flatMap(descendants)];
const normalized = text => text.replace(/\u00a0|\u202f/g, ' ');
(async () => {
  input.value = data.response.query;
  await nodes['search-form'].fire('submit');
  const article = descendants(nodes.results).find(n => n.className === 'card');
  assert.ok(article, status.textContent);
  const priceText = () => normalized(
    descendants(article).find(n => n.className === 'price').textContent);
  const initial = priceText();
  const select = descendants(article).find(n => n.events.change);
  const row = data.response.results[0];
  const original = row.variants.findIndex(v => v.sku === row.selected_sku);
  assert.equal(select.value, String(original));
  select.value = String(1 - original);
  await select.fire('change');
  assert.equal(priceText(), '12 345 ₽');
  select.value = String(original);
  await select.fire('change');
  assert.equal(priceText(), initial);
  const savings = descendants(article).filter(n => n.className === 'saving')
    .map(n => normalized(n.textContent));
  console.log(JSON.stringify({initial, switchedBack: priceText(), savings}));
})().catch(error => {console.error(error); process.exitCode = 1;});
"""


def render_price(amount, currency, oldprice=None):
    product = Product(
        "group:synthetic-nimbus", "Synthetic Nimbus", available=True,
        raw_fields={"catalog_date": "2026-11-25 14:12"}, variants=[
            Variant("ordinary", "Synthetic Nimbus 12 месяцев", "https://example.invalid/12",
                    price=12345, currency="RUB", params=[
                        {"name": "Срок действия", "value": "12 мес.", "unit": None}]),
            Variant("selected", "Synthetic Nimbus 24 месяца", "https://example.invalid/24",
                    price=amount, currency=currency, oldprice=oldprice, available=True, params=[
                        {"name": "Срок действия", "value": "24 мес.", "unit": None}]),
        ])
    with TestClient(create_app(products=[product])) as client:
        response = client.get("/search", params={"q": QUERY})
        assert response.status_code == 200
        payload = response.json()
        card = payload["results"][0]
        assert card["selected_sku"] == "selected"
        assert card["price"] == amount
        assert next(v for v in card["variants"] if v["sku"] == "selected")["price"] == amount
        page = client.get("/")
        script = client.get("/app.js")
        assert page.status_code == script.status_code == 200
    result = subprocess.run(
        ["node", "-e", HARNESS], input=json.dumps({
            "elements": Elements(page.text).elements,
            "script": script.text, "response": payload,
        }), text=True, capture_output=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout), card


@pytest.mark.parametrize("amount,currency,expected", CASES)
def test_a1_exact_selected_price_on_initial_render_and_sku_switch(amount, currency, expected):
    rendered, card = render_price(amount, currency)
    text = rendered["initial"]
    if expected is not None:
        assert text == expected
    assert rendered["switchedBack"] == text
    if amount is not None:
        digits, unit = text.rsplit(" ", 1)
        assert unit == ("₽" if currency in {"RUR", "RUB"} else currency)
        assert "e" not in digits.lower()
        assert Decimal(digits.replace(" ", "").replace(",", ".")) == Decimal(str(card["price"]))


@pytest.mark.parametrize("amount,oldprice,currency,expected_price,expected_saving", [
    (19.8, 19.9, "CHF", "19,8 CHF", "Прежняя цена: 19,9 CHF · Экономия: 0,1 CHF"),
    (3100, 4200, "RUR", "3 100 ₽", "Прежняя цена: 4 200 ₽ · Экономия: 1 100 ₽"),
    (731.125, 800, "CHF", "731,125 CHF", "Прежняя цена: 800 CHF · Экономия: 68,88 CHF"),
])
def test_a1_computed_savings_preserve_existing_format(
    amount, oldprice, currency, expected_price, expected_saving,
):
    rendered, card = render_price(amount, currency, oldprice=oldprice)
    assert card["badges"][0]["evidence_status"] == "feed"
    assert rendered["initial"] == expected_price
    assert rendered["savings"] == [expected_saving]
