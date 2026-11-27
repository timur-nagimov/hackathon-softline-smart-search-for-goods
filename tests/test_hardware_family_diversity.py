"""T1244 public-entry controls: genuine four-offer witness and labelled synthetic models."""

import hashlib
import json
import xml.etree.ElementTree as ET
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.families import hardware_family_identity
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search
from search.recommend import recommend

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
SKUS = {"531625", "467607", "467608", "467609"}


@pytest.fixture(scope="module")
def catalogs(tmp_path_factory):
    source = ROOT / "tests/fixtures/feed_sample.xml"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == (
        "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678"
    )
    root = ET.parse(source).getroot()
    offers = root.find("shop/offers")
    for offer in list(offers):
        if offer.get("id") not in SKUS:
            offers.remove(offer)
    assert {o.get("id") for o in offers} == SKUS
    witness = json.loads((ROOT / "docs/audits/family-diversity/responses.json").read_text())
    saved = next(r for r in witness["responses"] if r["query"] == "сервер")["top4"]
    for offer in offers:
        row = next(c["original"] for c in saved if c["original"]["attributes"]["id"]
                   == offer.get("id"))
        fields, params = {}, []
        for child in offer:
            if child.tag == "param":
                params.append({"name": child.get("name"), "value": child.text,
                               "unit": child.get("unit")})
            else:
                fields.setdefault(child.tag, []).append(child.text)
        assert fields == row["fields"]
        assert params == row["params"]
        assert offer.attrib == row["attributes"]
    directory = tmp_path_factory.mktemp("family-integration")
    genuine = directory / "genuine.xml"
    ET.ElementTree(root).write(genuine, encoding="utf-8")
    genuine_products = parse_feed(genuine)
    # Explicitly synthetic source rows: never external evidence or catalogue edits.
    template = next(o for o in offers if o.get("id") == "467607")
    for sku, model, vendor, cpu in (
        ("synthetic-cpu", "3470E2A", "DEPO", "Synthetic Quantum QX91"),
        ("synthetic-model-a", "ZX9000A", "DEPO", "Synthetic CPU Alpha"),
        ("synthetic-model-b", "ZX9000B", "DEPO", "Synthetic CPU Beta"),
        ("synthetic-vendor", "ZX9000A", "Synthetic Vendor", "Synthetic CPU Gamma"),
    ):
        offer = deepcopy(template)
        offer.set("id", sku)
        offer.find("name").text = f"Rack-сервер {vendor} Storm {model}"
        offer.find("vendor").text = vendor
        offer.find("url").text = f"https://example.test/synthetic/{sku}"
        offer.find("vendorCode").text = sku
        for param in offer.findall("param"):
            if param.get("name") == "Серия процессора":
                param.text = cpu
        offers.append(offer)
    synthetic = directory / "synthetic.xml"
    ET.ElementTree(root).write(synthetic, encoding="utf-8")
    result = {}
    for label, feed, products in (
        ("full", source, parse_feed(source)),
        ("genuine", genuine, genuine_products),
        ("synthetic", synthetic, parse_feed(synthetic)),
    ):
        index = directory / label
        build_index(feed, index)
        result[label] = (products, index)
    return result


@pytest.fixture(params=["memory", "fts", "http-memory", "http-fts"])
def entry(request, catalogs):
    clients = []

    def call(label, query):
        products, index = catalogs[label]
        if request.param == "memory":
            return search(query, products)
        if request.param == "fts":
            return search(query, load_products(index), index_dir=index)
        app = create_app(**({"products": products} if request.param == "http-memory"
                            else {"index_dir": index}))
        client = TestClient(app)
        clients.append(client)
        client.__enter__()
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        return response.json()

    yield call
    for client in clients:
        client.__exit__(None, None, None)


def assert_source_cards(cards, products):
    catalog = {p.product_key: p for p in products}
    keys = []
    for card in cards:
        product = catalog[card["product_key"]]
        selected = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert card["url"] == selected.url
        assert card["price"] == selected.price
        assert card["name"] == product.name
        assert sorted(card["variants"], key=lambda v: v["sku"]) == sorted(
            [v.to_dict() for v in product.variants], key=lambda v: v["sku"]
        )
        identity = hardware_family_identity(product)
        if identity["proven"]:
            assert card["family_identity"] == identity
        keys.append(identity["key"])
        assert card["section"] and card["explanation"]
    assert len(keys) == len(set(keys))


