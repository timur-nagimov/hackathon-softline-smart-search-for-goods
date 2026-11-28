"""Business buyers first: who may buy a licence orders and labels editions (T-1681).

Source witnesses are read from the raw fixture XML, independently of the parser and ranker.
"""

import json
import subprocess
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient
from test_web_long_query import DOM_TEST, Elements

from search import project_path
from search.api import create_app
from search.build import build_index, load_products
from search.buyer_eligibility import (
    ACADEMIC,
    COMMERCIAL,
    DEFAULT_BUYER,
    ELIGIBLE,
    GOVERNMENT,
    HOME,
    INDIVIDUAL,
    NONPROFIT,
    PREFERRED,
    RESTRICTED,
    assess,
    buyer_request,
    edition_name,
    eligibility,
    sku_evidence,
)
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import _select_variants, search
from search.understand import understand

FIXTURE = project_path("tests/fixtures/feed_sample.xml")
COMMERCIAL_QUERIES = [
    "офис для коммерческой организации на 7 пользователей",
    "офис для ООО на 7 пользователей",
    "р 7 офис",
]
ANTIVIRUS = "нужен антивирус для 10 компьютеров на Astra"
RESTRICTING_VALUES = {"Академическая", "Для дома", "Государственная", "Некоммерческая"}


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("buyer-eligibility") / "index"
    build_index(FIXTURE, index)
    offers = {o.get("id"): o for o in ElementTree.parse(FIXTURE).iter("offer")}
    return parse_feed(FIXTURE), load_products(index), index, offers


@pytest.fixture(scope="module")
def http(catalogue):
    _, _, index, _ = catalogue
    with TestClient(create_app(index_dir=index)) as client:
        yield client


def responses(catalogue, http, query):
    """The same query through the in-memory engine, the FTS index and the HTTP route."""
    products, persisted, index, _ = catalogue
    response = http.get("/search", params={"q": query})
    assert response.status_code == 200
    return [search(query, products), search(query, persisted, index_dir=index), response.json()]


def source_values(offer, name):
    return {param.text for param in offer.findall(f"param[@name='{name}']")}


def restricted_in_source(offer):
    """Raw XML: an academic/home/government/non-profit organisation type or an only-individual
    customer type restricts the SKU for a legal entity; no ranking code is consulted."""
    organisation = source_values(offer, "Тип организации")
    if organisation:
        return "Коммерческая" not in organisation and bool(organisation & RESTRICTING_VALUES)
    return source_values(offer, "Пользователь") == {"Физлицо"}


@pytest.mark.parametrize("query", COMMERCIAL_QUERIES)
def test_a1_commercial_buyer_never_gets_the_academic_r7_edition_first(catalogue, http, query):
    offers = catalogue[3]
    assert source_values(offers["267744"], "Тип организации") == {"Академическая"}
    for data in responses(catalogue, http, query):
        first = data["results"][0]
        assert first["relevant"]
        assert first["selected_sku"] != "267744"
        assert not restricted_in_source(offers[first["selected_sku"]])
        assert first["buyer_eligibility"]["status"] in {ELIGIBLE, PREFERRED}
        assert data["buyer"]["segments"] == [COMMERCIAL]


def test_a1_r7_academic_edition_is_kept_lower_with_a_visible_note(catalogue, http):
    for data in responses(catalogue, http, "р 7 офис"):
        assert data["buyer"]["explicit"] is False
        keys = [card["product_key"] for card in data["results"]]
        relevant = [card for card in data["results"] if card["relevant"]]
        academic = next(card for card in relevant if card["selected_sku"] == "267744")
        # Never hidden: still a relevant card, only ordered after the eligible editions.
        assert keys.index(academic["product_key"]) == len(relevant) - 1
        assert {"group:222227", "group:330399"} <= {card["product_key"] for card in relevant}
        verdict = academic["buyer_eligibility"]
        assert verdict["status"] == RESTRICTED and verdict["segments"] == [ACADEMIC]
        assert verdict["evidence"] == "Тип организации: Академическая"
        assert verdict["note"] in academic["explanation"]
        assert "Ограничение покупателя" in academic["explanation"]
        assert "коммерческая организация" in academic["explanation"]
        assert academic["score_components"]["buyer_eligibility"] == -1000


