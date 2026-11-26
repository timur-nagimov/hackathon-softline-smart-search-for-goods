"""Genuine fixture rows; synthetic relocation, permission and damage controls.

This audits consumer boundaries, not publication schedules or catalogue quality.
"""

import hashlib
import json
import shutil
import sqlite3
import stat
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.build import build_index, load_products
from search.feed import parse_feed

FIXTURE = project_path("tests/fixtures/feed_sample.xml")
FILES = ("products.json", "search.sqlite3", "metadata.json")
SKUS = {"504", "402265", "348527"}
QUERY = "Adobe InCopy"
SUGGEST_QUERY = "Adobe InC"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_state(path):
    """Include names, permissions and bytes, catching added SQLite sidecars too."""
    files = {
        str(p.relative_to(path)): (stat.S_IMODE(p.stat().st_mode), digest(p))
        for p in path.rglob("*") if p.is_file()
    }
    return {".": (stat.S_IMODE(path.stat().st_mode), None), **files}


def make_catalog(root):
    provenance = json.loads(FIXTURE.with_name("feed_provenance.json").read_text())
    assert digest(FIXTURE) == provenance["fixture_sha256"]
    tree = ET.parse(FIXTURE)
    offers = tree.find("./shop/offers")
    selected = []
    for offer in offers:
        # Preserve three explicit genuine rows and the first genuine CSP row.
        if offer.get("id") in SKUS or (
            offer.get("group_id") == "22268"
            and not any(o.get("group_id") == "22268" for o in selected)
        ):
            selected.append(offer)
    assert len(selected) == 4
    for offer in list(offers):
        if offer not in selected:
            offers.remove(offer)
    source = root / "consumer source.xml"
    tree.write(source, encoding="utf-8", xml_declaration=True)
    expected = parse_feed(source)
    assert len(expected) == 4
    output = root / "build"
    build_index(source, output)
    generation = (output / ".current").resolve(strict=True)
    metadata = json.loads((generation / "metadata.json").read_text())
    assert metadata["source_sha256"] == digest(source)
    assert metadata["variants"] == metadata["products"] == 4
    return source, generation, expected


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    return make_catalog(tmp_path_factory.mktemp("reader-source"))


def copy_index(generation, destination):
    destination.mkdir(parents=True)
    for name in FILES:
        shutil.copyfile(generation / name, destination / name)
        assert digest(destination / name) == digest(generation / name)
        assert not (destination / name).is_symlink()
    return destination


def observe(client, expected):
    assert client.app.state.products == expected
    landing = client.get("/")
    assert landing.status_code == 200 and "Индекс:" in landing.text
    response = client.get("/search", params={"q": QUERY})
    assert response.status_code == 200
    search = response.json()
    assert search["catalog"]["count"] == 4 and search["catalog"]["fixture"] is False
    assert len({c["product_key"] for c in search["results"]}) == 4
    assert search["results"][0]["product_key"] == "group:556"
    by_key = {p.product_key: p for p in expected}
    for card in search["results"]:
        product = by_key[card["product_key"]]
        assert card["variants"] == [v.to_dict() for v in product.variants]
        selected = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert (card["price"], card["url"]) == (selected.price, selected.url)
    suggestion = client.get("/suggest", params={"q": SUGGEST_QUERY})
    assert suggestion.status_code == 200
    assert client.get("/suggest", params={"q": "inc"}).json() == {
        "queries": [], "categories": [], "products": []
    }
    assert suggestion.json()["products"][0]["product_key"] == "group:556"
    badges = client.get("/variant-badges", params={"product_key": "group:556", "sku": "504"})
    assert badges.status_code == 200
    assert badges.json() == {"product_key": "group:556", "sku": "504", "badges": []}
    # The label alone records the chosen caller path; all other fields compare in full.
    search["catalog"].pop("label")
    return {"search": search, "suggest": suggestion.json(), "badges": badges.json()}


@pytest.mark.parametrize("choice", ["directory", "file", "environment"])
def test_a1_a2_relocated_readonly_index(catalogue, tmp_path, monkeypatch, choice):
    source, generation, expected = catalogue
    original = (digest(source), tree_state(generation), digest(FIXTURE))
    # '#' and '?' also probe correct SQLite URI escaping, beyond spaces/Unicode.
    relocated = copy_index(generation, tmp_path / "копия индекса #1 ? ü")
    for path in relocated.iterdir():
        path.chmod(0o444)
    relocated.chmod(0o555)
    before = tree_state(relocated)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SEARCH_INDEX_DIR", str(tmp_path / "unrelated absent"))
    options = {"index_dir": relocated if choice == "directory" else relocated / "products.json"}
    if choice == "environment":
        monkeypatch.setenv("SEARCH_INDEX_DIR", str(relocated))
        options = {}
    try:
        assert load_products(relocated) == expected
        assert load_products(relocated / "products.json") == expected
        with TestClient(create_app(**options)) as actual:
            observed = observe(actual, expected)
            assert actual.app.state.index == relocated
            assert observed["search"]["results"][0]["score_components"]["full_text"] > 0
        with TestClient(create_app(index_dir=generation)) as reference:
            assert observed == observe(reference, expected)
        assert tree_state(relocated) == before
        assert (digest(source), tree_state(generation), digest(FIXTURE)) == original
    finally:
        relocated.chmod(0o755)
        for path in relocated.iterdir():
            path.chmod(0o644)