@pytest.mark.parametrize("query", ["сервер", "сервер Depo"])
def test_a1_genuine_witness_reports_two_families_without_filler(entry, catalogs, query):
    products, _ = catalogs["genuine"]
    before = deepcopy(products)
    response = entry("genuine", query)
    assert {c["selected_sku"] for c in response["results"]} == {"531625", "467607"}
    assert response["family_diversity"] == {
        "suppressed_configurations": 2, "suitable_family_count": 2, "shortage": True,
    }
    assert response["relevant_count"] == 2
    assert all(c["relevant"] and c["vendor"] == "DEPO" for c in response["results"])
    assert all("подходящих семейств: 2" in c["explanation"] for c in response["results"])
    assert_source_cards(response["results"], products)
    assert products == before


@pytest.mark.parametrize("query", ["сервер", "сервер Depo"])
def test_a1_full_genuine_fixture_keeps_one_storm_configuration_in_top_four(entry, catalogs,
                                                                          query):
    products, _ = catalogs["full"]
    response = entry("full", query)
    cards = response["results"][:4]
    assert len(cards) == 4 and all(c["relevant"] for c in cards)
    storm = [c for c in response["results"] if c["name"] == "Rack-сервер DEPO Storm 3470E2A"]
    assert len(storm) == 1 and storm[0]["selected_sku"] in SKUS
    assert storm[0]["family_identity"]["proven"] is True
    if "Depo" in query:
        assert all(c["vendor"] == "DEPO" for c in cards) and storm[0] in cards
    diversity = response["family_diversity"]
    assert diversity["suppressed_configurations"] >= 2
    assert diversity["suitable_family_count"] >= 4 and diversity["shortage"] is False
    assert not any("подходящих семейств" in c["explanation"] for c in response["results"])
    assert_source_cards(response["results"], products)


@pytest.mark.parametrize("query", ["сервер dell", "антивирус касперский", "ноутбук"])
def test_ac4_other_queries_keep_four_cards_without_family_claims(entry, catalogs, query):
    """Collapsed filler configurations must not empty a response or add metadata."""
    products, _ = catalogs["full"]
    response = entry("full", query)
    assert len(response["results"]) >= 4
    assert all(c["section"] and c["explanation"] for c in response["results"])
    assert "family_diversity" not in response
    assert not any("подходящих семейств" in c["explanation"] for c in response["results"])
    if query == "сервер dell":
        assert response["relevant_count"] == 0
        assert not any(c["relevant"] for c in response["results"])
    assert_source_cards(response["results"], products)


@pytest.mark.parametrize("query", ["сервер", "сервер Depo"])
def test_a1_four_suitable_distinct_models_precede_other_families(entry, catalogs, query):
    products, _ = catalogs["synthetic"]
    response = entry("synthetic", query)
    cards = response["results"][:4]
    assert len(cards) == 4 and all(c["relevant"] for c in cards)
    assert sum(c["name"] == "Rack-сервер DEPO Storm 3470E2A" for c in cards) == 1
    if "Depo" in query:
        assert all(c["vendor"] == "DEPO" for c in cards)
        # Out-of-scope cards remain honestly labelled fallback after the DEPO families.
        others = [c for c in response["results"] if c["vendor"] != "DEPO"]
        assert others and not any(c["relevant"] for c in others)
        assert response["results"].index(others[0]) >= 4
    assert response["family_diversity"]["shortage"] is False
    assert_source_cards(response["results"], products)


@pytest.mark.parametrize("query,skus", [
    ("сервер Depo Xeon Gold", {"467608", "467609"}),
    ("сервер Depo Synthetic Quantum QX91", {"synthetic-cpu"}),
    ("сервер Depo 467609", {"467609"}),
    # Negated source mentions count against their configuration, never for it.
    ("сервер Depo без Xeon Gold", {"467607", "synthetic-cpu"}),
    ("сервер Depo кроме Xeon Gold", {"467607", "synthetic-cpu"}),
    ("сервер Depo не Xeon Gold", {"467607", "synthetic-cpu"}),
    ("сервер Depo без Synthetic Quantum QX91", {"467607", "467608", "467609"}),
    ("сервер Depo кроме 467609", {"467607", "467608", "synthetic-cpu"}),
    ("сервер Depo Xeon Gold, но не 467609", {"467608"}),
    ("сервер Depo кроме того Xeon Gold", {"467608", "467609"}),
])
def test_a2_requested_source_configuration_survives_family_selection(entry, catalogs, query, skus):
    response = entry("synthetic", query)
    card, = [c for c in response["results"] if c["name"] == "Rack-сервер DEPO Storm 3470E2A"]
    assert card["selected_sku"] in skus
    assert_source_cards(response["results"], catalogs["synthetic"][0])


