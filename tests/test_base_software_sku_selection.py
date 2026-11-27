"""Source-backed base/add-on selection through the public rules pipeline."""

import json
import subprocess
from copy import deepcopy
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient
from test_web_long_query import DOM_TEST, Elements

from search import project_path
from search.api import create_app
from search.build import build_index, load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search

FIXTURE = project_path("tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("base-offer") / "index"
    build_index(FIXTURE, index)
    return parse_feed(FIXTURE), load_products(index), index


def test_a1_genuine_anydesk_source_witness_and_backend_parity(catalogue, monkeypatch):
    monkeypatch.delenv("SEARCH_LLM_API_KEY", raising=False)
    products, persisted, index = catalogue
    offers = {o.get("id"): o for o in ElementTree.parse(FIXTURE).iter("offer")}
    base, addon = offers["402265"], offers["494431"]
    assert "лицензия на 1 год" in base.findtext("name")
    assert "Additional Managed Devices" in addon.findtext("name")
    assert base.findtext("param[@name='Тип лицензии']") == "Полная версия"
    assert addon.findtext("param[@name='Тип лицензии']") == "Полная версия"
    direct = search("AnyDesk", products)["results"][0]
    fts = search("AnyDesk", persisted, index_dir=index)["results"][0]
    with TestClient(create_app(index_dir=index)) as client:
        response = client.get("/search", params={"q": "AnyDesk"})
        assert response.status_code == 200
        http = response.json()["results"][0]
        assert client.get("/").status_code == 200
    for card in (direct, fts, http):
        assert card["product_key"] == "group:306539"
        assert card["selected_sku"] == "402265"
        assert card["price"] == float(base.findtext("price")) == 37358
        assert card["url"] == base.findtext("url")
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        assert selected["name"] == base.findtext("name")
        assert len(card["variants"]) == 11
        assert card["relevant"] and card["section"] == "Точное совпадение"


def offer(sku, title, price=1, **kwargs):
    return Variant(sku, title, f"https://example.test/{sku}", price=price,
                   available=True, **kwargs)


@pytest.mark.parametrize("addon", [
    "Additional Concurrent connection", "Additional Users", "Additional Managed Devices",
    "Custom Namespace", "Upgrade only", "Add-on", "дополнительное подключение",
    "дополнительный пользователь", "дополнительное устройство", "дополнение",
])
@pytest.mark.parametrize("source", ["title", "parameter"])
def test_a1_unseen_family_source_semantics_override_cheaper_addon(addon, source):
    extra = offer("cheap", "Nebula Relay " + (addon if source == "title" else "лицензия"),
                  params=[{"name": "Тип лицензии", "value": addon, "unit": None}]
                  if source == "parameter" else [])
    base = offer("base", "Nebula Relay лицензия на 1 год", 150)
    p = Product("synthetic:relay", "Nebula Relay", variants=[extra, base])
    before = deepcopy(p)
    card = search("Nebula Relay", [p])["results"][0]
    assert card["selected_sku"] == base.sku
    assert (card["price"], card["url"]) == (base.price, base.url)
    assert p == before


def test_a1_unseen_family_persisted_fts_and_real_http(tmp_path):
    # Authored test feed, never represented as genuine catalogue observations.
    feed = tmp_path / "synthetic.xml"
    root = ElementTree.Element("yml_catalog")
    shop = ElementTree.SubElement(root, "shop")
    categories = ElementTree.SubElement(shop, "categories")
    ElementTree.SubElement(categories, "category", id="900").text = "Remote tools"
    ElementTree.SubElement(categories, "category", id="901", parentId="900").text = "Quartz Bridge"
    offers = ElementTree.SubElement(shop, "offers")
    for sku, title, price in [
        ("extension", "Quartz Bridge Additional Concurrent Connection", 1),
        ("licence", "Quartz Bridge licence for 1 year", 400),
    ]:
        row = ElementTree.SubElement(offers, "offer", id=sku, group_id="901", available="true")
        for name, value in [("name", title), ("categoryId", "900"), ("price", str(price)),
                            ("url", f"https://example.test/{sku}")]:
            ElementTree.SubElement(row, name).text = value
        for name, value in [("Тип продукта", "софт"), ("Тип лицензии", "Полная версия")]:
            ElementTree.SubElement(row, "param", name=name).text = value
    ElementTree.ElementTree(root).write(feed, encoding="utf-8")
    index = tmp_path / "index"
    build_index(feed, index)
    direct = search("Quartz Bridge", parse_feed(feed))["results"][0]
    fts = search("Quartz Bridge", load_products(index), index)["results"][0]
    with TestClient(create_app(index_dir=index)) as client:
        http = client.get("/search", params={"q": "Quartz Bridge"}).json()["results"][0]
    for card in (direct, fts, http):
        assert card["selected_sku"] == "licence"
        assert card["price"] == 400 and card["url"] == "https://example.test/licence"
        assert card["relevant"] and card["constraint_status"] == {}


@pytest.mark.parametrize(("query", "sku"), [
    ("additional connection AnyDesk", "404142"),
    ("Custom Namespace AnyDesk", "404144"),
    ("additional managed devices AnyDesk", "494431"),
])
def test_a2_explicit_genuine_addon_remains_selected(catalogue, query, sku):
    products, persisted, index = catalogue
    witness = next(v for p in products for v in p.variants if v.sku == sku)
    cards = [search(query, products)["results"][0],
             search(query, persisted, index_dir=index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        cards.append(client.get("/search", params={"q": query}).json()["results"][0])
    for card in cards:
        assert card["selected_sku"] == sku
        assert (card["price"], card["url"]) == (witness.price, witness.url)


@pytest.mark.parametrize(("query", "sku", "price"), [
    ("astra linux", "517991", 3100),
    ("Microsoft Office для дома и бизнеса", "473582", 36584),
])
def test_a2_genuine_controls_keep_source_selection(catalogue, query, sku, price):
    products, _, _ = catalogue
    card = search(query, products)["results"][0]
    assert (card["selected_sku"], card["price"]) == (sku, price)
    source = next(v for p in products for v in p.variants if v.sku == sku)
    assert card["url"] == source.url


def test_a2_renewal_and_hard_requirements_precede_base_preference():
    p = Product("synthetic:relay", "Nebula Relay Special Edition", variants=[
        offer("base", "Nebula Relay 4.0 Common Edition Windows на 2 пользователей на 1 год "
              "новая лицензия", 100),
        offer("fits", "Nebula Relay 5.0 Special Edition Linux на 8 пользователей на 2 года "
              "продление дополнительного подключения", 5),
    ])
    query = ("Nebula Relay Special Edition версия 5.0 на Linux "
             "на 8 пользователей на 2 года продление")
    card = search(query, [p])["results"][0]
    assert card["selected_sku"] == "fits"
    assert set(card["constraint_status"].values()) == {"match"}
    assert (card["price"], card["url"]) == (5, p.variants[1].url)


@pytest.mark.parametrize("title", ["Nebula Relay дополнительное подключение", "Nebula Relay"])
def test_a2_no_base_entitlement_invented_for_addon_or_unknown_only(title):
    p = Product("synthetic:relay", "Nebula Relay", variants=[offer("only", title)])
    card = search("Nebula Relay", [p])["results"][0]
    assert card["selected_sku"] == "only"
    assert "базовая лицензия подтверждена" not in card["explanation"].lower()
    assert card["constraint_status"] == {}
    assert card["variants"] == [p.variants[0].to_dict()]


@pytest.mark.parametrize(("clause", "field", "wrong", "right"), [
    ("версия 5.0", "Версия", "4.0", "5.0"),
    ("на 8 пользователей", "К-во пользователей до", "2", "8"),
    ("на 9 устройств", "К-во устройств", "2", "9"),
    ("на 2 года", "Срок действия", "12 мес.", "24 мес."),
    ("на Linux", "Операционная система", "Windows", "Linux"),
])
def test_a2_each_hard_requirement_beats_a_base_offer(clause, field, wrong, right):
    def param(value):
        return [{"name": field, "value": value, "unit": None}]

    p = Product("synthetic:relay", "Nebula Relay", variants=[
        offer("base", "Nebula Relay лицензия", params=param(wrong)),
        offer("addon", "Nebula Relay дополнительное устройство", 100, params=param(right)),
    ])
    card = search("Nebula Relay " + clause, [p])["results"][0]
    assert card["relevant"]
    assert card["selected_sku"] == "addon"
    assert set(card["constraint_status"].values()) == {"match"}
    assert card["price"] == 100 and card["url"] == p.variants[1].url


def test_a2_sibling_description_and_type_do_not_prove_unknown_offer_is_base():
    p = Product("synthetic:relay", "Nebula Relay лицензия", description="Полная версия",
                variants=[offer("addon", "Nebula Relay additional user", 2),
                          offer("unknown", "Nebula Relay", 3)])
    before = deepcopy(p)
    card = search(p.name, [p])["results"][0]
    assert card["selected_sku"] == "addon"
    assert "базовая лицензия этим предложением не подтверждена" in card["explanation"]
    assert p == before


def test_a2_generic_explicit_addon_keeps_a_more_expensive_extension_eligible():
    p = Product("synthetic:relay", "Nebula Relay", variants=[
        offer("base", "Nebula Relay лицензия", 1),
        offer("addon", "Nebula Relay Additional User", 100),
    ])
    card = search("дополнение Nebula Relay", [p])["results"][0]
    assert card["relevant"] and card["selected_sku"] == "addon"
    assert card["price"] == 100 and card["url"] == p.variants[1].url


def test_a1_normal_demo_assets_render_the_http_selected_base(catalogue):
    _, _, index = catalogue
    with TestClient(create_app(index_dir=index)) as client:
        data = client.get("/search", params={"q": "AnyDesk"}).json()
        html = client.get("/").text
        script = client.get("/app.js").text
    harness = DOM_TEST.split("let timer = null;")[0] + r"""
Element.prototype.prepend = function(...nodes) { this.children.unshift(...nodes); };
document.createTextNode = text => Object.assign(new Element(), {textContent: text});
global.fetch = async () => ({ok: true, json: async () => data.response});
vm.runInThisContext(data.script);
const walk = n => [n, ...n.children.flatMap(walk)];
(async () => {
  input.value = 'AnyDesk';
  await nodes['search-form'].fire('submit');
  const card = nodes.results.querySelectorAll('.card').find(
    n => n.dataset.productKey === 'group:306539');
  assert.ok(card, status.textContent);
  const all = walk(card);
  assert.ok(all.some(n => n.textContent === new Intl.NumberFormat('ru-RU').format(37358) + ' ₽'));
  assert.ok(all.some(n => n.href === 'https://store.softline.ru/anydesk/-402265/'));
  assert.ok(all.some(n => n.textContent.includes('SKU: 402265')));
})().catch(error => {console.error(error); process.exitCode = 1;});
"""
    result = subprocess.run(["node", "-e", harness], input=json.dumps({
        "elements": Elements(html).elements, "script": script, "response": data,
    }), capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("query", [
    "Сканер-ВС дополнительный IP", "дополнительный IP Сканер-ВС",
    "Сканер-ВС дополнительный IP к лицензии на 1 год",
    "дополнительный IP к лицензии Сканер-ВС",
    "Эшелон Сканер-ВС дополнительный IP-адрес",
])
def test_a2_review_additional_ip_source_and_backend_parity(catalogue, query):
    products, persisted, index = catalogue
    witness = ElementTree.parse(FIXTURE).find(".//offer[@id='519523']")
    assert "дополнительный IP" in witness.findtext("name")
    assert witness.findtext("param[@name='Тип лицензии']") == "Add-on"
    cards = [search(query, products)["results"][0],
             search(query, persisted, index_dir=index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        cards.append(client.get("/search", params={"q": query}).json()["results"][0])
    for card in cards:
        assert card["product_key"] == "group:46421" and card["relevant"]
        assert card["selected_sku"] == witness.get("id")
        assert (card["price"], card["url"]) == (
            float(witness.findtext("price")), witness.findtext("url"))


@pytest.mark.parametrize("query", [
    "AnyDesk без дополнительных подключений",
    "AnyDesk не нужно дополнительное подключение", "AnyDesk без add-on",
    "AnyDesk кроме дополнительных подключений", "AnyDesk without additional connections",
])
def test_a2_review_negated_addon_keeps_source_base(catalogue, query):
    products, persisted, index = catalogue
    witness = ElementTree.parse(FIXTURE).find(".//offer[@id='402265']")
    cards = [search(query, products)["results"][0],
             search(query, persisted, index_dir=index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        cards.append(client.get("/search", params={"q": query}).json()["results"][0])
    for card in cards:
        assert card["relevant"] and card["selected_sku"] == witness.get("id")
        assert (card["price"], card["url"]) == (
            float(witness.findtext("price")), witness.findtext("url"))


@pytest.mark.parametrize("role", [
    "дополнительный IP", "additional IP address", "дополнительное рабочее место",
    "additional seat", "дополнительная лицензия", "additional licence",
])
def test_a2_unseen_addon_roles_are_symmetric_and_negation_is_scoped(role):
    p = Product("synthetic:relay", "Nebula Relay", variants=[
        offer("addon", "Nebula Relay " + role, 1),
        offer("base", "Nebula Relay лицензия", 150),
        offer("namespace", "Nebula Relay Custom Namespace", 200),
    ])
    for query, sku in [
        ("Nebula Relay", "base"), (role + " Nebula Relay", "addon"),
        ("Nebula Relay без " + role, "base"),
        ("не только " + role + " Nebula Relay", "addon"),
        ("not only " + role + " Nebula Relay", "addon"),
        ("без " + role + ", Custom Namespace Nebula Relay", "namespace"),
        ("Custom Namespace Nebula Relay, но без " + role, "namespace"),
    ]:
        card = search(query, [p])["results"][0]
        assert card["relevant"] and card["selected_sku"] == sku, query


def test_a2_review_plain_renewal_prefers_base_renewal(catalogue):
    products, persisted, index = catalogue
    witness = ElementTree.parse(FIXTURE).find(".//offer[@id='487019']")
    assert "Продление лицензии" in witness.findtext("name")
    assert witness.findtext("param[@name='Тип лицензии']") == "Продление"
    query = "продление Сканер-ВС"
    cards = [search(query, products)["results"][0],
             search(query, persisted, index_dir=index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        cards.append(client.get("/search", params={"q": query}).json()["results"][0])
    for card in cards:
        assert card["selected_sku"] == witness.get("id")
        assert card["constraint_status"]["license_type"] == "match"
        assert (card["price"], card["url"]) == (
            float(witness.findtext("price")), witness.findtext("url"))


def test_a2_explicit_additional_ip_renewal_keeps_addon(catalogue):
    products, persisted, index = catalogue
    witness = ElementTree.parse(FIXTURE).find(".//offer[@id='519524']")
    assert "дополнительный IP к продлению" in witness.findtext("name")
    assert {p.text for p in witness.findall("param[@name='Тип лицензии']")} == {
        "Продление", "Add-on"}
    query = "дополнительный IP к продлению Сканер-ВС"
    cards = [search(query, products)["results"][0],
             search(query, persisted, index_dir=index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        cards.append(client.get("/search", params={"q": query}).json()["results"][0])
    for card in cards:
        assert card["selected_sku"] == witness.get("id")
        assert card["constraint_status"]["license_type"] == "match"
        assert (card["price"], card["url"]) == (
            float(witness.findtext("price")), witness.findtext("url"))


def test_a2_missing_requested_addon_role_is_reported(catalogue):
    products, _, _ = catalogue
    card = search("дополнительный пользователь AnyDesk", products)["results"][0]
    assert "тип дополнения выбранным SKU не подтвержден" in card["explanation"]
    assert card["section"] == "Требует проверки ограничений"


def test_a2_genuine_additional_workplace_does_not_claim_base(catalogue):
    products, persisted, index = catalogue
    witness = ElementTree.parse(FIXTURE).find(".//offer[@id='530679']")
    assert "дополнительное рабочее место" in witness.findtext("name")
    query = "Dental4Windows"
    cards = [search(query, products)["results"][0],
             search(query, persisted, index_dir=index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        cards.append(client.get("/search", params={"q": query}).json()["results"][0])
    for card in cards:
        assert card["selected_sku"] == witness.get("id")
        assert (card["price"], card["url"]) == (
            float(witness.findtext("price")), witness.findtext("url"))
        assert "базовая лицензия этим предложением не подтверждена" in card["explanation"]