@pytest.mark.parametrize("metadata", ["missing", "truncated"])
@pytest.mark.parametrize("fts", ["present", "missing"])
def test_a1_a2_optional_siblings_are_not_runtime_dependencies(
    catalogue, tmp_path, monkeypatch, metadata, fts
):
    _, generation, expected = catalogue
    path = copy_index(generation, tmp_path / "отдельный экспорт")
    (path / "metadata.json").unlink()
    if metadata == "truncated":
        (path / "metadata.json").write_bytes(b'{"source_sha256":')
    if fts == "missing":
        (path / "search.sqlite3").unlink()
    for file in path.iterdir():
        file.chmod(0o444)
    before = tree_state(path)
    # A valid ambient FTS index must not fill in a missing local sibling.
    monkeypatch.setenv("SEARCH_INDEX_DIR", str(generation))
    assert load_products(path) == expected
    with TestClient(create_app(index_dir=path)) as client:
        observed = observe(client, expected)
        assert client.app.state.index == (path if fts == "present" else None)
    options = {"index_dir": generation}
    if fts == "missing":
        options["products"] = expected
    with TestClient(create_app(**options)) as reference:
        # Injected products use a different landing label; use the same HTTP payload oracle.
        # observe requires an index-labelled landing, so only compare search/suggest directly.
        payload = reference.get("/search", params={"q": QUERY}).json()
        payload["catalog"].pop("label")
        assert observed["search"] == payload
        assert observed["suggest"] == reference.get("/suggest", params={"q": SUGGEST_QUERY}).json()
    if fts == "missing":
        assert all(c["score_components"]["full_text"] == 0
                   for c in observed["search"]["results"])
    assert tree_state(path) == before


@pytest.mark.parametrize(
    ("damage", "error", "message"),
    [
        ("missing-json", FileNotFoundError, "products.json"),
        ("truncated-json", json.JSONDecodeError, "Expecting value"),
        ("invalid-utf8", UnicodeDecodeError, "invalid start byte"),
    ],
)
def test_a1_a2_rejected_json_preserves_input_and_other_readers(
    catalogue, tmp_path, monkeypatch, damage, error, message
):
    source, generation, expected = catalogue
    path = copy_index(generation, tmp_path / "ошибка JSON")
    candidate = path / "products.json"
    if damage == "missing-json":
        candidate.unlink()
    else:
        candidate.write_bytes(b"[" if damage == "truncated-json" else b"[\xff]")
    before, original = tree_state(path), (digest(source), tree_state(generation))
    monkeypatch.setenv("SEARCH_INDEX_DIR", str(generation))
    with TestClient(create_app(index_dir=generation)) as retained:
        reference = observe(retained, expected)
        for selected in (path, candidate):
            with pytest.raises(error, match=message):
                load_products(selected)
            with pytest.raises(error, match=message), TestClient(create_app(index_dir=selected)):
                pytest.fail("Invalid explicit JSON unexpectedly started an app")
        assert observe(retained, expected) == reference
    with TestClient(create_app(index_dir=generation)) as fresh:
        assert observe(fresh, expected) == reference
    assert tree_state(path) == before
    assert (digest(source), tree_state(generation)) == original


@pytest.mark.parametrize(
    ("contents", "error", "message"),
    [(b"", sqlite3.OperationalError, "no such table: products_fts"),
     (b"SQLite format 3\x00", sqlite3.DatabaseError, "file is not a database")],
    ids=["empty-fts", "truncated-fts"],
)
def test_a1_a2_broken_existing_fts_rejects_search_without_fallback(
    catalogue, tmp_path, monkeypatch, contents, error, message
):
    source, generation, expected = catalogue
    path = copy_index(generation, tmp_path / "ошибка FTS # ?")
    (path / "search.sqlite3").write_bytes(contents)
    for file in path.iterdir():
        file.chmod(0o444)
    before, original = tree_state(path), (digest(source), tree_state(generation))
    monkeypatch.setenv("SEARCH_INDEX_DIR", str(generation))
    assert load_products(path) == expected  # JSON loader does not validate SQLite.
    with TestClient(create_app(index_dir=generation)) as retained:
        reference = observe(retained, expected)
        with TestClient(create_app(index_dir=path)) as broken:
            assert broken.app.state.products == expected
            assert broken.get("/").status_code == 200
            for _ in range(2):
                with pytest.raises(error, match=message):
                    broken.get("/search", params={"q": QUERY})
                # The error must not poison the other independently usable endpoints.
                suggestion = broken.get("/suggest", params={"q": SUGGEST_QUERY})
                assert suggestion.json() == reference["suggest"]
        with TestClient(create_app(index_dir=path), raise_server_exceptions=False) as broken:
            response = broken.get("/search", params={"q": QUERY})
            assert (response.status_code, response.text) == (500, "Internal Server Error")
        assert observe(retained, expected) == reference
    with TestClient(create_app(index_dir=generation)) as fresh:
        assert observe(fresh, expected) == reference
    assert tree_state(path) == before
    assert (digest(source), tree_state(generation)) == original
