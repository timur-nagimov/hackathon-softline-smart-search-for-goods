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
from search.understand import positive_query, understand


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


@pytest.mark.parametrize("name", ["Всё кроме Beacon Suite", "кроме Beacon Suite"])
def test_a1_preserved_complete_alias(entry, name):
    # Exact original identities and row; synthetic expectation is conditional on this mapping.
    products = [Product("group:literal", "Orbit Tool"),
                Product("synthetic:beacon", "Beacon Suite")]
    row = alias(name)
    response = entry(name, products, [row])
    assert not response["understanding"]["constraints"].get("excluded_entities")
    assert_identity(response, "group:literal", source=row)


@pytest.mark.parametrize("name", ["Studio кроме Lantern Pack", "Archive без Quartz Kit"])
def test_a2_complete_literal_catalogue_name(entry, name):
    embedded = "Lantern Pack" if "Lantern" in name else "Quartz Kit"
    response = entry(name, [product("group:literal", name), product("group:short", embedded)], [])
    assert_identity(response, "group:literal")


def test_a2_complete_alias_with_real_negative_and_purchase(entry):
    name = "Studio кроме Lantern Pack"
    row = alias(name)
    query = name + " на 2 года кроме Quartz Kit"
    products = [product("group:literal", "Orbit Tool"), product("group:short", "Lantern Pack"),
                product("group:excluded", "Quartz Kit")]
    response = entry(query, products, [row])
    parsed = response["understanding"]
    assert parsed["constraints"]["duration_months"] == 24
    exclusions = parsed["constraints"].get("excluded_entities", [])
    assert {e["target"] for e in exclusions} == {"group:excluded"}, parsed
    assert normalize(positive_query(query, exclusions)) == normalize(name + " на 2 года")
    assert_identity(response, "group:literal", source=row, excluded={"group:excluded"})
    if "results" in response:
        assert response["results"][0]["constraint_status"]["duration_months"] == "match"


def test_a2_full_catalogue_collision_precedes_alias(entry):
    # F3 exact full product > alias; the alias must not blindly take precedence.
    name = "Studio кроме Lantern Pack"
    products = [product("group:literal", "Orbit Tool"), product("group:collision", name),
                product("group:short", "Lantern Pack")]
    response = entry(name, products, [alias(name)])
    assert_identity(response, "group:collision")


@pytest.mark.parametrize("reverse", [False, True])
def test_a2_ambiguous_complete_alias_never_silently_certifies_one_target(entry, reverse):
    # No scope or query qualifier distinguishes these equal synthetic witnesses.
    name = "Studio кроме Lantern Pack"
    rows = [alias(name, "group:first"), alias(name, "group:second")]
    if reverse:
        rows.reverse()
    products = [product("group:first", "Orbit Tool"), product("group:second", "Delta Tool")]
    response = entry(name, products, rows)
    parsed = response["understanding"]
    assert not parsed["constraints"].get("excluded_entities"), parsed
    keys = {e.get("product_key") for e in parsed["entities"]}
    # Both explicitly exposed hypotheses or conservative unresolved fallback is acceptable.
    assert keys in (set(), {"group:first", "group:second"}), parsed
    if "results" in response and not keys:
        assert not any(c["relevant"] for c in response["results"])


def test_a2_documented_alias_scope_retains_explicit_other_year(entry):
    row = next(r for r in load_knowledge() if r.get("id") == "office-home-business")
    # Genuine fixture projection, no external or complete-feed claims.
    from search import project_path

    products = [p for p in parse_feed(project_path("tests/fixtures/feed_sample.xml"))
                if p.product_key == "group:391338"]
    assert len(products) == 1
    response = entry(row["source"] + " 2031", products, [row])
    parsed = response["understanding"]
    assert parsed["constraints"]["year"] == 2031
    assert not parsed["constraints"].get("excluded_entities")
    if "results" in response:
        for card in response["results"]:
            assert not card["relevant"]
            assert card["constraint_status"]["year"] == "conflict"


def test_a2_documented_complete_alias_beats_embedded_short_name(entry):
    from search import project_path

    row = next(r for r in load_knowledge() if r.get("id") == "office-home-business")
    products = [p for p in parse_feed(project_path("tests/fixtures/feed_sample.xml"))
                if p.product_key == "group:391338"]
    assert len(products) == 1
    # The target and alias are genuine fixture/knowledge records. Only this competing
    # short product is invented; this is an interference control, not a feed claim.
    products.append(product("group:synthetic-short-office", "Office"))
    response = entry(row["source"], products, [row])
    assert_identity(response, "group:391338", source=row)
