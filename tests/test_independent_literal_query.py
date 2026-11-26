"""Independent synthetic transport/selection audit; no full feed or network."""

from urllib.parse import parse_qs, quote, urlencode, urlsplit

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant
from search.rank import search
from search.recommend import recommend
from search.suggest import suggest
from search.understand import understand

CONSTRAINTS = {"version": "8.7", "duration_months": 19, "devices": 43,
               "license_type": "renewal"}
CLAUSE = "версия 8.7 на 19 месяцев на 43 устройства продление"
QUERIES = [
    f"Полярный Архив 61%+& #Ё {CLAUSE}",
    f"Полярный Архив %23q%3Dчужой%26sku%3Dиной {CLAUSE}",
    f"Полярный Архив %2526 +ёж&mode=site#хвост {CLAUSE}",
    f"Полярный Архив {CLAUSE} &q=версия%209.6+#終",
]
KEY = "group:synthetic-polar"
GOOD = "synthetic+%26&#ёж"
BAD = "synthetic-conflict"


def wire(path, query, encoding, **parameters):
    values = {**parameters, "q": query}
    # Both stdlib encoders round-trip to exactly one q, including apparent parameters.
    encoded = urlencode(values, **({"quote_via": quote} if encoding == "percent" else {}))
    assert parse_qs(encoded) == {key: [value] for key, value in values.items()}
    return f"{path}?{encoded}"


@pytest.fixture
def catalogue():
    def variant(sku, clause, price):
        return Variant(sku, f"Полярный Архив {clause}",
                       "https://example.invalid/" + quote(sku, safe=""),
                       price=price, available=True)

    return [Product(KEY, "Полярный Архив", variants=[
        variant(BAD, "версия 9.6 на 7 месяцев на 2 устройства новая лицензия", 1),
        variant(GOOD, CLAUSE, 900),
    ])] + [Product(f"group:synthetic-extra-{i}", f"Synthetic filler {i}", variants=[
        Variant(f"extra-{i}", "Synthetic filler", f"https://example.invalid/{i}")
    ]) for i in range(3)]


@pytest.mark.parametrize("encoding", ["form", "percent"])
@pytest.mark.parametrize("query", QUERIES)
def test_a1_literal_query_routes_and_cold_warm_selection(catalogue, tmp_path, query, encoding):
    # Empty local knowledge keeps this synthetic catalogue independent of real identities.
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    expected = search(query, catalogue, knowledge_dir=knowledge)
    assert expected["query"] == query
    assert expected["understanding"] == understand(query, catalogue, knowledge).to_dict()
    assert expected["understanding"]["constraints"] == CONSTRAINTS
    expected_suggest = suggest(query, catalogue, knowledge_dir=knowledge)
    matched = [c["product_key"] for c in expected["results"] if c["relevant"]]
    expected_recommend = recommend(query, catalogue, matched, knowledge)
    assert expected["results"][0]["selected_sku"] == GOOD

    app = create_app(products=catalogue, knowledge_dir=knowledge,
                     baseline_dir=tmp_path / "baseline")
    decoded_requests = []

    @app.middleware("http")
    async def observe_request(request, call_next):
        decoded_requests.append((request.url.path, request.query_params.getlist("q")))
        return await call_next(request)

    with TestClient(app) as client:
        def selection(sku):
            response = client.get(wire("/variant-badges", query, encoding,
                                       product_key=KEY, sku=sku))
            assert response.status_code == 200
            assert decoded_requests[-1] == ("/variant-badges", [query])
            return response.json()

        # Cold selection interprets q directly; warm selection reuses search constraints.
        for warm in (False, True):
            if warm:
                response = client.get(wire("/search", query, encoding))
                assert response.status_code == 200
                assert decoded_requests[-1] == ("/search", [query])
                actual = response.json()
                assert actual.pop("catalog")["count"] == 4
                expected["recommendations"] = expected_recommend
                assert actual == expected
                assert len({card["product_key"] for card in actual["results"]}) == 4
                assert actual["results"][0]["constraint_status"] == {
                    key: "match" for key in CONSTRAINTS
                }
            for sku, status in ((GOOD, "match"), (BAD, "conflict")):
                assert selection(sku) == {
                    "product_key": KEY, "sku": sku, "badges": [], "query": query,
                    "constraint_status": {key: status for key in CONSTRAINTS},
                }

        response = client.get(wire("/suggest", query, encoding))
        assert response.status_code == 200
        assert response.json() == expected_suggest
        assert decoded_requests[-1] == ("/suggest", [query])
        # Suggestions do not echo q; observe actual decoded request separately.
        assert parse_qs(urlsplit(str(response.request.url)).query)["q"] == [query]


@pytest.mark.parametrize("endpoint", ["/search", "/suggest", "/variant-badges"])
def test_a1_valid_request_after_malformed_transport(catalogue, tmp_path, endpoint):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    parameters = {"product_key": KEY, "sku": GOOD} if endpoint == "/variant-badges" else {}
    target = wire(endpoint, QUERIES[0], "percent", **parameters)
    with TestClient(create_app(products=catalogue, knowledge_dir=knowledge)) as client:
        before = client.get(target)
        assert before.status_code == 200
        for malformed in ("%ED%A0%80%", "%F0%28%8C%BC%xy"):
            prefix = urlencode(parameters)
            response = client.get(f"{endpoint}?{prefix}&q={malformed}")
            # Invalid UTF-8 is replaced by the HTTP stack; no crash or state poisoning.
            assert response.status_code == 200
            assert client.get(target).json() == before.json()
        rejected = client.get(wire(endpoint, "拒否\x07&+#%", "form", **parameters))
        assert rejected.status_code == 422
        assert client.get(target).json() == before.json()
