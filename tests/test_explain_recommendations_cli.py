"""Real tiny feed and explicitly synthetic CLI failure/constraint observations."""

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from search.build import build_index, load_products
from search.explain_recommendations import _cell, explain
from search.models import Product, Variant
from search.rank import search
from search.recommend import recommend

ROOT = Path(__file__).resolve().parents[1]


def cli(index, query, *args):
    return subprocess.run(
        [sys.executable, "-m", "search.explain_recommendations", query,
         "--index", str(index), *map(str, args)],
        capture_output=True, text=True, timeout=45,
    )


def snapshot(index):
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in index.rglob("*") if p.is_file()}


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("recommendation-cli")
    build_index(ROOT / "tests/fixtures/feed_sample.xml", index)
    return index


@pytest.mark.parametrize("query", ["astra linux", "КриптоПро CSP 5.0 на 17 пользователей"])
def test_a1_actual_cli_matches_runtime_and_table(genuine, query):
    before = snapshot(genuine)
    products = load_products(genuine)
    response = search(query, products, index_dir=genuine)
    expected = response.get("recommendations") or recommend(
        query, products, [c["product_key"] for c in response["results"] if c.get("relevant")])
    result = cli(genuine, query, "--json")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["query"] == query
    assert report["index_generation"] == str((genuine / ".current").resolve())
    assert report["build_metadata"] == json.loads((genuine / "metadata.json").read_text())
    assert expected and len(report["recommendations"]) == len(expected)
    table = cli(genuine, query)
    assert table.returncode == 0, table.stderr
    for actual, original in zip(report["recommendations"], expected, strict=True):
        currency = actual.pop("currency")
        if "constraint_status" not in original:
            assert actual.pop("constraint_status") is None
        assert actual == original
        variant = next(v for v in original["variants"] if v["sku"] == original["selected_sku"])
        assert currency == variant["currency"]
        for key in ("product_key", "name", "relation", "reason", "source", "date",
                    "selected_sku", "price", "url", "constraint_status", "caveat"):
            assert _cell(original.get(key)) in table.stdout
        assert _cell(currency) in table.stdout
    assert snapshot(genuine) == before


def synthetic_index(path, products):
    """Deliberately synthetic catalogue with a minimal real FTS database."""
    path.mkdir()
    (path / "products.json").write_text(json.dumps([p.to_dict() for p in products]))
    with sqlite3.connect(path / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key,name,vendor,aliases,category,description)")
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)",
                       [(p.product_key, p.name, p.vendor, "", "", "") for p in products])
    return path


def test_a2_synthetic_mixed_constraints_stay_unknown_and_conflicting(tmp_path):
    source = Product("group:synthetic-source", "Synthetic Aurora", available=False,
                     category_ids=["synthetic"], variants=[
                         Variant("source", "Synthetic Aurora", "https://example.invalid/source")])
    target = Product("group:synthetic-target", "Synthetic Borealis", available=True,
                     category_ids=["synthetic"], variants=[
                         Variant("target", "Synthetic Borealis", "https://example.invalid/target",
                                 available=True, params=[
                                     {"name": "Тип лицензии", "value": "новая", "unit": None}])])
    index = synthetic_index(tmp_path / "index", [source, target])
    query = "  Synthetic Aurora продление на 17 пользователей на 3 года  "
    before = snapshot(index)
    result = cli(index, query, "--json")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["query"] == query
    assert report["build_metadata"] == {}
    card, = report["recommendations"]
    assert card["constraint_status"] == {
        "duration_months": "unknown", "users": "unknown", "license_type": "conflict"}
    assert card["price"] is None and card["date"] is None
    assert card["selected_sku"] == "target"
    table = cli(index, query)
    assert table.returncode == 0 and "неизвестно" in table.stdout
    assert '"license_type": "conflict"' in table.stdout
    assert snapshot(index) == before


def test_a2_no_recommendations(tmp_path):
    index = synthetic_index(tmp_path / "empty", [])
    result = cli(index, "несуществующий спектрометр 37")
    assert result.returncode == 0 and "Рекомендаций нет." in result.stdout
    assert json.loads(cli(index, "несуществующий спектрометр 37", "--json").stdout)[
        "recommendations"] == []


@pytest.mark.parametrize("case", ["missing", "products", "metadata", "sqlite", "population",
                                  "shape", "empty-query", "object-catalog"])
def test_a2_bad_input_is_concise_and_read_only(tmp_path, case):
    index = synthetic_index(tmp_path / "bad", [])
    query = "новый диагностический запрос"
    if case == "missing":
        index = tmp_path / "absent"
    elif case in {"products", "metadata"}:
        (index / f"{case}.json").write_text("{")
    elif case == "shape":
        (index / "products.json").write_text('[{"name": null}]')
    elif case == "object-catalog":
        (index / "products.json").write_text('{}')
    elif case == "sqlite":
        (index / "search.sqlite3").write_text("invalid sqlite")
    elif case == "population":
        (index / "products.json").write_text(json.dumps([Product("x", "Synthetic").to_dict()]))
    else:
        query = "   "
    before = snapshot(tmp_path)
    result = cli(index, query)
    assert result.returncode == 2 and not result.stdout
    assert "explain_recommendations:" in result.stderr and "Traceback" not in result.stderr
    assert snapshot(tmp_path) == before


def test_a2_pin_once_when_current_changes(genuine, tmp_path, monkeypatch):
    import search.explain_recommendations as module

    old_generation = (genuine / ".current").resolve()
    wrapper = tmp_path / "wrapper"
    wrapper.mkdir()
    (wrapper / ".current").symlink_to(old_generation, target_is_directory=True)
    real_search = module.search

    def swap(*args, **kwargs):
        (wrapper / ".current").unlink()
        (wrapper / ".current").symlink_to(tmp_path / "missing-generation")
        assert kwargs["index_dir"] == old_generation
        return real_search(*args, **kwargs)

    monkeypatch.setattr(module, "search", swap)
    report = explain("astra linux", wrapper)
    assert report["index_generation"] == str(old_generation)
    assert report["recommendations"]
