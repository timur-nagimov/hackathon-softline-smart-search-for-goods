"""Owner-reported query regressions through the real /search on the genuine fixture.

Both requested products are in the genuine fixture (tests/fixtures/feed_sample.xml):
group:121231 «Astra Linux Special Edition» and group:437421 «MaxPatrol Endpoint
Protection Platform». The fixture has no Astra Linux Common Edition or MaxPatrol
SIEM product, and the full feed was not available offline. The distinct-product
controls therefore run twice: on the fixture, where those identities must stay
honestly unavailable, and on the fixture plus two clearly synthetic products
named for them, where each must win its own first card.
"""

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.understand import understand

ASTRA_SE = "group:121231"
MAXPATROL_EPP = "group:437421"
# Synthetic stand-ins, not catalogue evidence: genuine vendor/category context
# from the fixture's own Astra and MaxPatrol groups, invented keys and SKUs.
ASTRA_CE = "synthetic:astra-linux-common-edition"
MAXPATROL_SIEM = "synthetic:maxpatrol-siem"


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def _synthetic(key, name, template):
    sku = key.rsplit(":", 1)[1]
    return Product(
        key, name, vendor=template.vendor, vendor_url=template.vendor_url,
        category_ids=list(template.category_ids),
        category_path=list(template.category_path), product_type=template.product_type,
        variants=[Variant(sku, name, f"https://example.test/{sku}", price=1000.0,
                          available=True)],
        min_price=1000.0, available=True,
    )


@pytest.fixture(scope="module")
def augmented(products):
    by_key = {product.product_key: product for product in products}
    return [
        *products,
        _synthetic(ASTRA_CE, "Astra Linux Common Edition", by_key[ASTRA_SE]),
        _synthetic(MAXPATROL_SIEM, "MaxPatrol SIEM", by_key[MAXPATROL_EPP]),
    ]


def _client(catalogue, tmp_path_factory):
    return TestClient(create_app(products=catalogue,
                                 baseline_dir=tmp_path_factory.mktemp("cache")))


@pytest.fixture(scope="module")
def client(products, tmp_path_factory):
    with _client(products, tmp_path_factory) as c:
        yield c


@pytest.fixture(scope="module")
def augmented_client(augmented, tmp_path_factory):
    with _client(augmented, tmp_path_factory) as c:
        yield c


def _search(client, query):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    return response.json()


def _assert_first(data, key):
    first = data["results"][0]
    assert first["product_key"] == key, [c["product_key"] for c in data["results"][:4]]
    assert first["relevant"] is True
    understanding = data["understanding"]
    assert understanding["entities"][0]["product_key"] == key
    assert "unavailable_identity" not in understanding["constraints"]


# A1: the two owner-reported queries.
@pytest.mark.parametrize(("query", "key", "name"), [
    ("satra linux special edition", ASTRA_SE, "Astra Linux Special Edition"),
    ("макс патрол epp", MAXPATROL_EPP, "MaxPatrol Endpoint Protection Platform"),
])
def test_a1_reported_queries_return_their_product_first(client, query, key, name):
    data = _search(client, query)
    _assert_first(data, key)
    assert data["results"][0]["name"] == name


def test_a1_astra_typo_keeps_the_requested_edition(client):
    understanding = _search(client, "satra linux special edition")["understanding"]
    assert understanding["constraints"]["edition"] == "special edition"
    assert understanding["entities"][0]["mechanism"] == "typo"


def test_a1_cyrillic_maxpatrol_cites_both_sourced_aliases(client):
    understanding = _search(client, "макс патрол epp")["understanding"]
    # The Cyrillic family spelling and the specific EPP name are separate rows.
    assert [s["from"] for s in understanding["sources"][:2]] == ["макс патрол", "maxpatrol epp"]
    assert understanding["entities"][0]["mechanism"] == "translit"
    assert understanding["constraints"] == {}


# A2: three or more novel variants of each, never seen by the repairs above.
@pytest.mark.parametrize("query", [
    "astra linx se",
    "Satra Linux SE",
    "astar linux special edition",
    "ыфекф дштгч ызусшфд увшешщт",
    "астра линукс se",
])
def test_a2_novel_astra_variants_resolve_to_special_edition(client, query):
    data = _search(client, query)
    _assert_first(data, ASTRA_SE)
    assert data["understanding"]["constraints"]["edition"] == "special edition"


