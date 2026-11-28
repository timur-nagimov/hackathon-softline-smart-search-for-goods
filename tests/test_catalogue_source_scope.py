"""Real fixture build/HTTP/demo; synthetic metadata damage and publication schedules."""

import hashlib
import json
import os
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from search import api, catalogue_scope, project_path
from search.build import build_index, load_products
from search.catalogue_scope import SAMPLE_LABEL, UNKNOWN_LABEL
from search.feed import parse_feed
from search.models import Product

FIXTURE = project_path("tests/fixtures/feed_sample.xml")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("source-scope")
    # Byte identity survives arbitrary source and output names.
    source = root / "renamed-input.bin"
    shutil.copyfile(FIXTURE, source)
    output = root / "anonymous-index"
    command = subprocess.run(
        [sys.executable, "-m", "search.build", str(source), "--output", str(output)],
        capture_output=True, text=True, check=True,
    )
    metadata = json.loads(command.stdout)
    assert metadata["source_sha256"] == digest(FIXTURE)
    source.unlink()  # Published source evidence outlives the original source file.
    return output, metadata


def observe(client, population, fixture, sha):
    root = client.get("/")
    response = client.get("/search", params={"q": "сервер"})
    assert root.status_code == response.status_code == 200
    payload = response.json()
    catalog = payload["catalog"]
    assert catalog["source_population"] == population
    assert catalog["fixture"] is fixture
    assert catalog["source_sha256"] == sha
    assert catalog["count"] == len(client.app.state.products)
    label = SAMPLE_LABEL if population == "representative_sample" else UNKNOWN_LABEL
    assert catalog["label"] == label
    assert label in root.text
    assert "Индекс:" not in root.text
    assert len({card["product_key"] for card in payload["results"]}) >= 4
    assert all(card["explanation"] for card in payload["results"])
    return payload


@pytest.mark.parametrize("as_file", [False, True])
def test_a1_built_fixture_renamed_path_preserves_products(built, tmp_path, as_file):
    output, metadata = built
    renamed = tmp_path / "entire-catalogue-999999"
    shutil.copytree(output, renamed)  # Durable dereferenced generation, not symlink-only.
    chosen = renamed / "products.json" if as_file else renamed
    with TestClient(api.create_app(index_dir=chosen)) as client:
        payload = observe(client, "representative_sample", False, digest(FIXTURE))
        assert payload["catalog"]["source_scope_evidence"] == "verified_fixture"
        assert payload["catalog"]["count"] == metadata["products"]
        assert client.app.state.products == parse_feed(FIXTURE)
        assert str(renamed) not in payload["catalog"]["label"]
        by_key = {p.product_key: p for p in client.app.state.products}
        for card in payload["results"]:
            product = by_key[card["product_key"]]
            variant = next(v for v in product.variants if v.sku == card["selected_sku"])
            assert card["url"] == variant.url
            assert card["price"] == variant.price


def test_a1_fallback_flag_is_loading_mode(monkeypatch, tmp_path):
    monkeypatch.delenv("SEARCH_INDEX_DIR", raising=False)
    original = api.project_path
    monkeypatch.setattr(
        api, "project_path", lambda p: tmp_path / "absent" if p == "data/index" else original(p)
    )
    with TestClient(api.create_app()) as client:
        observe(client, "representative_sample", True, digest(FIXTURE))


def test_a1_real_demo_smoke_labels_built_fixture(built):
    output, _ = built
    env = {**os.environ, "SEARCH_INDEX_DIR": str(output)}
    result = subprocess.run(
        ["bash", "scripts/demo.sh", "--smoke"],
        env=env, capture_output=True, text=True, timeout=60, check=True,
    )
    assert SAMPLE_LABEL in result.stdout
    assert '"source_population": "representative_sample"' in result.stdout
    assert '"fixture": false' in result.stdout
    assert "GET /search?q=сервер: 200" in result.stdout
    assert "GET /suggest?q=аст: 200" in result.stdout


