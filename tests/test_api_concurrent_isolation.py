"""Bounded overlapping HTTP requests on the unedited genuine feed fixture.

Serial responses are the isolation oracle, with separate catalogue/SKU/evidence
assertions. Scheduling wrappers call the actual implementation without editing it.
"""

from copy import deepcopy
from hashlib import sha256
from queue import Queue
from threading import Barrier, BrokenBarrierError, Event, Thread

import pytest
import yaml
from fastapi.testclient import TestClient
from lxml import etree

from search import project_path, rank
from search.api import create_app
from search.build import build_index
from search.feed import parse_feed
from search.suggest import _vocabulary

WAIT = 10  # Deadlock guard, never a latency assertion or a scheduling sleep.
PAIRS = [
    (
        ("крипто про csp 5.0 новая лицензия", {"version": "5.0", "license_type": "new"}),
        ("Microsoft Office 2024 для дома и бизнеса", {"year": 2024}),
    ),
    (
        ("Astra Linux Special Edition на 12 месяцев", {
            "edition": "special edition", "duration_months": 12, "os": ["Astra Linux"],
        }),
        ("AnyDesk на 12 месяцев", {"duration_months": 12}),
    ),
    (
        ("MaxPatrol EPP на 10 устройств", {"devices": 10}),
        ("MaxPatrol VM на 10 устройств", {
            "devices": 10, "unavailable_identity": "maxpatrol vm",
        }),
    ),
    (
        ("купить стоечный сервер", {}),
        ("ПО для сервера на 10 пользователей", {"users": 10}),
    ),
]


@pytest.fixture(scope="module")
def fixture_index(tmp_path_factory):
    fixture = project_path("tests/fixtures/feed_sample.xml")
    index = tmp_path_factory.mktemp("concurrent-http") / "index"
    build_index(fixture, index)
    original = parse_feed(fixture)
    offers = {row.get("id"): row for row in etree.parse(str(fixture)).findall(".//offer")}
    records = []
    for name in ("aliases.yaml", "intents.yaml", "relations.yaml"):
        records.extend(yaml.safe_load(project_path(f"knowledge/{name}").read_text())["entries"])
    return index, original, offers, records


@pytest.fixture
def client(fixture_index, tmp_path):
    index, original, _, _ = fixture_index
    with TestClient(create_app(index_dir=index, baseline_dir=tmp_path / "baseline")) as client:
        assert client.app.state.index == (index / "products.json").resolve(strict=True).parent
        assert client.app.state.products == original
        yield client


class Rendezvous:
    """Hold both real calls at entry and with their computed outputs still live."""

    def __init__(self, *, timeout=WAIT):
        self.timeout = timeout
        self.entered = Barrier(2)
        self.ready = Barrier(2)

    def wait(self, barrier, label):
        try:
            barrier.wait(timeout=self.timeout)
        except BrokenBarrierError as error:
            raise AssertionError(f"Concurrent HTTP rendezvous failed: {label}") from error

    def wrap(self, function, label, after=None):
        def call(query, *args, **kwargs):
            self.wait(self.entered, f"{label} {query!r}: entry missing peer")
            result = function(query, *args, **kwargs)
            self.wait(self.ready, f"{label} {query!r}: computed output missing peer")
            if after is not None:
                after()
            return result

        return call

    def abort(self):
        self.entered.abort()
        self.ready.abort()


def get_json(client, path, query):
    response = client.get(path, params={"q": query})
    assert response.status_code == 200, response.text
    return response.json()


def overlap(client, monkeypatch, requests, *, inner=False, mutate=None):
    """Two caller threads share one live app; all waits and cleanup are bounded.

    When mutating, keep the peer delegate in flight until the caller has edited
    its decoded JSON. The mutation event is signalled on failure too.
    """
    gate, understanding_gate = Rendezvous(), Rendezvous()
    mutated = Event()
    outcomes = Queue()

    def await_mutation():
        assert mutated.wait(WAIT), "Concurrent HTTP peer did not finish decoded JSON mutation"

    def worker(position, path, query):
        try:
            data = get_json(client, path, query)
            if mutate is not None and position == mutate[0]:
                mutate[1](data)
                mutated.set()
            outcomes.put((position, data, None))
        except Exception as error:
            outcomes.put((position, None, error))
            gate.abort()
            understanding_gate.abort()
            mutated.set()

    with monkeypatch.context() as patch:
        for path in {path for path, _ in requests}:
            name = path.lstrip("/")
            after = None
            if mutate is not None and requests[1 - mutate[0]][0] == path:
                after = await_mutation
            # State stores dynamic attributes in a mapping; patch that mapping so
            # pytest restores the delegate instead of deleting the dynamic attr.
            patch.setitem(client.app.state._state, name, gate.wrap(
                getattr(client.app.state, name), path, after,
            ))
        if inner:
            # Both independent understandings coexist before either request ranks.
            patch.setattr(rank, "understand", understanding_gate.wrap(
                rank.understand, "rank.understand",
            ))
        threads = [
            Thread(target=worker, args=(i, path, query), daemon=True)
            for i, (path, query) in enumerate(requests)
        ]
        try:
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=WAIT * 3)
            assert not any(t.is_alive() for t in threads), (
                f"Concurrent HTTP workers did not finish: {requests!r}"
            )
            assert outcomes.qsize() == 2, f"Missing concurrent HTTP outcomes: {requests!r}"
            result = [None, None]
            for _ in threads:
                position, data, error = outcomes.get_nowait()
                if error is not None:
                    raise AssertionError(
                        f"Concurrent HTTP request failed: {requests[position]!r}"
                    ) from error
                result[position] = data
            return result
        finally:
            gate.abort()
            understanding_gate.abort()
            mutated.set()
            for thread in threads:
                thread.join(timeout=WAIT)


