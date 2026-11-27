"""Real pipeline integration on the genuine, provenance-preserving feed fixture.

Temporary cache records and edited commercial variants are synthetic test evidence.
They are never written to the production baseline or knowledge directories.
"""

import hashlib
import json
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.fixture(scope="module")
def client(products, tmp_path_factory):
    with TestClient(
        create_app(products=products, baseline_dir=tmp_path_factory.mktemp("cache"))
    ) as c:
        yield c


@pytest.mark.parametrize("query", ["сервер", "купить сервер", "астра линукс", "Qzxv 9812?!"])
def test_real_search_cardinality_explanations_and_semantic_flags(client, query):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == query
    assert len({c["product_key"] for c in data["results"]}) >= 4
    for card in data["results"]:
        assert card["section"] and card["explanation"]
        assert isinstance(card["relevant"], bool)
        assert isinstance(card["constraint_status"], dict)
        assert set(card["constraint_status"].values()) <= {"match", "conflict", "unknown"}
        assert card["selected_sku"] in {v["sku"] for v in card["variants"]}
    # The engine counts strict retrieval before limiting the displayed cards.
    assert data["relevant_count"] >= sum(c["relevant"] for c in data["results"])
    if query.startswith("Qzxv"):
        assert not data["relevant_count"]
        assert not data["recommendations"]


def test_actual_recommendations_have_evidence(client):
    data = client.get("/search", params={"q": "astra linux"}).json()
    assert len(data["recommendations"]) >= 3
    for card in data["recommendations"]:
        assert card["source"] and card["date"] and card["explanation"]
        assert card["relation"] in {"complements", "alternative", "compatible_with"}


@pytest.mark.parametrize("query", ["аст", "а", "фыек", "серв"])
def test_real_grouped_suggestions(client, query):
    response = client.get("/suggest", params={"q": query})
    assert response.status_code == 200
    data = response.json()
    assert set(data) >= {"queries", "categories", "products"}
    assert data["products"]
    assert all(p["product_key"] and p["name"] and p["explanation"] for p in data["products"])


@pytest.mark.parametrize(
    "path,params",
    [
        ("/search", {"mode": "invalid"}),
        ("/search", {"q": "a" * 1001}),
        ("/suggest", {"q": "\x00"}),
        ("/search", {"q": "\x01"}),
    ],
)
def test_malformed_queries_fail_validation(client, path, params):
    assert client.get(path, params=params).status_code == 422


@pytest.mark.parametrize("path", ["/search", "/suggest"])
def test_empty_and_markup_inputs_are_json_not_executable(client, path):
    for query in ("", "  ", "<script>alert(1)</script>", "' OR 1=1 --"):
        response = client.get(path, params={"q": query})
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"


