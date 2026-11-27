"""T1437 novel representation controls; every catalogue row here is synthetic."""

import json
import os
import sqlite3
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant
from search.normalize import correct_layout, normalize
from search.rank import search
from search.understand import understand


@pytest.fixture
def catalog(tmp_path):
    names = [
        "Orion Invoice Basic Edition", "Orion Invoice 2024 Home", "Orion Invoice Team",
        "Atlas Backup", "Praxis Utility", "Polar Archive",
    ]
    products = [
        Product(
            f"synthetic:{i}", name,
            variants=[Variant(f"sku:{i}", name, f"https://example.invalid/{i}")],
        )
        for i, name in enumerate(names)
    ]
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "aliases.yaml").write_text(yaml.safe_dump({
        "schema_version": 1,
        "entries": [{
            "id": "synthetic-orion", "type": "alias", "source": "Orion Invoice",
            "target": "family:Orion Invoice", "direction": "source_to_target",
            "source_url": "catalog", "verified_on": "2026-11-26",
            "verified_by": "synthetic-audit", "evidence_status": "proposed",
            "scope": "Synthetic audit only", "note": "Invented test vocabulary",
        }],
    }))
    index = tmp_path / "index"
    index.mkdir()
    (index / "products.json").write_text(json.dumps([p.to_dict() for p in products]))
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description)")
        for product in products:
            db.execute("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", (
                product.product_key, product.name, "", "", "",
                "Orion Invoice Pro Edition Orion Invoice 2031 Home PlatinumPlus",
            ))
        assert db.execute(
            "SELECT count(*) FROM products_fts WHERE products_fts MATCH ?",
            ('"Orion Invoice" "Pro Edition"',),
        ).fetchone() == (6,)
    return products, index, knowledge


PURCHASE = " new license for 11 users on 3 years without Atlas Backup"
CASES = [
    ("  rOion Invoice Pro Edtion" + PURCHASE + "  ", "orion invoice pro edition",
     {"edition": "pro edition", "users": 11, "duration_months": 36, "license_type": "new"}),
    ("Orion Invoice Pro Edition" + PURCHASE, "orion invoice pro edition",
     {"edition": "pro edition", "users": 11, "duration_months": 36, "license_type": "new"}),
    ("rOion Invoice 2031 Home on 4 devices", "orion invoice 2031 home",
     {"year": 2031, "devices": 4}),
    ("rOion Invoice PlatinumPlus", "orion invoice platinumplus", {}),
    (correct_layout("Orion Invoice Pro Edition", "en_to_ru"),
     "orion invoice pro edition", {"edition": "pro edition"}),
]


def capture(entry, query, payload):
    destination = os.environ.get("SEARCH_AUDIT_CAPTURE")
    if destination:
        with Path(destination).open("a") as stream:
            stream.write(json.dumps({"entry": entry, "query": query, "payload": payload},
                                    ensure_ascii=False) + "\n")


@pytest.mark.parametrize("entry", ["parser", "memory", "fts", "http"])
@pytest.mark.parametrize(("query", "identity", "requirements"), CASES,
                         ids=["typo-purchase-exclusion", "corrected-purchase-exclusion",
                              "absent-year", "unknown-plan", "layout"])
def test_a1_a2_raw_and_interpreted_absence(catalog, entry, query, identity, requirements):
    products, index, knowledge = catalog
    if entry == "parser":
        payload = {"understanding": understand(query, products, knowledge).to_dict()}
    elif entry == "http":
        with TestClient(create_app(index_dir=index, knowledge_dir=knowledge)) as client:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            payload = response.json()
            selection = client.get("/variant-badges", params={
                "q": query, "product_key": "synthetic:0", "sku": "sku:0",
            })
            assert selection.status_code == 200
            assert selection.json()["query"] == query
            assert "unavailable_identity" not in selection.json()["constraint_status"]
    else:
        payload = search(query, products, index if entry == "fts" else None, knowledge)
    capture(entry, query, payload)
    understanding = payload["understanding"]
    assert understanding["normalized"] == normalize(query)
    constraints = understanding["constraints"]
    assert constraints["unavailable_identity"] == identity
    assert constraints.items() >= requirements.items()
    assert understanding["entities"] == []
    if "without" in query:
        assert constraints["excluded_entities"] == [{
            "kind": "product", "target": "synthetic:3", "matched": "without Atlas Backup",
        }]
        assert "without" in understanding["normalized"]
        assert "without" not in identity
    if "rOion" in query or "Edtion" in query:
        assert "typo" in understanding["mechanisms"]
    if entry == "parser":
        return
    assert payload["query"] == query
    assert payload["relevant_count"] == 0
    assert len({card["product_key"] for card in payload["results"]}) >= 4
    for card in payload["results"]:
        assert not card["relevant"]
        assert card["section"] == "Популярное в категории"
        assert identity in card["explanation"]
        assert "unavailable_identity" not in card["explanation"]
        assert "unavailable_identity" not in card["constraint_status"]
        assert card["score_components"]["full_text"] == 0
        if "without" in query:
            assert card["product_key"] != "synthetic:3"


def test_a2_exact_available_identity_is_not_absence(catalog):
    products, index, knowledge = catalog
    query = "  Orion Invoice Basic Edition  "
    with TestClient(create_app(index_dir=index, knowledge_dir=knowledge)) as client:
        response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    payload = response.json()
    capture("http-available", query, payload)
    assert payload["query"] == query
    assert payload["understanding"]["normalized"] == normalize(query)
    assert "unavailable_identity" not in payload["understanding"]["constraints"]
    assert payload["results"][0]["product_key"] == "synthetic:0"
    assert payload["results"][0]["relevant"]
