"""Official acceptance cases use genuine grouped fixture products."""

from pathlib import Path

import pytest

from search.feed import parse_feed
from search.rank import search
from search.understand import understand


@pytest.fixture(scope="module")
def catalog():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.mark.parametrize(
    ("query", "key"),
    [
        ("astra linux", "group:121231"),
        ("Microsoft Office для дома и бизнеса", "group:391338"),
        ("kaspersky small office security", "group:3761"),
        ("крипто про csp 5.0", "group:22268"),
        ("anydesk", "group:306539"),
        ("сканер-вс", "group:46421"),
        ("max patrol", "group:437421"),
        ("365", "group:165034"),
    ],
)
def test_organiser_first_product(catalog, query, key):
    assert search(query, catalog)["results"][0]["product_key"] == key


def test_cyber_backup_and_mts_scopes(catalog):
    cards = search("кибер бэкап", catalog)["results"][:4]
    assert {c["product_key"] for c in cards} == {
        "group:173614",
        "group:173615",
        "group:442025",
        "group:444870",
    }
    assert all("1033" in c["category_ids"] and c["vendor"] == "Киберпротект" for c in cards)
    cards = search("мтс", catalog)["results"]
    assert {c["product_key"] for c in cards[:3]} == {"group:414326", "group:447242", "group:447243"}


@pytest.mark.parametrize("query", ["сервер", "серверы", "купить сервер"])
def test_complete_servers_and_real_feed_contradiction(catalog, query):
    cards = search(query, catalog)["results"][:4]
    assert all(c["relevant"] and c["product_type"] == "электроника" for c in cards)
    assert all("сервер" in c["name"].casefold() for c in cards)
    assert all(
        not any(
            w in c["name"].casefold()
            for w in ("шасси", "станция", "память", "процессор", "комплект")
        )
        for c in cards
    )
    assert all("depo-race-st918" not in c["product_key"] for c in cards)


@pytest.mark.parametrize(
    "query", ["ПО для сервера", "windows server", "серверная лицензия", "альт сервер"]
)
def test_explicit_server_software(catalog, query):
    cards = search(query, catalog)["results"]
    assert cards[0]["relevant"]
    assert all(c["product_type"] == "софт" for c in cards[:4])


@pytest.mark.parametrize(
    "query",
    [
        "лицензия Windows Server на 2 процессора",
        "windows server для двух процессоров",
        "серверная лицензия на 2 процессора",
        "ПО для сервера на 4 процессора",
    ],
)
def test_processor_licensing_preserves_real_software_scope(catalog, query):
    understood = understand(query, catalog)
    assert understood.intent == "software_category"
    expected_keys = {key for e in understood.entities for key in e.get("product_keys", [])}
    response = search(query, catalog, limit=4)
    assert response["understanding"]["intent"] == understood.intent
    assert response["understanding"]["entities"] == understood.entities
    assert response["relevant_count"] == len(expected_keys)
    assert len(response["results"]) == 4
    assert all(
        card["relevant"] and card["product_type"] == "софт" and card["product_key"] in expected_keys
        for card in response["results"]
    )


@pytest.mark.parametrize(
    ("query", "fragment"),
    [
        ("антивирь", "security"),
        ("винда", "windows"),
        ("офис", "office"),
        ("мдаемон", "mdaemon"),
        ("астра линукс", "astra"),
        ("фыекф дштгч", "astra"),
        ("каспер", "kaspersky"),
        ("крипто про", "криптопро"),
        ("макс патрол", "maxpatrol"),
        ("кибербэкап", "кибер"),
        ("анидеск", "anydesk"),
        ("офис 365", "365"),
        ("р7 офис", "р7"),
        ("мой офис", "мойофис"),
    ],
)
def test_ac3_mechanisms_and_real_products(catalog, query, fragment):
    cards = search(query, catalog)["results"][:4]
    assert any(fragment in c["name"].casefold() for c in cards if c["relevant"])
    assert any(
        any(
            m in c["explanation"]
            for m in ("алиас", "раскладк", "транслит", "опечатк", "нормализац")
        )
        for c in cards
        if c["relevant"]
    )


@pytest.mark.parametrize(
    ("query", "key"),
    [
        ("каспер", "group:3761"),
        ("крипто про", "group:22268"),
        ("макс патрол", "group:437421"),
        ("астра линукс", "group:121231"),
        ("фыекф дштгч", "group:121231"),
        ("анидеск", "group:306539"),
    ],
)
def test_ac3_curated_products_stay_in_top_four(catalog, query, key):
    cards = search(query, catalog)["results"][:4]
    assert key in {card["product_key"] for card in cards if card["relevant"]}


def test_real_csp_version_and_kaspersky_term_devices(catalog):
    card = search("крипто про csp 5.0", catalog)["results"][0]
    assert "5.0" in card["variants"][0]["name"]
    versions = [v["name"] for v in card["variants"]]
    first_four = next(i for i, name in enumerate(versions) if "4.0" in name)
    assert all("5.0" in name for name in versions[:first_four])
    card = search(
        "kaspersky small office security на 10 устройств на 2 года новая лицензия", catalog
    )["results"][0]
    # These truncated two-year SKUs document users, not device coverage. Do not
    # invent equivalence between licence users and devices to satisfy the query.
    assert card["constraint_status"]["devices"] == "unknown"
    assert "требуют проверки" in card["explanation"]
    card = search(
        "kaspersky small office security на 10 пользователей на 2 года новая лицензия", catalog
    )["results"][0]
    assert set(card["constraint_status"].values()) == {"match"}
    selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    assert "10 до" in selected["description"] and "2 года" in selected["name"]
    assert card["price"] == selected["price"]
    card = search(
        "kaspersky small office security на 5 устройств на 1 год новая лицензия", catalog
    )["results"][0]
    assert set(card["constraint_status"].values()) == {"match"}
    assert "5 ПК" in card["variants"][0]["name"]


def test_named_workstation_preserves_ancestry(catalog):
    product = next(p for p in catalog if "depo-race-st918-535372" in p.product_key)
    ancestry = product.category_path.copy()
    card = search(product.name, catalog)["results"][0]
    assert card["product_key"] == product.product_key
    assert "Конфликт категории фида" in card["explanation"]
    assert product.category_path == ancestry
