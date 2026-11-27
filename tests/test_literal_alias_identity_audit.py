"""Strict evidence-contract probes; invented products/aliases are synthetic only."""

import json
import os
import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed
from search.knowledge import evidence, load_knowledge
from search.models import Product, Variant
from search.normalize import normalize
from search.rank import search
from search.understand import understand


def product(key, name):
    """Explicitly synthetic catalogue, including licence metadata for qualifiers."""
    return Product(key, name, vendor="Synthetic Audit", variants=[Variant(
        sku=key + ":sku", name=name, url="https://synthetic.invalid/" + key,
        params=[{"name": "Срок действия", "value": "2 года", "unit": None}],
    )])


def alias(source, target="group:literal"):
    # Preserve the original T1436 evidence fields, including proposed (not verified).
    return {
        "type": "alias", "source": source, "target": target,
        "direction": "source_to_target", "source_url": "catalog",
        "verified_on": "2026-11-26", "verified_by": "synthetic-test",
        "evidence_status": "proposed", "scope": "Synthetic only", "note": "Literal name",
    }


@pytest.fixture(params=["parser", "memory", "fts", "http-memory", "http-disk"])
def entry(request, tmp_path):
    def run(query, products, rows):
        root = tmp_path / "knowledge"
        root.mkdir(exist_ok=True)
        (root / "aliases.yaml").write_text(
            json.dumps({"schema_version": 1, "entries": rows}, ensure_ascii=False),
            encoding="utf-8",
        )
        before = deepcopy(products)
        if request.param == "parser":
            response = {
                "query": query, "understanding": understand(query, products, root).to_dict()
            }
        else:
            index = tmp_path / "index"
            if request.param in {"fts", "http-disk"}:
                index.mkdir()
                (index / "products.json").write_text(
                    json.dumps([p.to_dict() for p in products], ensure_ascii=False),
                    encoding="utf-8",
                )
                with sqlite3.connect(index / "search.sqlite3") as db:
                    db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                               "product_key UNINDEXED,name,vendor,aliases,category,description,"
                               "tokenize='unicode61')")
                    db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
                        (p.product_key, p.name, p.vendor,
                         " ".join(r["source"] for r in rows if r["target"] == p.product_key),
                         "", "") for p in products
                    ])
            if request.param in {"memory", "fts"}:
                response = search(query, products, index if request.param == "fts" else None,
                                  knowledge_dir=root)
            else:
                app = create_app(knowledge_dir=root, baseline_dir=tmp_path / "baseline",
                                 **({"index_dir": index} if request.param == "http-disk"
                                    else {"products": products}))
                with TestClient(app) as client:
                    result = client.get("/search", params={"q": query})
                    assert result.status_code == 200, result.text
                    response = result.json()
        assert products == before
        assert response["query"] == query
        assert response["understanding"]["normalized"] == normalize(query)
        if destination := os.environ.get("LITERAL_ALIAS_AUDIT_OBSERVATIONS"):
            with Path(destination).open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({
                    "test": request.node.nodeid, "entry": request.param, "query": query,
                    "products": [p.to_dict() for p in products], "rows": rows,
                    "response": response,
                }, ensure_ascii=False) + "\n")
        return response
    return run


def assert_identity(response, expected, *, source=None, excluded=()):
    parsed = response["understanding"]
    constraints = parsed["constraints"]
    assert {e.get("product_key") for e in parsed["entities"]} == {expected}, parsed
    assert {e["target"] for e in constraints.get("excluded_entities", [])} == set(excluded)
    assert "unavailable_identity" not in constraints
    if source is not None:
        assert evidence(source) in parsed["sources"], parsed
    if "results" in response:
        first = response["results"][0]
        assert first["product_key"] == expected and first["relevant"], response
        assert not set(excluded).intersection(c["product_key"] for c in response["results"])



def test_full_literal_name_identical_to_alias_wins(entry):
    name = "Studio кроме Lantern Pack"
    products = [product("group:literal", "Orbit Tool"), product("group:collision", name),
                product("group:short", "Lantern Pack")]
    assert_identity(entry(name, products, [alias(name)]), "group:collision")


def test_complete_literal_krome_product_keeps_identity(entry):
    name = "Studio кроме Lantern Pack"
    products = [product("group:literal", name), product("group:short", "Lantern Pack")]
    assert_identity(entry(name, products, []), "group:literal")


def test_genuine_alias_preserves_explicit_other_year(tmp_path):
    from search import project_path

    row = next(r for r in load_knowledge() if r.get("id") == "office-home-business")
    products = [p for p in parse_feed(project_path("tests/fixtures/feed_sample.xml"))
                if p.product_key == "group:391338"]
    assert len(products) == 1
    (tmp_path / "aliases.yaml").write_text(
        json.dumps({"schema_version": 1, "entries": [row]}), encoding="utf-8"
    )
    query = row["source"] + " 2031"
    parsed = understand(query, products, tmp_path)
    assert parsed.normalized == normalize(query)
    assert parsed.constraints["year"] == 2031
    assert not parsed.constraints.get("excluded_entities")