def assert_sources(sources, records):
    for source in sources:
        assert any(
            source["source"] == ("каталог" if r["source_url"] == "catalog" else r["source_url"])
            and source["date"] == r["verified_on"]
            and source["verified_by"] == r["verified_by"]
            and source["from"] == r["source"]
            and source["to"] == r["target"]
            and source["relation"] == r["type"]
            for r in records
        ), source


def assert_search_truth(data, fixture_index):
    _, products, offers, records = fixture_index
    by_key = {p.product_key: p for p in products}
    keys = [c["product_key"] for c in data["results"]]
    assert len(keys) == len(set(keys)) >= 4
    assert_sources(data["understanding"]["sources"], records)
    for card in data["results"] + data["recommendations"]:
        product = by_key[card["product_key"]]
        assert card["name"] == product.name
        assert card["section"] and card["explanation"]
        selected = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert (card["price"], card["url"]) == (selected.price, selected.url)
        assert card["selected_sku"] in {v["sku"] for v in card["variants"]}
        assert next(v for v in card["variants"] if v["sku"] == selected.sku) == selected.to_dict()
        # Independent raw XML oracle: do not validate prices only against rank output.
        offer = offers[card["selected_sku"]]
        raw_price = float(offer.findtext("price") or 0)
        assert card["price"] == (raw_price if raw_price > 0 else None)
        assert card["url"] == offer.findtext("url")
        assert_sources(card.get("sources", []), records)
        if "provenance" in card:
            provenance = card["provenance"]
            if provenance.get("verified_by") == "catalog":
                # A catalogue-category alternative is evidenced by the feed, not by a
                # knowledge record: check both observations against the raw XML.
                observations = provenance["catalog_observations"]
                assert provenance["evidence_status"] == "catalog_category"
                assert provenance["source"] == observations["source"]["product_key"]
                assert provenance["target"] == observations["target"]["product_key"]
                assert provenance["target"] == card["product_key"]
                for observed in observations.values():
                    owner = by_key[observed["product_key"]]
                    assert observed["sku"] in {v.sku for v in owner.variants}
                    assert observed["url"] == offers[observed["sku"]].findtext("url")
                assert provenance["source_url"] == observations["source"]["url"]
                assert set(by_key[provenance["source"]].category_ids) & set(product.category_ids)
            else:
                assert provenance in records
            assert card["source"] == provenance["source_url"]
            assert card["date"] == provenance["verified_on"]


def assert_query_identity(data):
    query = data["query"]
    first = data["results"][0]
    expected = {
        PAIRS[0][0][0]: ("group:22268", "411620"),
        PAIRS[0][1][0]: ("group:391338", "473582"),
        PAIRS[1][0][0]: ("group:121231", "517991"),
        PAIRS[1][1][0]: ("group:306539", "402265"),
        PAIRS[2][0][0]: ("group:437421", "531245"),
    }
    if query in expected:
        assert (first["product_key"], first["selected_sku"]) == expected[query]
        assert first["relevant"]
        if query in {PAIRS[0][0][0], PAIRS[0][1][0], PAIRS[1][0][0], PAIRS[1][1][0]}:
            assert set(first["constraint_status"].values()) == {"match"}
    if query == PAIRS[2][1][0]:
        assert not data["understanding"]["entities"]
        assert data["relevant_count"] == 0
        assert not data["recommendations"]
        for card in data["results"]:
            assert not card["relevant"]
            assert card["section"] == "Популярное в категории"
            assert card["score_components"]["identity"] == 0
            assert "maxpatrol vm" in card["explanation"]
            assert "unavailable_identity" not in card["constraint_status"]


@pytest.mark.parametrize(
    "pair", PAIRS, ids=["version-year", "edition-term", "absent-plan", "hw-sw"],
)
def test_a1_overlapping_searches_retain_serial_identity_and_sku(
    client, fixture_index, monkeypatch, pair,
):
    serial = [get_json(client, "/search", query) for query, _ in pair]
    for data, (query, constraints) in zip(serial, pair, strict=True):
        assert data["query"] == query
        assert data["understanding"]["constraints"] == constraints
        assert_search_truth(data, fixture_index)
        assert_query_identity(data)
    if pair == PAIRS[2]:
        assert not any("maxpatrol vm" in p.name.casefold() for p in fixture_index[1])
    if pair == PAIRS[3]:
        catalog = {p.product_key: p for p in fixture_index[1]}
        for data, kind in zip(serial, ("электроника", "софт"), strict=True):
            assert all(c["relevant"] for c in data["results"][:4])
            assert all(catalog[c["product_key"]].product_type == kind for c in data["results"][:4])
        assert serial[1]["results"][0]["constraint_status"]["users"] == "match"
    before = snapshot(client, fixture_index)
    # Reverse caller launch order as a second bounded wave on the same app/cache.
    for order in ((0, 1), (1, 0)):
        requests = [("/search", pair[i][0]) for i in order]
        concurrent = overlap(client, monkeypatch, requests, inner=True)
        assert concurrent == [serial[i] for i in order]
        for data in concurrent:
            assert_search_truth(data, fixture_index)
            assert_query_identity(data)
    assert snapshot(client, fixture_index) == before


