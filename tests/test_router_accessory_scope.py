"""Router-module scope: source witness identities and synthetic negative controls."""

import json
import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant
from search.router_scope import router_module_scope

ROOT = Path(__file__).resolve().parents[1]
MODULES = {"473262", "473263"}
ROUTERS = {"84937", "371481", "372541", "424281"}
MODULE_QUERIES = [
    "модуль расширения для маршрутизатора", "модуль для маршрутизатора",
    "модуль для роутера", "модули расширения для маршрутизаторов",
    "карта расширения для роутера", "expansion module for router",
]


def synthetic(name, *, kind="электроника", description=""):
    return Product(
        product_key="synthetic:" + name, name=name, product_type=kind,
        description=description, category_path=["Сетевое оборудование", "Сетевые карты"],
        variants=[Variant(sku=name, name=name, url="https://example.invalid/module")],
    )


@pytest.fixture
def catalogue():
    # Original feed names, URLs, paths and product types from the committed witness.
    rows = json.loads((ROOT / "docs/router-scope-source.json").read_text())["matching_title_rows"]
    products = [
        Product(
            product_key="url:" + row["url"], name=row["name"],
            category_ids=[row["category_id"]], category_path=row["category_path"],
            product_type="электроника", available=row["available"] == "true",
            variants=[Variant(
                sku=row["sku"], name=row["name"], url=row["url"],
                available=row["available"] == "true",
                params=[{**param, "unit": None} for param in row["params"]],
            )],
        )
        for row in rows if row["sku"] in MODULES | ROUTERS
    ]
    assert {p.variants[0].sku for p in products} == MODULES | ROUTERS
    return products + [
        synthetic("Модуль расширения для коммутатора Synthetic S90"),
        synthetic("Лицензия модуля для маршрутизатора Synthetic R90", kind="софт"),
        synthetic("Сетевая карта Synthetic N90", description="Модуль для маршрутизатора"),
        synthetic("Поддержка модуля для маршрутизатора Synthetic R90"),
    ]


@pytest.mark.parametrize("query", MODULE_QUERIES)
def test_module_scope_uses_source_identity_and_preserves_catalogue(catalogue, query):
    before = deepcopy(catalogue)
    scope = router_module_scope(query, catalogue)
    assert scope["semantic_category"] == "router-modules"
    assert set(scope["product_keys"]) == {
        p.product_key for p in catalogue if p.variants[0].sku in MODULES
    }
    assert catalogue == before


@pytest.mark.parametrize("query", ["маршрутизатор", "роутер для офиса", "router",
                                   "роутер с модулем расширения", "модуль для коммутатора"])
def test_router_requests_do_not_become_module_requests(catalogue, query):
    assert router_module_scope(query, catalogue) is None


@pytest.mark.parametrize("conflict", ["variant", "raw", "type", "delivery"])
def test_module_scope_rejects_conflicting_original_evidence(conflict):
    product = synthetic("Модуль расширения для маршрутизатора Synthetic R90")
    if conflict == "variant":
        product.variants[0].name = "Маршрутизатор Synthetic R90"
    elif conflict == "raw":
        product.variants[0].raw_fields = {"fields": {"name": ["Лицензия для роутера"]}}
    else:
        product.variants[0].params = [{
            "name": "Тип продукта" if conflict == "type" else "Тип поставки",
            "value": "софт" if conflict == "type" else "электронная", "unit": None,
        }]
    assert router_module_scope("модуль для роутера", [product])["product_keys"] == []


@pytest.fixture(params=[False, True], ids=["memory", "fts"])
def client(catalogue, tmp_path, request):
    if request.param:
        (tmp_path / "products.json").write_text(
            json.dumps([p.to_dict() for p in catalogue], ensure_ascii=False), encoding="utf-8",
        )
        with sqlite3.connect(tmp_path / "search.sqlite3") as db:
            db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                       "product_key UNINDEXED,name,vendor,aliases,category,description)")
            db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
                (p.product_key, p.name, p.vendor, "роутер маршрутизатор модуль",
                 " ".join(p.category_path), p.description) for p in catalogue
            ])
        app = create_app(index_dir=tmp_path)
    else:
        app = create_app(products=catalogue)
    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize("query", MODULE_QUERIES)
def test_a1_search_returns_module_families_before_complete_routers(client, query):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    result = response.json()
    cards = result["results"]
    assert {c["selected_sku"] for c in cards[:2]} == MODULES
    assert all(c["relevant"] for c in cards[:2])
    assert result["relevant_count"] == 2
    assert len({c["product_key"] for c in cards}) >= 4
    assert all(not c["relevant"] for c in cards if c["selected_sku"] in ROUTERS)
    assert all(c["explanation"] and c["url"] for c in cards[:2])


@pytest.mark.parametrize("query", ["маршрутизатор", "роутер для офиса"])
def test_a2_search_keeps_four_complete_router_families(client, query):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    cards = response.json()["results"]
    assert {c["selected_sku"] for c in cards[:4]} == ROUTERS
    assert len({c["product_key"] for c in cards[:4]}) == 4
    assert all(c["relevant"] for c in cards[:4])


def test_a1_missing_modules_do_not_reopen_router_relevance(catalogue):
    products = [p for p in catalogue if p.variants[0].sku not in MODULES]
    assert router_module_scope("модуль для роутера", products)["product_keys"] == []
    with TestClient(create_app(products=products)) as client:
        result = client.get("/search", params={"q": "модуль для роутера"}).json()
    assert result["relevant_count"] == 0
    assert len({c["product_key"] for c in result["results"]}) >= 4
    assert all(not c["relevant"] for c in result["results"])
