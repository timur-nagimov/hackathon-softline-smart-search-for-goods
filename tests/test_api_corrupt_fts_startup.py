"""Genuine tiny fixture rows with explicitly artificial SQLite damage controls."""

import hashlib
import json
import os
import shutil
import sqlite3
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from search import api, project_path
from search.build import build_index, load_products


@pytest.fixture(scope="module")
def genuine_index(tmp_path_factory):
    root = tmp_path_factory.mktemp("genuine-startup-source")
    fixture = project_path("tests/fixtures/feed_sample.xml")
    provenance = json.loads(fixture.with_name("feed_provenance.json").read_text())
    assert hashlib.sha256(fixture.read_bytes()).hexdigest() == provenance["fixture_sha256"]
    tree = ET.parse(fixture)
    offers = tree.find("./shop/offers")
    families = {}
    for offer in offers:
        families.setdefault(offer.get("group_id") or offer.findtext("url"), offer)
    selected = list(families.values())[:4]
    for offer in list(offers):
        if offer not in selected:
            offers.remove(offer)
    source = root / "genuine-four-products.xml"
    tree.write(source, encoding="utf-8", xml_declaration=True)
    output = root / "index"
    stats = build_index(source, output)
    assert stats["products"] == 4
    assert stats["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert load_products(output)[0].product_key == "group:556"
    return output


@pytest.fixture
def copied_index(genuine_index, tmp_path):
    output = tmp_path / "каталог with spaces # ? %"
    shutil.copytree((genuine_index / "products.json").resolve().parent, output)
    return output


def manifest(root):
    entries = {
        str(path.relative_to(root)): (
            "link", os.readlink(path)
        ) if path.is_symlink() else (
            "dir" if path.is_dir() else hashlib.sha256(path.read_bytes()).hexdigest(),
            path.stat().st_mode,
        )
        for path in root.rglob("*")
    }
    entries["."] = ("dir", root.stat().st_mode)
    return entries


def observe(client):
    assert client.get("/").status_code == 200
    response = client.get("/search", params={"q": "Adobe InCopy"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["catalog"]["fixture"] is False
    assert payload["catalog"]["count"] == 4
    products = {p.product_key: p for p in client.app.state.products}
    assert {row["product_key"] for row in payload["results"]} == set(products)
    assert payload["results"][0]["product_key"] == "group:556"
    for row in payload["results"]:
        product = products[row["product_key"]]
        assert row["variants"] == [v.to_dict() for v in product.variants]
        variant = next(v for v in product.variants if v.sku == row["selected_sku"])
        assert (row["price"], row["url"]) == (variant.price, variant.url)
    response = client.get("/suggest", params={"q": "adobe"})
    assert response.status_code == 200
    suggestions = response.json()
    assert any(row["product_key"] == "group:556" for row in suggestions["products"])
    assert all(row["product_key"] in products for row in suggestions["products"])
    inner = client.get("/suggest", params={"q": "inc"})
    assert inner.status_code == 200
    matched = inner.json()
    source = products["group:556"]
    assert source.name == "Adobe InCopy"
    assert [(row["product_key"], row["name"], row["mechanism"])
            for row in matched["products"]] == [(source.product_key, source.name, "exact")]
    assert [(row["query"], row["mechanism"]) for row in matched["queries"]] == [
        (source.name, "exact")
    ]
    assert matched["products"][0]["url"] in {v.url for v in source.variants}
    nonprefix = client.get("/suggest", params={"q": "qzxvnonexistent"})
    assert nonprefix.status_code == 200
    assert nonprefix.json() == {"queries": [], "categories": [], "products": []}
    return payload, suggestions


@pytest.mark.parametrize(
    "damage,diagnostic",
    [
        ("zero", "no such table: products_fts"),
        ("truncated", "malformed"),
        ("not_sqlite", "not a database"),
        ("missing_table", "no such table: products_fts"),
        ("ordinary_table", "no such column: products_fts"),
        ("missing_column", "no such column: description"),
        ("directory", "expected a SQLite file, found a directory"),
        ("dangling_link", "unable to open database file"),
    ],
)
def test_a1_invalid_present_fts_rejects_lifespan(copied_index, damage, diagnostic):
    database = copied_index / "search.sqlite3"
    original = database.read_bytes()
    database.unlink()
    if damage == "zero":
        database.write_bytes(b"")
    elif damage == "truncated":
        database.write_bytes(original[:100])
    elif damage == "not_sqlite":
        database.write_bytes(b"artificial invalid SQLite control")
    elif damage == "directory":
        database.mkdir()
    elif damage == "dangling_link":
        database.symlink_to("nonexistent.sqlite3")
    else:
        with sqlite3.connect(database) as db:
            if damage == "ordinary_table":
                db.execute(
                    "CREATE TABLE products_fts "
                    "(product_key,name,vendor,aliases,category,description)"
                )
            elif damage == "missing_column":
                db.execute(
                    "CREATE VIRTUAL TABLE products_fts USING fts5("
                    "product_key UNINDEXED,name,vendor,aliases,category)"
                )
            else:
                db.execute("CREATE TABLE unrelated(value)")
    expected = manifest(copied_index)
    app = api.create_app(index_dir=copied_index)
    with pytest.raises(ValueError) as caught, TestClient(app):
        pytest.fail("Invalid present FTS must reject startup before serving routes")
    assert str(caught.value) == f"Invalid FTS index {database}: {caught.value.__cause__}"
    assert diagnostic in str(caught.value)
    expected_cause = IsADirectoryError if damage == "directory" else sqlite3.Error
    assert isinstance(caught.value.__cause__, expected_cause)
    assert not hasattr(app.state, "products")
    assert manifest(copied_index) == expected


@pytest.mark.parametrize("damage", [
    "missing_docsize", "empty_docsize", "fts4", "empty_fts4",
    "missing_data", "missing_idx", "missing_config", "missing_content", "sample_docsize",
])
def test_a1_ranking_schema_damage_rejects_lifespan(copied_index, damage):
    database = copied_index / "search.sqlite3"
    with sqlite3.connect(database) as db:
        if damage.startswith("missing_"):
            db.execute(f"DROP TABLE products_fts_{damage.removeprefix('missing_')}")
        elif damage == "empty_docsize":
            db.execute("DELETE FROM products_fts_docsize")
        elif damage == "sample_docsize":
            db.execute(
                "DELETE FROM products_fts_docsize "
                "WHERE id=(SELECT rowid FROM products_fts LIMIT 1)"
            )
        else:
            db.execute("DROP TABLE products_fts")
            db.execute(
                "CREATE VIRTUAL TABLE products_fts USING fts4("
                "product_key,name,vendor,aliases,category,description)"
            )
            if damage == "fts4":
                db.execute(
                    "INSERT INTO products_fts VALUES (?,?,?,?,?,?)",
                    ("group:556", "Adobe InCopy", "Adobe", "", "", ""),
                )
    expected = manifest(copied_index)
    app = api.create_app(index_dir=copied_index)
    with pytest.raises(ValueError) as caught, TestClient(app, raise_server_exceptions=False):
        pytest.fail("Unusable BM25 must reject lifespan before any route can serve HTTP 500")
    assert str(caught.value) == f"Invalid FTS index {database}: {caught.value.__cause__}"
    assert isinstance(caught.value.__cause__, sqlite3.Error)
    assert not hasattr(app.state, "products")
    assert manifest(copied_index) == expected


@pytest.mark.parametrize("text", [None, 'Система "été" OR (测试) *', "?! - _"])
def test_a2_valid_empty_and_quoted_content_controls(copied_index, text):
    """Explicitly synthetic FTS text/empty catalogue controls; source fixture stays intact."""
    with sqlite3.connect(copied_index / "search.sqlite3") as db:
        if text is None:
            db.execute("DELETE FROM products_fts")
            (copied_index / "products.json").write_text("[]", encoding="utf-8")
        else:
            db.execute(
                "UPDATE products_fts SET name=?,vendor='',aliases='',category='',description='' "
                "WHERE rowid=(SELECT rowid FROM products_fts LIMIT 1)",
                (text,),
            )
    expected = manifest(copied_index)
    with TestClient(api.create_app(index_dir=copied_index)) as client:
        assert client.get("/").status_code == 200
        response = client.get("/search", params={"q": text or "Adobe InCopy"})
        assert response.status_code == 200
        assert response.json()["catalog"]["count"] == (0 if text is None else 4)
        assert client.get("/suggest", params={"q": "adobe"}).status_code == 200
    assert manifest(copied_index) == expected


def test_a2_readonly_escaped_path_validates_once_and_serves(copied_index, monkeypatch):
    statements = []
    connections = []
    handles = []
    closed = []
    issued = []
    connect = sqlite3.connect

    class ObservedConnection(sqlite3.Connection):
        def execute(self, sql, parameters=()):
            issued.append(sql)
            return super().execute(sql, parameters)

        def close(self):
            super().close()
            closed.append(self)

    def traced_connect(*args, **kwargs):
        connections.append((args, kwargs))
        db = connect(*args, **kwargs, factory=ObservedConnection)
        handles.append(db)
        db.set_trace_callback(statements.append)
        return db

    monkeypatch.setattr(sqlite3, "connect", traced_connect)
    for path in copied_index.iterdir():
        path.chmod(0o444)
    copied_index.chmod(0o555)
    expected = manifest(copied_index)
    try:
        with TestClient(api.create_app(index_dir=copied_index)) as client:
            assert client.app.state.index == copied_index
            assert len(connections) == 1
            assert connections[0] == (
                ((copied_index / "search.sqlite3").as_uri() + "?mode=ro",), {"uri": True}
            )
            assert handles[0] in closed
            assert all(
                sql.startswith("SELECT ") and sql.endswith(("LIMIT 0", "LIMIT 1"))
                for sql in issued
            ), issued
            first = observe(client)
            assert first[0]["results"][0]["score_components"]["full_text"] > 0
            for _ in range(2):
                assert observe(client) == first
        probes = [sql for sql in statements if "SELECT product_key,name,vendor" in sql]
        assert len(probes) == 1
        ranking_probes = [sql for sql in statements if "WHERE rowid=" in sql and "MATCH" in sql]
        assert len(ranking_probes) == 1
        assert '"Adobe InCopy"' in ranking_probes[0]
        assert not any('MATCH \'"startup"\'' in sql for sql in statements)
        assert not any("integrity_check" in sql.lower() for sql in statements)
        assert manifest(copied_index) == expected
    finally:
        copied_index.chmod(0o755)
        for path in copied_index.iterdir():
            path.chmod(0o644)


@pytest.mark.parametrize("injected", [False, True])
def test_a2_json_only_and_injected_ignore_fts(copied_index, monkeypatch, injected):
    products = load_products(copied_index)
    database = copied_index / "search.sqlite3"
    if injected:
        database.write_bytes(b"artificial broken FTS ignored for explicit products")
    else:
        database.unlink()
    expected = manifest(copied_index)

    def forbidden_connect(*args, **kwargs):
        pytest.fail("In-memory catalogue modes must not open SQLite")

    monkeypatch.setattr(sqlite3, "connect", forbidden_connect)
    options = {"products": products} if injected else {}
    with TestClient(api.create_app(index_dir=copied_index, **options)) as client:
        assert client.app.state.products == products
        assert client.app.state.index is None
        payload, _ = observe(client)
        assert all(row["score_components"]["full_text"] == 0 for row in payload["results"])
    assert manifest(copied_index) == expected


def test_a2_startup_validation_uses_pinned_generation(genuine_index, tmp_path, monkeypatch):
    published = tmp_path / "published"
    published.mkdir()
    old = tmp_path / "generation A"
    new = tmp_path / "generation B"
    source = (genuine_index / "products.json").resolve().parent
    shutil.copytree(source, old)
    shutil.copytree(source, new)
    (new / "search.sqlite3").write_bytes(b"artificial broken next generation")
    (published / ".current").symlink_to(old, target_is_directory=True)
    for name in ("products.json", "search.sqlite3"):
        (published / name).symlink_to(f".current/{name}")
    before = manifest(old), manifest(new)
    load = api.load_products

    def load_then_publish(path):
        assert path == old / "products.json"
        products = load(path)
        next_link = published / ".next"
        next_link.symlink_to(new, target_is_directory=True)
        os.replace(next_link, published / ".current")
        return products

    monkeypatch.setattr(api, "load_products", load_then_publish)
    with TestClient(api.create_app(index_dir=published)) as retained:
        assert retained.app.state.index == old
        assert (published / "products.json").resolve().parent == new
        first = observe(retained)
        assert observe(retained) == first
        monkeypatch.setattr(api, "load_products", load)
        with pytest.raises(ValueError, match="Invalid FTS index") as caught:
            with TestClient(api.create_app(index_dir=published)):
                pytest.fail("Fresh app must reject the newly published invalid FTS")
        assert str(new / "search.sqlite3") in str(caught.value)
        assert observe(retained) == first
    assert (manifest(old), manifest(new)) == before