def snapshot(client, fixture_index):
    index, original, _, _ = fixture_index
    vocabulary = _vocabulary(client.app.state.products, "knowledge")
    paths = [
        project_path("tests/fixtures/feed_sample.xml"),
        *project_path("knowledge").glob("*.yaml"),
        *project_path("knowledge").glob("*.json"),
        *[p for p in index.rglob("*") if p.is_file()],
    ]
    return deepcopy({
        "original": original,
        "app_products": client.app.state.products,
        "app_by_key": client.app.state.by_key,
        "catalog": client.app.state.catalog,
        "cached_entries": vocabulary.entries,
        "cached_terms": vocabulary.terms,
        "cached_by_key": vocabulary.by_key,
        "file_hashes": {str(p): sha256(p.read_bytes()).hexdigest() for p in paths},
    })


def assert_suggest_truth(data, fixture_index):
    _, products, offers, records = fixture_index
    by_key = {p.product_key: p for p in products}
    assert set(data) == {"queries", "categories", "products"}
    assert data["queries"] and data["categories"] and data["products"]
    assert len(data["products"]) == len({c["product_key"] for c in data["products"]})
    for card in data["products"]:
        product = by_key[card["product_key"]]
        assert card["name"] == product.name
        assert card["explanation"]
        selected = next(v for v in product.variants if v.url == card["url"])
        assert card["price"] == selected.price
        offer = offers[selected.sku]
        assert card["url"] == offer.findtext("url")
        raw_price = float(offer.findtext("price") or 0)
        assert card["price"] == (raw_price if raw_price > 0 else None)
        assert_sources(card["sources"], records)
    for query in data["queries"]:
        assert_sources(query["sources"], records)


def mutate_decoded(data):
    marker = "synthetic:decoded-caller-edit"
    if "understanding" in data:
        data["understanding"]["constraints"]["version"] = marker
        data["understanding"]["sources"][0]["source"] = marker
        card = data["results"][0]
        card["category_ids"].append(marker)
        card["variants"][0]["params"][0]["value"] = marker
        card["variants"][0]["raw_fields"][marker] = [marker]
        card["sources"][0]["date"] = marker
        assert data["recommendations"]
        data["recommendations"][0]["provenance"]["source_url"] = marker
    else:
        data["products"][0]["sources"][0]["source"] = marker
        data["queries"][0]["sources"][0]["date"] = marker
        data["categories"][0]["name"] = marker
        data["products"].append({"product_key": marker})


@pytest.mark.parametrize("mutated_position", [0, 1], ids=["search-caller", "suggest-caller"])
def test_a2_mixed_requests_and_decoded_mutation_preserve_catalog_and_cache(
    client, fixture_index, monkeypatch, mutated_position,
):
    requests = [("/search", PAIRS[0][0][0]), ("/suggest", "аст")]
    expected = [get_json(client, path, query) for path, query in requests]
    assert_search_truth(expected[0], fixture_index)
    assert_suggest_truth(expected[1], fixture_index)
    assert expected[1]["products"][0]["product_key"] == "group:121231"
    retained = deepcopy(expected)
    before = snapshot(client, fixture_index)
    actual = overlap(
        client, monkeypatch, requests, mutate=(mutated_position, mutate_decoded),
    )
    peer = 1 - mutated_position
    assert actual[mutated_position] != expected[mutated_position]
    assert actual[peer] == expected[peer]
    assert expected == retained
    assert snapshot(client, fixture_index) == before
    # No cache reset: the subsequent real HTTP calls must retain original data.
    assert [get_json(client, path, query) for path, query in requests] == expected
    assert snapshot(client, fixture_index) == before


def test_a2_missing_peer_fails_usefully_and_restores_real_http_delegate(client, monkeypatch):
    query = PAIRS[0][0][0]
    expected = get_json(client, "/search", query)
    # No peer is launched. A zero timeout makes this negative control immediate
    # and deterministic, without sleeping or imposing a performance threshold.
    gate = Rendezvous(timeout=0)
    with monkeypatch.context() as patch:
        patch.setitem(client.app.state._state, "search", gate.wrap(
            client.app.state.search, "/search",
        ))
        with pytest.raises(AssertionError, match=r"/search .*entry missing peer"):
            get_json(client, "/search", query)
    assert gate.entered.broken
    assert get_json(client, "/search", query) == expected
