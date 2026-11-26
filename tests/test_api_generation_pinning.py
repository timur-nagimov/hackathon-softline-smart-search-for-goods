"""Real fixture rows; synthetic publication schedules, never full-feed measurements."""

import hashlib
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search import api, project_path
from search.build import build_index, load_products
from search.feed import parse_feed

FIXTURE = project_path("tests/fixtures/feed_sample.xml")
QUERIES = ("Adobe InCopy", "InCopy", "Триммер", "zzunpublishedcatalogue529zz")
FILES = ("products.json", "search.sqlite3", "metadata.json")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def generations(tmp_path):
    provenance = json.loads(FIXTURE.with_name("feed_provenance.json").read_text())
    assert digest(FIXTURE) == provenance["fixture_sha256"]
    paths = []
    for name, tail in (("A", False), ("B", True)):
        tree = ET.parse(FIXTURE)
        offers = tree.find("./shop/offers")
        families = {}
        for offer in offers:
            families.setdefault(offer.get("group_id") or offer.findtext("url"), offer)
        selected = list(families.values())[-5:] if tail else list(families.values())[:4]
        for offer in list(offers):
            if offer not in selected:
                offers.remove(offer)
        path = tmp_path / f"source-{name}.xml"
        tree.write(path, encoding="utf-8", xml_declaration=True)
        paths.append(path)
    old, new = (parse_feed(path) for path in paths)
    assert len(old) == 4 and len(new) == 5
    assert {p.product_key for p in old}.isdisjoint(p.product_key for p in new)
    assert old[0].product_key == "group:556" and old[0].variants[0].sku == "504"
    return paths


def observe(client):
    """Compare complete HTTP payloads, including scores, prices and source evidence."""
    responses = {}
    for query in QUERIES:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        responses[query] = response.json()
    response = client.get("/suggest", params={"q": "inc"})
    assert response.status_code == 200
    responses["suggest"] = response.json()
    return responses


def assert_source(client, source):
    expected = parse_feed(source)
    assert client.app.state.products == expected
    generation = client.app.state.index
    assert generation == generation.resolve(strict=True)
    assert load_products(generation) == expected
    metadata = json.loads((generation / "metadata.json").read_text())
    assert metadata["source_sha256"] == digest(source)
    assert metadata["products"] == len(expected)
    by_key = {p.product_key: p for p in expected}
    responses = observe(client)
    for payload in (responses[q] for q in QUERIES):
        assert payload["catalog"]["count"] == len(expected)
        for card in payload["results"]:
            product = by_key[card["product_key"]]
            assert card["variants"] == [v.to_dict() for v in product.variants]
            variant = next(v for v in product.variants if v.sku == card["selected_sku"])
            assert (card["price"], card["url"]) == (variant.price, variant.url)
    return generation


def app_options(output, mode, monkeypatch):
    if mode == "environment":
        monkeypatch.setenv("SEARCH_INDEX_DIR", str(output))
        return {}
    if mode == "default":
        monkeypatch.delenv("SEARCH_INDEX_DIR", raising=False)
        original = api.project_path
        monkeypatch.setattr(
            api, "project_path", lambda path: output if path == "data/index" else original(path)
        )
        return {}
    if mode == "file":
        return {"index_dir": output / "products.json"}
    if mode == "symlink":
        alias = output.with_name("alias")
        alias.symlink_to(output, target_is_directory=True)
        return {"index_dir": alias}
    return {"index_dir": output}


@pytest.mark.parametrize("mode", ["directory", "file", "symlink", "environment", "default"])
def test_a1_loaded_app_keeps_generation_and_fresh_app_loads_publication(
    tmp_path, generations, monkeypatch, mode
):
    old, new = generations
    output = tmp_path / "published index"
    build_index(old, output)
    options = app_options(output, mode, monkeypatch)
    with TestClient(api.create_app(**options)) as retained:
        generation = assert_source(retained, old)
        hashes = {name: digest(generation / name) for name in FILES}
        before = observe(retained)
        card = before["Adobe InCopy"]["results"][0]
        assert card["product_key"] == "group:556" and card["selected_sku"] == "504"
        assert card["score_components"]["full_text"] > 0
        build_index(new, output)
        assert observe(retained) == before
        assert assert_source(retained, old) == generation
        assert {name: digest(generation / name) for name in FILES} == hashes
        with TestClient(api.create_app(**options)) as fresh:
            assert assert_source(fresh, new) != generation
            payload = observe(fresh)["Adobe InCopy"]
            assert "group:556" not in {c["product_key"] for c in payload["results"]}
            assert all(c["score_components"]["full_text"] == 0 for c in payload["results"])


def test_a1_startup_pins_before_first_product_load(tmp_path, generations, monkeypatch):
    old, new = generations
    output = tmp_path / "index"
    build_index(old, output)
    with TestClient(api.create_app(index_dir=output)) as reference:
        expected = observe(reference)
    real_load = api.load_products
    published = False

    def load_then_publish(path):
        nonlocal published
        snapshot = real_load(path)
        if not published:
            published = True
            build_index(new, output)
        return snapshot

    monkeypatch.setattr(api, "load_products", load_then_publish)
    with TestClient(api.create_app(index_dir=output)) as straddled:
        assert published
        assert observe(straddled) == expected
        assert_source(straddled, old)
    with TestClient(api.create_app(index_dir=output)) as fresh:
        assert_source(fresh, new)


@pytest.mark.parametrize("fail", [False, True])
def test_a2_completed_staging_boundary_and_injected_products(
    tmp_path, generations, monkeypatch, fail
):
    old, new = generations
    output = tmp_path / "index"
    build_index(old, output)
    old_generation = (output / "products.json").resolve().parent
    injected = parse_feed(old)
    real_replace = os.replace
    staged = None
    with (
        TestClient(api.create_app(index_dir=output)) as retained,
        TestClient(api.create_app(products=injected, index_dir=output)) as memory,
    ):
        before, in_memory = observe(retained), observe(memory)
        assert memory.app.state.index is None

        def replace(source, destination):
            nonlocal staged
            assert Path(destination) == output / ".current"
            staged = (output / os.readlink(source)).resolve(strict=True)
            assert all((staged / name).is_file() for name in FILES)
            assert load_products(staged) == parse_feed(new)
            assert observe(retained) == before
            with TestClient(api.create_app(index_dir=output)) as fresh_before:
                assert observe(fresh_before) == before
                assert_source(fresh_before, old)
            if fail:
                raise OSError("synthetic failure before publication")
            real_replace(source, destination)

        monkeypatch.setattr(os, "replace", replace)
        if fail:
            with pytest.raises(OSError, match="synthetic failure before publication"):
                build_index(new, output)
            assert not staged.exists()
        else:
            build_index(new, output)
            assert staged.exists()
        assert observe(retained) == before
        assert observe(memory) == in_memory
        assert memory.app.state.products == injected
        assert assert_source(retained, old) == old_generation
        with TestClient(api.create_app(index_dir=output)) as fresh_after:
            assert_source(fresh_after, old if fail else new)
            if fail:
                assert observe(fresh_after) == before
    # Explicit injection also ignores an invalid index, without probing it.
    with TestClient(api.create_app(products=injected, index_dir=tmp_path / "absent")) as memory:
        assert memory.app.state.index is None
        assert observe(memory) == in_memory