@pytest.mark.parametrize("damage", [
    "missing", "invalid_json", "list", "duplicate", "hash", "bytes", "count", "variants",
    "date", "types", "product_tampering", "other_generation_metadata", "missing_hash",
    "missing_source", "missing_bytes", "invalid_encoding",
])
def test_a2_damaged_metadata_never_establishes_scope(built, tmp_path, damage):
    output, metadata = built
    index = tmp_path / "feed_sample.xml-2263"
    shutil.copytree(output, index)
    target = index / "metadata.json"
    if damage == "missing":
        target.unlink()
    elif damage == "invalid_json":
        target.write_text("{")
    elif damage == "list":
        target.write_text("[]")
    elif damage == "invalid_encoding":
        target.write_bytes(b"\xff\xfe")
    elif damage.startswith("missing_"):
        field = {"missing_hash": "source_sha256", "missing_source": "source",
                 "missing_bytes": "source_bytes"}[damage]
        target.write_text(json.dumps({k: v for k, v in metadata.items() if k != field}))
    elif damage == "duplicate":
        target.write_text('{"source_sha256": "bad",' + target.read_text()[1:])
    elif damage == "product_tampering":
        rows = json.loads((index / "products.json").read_text())
        rows[0]["name"] += " altered synthetic control"
        (index / "products.json").write_text(json.dumps(rows))
    elif damage == "other_generation_metadata":
        target.unlink()
        target.symlink_to(output / "metadata.json")
    else:
        changes = {
            "hash": ("source_sha256", "not-a-sha"),
            "bytes": ("source_bytes", metadata["source_bytes"] + 1),
            "count": ("products", metadata["products"] + 1),
            "variants": ("variants", metadata["variants"] - 1),
            "date": ("catalog_date", "2099-01-01"),
            "types": ("products_by_type", {}),
        }
        key, value = changes[damage]
        target.write_text(json.dumps({**metadata, key: value}))
    with TestClient(api.create_app(index_dir=index)) as client:
        observe(client, "unknown", False, None)


@pytest.mark.parametrize("asset", ["missing_provenance", "wrong_expected_hash", "wrong_bytes"])
def test_a2_unverifiable_original_fixture_stays_unknown(built, tmp_path, monkeypatch, asset):
    output, _ = built
    fixture = tmp_path / "feed_sample.xml"
    shutil.copyfile(FIXTURE, fixture)
    provenance = json.loads(FIXTURE.with_name("feed_provenance.json").read_text())
    if asset == "wrong_expected_hash":
        provenance["fixture_sha256"] = "f" * 64
    if asset == "wrong_bytes":
        fixture.write_bytes(fixture.read_bytes() + b"\n")
    if asset != "missing_provenance":
        fixture.with_name("feed_provenance.json").write_text(json.dumps(provenance))
    monkeypatch.setattr(catalogue_scope, "project_path", lambda p: fixture)
    with TestClient(api.create_app(index_dir=output)) as client:
        observe(client, "unknown", False, None)


def test_a2_injected_genuine_products_cannot_borrow_index_provenance(built):
    output, _ = built
    with TestClient(api.create_app(products=load_products(output), index_dir=output)) as client:
        observe(client, "unknown", False, None)
        assert client.app.state.index is None


@pytest.mark.parametrize("during_startup", [False, True])
def test_a2_scope_and_fts_stay_with_pinned_generation(built, tmp_path, monkeypatch, during_startup):
    output = tmp_path / "published"
    build_index(FIXTURE, output)
    old_generation = (output / "products.json").resolve().parent
    # Same genuine rows/counts, different source bytes: not the verified fixture.
    unknown_source = tmp_path / "feed_sample.xml"
    unknown_source.write_bytes(FIXTURE.read_bytes() + b"\n")
    unknown_sha = digest(unknown_source)
    original = api.load_products

    def publish_after_pin(path):
        build_index(unknown_source, output)
        return original(path)

    if during_startup:
        monkeypatch.setattr(api, "load_products", publish_after_pin)
    with TestClient(api.create_app(index_dir=output)) as retained:
        before = observe(retained, "representative_sample", False, digest(FIXTURE))
        assert retained.app.state.index == old_generation
        monkeypatch.setattr(api, "load_products", original)
        if not during_startup:
            build_index(unknown_source, output)
        unknown_source.unlink()
        assert (output / "products.json").resolve().parent != old_generation
        assert observe(retained, "representative_sample", False, digest(FIXTURE)) == before
        with TestClient(api.create_app(index_dir=output)) as fresh:
            payload = observe(fresh, "unknown", False, unknown_sha)
            assert payload["catalog"]["source_scope_evidence"] == "unverified_build_metadata"
            assert fresh.app.state.index != old_generation