def test_a1_antivirus_for_astra_has_no_home_or_individual_card_first(catalogue, http):
    offers = catalogue[3]
    for data in responses(catalogue, http, ANTIVIRUS):
        first = data["results"][0]
        assert first["relevant"]
        offer = offers[first["selected_sku"]]
        assert "Для дома" not in source_values(offer, "Тип организации")
        assert source_values(offer, "Пользователь") != {"Физлицо"}
        assert not restricted_in_source(offer)
        relevant = [card for card in data["results"] if card["relevant"]]
        statuses = [card["buyer_eligibility"]["status"] for card in relevant]
        assert statuses == sorted(statuses, key=lambda status: status == RESTRICTED)


def test_a1_home_antivirus_editions_follow_business_ones_on_a_broad_query(catalogue):
    products = catalogue[0]
    cards = search("антивирус для astra linux", products, limit=40)["results"]
    relevant = [card for card in cards if card["relevant"]]
    restricted = [card for card in relevant if card["buyer_eligibility"]["status"] == RESTRICTED]
    # Kaspersky Standard/Plus/Premium and Dr.Web home editions remain listed and labelled.
    home = {"group:341252", "group:341263", "group:341274", "group:192868", "group:193420"}
    assert home <= {card["product_key"] for card in restricted}
    first_restricted = relevant.index(restricted[0])
    assert all(c["buyer_eligibility"]["status"] == RESTRICTED for c in relevant[first_restricted:])
    for card in restricted:
        assert "Ограничение покупателя" in card["explanation"]


@pytest.mark.parametrize("query", ["р 7 офис для вуза", "р7 офис для университета"])
def test_a2_explicit_academic_buyer_selects_the_academic_edition(catalogue, http, query):
    for data in responses(catalogue, http, query):
        assert data["buyer"]["segments"] == [ACADEMIC] and data["buyer"]["explicit"]
        assert "unavailable_identity" not in data["understanding"]["constraints"]
        first = data["results"][0]
        assert (first["product_key"], first["selected_sku"]) == ("group:222293", "267744")
        assert first["buyer_eligibility"]["status"] == PREFERRED
        assert first["buyer_eligibility"]["note"] in first["explanation"]
        # The commercial editions remain listed: an organisation may buy them as well.
        assert {"group:222227", "group:330399"} <= {
            card["product_key"] for card in data["results"] if card["relevant"]
        }


@pytest.mark.parametrize("query", ["kaspersky для дома", "касперский для дома"])
def test_a2_explicit_home_buyer_puts_a_home_edition_first(catalogue, http, query):
    offers = catalogue[3]
    for data in responses(catalogue, http, query):
        assert data["buyer"]["segments"] == [HOME]
        first = data["results"][0]
        assert first["relevant"] and first["vendor"] == "Лаборатория Касперского"
        assert source_values(offers[first["selected_sku"]], "Тип организации") == {"Для дома"}
        assert first["buyer_eligibility"]["status"] == PREFERRED
        assert "Для дома" in first["explanation"]