# Genuine fixture models offered with both CPU series (source 'Серия процессора').
MIXED_CPU_MODELS = {f"Rack-сервер DEPO Storm {m}" for m in ("3470E2A", "3470S2A", "3470Z1A")}


@pytest.mark.parametrize("query,forbidden", [
    ("сервер Depo без Xeon Gold", "Xeon Gold"),
    ("сервер Depo кроме Xeon Gold", "Xeon Gold"),
    ("сервер Depo не Xeon Gold", "Xeon Gold"),
    ("сервер Depo без Xeon Silver", "Xeon Silver"),
])
def test_a2_full_fixture_negated_cpu_never_represents_a_mixed_model(entry, catalogs, query,
                                                                   forbidden):
    products, _ = catalogs["full"]
    catalog = {p.product_key: p for p in products}
    response = entry("full", query)
    cards = [c for c in response["results"] if c["name"] in MIXED_CPU_MODELS]
    assert sorted(c["name"] for c in cards) == sorted(MIXED_CPU_MODELS)
    for card in cards:
        variant, = [v for v in catalog[card["product_key"]].variants
                    if v.sku == card["selected_sku"]]
        cpu = [p["value"] for p in variant.params if p["name"] == "Серия процессора"]
        assert cpu and forbidden not in cpu
    assert_source_cards(response["results"], products)


@pytest.mark.parametrize("query,skus", [
    ("сервер Depo кроме 467609", {"467607", "467608"}),
    ("сервер Depo Xeon Gold, но не 467609", {"467608"}),
    ("сервер Depo Xeon Gold", {"467608", "467609"}),
    ("сервер Depo 467609", {"467609"}),
])
def test_a2_full_fixture_excluded_sku_never_represents_its_model(entry, catalogs, query, skus):
    products, _ = catalogs["full"]
    response = entry("full", query)
    card, = [c for c in response["results"] if c["name"] == "Rack-сервер DEPO Storm 3470E2A"]
    assert card["selected_sku"] in skus
    assert_source_cards(response["results"], products)


def test_a2_unproven_models_and_software_groups_stay_distinct(catalogs):
    base = catalogs["genuine"][0][0]
    products = [deepcopy(base), deepcopy(base)]
    for i, product in enumerate(products):
        product.product_key = f"synthetic:unconfirmed:{i}"
        product.variants[0].params = [p for p in product.variants[0].params
                                      if p["name"] != "Серия сервера"]
    products += [Product(f"group:synthetic:{i}", "Synthetic Suite", variants=[
        Variant(f"software-{i}", "Synthetic Suite", f"https://example.test/software/{i}")
    ]) for i in range(2)]
    response = search("unmatched synthetic request", products)
    assert {c["product_key"] for c in response["results"]} == {p.product_key for p in products}
    assert all("family_identity" not in c for c in response["results"])


def test_a2_rank_existing_sku_constraints_precede_configuration_and_commerce(catalogs):
    """Synthetic term/price mutations on copies, never changes to original source rows."""
    products = deepcopy(catalogs["genuine"][0])
    for product in products:
        variant = product.variants[0]
        if variant.sku == "531625":
            continue
        variant.params.append({"name": "Срок действия", "value": "2 года"
                               if variant.sku == "467609" else "1 год", "unit": None})
        variant.price = 10000 if variant.sku == "467609" else 1
        variant.available = variant.sku != "467609"
    response = search("сервер Depo Xeon Silver на 2 года", products)
    card, = [c for c in response["results"] if c["name"] == "Rack-сервер DEPO Storm 3470E2A"]
    assert card["selected_sku"] == "467609"
    assert card["constraint_status"] == {"duration_months": "match"}
    assert card["price"] == 10000
    assert_source_cards(response["results"], products)


def relations(tmp_path, products, targets):
    rows = [{
        "id": f"synthetic-relation-{i}", "source": products[0].product_key,
        "target": target.product_key, "type": "alternative",
        "direction": "source_to_target", "reason": "Synthetic family integration control",
        "caveat": "Synthetic relation; equivalence and compatibility not certified",
        "source_url": "https://example.test/synthetic-evidence", "verified_on": "2026-11-26",
        "verified_by": "synthetic test", "evidence_status": "functional_alternative",
    } for i, target in enumerate(targets)]
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({"entries": rows}))
    return tmp_path