@pytest.mark.parametrize("damage", [None, "hash", "bytes"])
def test_frozen_full_feed_label_through_landing(tmp_path, damage):
    """Synthetic index with the report's source identity; no full-feed measurement."""
    recorded = json.loads(project_path("reports/metrics.json").read_text())
    quality = recorded["quality"]
    feed = quality["artifacts"]["data/t1155/full/feed.xml"]
    count = quality["catalogue"]["products"]
    # The date comes from the recorded index metadata, just as in production.
    date = recorded["final_evaluation"]["input_verification"]["metadata"]["catalog_date"]
    products = [Product(product_key=f"synthetic:{i}", name=f"Synthetic {i}",
                        raw_fields={"catalog_date": date}) for i in range(count)]
    index = tmp_path / "index"
    index.mkdir()
    (index / "products.json").write_text(json.dumps([p.to_dict() for p in products]))
    metadata = {
        "source": "deleted-source.xml", "source_sha256": feed["sha256"],
        "source_bytes": feed["bytes"], "products": count, "variants": 0,
        "products_by_type": {"софт": count}, "catalog_date": date,
    }
    if damage == "hash":
        metadata["source_sha256"] = ("0" if feed["sha256"][0] != "0" else "1") + feed["sha256"][1:]
    elif damage == "bytes":
        metadata["source_bytes"] += 1
    (index / "metadata.json").write_text(json.dumps(metadata))
    with TestClient(api.create_app(index_dir=index)) as client:
        page = client.get("/")
        assert page.status_code == 200
        if damage:
            assert UNKNOWN_LABEL in page.text
            assert "Полный каталог Softline:" not in page.text
        else:
            assert "Полный каталог Softline: 12 538 товаров, снимок от 25.11.2026" in page.text


@pytest.mark.parametrize("report_damage", [None, "missing", "invalid", "count", "hash", "bytes"])
def test_full_feed_values_are_read_from_files(built, tmp_path, monkeypatch, report_damage):
    output, metadata = built
    index = tmp_path / "index"
    shutil.copytree(output, index)
    # An independently authored report control proves values aren't hardcoded.
    metadata = {**metadata, "source_sha256": "a" * 64, "source_bytes": 1234567,
                "catalog_date": "2024-02-29 10:15"}
    (index / "metadata.json").write_text(json.dumps(metadata))
    products = load_products(index)
    for product in products:
        product.raw_fields["catalog_date"] = metadata["catalog_date"]
    feed = {"sha256": metadata["source_sha256"], "bytes": metadata["source_bytes"]}
    catalogue = {"source_sha256": feed["sha256"], "products": metadata["products"],
                 "scope": "frozen full feed"}
    if report_damage == "count":
        catalogue["products"] += 1
    elif report_damage == "hash":
        feed["sha256"] = "b" * 64
    elif report_damage == "bytes":
        feed["bytes"] += 1
    report = tmp_path / "metrics.json"
    if report_damage != "missing":
        report.write_text("{" if report_damage == "invalid" else json.dumps({"quality": {
            "artifacts": {"data/t1155/full/feed.xml": feed}, "catalogue": catalogue,
        }}))
    original = catalogue_scope.project_path
    monkeypatch.setattr(catalogue_scope, "project_path",
                        lambda p: report if p == "reports/metrics.json" else original(p))
    result = catalogue_scope.catalogue_scope(products,
                                           product_file=(index / "products.json").resolve())
    if report_damage:
        assert result["label"] == UNKNOWN_LABEL
        assert result["source_population"] == "unknown"
    else:
        from datetime import date

        day = date.fromisoformat(metadata["catalog_date"][:10]).strftime("%d.%m.%Y")
        count = f'{metadata["products"]:,}'.replace(",", " ")
        assert result["label"] == f"Полный каталог Softline: {count} товаров, снимок от {day}"
        assert result["source_population"] == "full_catalogue"
        assert result["source_scope_evidence"] == "verified_frozen_feed"