def save_cache(root, query="сервер", **overrides):
    record = {
        "query": query,
        "status": "ok",
        "fetched_at": "2026-11-26T10:00:00+00:00",
        "source_url": "https://store.softline.ru/search/?query=сервер",
        "provenance": "synthetic_test_only",
        "results": [
            {
                "name": "Synthetic observation",
                "url": "https://store.softline.ru/a/",
                "product_key": None,
            }
        ],
    }
    record.update(overrides)
    if record["status"] == "ok":
        body = json.dumps(record["results"]).encode()
        record.update(
            provenance="manual_import", saved_by="synthetic-test-only",
            raw_path="synthetic.saved.json", sha256=hashlib.sha256(body).hexdigest(),
        )
    else:
        record["results"] = []
    path = root / record["fetched_at"][:10] / (hashlib.sha256(query.encode()).hexdigest() + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    if record["status"] == "ok":
        (path.parent / record["raw_path"]).write_bytes(body)
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


@pytest.mark.parametrize("product_key", [None, "group:121231"])
@pytest.mark.parametrize("provenance", ["manual_import", "automated"])
def test_site_cache_provenance_unmapped_and_same_query(products, tmp_path, product_key, provenance):
    path = save_cache(tmp_path, results=[{
        "name": "Synthetic observation", "url": "https://store.softline.ru/a/",
        "product_key": product_key,
    }])
    record = json.loads(path.read_text())
    if provenance == "automated":
        record.update(provenance="automated", http_status=200, robots={"allowed": True})
        path.write_text(json.dumps(record))
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        data = client.get("/search", params={"q": "сервер", "mode": "site"}).json()
        assert data["baseline"] == {
            "status": "available",
            "original_status": "ok",
            "reason": "Сохранённая выдача сайта",
            "source": "https://store.softline.ru/search/?query=сервер",
            "date": "2026-11-26T10:00:00+00:00",
        }
        assert data["query"] == "сервер"
        row = data["results"][0]
        expected_identity = hashlib.sha256(
            b"synthetic observation\nhttps://store.softline.ru/a/"
        ).hexdigest()
        assert row["product_key"] == "unmapped-site:" + expected_identity
        assert row["name"] == "Synthetic observation"
        assert row["url"] == "https://store.softline.ru/a/"
        assert "price" not in row and "variants" not in row
        missing = client.get("/search", params={"q": "серверы", "mode": "site"}).json()
        assert missing["baseline"]["status"] == "unavailable_missing"
        assert missing["results"] == []


@pytest.mark.parametrize(
    "status", ["unavailable_robots", "unavailable_captcha", "unavailable_parse"]
)
def test_unavailable_cache_never_exposes_rows(products, tmp_path, status):
    save_cache(tmp_path, status=status)
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        data = client.get("/search", params={"q": "сервер", "mode": "site"}).json()
        assert data["baseline"]["status"] == status
        assert data["baseline"]["original_status"] == status
        assert data["baseline"]["date"]
        assert not data["results"] and not data["recommendations"]


def test_genuine_robots_denial_retains_actual_date_and_source(products, tmp_path):
    original = project_path("tests/fixtures/baseline/server-denied.json").read_text()
    record = json.loads(original)
    path = save_cache(tmp_path, **record)
    path.write_text(original)
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        data = client.get("/search", params={"q": record["query"], "mode": "site"}).json()
        assert data["baseline"]["status"] == "unavailable_robots"
        assert data["baseline"]["source"] == record["source_url"]
        assert data["baseline"]["date"] == record["fetched_at"]
        assert data["baseline"]["original_status"] == record["status"]
        assert data["results"] == []


def test_broken_cache_json_is_unavailable_not_server_error(products, tmp_path):
    path = save_cache(tmp_path)
    path.write_text("{broken")
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        response = client.get("/search", params={"q": "сервер", "mode": "site"})
        assert response.status_code == 200
        assert response.json()["baseline"]["status"] == "unavailable_provenance"
        assert response.json()["results"] == []


def test_latest_cache_wins_and_empty_ok_is_available(products, tmp_path):
    save_cache(tmp_path, status="unavailable_robots")
    save_cache(tmp_path, fetched_at="2026-11-27T09:00:00Z", results=[])
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        data = client.get("/search", params={"q": "сервер", "mode": "site"}).json()
        assert data["baseline"]["status"] == "available"
        assert data["baseline"]["date"] == "2026-11-27T09:00:00Z"
        assert data["results"] == []


@pytest.mark.parametrize(
    "change",
    [
        {"query": "different"},
        {"source_url": None},
        {"fetched_at": "bad"},
        {"results": [None]},
        {"source_url": "https://store.softline.ru/search/?query=other"},
        {"source_url": "https://store.softline.ru:443/search/?query=сервер"},
    ],
)
def test_malformed_cache_is_explicitly_unavailable(products, tmp_path, change):
    path = save_cache(tmp_path)
    record = json.loads(path.read_text())
    record.update(change)
    path.write_text(json.dumps(record))
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        data = client.get("/search", params={"q": "сервер", "mode": "site"}).json()
        assert data["baseline"]["status"] == "unavailable_provenance"
        assert data["results"] == []


def test_offline_runtime_does_not_open_network_connections(products, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("API runtime must not acquire remote evidence")

    monkeypatch.setattr("socket.create_connection", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        assert client.get("/").status_code == 200
        assert client.get("/suggest", params={"q": "аст"}).json()["products"]
        assert client.get("/search", params={"q": "astra linux"}).json()["recommendations"]
        data = client.get("/search", params={"q": "сервер", "mode": "site"}).json()
        assert data["baseline"]["status"] == "unavailable_missing"


def test_index_loaded_once_env_and_cwd_independent(products, tmp_path, monkeypatch):
    path = tmp_path / "products.json"
    path.write_text(json.dumps([p.to_dict() for p in products], ensure_ascii=False))
    monkeypatch.setenv("SEARCH_INDEX_DIR", str(path))
    monkeypatch.chdir(tmp_path)
    from search import api

    actual_load = api.load_products
    loads = []

    def counted_load(path):
        loads.append(path)
        return actual_load(path)

    monkeypatch.setattr(api, "load_products", counted_load)
    with TestClient(create_app()) as client:
        snapshot = client.app.state.products
        path.unlink()  # Requests use the loaded snapshot, never reread JSON.
        for _ in range(2):
            assert client.get("/search", params={"q": "сервер"}).status_code == 200
            assert client.get("/suggest", params={"q": "аст"}).status_code == 200
            assert client.app.state.products is snapshot
        assert client.get("/").status_code == 200
        assert not client.app.state.catalog["fixture"]
    assert loads == [path]


def test_explicit_missing_index_never_silently_uses_fixture(tmp_path):
    with pytest.raises(FileNotFoundError), TestClient(create_app(index_dir=tmp_path / "missing")):
        pass


def test_real_built_index_uses_fts_and_explicit_path_overrides_environment(tmp_path, monkeypatch):
    from search.build import build_index

    index = tmp_path / "index"
    build_index(project_path("tests/fixtures/feed_sample.xml"), index)
    monkeypatch.setenv("SEARCH_INDEX_DIR", str(tmp_path / "nonexistent"))
    with TestClient(create_app(index_dir=index)) as client:
        assert client.app.state.index == (index / "products.json").resolve(strict=True).parent
        response = client.get("/search", params={"q": "сервер"})
        assert response.status_code == 200
        assert len({c["product_key"] for c in response.json()["results"]}) >= 4
        assert client.get("/suggest", params={"q": "аст"}).json()["products"]
        assert not response.json()["catalog"]["fixture"]


def test_badges_bound_to_actual_selected_variant(products):
    # Explicitly synthetic discount evidence on the real catalogue copy.
    from search.models import Product

    copied = [Product.from_dict(p.to_dict()) for p in products]
    target = next(p for p in copied if p.product_key == "group:121231")
    for variant in target.variants:
        variant.price, variant.oldprice = 100, 150
    with TestClient(create_app(products=copied)) as client:
        data = client.get("/search", params={"q": "astra linux"}).json()
        card = next(c for c in data["results"] if c["product_key"] == target.product_key)
        assert card["badges"]
        assert all(b["source"] and b["date"] for b in card["badges"])
        assert card["price"] == 100


def test_injected_snapshot_is_independent_of_caller_mutations(products):
    caller_products = deepcopy(products)
    target = next(p for p in caller_products if p.product_key == "group:121231")
    with TestClient(create_app(products=caller_products)) as client:
        original = client.get("/search", params={"q": "astra linux"}).json()
        suggestions = client.get("/suggest", params={"q": "аст"}).json()
        assert client.app.state.by_key[target.product_key] is not target
        target.name = "SYNTHETIC MUTATION AFTER STARTUP"
        target.min_price = 123456
        target.raw_fields["synthetic"] = ["mutated"]
        for variant in target.variants:
            variant.price = 123456
            variant.params.append({"name": "synthetic", "value": "mutated", "unit": None})
        caller_products.clear()
        assert client.get("/search", params={"q": "astra linux"}).json() == original
        assert client.get("/suggest", params={"q": "аст"}).json() == suggestions


@pytest.mark.parametrize("damage", [
    "tampered_raw", "missing_raw", "unverified", "missing_provenance", "missing_saved_by",
    "robots_denied", "bad_http_status", "raw_escape", "raw_symlink", "record_symlink",
    "wrong_day", "missing_hash", "bad_row_url", "unavailable_with_rows",
])
def test_site_replay_rejects_invalid_imported_evidence(products, tmp_path, monkeypatch, damage):
    # Disposable synthetic observation passed through the actual offline importer.
    monkeypatch.syspath_prepend(str(project_path(".")))
    from scripts.capture_baseline import Capture, cache_path, source_url
    from scripts.import_baseline import import_saved

    query = "синтетический аудит №1131"
    date = "2026-11-26T12:00:00+00:00"
    saved = tmp_path / "synthetic.json"
    saved.write_text(json.dumps([
        {"name": "SYNTHETIC REVIEW OBSERVATION", "url": "https://store.softline.ru/synthetic/"}
    ]))
    cache = tmp_path / "cache"
    record = import_saved(
        saved, query=query, source_url=source_url(query), fetched_at=date,
        saved_by="synthetic-test-only", root=cache,
    )
    target = cache_path(cache, query, date[:10])
    raw = target.parent / record["raw_path"]

    def forbidden(*args, **kwargs):
        pytest.fail("Cache replay must not acquire evidence")

    with TestClient(create_app(products=products, baseline_dir=cache)) as client:
        params = {"q": query, "mode": "site"}
        valid = client.get("/search", params=params).json()
        assert valid["baseline"]["status"] == "available"
        assert len(valid["results"]) == 1
        if damage == "tampered_raw":
            raw.write_bytes(b"tampered synthetic raw")
        elif damage == "missing_raw":
            raw.unlink()
        elif damage == "unverified":
            record["provenance"] = "unverified"
            for key in ("saved_by", "raw_path", "sha256"):
                record.pop(key)
        elif damage == "missing_saved_by":
            record.pop("saved_by")
        elif damage == "missing_provenance":
            record.pop("provenance")
        elif damage == "unavailable_with_rows":
            record["status"] = "unavailable_robots"
        elif damage in ("robots_denied", "bad_http_status"):
            record.update(provenance="automated", robots={"allowed": True}, http_status=200)
            if damage == "robots_denied":
                record["robots"]["allowed"] = False
            else:
                record["http_status"] = 403
        elif damage == "raw_escape":
            record["raw_path"] = "../outside.json"
        elif damage == "raw_symlink":
            raw.unlink()
            raw.symlink_to(saved)
        elif damage == "wrong_day":
            record["fetched_at"] = "2026-11-25T12:00:00+00:00"
        elif damage == "missing_hash":
            record.pop("sha256")
        elif damage == "bad_row_url":
            record["results"][0]["url"] = "https://example.com/unverified/"
        if damage == "record_symlink":
            outside = tmp_path / "outside.json"
            outside.write_text(json.dumps(record))
            target.unlink()
            target.symlink_to(outside)
        else:
            target.write_text(json.dumps(record))
        replay = client.get("/search", params=params)
        assert replay.status_code == 200
        rejected = replay.json()
        assert rejected["baseline"]["status"] == "unavailable_provenance"
        assert rejected["baseline"]["reason"]
        assert rejected["results"] == [] and rejected["recommendations"] == []
        captured = Capture(cache, now=lambda: date, transport=forbidden).get(query)
        assert captured["status"] == rejected["baseline"]["status"]
        assert captured["results"] == []