def test_a2_restricted_note_is_rendered_on_the_demo_card(catalogue):
    _, _, index, _ = catalogue
    with TestClient(create_app(index_dir=index)) as client:
        data = client.get("/search", params={"q": "р 7 офис"}).json()
        html = client.get("/").text
        script = client.get("/app.js").text
    harness = DOM_TEST.split("let timer = null;")[0] + r"""
Element.prototype.prepend = function(...nodes) { this.children.unshift(...nodes); };
document.createTextNode = text => Object.assign(new Element(), {textContent: text});
global.fetch = async () => ({ok: true, json: async () => data.response});
vm.runInThisContext(data.script);
const walk = n => [n, ...n.children.flatMap(walk)];
(async () => {
  input.value = 'р 7 офис';
  await nodes['search-form'].fire('submit');
  const cards = nodes.results.querySelectorAll('.card');
  const keys = cards.map(n => n.dataset.productKey);
  const academic = cards.find(n => n.dataset.productKey === 'group:222293');
  assert.ok(academic, status.textContent);
  assert.ok(keys.indexOf('group:222227') < keys.indexOf('group:222293'));
  assert.ok(keys.indexOf('group:330399') < keys.indexOf('group:222293'));
  const text = walk(academic).map(n => n.textContent || '').join('\n');
  assert.ok(text.includes('Ограничение покупателя: лицензия для образовательных организаций'));
  assert.ok(text.includes('SKU: 267744'));
  const legal = cards.find(n => n.dataset.productKey === 'group:222227');
  assert.ok(!walk(legal).some(n => (n.textContent || '').includes('Ограничение покупателя')));
})().catch(error => {console.error(error); process.exitCode = 1;});
"""
    result = subprocess.run(["node", "-e", harness], input=json.dumps({
        "elements": Elements(html).elements, "script": script, "response": data,
    }), capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_eligible_sku_is_selected_inside_a_mixed_product(catalogue):
    products, _, _, offers = catalogue
    backup = next(p for p in products if p.product_key == "group:173614")
    # Base selection precedes price; buyer selection still precedes the offer role.
    assert _select_variants(backup, {})[0][0].sku == "530606"
    assert source_values(offers["530623"], "Тип организации") == {"Академическая"}
    for sku in ("530623", "499972"):
        assert source_values(offers[sku], "Тип лицензии") == {
            "Техподдержка", "Перекрестное обновление",
        }
    assert source_values(offers["530606"], "Тип организации") == {"Академическая"}
    assert source_values(offers["530606"], "Тип лицензии") == {"Полная версия"}
    card = search("Кибер Бэкап Стандартная редакция", products)["results"][0]
    assert card["product_key"] == "group:173614"
    assert source_values(offers[card["selected_sku"]], "Тип организации") == {"Коммерческая"}
    assert card["selected_sku"] == "421471"
    assert source_values(offers[card["selected_sku"]], "Тип лицензии") == {"Полная версия"}
    # Explicit academic buyers get the academic SKU of the same product.
    academic = search("Кибер Бэкап Стандартная редакция для вуза", products)["results"][0]
    assert academic["product_key"] == "group:173614"
    assert source_values(offers[academic["selected_sku"]], "Тип организации") == {"Академическая"}
    assert academic["buyer_eligibility"]["status"] == PREFERRED


@pytest.mark.parametrize("query", [
    # Commercial buyer words never strip an identity.
    "Microsoft Office 2021 для дома и бизнеса",
    # The fixture has no academic МойОфис edition: the request stays honestly absent.
    "МойОфис для вуза",
])
def test_absent_edition_stays_absent(catalogue, query):
    products = catalogue[0]
    my_office = [p for p in products if p.name.startswith("МойОфис")]
    assert my_office and not any(
        ACADEMIC in (sku_evidence(v, p) or DEFAULT_BUYER).segments
        for p in my_office for v in p.variants
    )
    data = search(query, products)
    assert data["understanding"]["constraints"]["unavailable_identity"]
    assert data["relevant_count"] == 0


@pytest.mark.parametrize("query", [
    "microsoft office для ООО",
    "microsoft office для коммерческой организации",
])
def test_commercial_buyer_words_keep_the_named_product(catalogue, http, query):
    """On main these read as the absent product «microsoft office для ооо» (0 relevant)."""
    products, offers = catalogue[0], catalogue[3]

    def shown(text):
        cards = search(text, products, limit=60)["results"]
        return {card["product_key"] for card in cards if card["relevant"]}

    # The buyer words change the order only, never which products match.
    assert shown(query) == shown("microsoft office") and len(shown(query)) > 4
    for data in responses(catalogue, http, query):
        assert data["buyer"]["segments"] == [COMMERCIAL] and data["buyer"]["explicit"]
        assert "unavailable_identity" not in data["understanding"]["constraints"]
        assert data["relevant_count"] == len(shown(query))
        relevant = [card for card in data["results"] if card["relevant"]]
        first = relevant[0]
        assert first["buyer_eligibility"]["status"] == PREFERRED
        assert "Коммерческая" in source_values(offers[first["selected_sku"]], "Тип организации")
        # Strict ordering for an explicit buyer: preferred, then eligible, then restricted.
        statuses = [card["buyer_eligibility"]["status"] for card in relevant]
        assert statuses == sorted(statuses, key=[PREFERRED, ELIGIBLE, RESTRICTED].index)


@pytest.mark.parametrize("query", ["р7 офис для учебного центра", "р7 офис центра для вуза"])
def test_unavailable_reduced_reading_keeps_the_original_reading(catalogue, query):
    """A re-read without buyer words is adopted only when it finds the product.

    'учебный центр' (a training centre) is not an educational institution, so it names
    no academic buyer; the identity reading then stays exactly as without this helper.
    """
    products = catalogue[0]
    data = search(query, products)
    original = understand(query, products, project_path("knowledge"))
    assert data["understanding"]["constraints"]["unavailable_identity"] == (
        original.constraints["unavailable_identity"]
    )
    assert data["relevant_count"] == 0


def test_explicit_academic_buyer_orders_a_category(catalogue):
    products = catalogue[0]
    data = search("Кибер Бэкап для школы", products)
    relevant = [card for card in data["results"] if card["relevant"]]
    statuses = [card["buyer_eligibility"]["status"] for card in relevant]
    assert statuses[:2] == [PREFERRED, PREFERRED]
    assert statuses == sorted(statuses, key=[PREFERRED, ELIGIBLE, RESTRICTED].index)
    for card in relevant[:2]:
        assert card["buyer_eligibility"]["segments"] == [ACADEMIC]


WINDOWS_STANDARD = ("group:161664", "235429")


@pytest.mark.parametrize("query", [
    # Frozen DEV translit and keyboard-layout forms, and a novel plain form.
    "operatsionnaya sistema microsoft windows server standard",
    "jgthfwbjyyfz cbcntvf ьшскщыщае цштвщцы ыукмук ыефтвфкв",
    "windows server standard",
])
def test_a2_named_edition_outranks_the_assumed_buyer(catalogue, http, query):
    offers = catalogue[3]
    # Windows Server Standard is sold only to government organisations.
    assert source_values(offers["235429"], "Тип организации") == {"Государственная"}
    for data in responses(catalogue, http, query):
        assert data["buyer"]["explicit"] is False
        first = data["results"][0]
        assert (first["product_key"], first["selected_sku"]) == WINDOWS_STANDARD
        verdict = first["buyer_eligibility"]
        # Kept in place, still labelled restricted: no eligibility is claimed.
        assert verdict["status"] == RESTRICTED and verdict["segments"] == [GOVERNMENT]
        assert first["score_components"]["buyer_eligibility"] == 0
        assert verdict["note"] in first["explanation"]
        assert "Не подходит покупателю: коммерческая организация" in first["explanation"]
        assert "Редакция названа в запросе" in first["explanation"]
        assert "Ранжируется после" not in first["explanation"]
        others = [card for card in data["results"][1:] if card["relevant"]]
        assert others and all(c["buyer_eligibility"]["status"] == ELIGIBLE for c in others)


@pytest.mark.parametrize("query,explicit", [
    # No word names the Standard edition: the assumed buyer orders the tier.
    ("windows server", False),
    # An explicit commercial buyer stays strictly ordered, even for a named edition.
    ("windows server standard для ООО", True),
])
def test_a2_unnamed_edition_or_explicit_buyer_keeps_the_demotion(catalogue, http, query, explicit):
    for data in responses(catalogue, http, query):
        assert data["buyer"]["explicit"] is explicit
        relevant = [card for card in data["results"] if card["relevant"]]
        standard = relevant[-1]
        assert (standard["product_key"], standard["selected_sku"]) == WINDOWS_STANDARD
        assert standard["buyer_eligibility"]["status"] == RESTRICTED
        assert standard["score_components"]["buyer_eligibility"] == -1000
        assert "Ранжируется после подходящих покупателю лицензий" in standard["explanation"]
        assert "Редакция названа в запросе" not in standard["explanation"]
        assert len(relevant) > 1


@pytest.mark.parametrize("query", ["р 7 офис", "р7-офис"])
def test_generic_r7_query_names_no_edition(catalogue, query):
    # Both Р7 names carry every query word: nothing names the academic edition.
    data = search(query, catalogue[0])
    relevant = [card for card in data["results"] if card["relevant"]]
    assert relevant[-1]["selected_sku"] == "267744"
    assert relevant[-1]["score_components"]["buyer_eligibility"] == -1000
    assert "Ранжируется после подходящих покупателю лицензий" in relevant[-1]["explanation"]


def vault(key, organisation, description, sku_name=None):
    name = f"Velora Vault {key.title()}"
    variant = Variant(f"{key}-1", sku_name or name, f"https://example.test/{key}",
                      params=[param("Тип организации", organisation)], price=100.0)
    return Product(f"synthetic:{key}", name, vendor="Velora", product_type="софт",
                   description=description, variants=[variant])


@pytest.mark.parametrize("query", [
    # 'премиум' is description text only; 'бессрочная' only a parenthesised licence term.
    "velora vault премиум",
    "velora vault бессрочная",
    "velora vault",
])
def test_description_and_licence_terms_are_no_edition_evidence(query):
    products = [
        vault("ultra", "Государственная", "Velora Vault Ultra: шифрование, премиум поддержка",
              "Velora Vault Ultra (бессрочная лицензия для государственных организаций)"),
        vault("basic", "Коммерческая", "Velora Vault Basic: шифрование"),
        vault("pro", "Коммерческая", "Velora Vault Pro: шифрование"),
    ]
    relevant = [card for card in search(query, products)["results"] if card["relevant"]]
    assert [card["product_key"] for card in relevant][-1] == "synthetic:ultra"
    assert relevant[-1]["score_components"]["buyer_eligibility"] == -1000
    assert len({card["score_components"]["identity"] for card in relevant}) == 1


@pytest.mark.parametrize("name,edition", [
    ("Операционная система Microsoft Windows Server Standard",
     "операционная система microsoft windows server standard"),
    ("Microsoft Windows Server Standard 2019 (бессрочная лицензия для государственных организаций)",
     "microsoft windows server standard 2019"),
    ("«Р7-Офис» для высших образовательных учреждений", "«р7-офис»"),
    ("Microsoft Office 2024 для дома и бизнеса", "microsoft office 2024"),
])
def test_edition_name_drops_buyer_phrases_and_licence_terms(name, edition):
    assert edition_name(name) == edition


def test_fallback_cards_keep_their_order_and_show_a_restriction(catalogue):
    products = catalogue[0]
    data = search("рецепт торта", products)
    assert data["relevant_count"] == 0
    for card in data["results"]:
        assert "buyer_eligibility" not in card["score_components"]
        verdict = card["buyer_eligibility"]
        assert (verdict["status"] == RESTRICTED) == (verdict["note"] is not None)
        if verdict["note"]:
            assert verdict["note"] in card["explanation"]


# Pure helper: query buyer words.


@pytest.mark.parametrize("query,segments,phrases,residual", [
    ("р 7 офис", {COMMERCIAL}, (), "р 7 офис"),
    ("офис для ООО на 7 пользователей", {COMMERCIAL}, ("для ООО",), "офис на 7 пользователей"),
    ("офис для коммерческой организации", {COMMERCIAL}, ("для коммерческой организации",), "офис"),
    ("р 7 офис для вуза", {ACADEMIC}, ("для вуза",), "р 7 офис"),
    ("антивирус для образовательных организаций", {ACADEMIC},
     ("для образовательных организаций",), "антивирус"),
    ("лицензия для студентов", {ACADEMIC}, ("для студентов",), "лицензия"),
    ("офис для учебного заведения", {ACADEMIC}, ("для учебного заведения",), "офис"),
    ("kaspersky для дома", {HOME}, ("для дома",), "kaspersky"),
    ("Microsoft Office для дома и учёбы", {HOME}, ("для дома и учёбы",), "Microsoft Office"),
    ("Microsoft Office для дома и бизнеса", {COMMERCIAL}, ("для дома и бизнеса",),
     "Microsoft Office"),
    ("антивирус для физических лиц", {INDIVIDUAL}, ("для физических лиц",), "антивирус"),
    ("офис для госучреждения", {GOVERNMENT}, ("для госучреждения",), "офис"),
    ("windows для бюджетной организации", {GOVERNMENT}, ("для бюджетной организации",),
     "windows"),
    ("1с для некоммерческой организации", {NONPROFIT}, ("для некоммерческой организации",), "1с"),
    ("р7 офис для ООО и вуза", {COMMERCIAL, ACADEMIC}, ("для ООО", "вуза"), "р7 офис"),
])
def test_buyer_words(query, segments, phrases, residual):
    buyer = buyer_request(query)
    assert buyer.segments == segments
    assert buyer.explicit == bool(phrases)
    assert buyer.phrases == phrases
    assert buyer.residual == residual


@pytest.mark.parametrize("query", [
    "антивирус не для дома",
    "офис кроме академических",
    "СЗИ для государственной тайны",
    "Windows 11 Home",
    "Velora Archive Education Edition",
    "Microsoft 365 Business Premium",
    "Microsoft 365 Family",
    "исследование рынка",
    # A training centre is an organisation, not an educational institution.
    "р7 офис для учебного центра",
    "",
])
def test_negated_words_and_edition_labels_name_no_buyer(query):
    buyer = buyer_request(query)
    assert buyer.segments == {COMMERCIAL}
    assert not buyer.explicit and not buyer.special_edition
    assert buyer.to_dict()["label"].endswith("(по умолчанию: покупатель — юрлицо)")


def test_only_non_commercial_buyers_ask_for_a_special_edition():
    assert not buyer_request("офис для ООО").special_edition
    assert buyer_request("офис для вуза").special_edition
    assert buyer_request("офис для ООО и вуза").special_edition


# Pure helper: SKU evidence and eligibility.


def param(name, value):
    return {"name": name, "value": value, "unit": None}


def sku(name="Synthetic licence", *params):
    return Variant("s", name, "https://example.test/s", params=list(params))


def soft(name="Synthetic product", product_type="софт"):
    return Product("synthetic:p", name, product_type=product_type)


@pytest.mark.parametrize("variant,product,segments,source", [
    (sku("X", param("Тип организации", "Академическая")), soft(), {ACADEMIC},
     "Тип организации: Академическая"),
    (sku("X", param("Тип организации", "Для дома"), param("Тип организации", "Некоммерческая")),
     soft(), {HOME, NONPROFIT}, "Тип организации: Для дома; Тип организации: Некоммерческая"),
    # The organisation type outranks a contradicting customer type and name.
    (sku("X для дома", param("Тип организации", "Коммерческая"), param("Пользователь", "Физлицо")),
     soft(), {COMMERCIAL}, "Тип организации: Коммерческая"),
    (sku("X", param("Пользователь", "Физлицо")), soft(), {INDIVIDUAL}, "Пользователь: Физлицо"),
    (sku("X", param("Пользователь", "Юрлицо"), param("Пользователь", "НКО")), soft(),
     {COMMERCIAL, NONPROFIT}, "Пользователь: Юрлицо; Пользователь: НКО"),
    (sku("X (лицензия для образовательных организаций)"), soft(), {ACADEMIC},
     "название SKU: «для образовательных организаций»"),
    (sku("X для государственных организаций"), soft(), {GOVERNMENT},
     "название SKU: «для государственных организаций»"),
    (sku("Microsoft Office для дома 2024"), soft(), {HOME}, "название SKU: «для дома»"),
    (sku("Microsoft Office для дома и бизнеса 2024"), soft(), {HOME, COMMERCIAL},
     "название SKU: «для дома», «для дома и бизнеса»"),
    (sku("X"), soft("«Р7-Офис» для высших образовательных учреждений"), {ACADEMIC},
     "название продукта: «для высших образовательных учреждений»"),
])
def test_sku_evidence_precedence(variant, product, segments, source):
    evidence = sku_evidence(variant, product)
    assert evidence.segments == segments
    assert evidence.source == source


def test_unknown_values_hardware_and_missing_evidence_restrict_nothing():
    assert sku_evidence(sku("X", param("Тип организации", "другое")), soft()) is None
    assert sku_evidence(sku("Роутер для дома"), soft("Роутер", "электроника")) is None
    assert sku_evidence(sku("Netop Vision Pro, Преподаватель + Студент"), soft()) is None
    assert eligibility(None) == ELIGIBLE
    verdict = assess(None, None)
    assert verdict["status"] == ELIGIBLE and verdict["note"] is None


@pytest.mark.parametrize("segments,query,status", [
    ({ACADEMIC}, "р 7 офис", RESTRICTED),
    ({HOME}, "антивирус", RESTRICTED),
    ({INDIVIDUAL}, "антивирус", RESTRICTED),
    ({GOVERNMENT}, "windows server", RESTRICTED),
    ({NONPROFIT}, "офис", RESTRICTED),
    ({COMMERCIAL}, "офис", ELIGIBLE),
    ({HOME, COMMERCIAL}, "офис", ELIGIBLE),
    ({COMMERCIAL}, "офис для ООО", PREFERRED),
    ({HOME, COMMERCIAL}, "офис для ООО", ELIGIBLE),
    ({ACADEMIC}, "офис для вуза", PREFERRED),
    ({COMMERCIAL}, "офис для вуза", ELIGIBLE),
    ({HOME}, "офис для вуза", RESTRICTED),
    ({INDIVIDUAL}, "антивирус для дома", PREFERRED),
    ({HOME}, "антивирус для физлица", PREFERRED),
    ({HOME, COMMERCIAL}, "офис для дома", ELIGIBLE),
    ({ACADEMIC, COMMERCIAL, GOVERNMENT, HOME, NONPROFIT}, "антивирус для дома", ELIGIBLE),
    ({GOVERNMENT}, "windows для госучреждения", PREFERRED),
])
def test_eligibility_matrix(segments, query, status):
    values = {ACADEMIC: "Академическая", COMMERCIAL: "Коммерческая", HOME: "Для дома",
              GOVERNMENT: "Государственная", NONPROFIT: "Некоммерческая"}
    variant = (
        sku("X", param("Пользователь", "Физлицо")) if segments == {INDIVIDUAL}
        else sku("X", *(param("Тип организации", values[s]) for s in sorted(segments)))
    )
    assert sku_evidence(variant, soft()).segments == segments
    assert eligibility(sku_evidence(variant, soft()), buyer_request(query)) == status


def test_default_buyer_note_names_the_restriction_and_the_buyer():
    variant = sku("X", param("Тип организации", "Академическая"))
    verdict = assess(variant, soft(), DEFAULT_BUYER)
    assert verdict == {
        "status": RESTRICTED,
        "segments": [ACADEMIC],
        "evidence": "Тип организации: Академическая",
        "buyer": [COMMERCIAL],
        "buyer_explicit": False,
        "note": "Ограничение покупателя: лицензия для образовательных организаций "
                "(Тип организации: Академическая). Не подходит покупателю: коммерческая "
                "организация (по умолчанию: покупатель — юрлицо).",
    }
    preferred = assess(variant, soft(), buyer_request("для вуза"))
    assert preferred["status"] == PREFERRED
    assert preferred["note"].endswith("соответствует покупателю из запроса: образовательная "
                                      "организация.")