def test_a2_recommendations_do_not_repeat_matched_or_related_model(catalogs, tmp_path):
    products = catalogs["synthetic"][0]
    stream = next(p for p in products if p.variants[0].sku == "531625")
    ordered = [stream] + [p for p in products if p is not stream]
    knowledge = relations(tmp_path, ordered, ordered[1:])
    cards = recommend("сервер", ordered, [stream.product_key], knowledge, now=NOW)
    assert len(cards) == 4
    assert_source_cards(cards, products)
    storm = next(p for p in ordered if p.variants[0].sku == "467607")
    cards = recommend("сервер", ordered, [stream.product_key, storm.product_key],
                      knowledge, now=NOW)
    assert len(cards) == 3
    assert all(c["name"] != storm.name for c in cards)
    assert all(not c["compatibility_badge_eligible"] for c in cards)


def test_a2_recommendation_configuration_and_constraints_precede_family(catalogs, tmp_path):
    products = deepcopy(catalogs["synthetic"][0])
    stream = next(p for p in products if p.variants[0].sku == "531625")
    ordered = [stream] + [p for p in products if p is not stream]
    storm = [p for p in products if p.name == "Rack-сервер DEPO Storm 3470E2A"]
    for product in storm:
        variant = product.variants[0]
        variant.params.append({"name": "Срок действия", "value": "2 года"
                               if variant.sku == "467609" else "1 год", "unit": None})
    knowledge = relations(tmp_path, ordered, storm)
    cards = recommend("сервер на 2 года", ordered, [stream.product_key], knowledge, now=NOW)
    assert len(cards) == 1
    assert cards[0]["selected_sku"] == "467609"
    assert cards[0]["constraint_status"] == {"duration_months": "match"}
    assert_source_cards(cards, products)
    cards = recommend("сервер Synthetic Quantum QX91", ordered,
                      [stream.product_key], knowledge, now=NOW)
    assert len(cards) == 1 and cards[0]["selected_sku"] == "synthetic-cpu"


@pytest.mark.parametrize("query,skus", [
    ("сервер без Xeon Gold", {"467607", "synthetic-cpu"}),
    ("сервер кроме Xeon Silver", {"467608", "467609", "synthetic-cpu"}),
    ("сервер без Synthetic Quantum QX91", {"467607", "467608", "467609"}),
    ("сервер Xeon Gold кроме 467608", {"467609"}),
    ("сервер не 467607", {"467608", "467609", "synthetic-cpu"}),
])
def test_a2_recommendation_negated_configuration_never_represents_family(catalogs, tmp_path,
                                                                         query, skus):
    products = catalogs["synthetic"][0]
    stream = next(p for p in products if p.variants[0].sku == "531625")
    ordered = [stream] + [p for p in products if p is not stream]
    storm = [p for p in products if p.name == "Rack-сервер DEPO Storm 3470E2A"]
    knowledge = relations(tmp_path, ordered, storm)
    cards = recommend(query, ordered, [stream.product_key], knowledge, now=NOW)
    assert len(cards) == 1 and cards[0]["selected_sku"] in skus
    assert_source_cards(cards, products)


def test_a2_recommendation_exclusion_does_not_consume_other_family(catalogs, tmp_path):
    products = catalogs["synthetic"][0]
    source = Product("group:synthetic:source", "Synthetic Platform", variants=[
        Variant("synthetic-source", "Synthetic Platform", "https://example.test/source")
    ])
    knowledge = relations(tmp_path, [source], products)
    cards = recommend("сервер без DEPO", [source, *products], [source.product_key],
                      knowledge, now=NOW)
    assert cards
    assert all("DEPO" not in c["name"] for c in cards)
    assert_source_cards(cards, products)


def test_a2_unavailable_hardware_category_alternatives_exclude_matched_family(catalogs, tmp_path):
    """Synthetic stock change exercises the production category-alternative branch."""
    products = deepcopy(catalogs["synthetic"][0])
    source = next(p for p in products if p.variants[0].sku == "467607")
    source.available = source.variants[0].available = False
    before = deepcopy(products)
    cards = recommend("сервер", products, [source.product_key], tmp_path, now=NOW)
    assert len(cards) == 3
    assert all(c["name"] != source.name for c in cards)
    assert all(c["relation"] == "alternative" and c["evidence_status"] == "catalog_category"
               and not c["compatibility_badge_eligible"] for c in cards)
    assert_source_cards(cards, products)
    expected = deepcopy(cards)
    cards[0]["family_identity"]["evidence"][0]["vendor"]["value"] = "caller mutation"
    assert recommend("сервер", products, [source.product_key], tmp_path, now=NOW) == expected
    assert products == before