@pytest.mark.parametrize("query", [
    "макспатрол епп",
    "макс патрол епп",
    "Макс-Патрол EPP",
    "maks patrol epp",
    "купить макс патрол эпп",
])
def test_a2_novel_maxpatrol_variants_resolve_to_epp(client, query):
    _assert_first(_search(client, query), MAXPATROL_EPP)


@pytest.mark.parametrize(("query", "key", "constraints"), [
    ("макс патрол epp на 10 устройств", MAXPATROL_EPP, {"devices": 10}),
    ("astra linux se на 2 года", ASTRA_SE,
     {"edition": "special edition", "duration_months": 24, "os": ["Astra Linux"]}),
])
def test_a2_variants_keep_purchase_constraints(client, query, key, constraints):
    data = _search(client, query)
    _assert_first(data, key)
    assert data["understanding"]["constraints"] == constraints


@pytest.mark.parametrize(("query", "own"), [
    ("astra linux common edition", ASTRA_CE),
    ("maxpatrol siem", MAXPATROL_SIEM),
    ("макс патрол siem", MAXPATROL_SIEM),
])
def test_a2_distinct_products_win_their_own_first_card(augmented_client, query, own):
    data = _search(augmented_client, query)
    _assert_first(data, own)
    relevant = {card["product_key"] for card in data["results"] if card["relevant"]}
    assert not relevant & {ASTRA_SE, MAXPATROL_EPP}


@pytest.mark.parametrize(("query", "requested"), [
    ("satra linux special edition", ASTRA_SE),
    ("astra linx se", ASTRA_SE),
    ("макс патрол epp", MAXPATROL_EPP),
    ("макспатрол епп", MAXPATROL_EPP),
    # A complete transliterated EPP name outranks its exact shorter family prefix.
    ("maxpatrol епп", MAXPATROL_EPP),
])
def test_a2_variants_keep_resolving_beside_their_siblings(augmented_client, query, requested):
    data = _search(augmented_client, query)
    _assert_first(data, requested)
    relevant = {card["product_key"] for card in data["results"] if card["relevant"]}
    assert not relevant & {ASTRA_CE, MAXPATROL_SIEM}


@pytest.mark.parametrize(("query", "unavailable"), [
    ("astra linux common edition", "astra linux common edition"),
    ("astra linux ce", "astra linux ce"),
    ("maxpatrol siem", "maxpatrol siem"),
    ("макс патрол siem", "макс патрол siem"),
    # An unknown plan label is never repaired into the sourced EPP name.
    ("макс патрол epp pro", "макс патрол epp pro"),
])
def test_a2_absent_identities_never_become_se_or_epp(client, query, unavailable):
    data = _search(client, query)
    assert data["understanding"]["entities"] == []
    assert data["understanding"]["constraints"]["unavailable_identity"] == unavailable
    assert not any(card["relevant"] for card in data["results"])


@pytest.mark.parametrize(("query", "key", "mechanism"), [
    ("astra linux special edition", ASTRA_SE, "exact"),
    ("MaxPatrol Endpoint Protection Platform", MAXPATROL_EPP, "exact"),
    ("maxpatrol epp", MAXPATROL_EPP, "alias"),
])
def test_a2_exact_spellings_keep_their_exact_mechanism(client, query, key, mechanism):
    data = _search(client, query)
    _assert_first(data, key)
    assert data["understanding"]["entities"][0]["mechanism"] == mechanism
    assert "typo" not in data["understanding"]["mechanisms"]


def test_a2_literal_catalogue_name_beats_the_se_expansion(products):
    literal = Product("synthetic:astra-se-literal", "Astra Linux SE", vendor="Группа Астра")
    result = understand("astra linux se", [*products, literal], project_path("knowledge"))
    assert result.entities[0]["product_key"] == literal.product_key
    assert "edition" not in result.constraints


def test_a2_se_inside_a_platform_clause_is_not_an_identity_edition(products):
    # Only an identity that starts with Astra Linux spells out the catalogue label.
    result = understand("криптопро csp для astra linux se версия 5.0", products,
                        project_path("knowledge"))
    assert "edition" not in result.constraints
    assert "os_edition" not in result.constraints
