"""Skeleton checks use explicitly synthetic catalogue data and no external requests."""

import importlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search import PROJECT_ROOT, project_path
from search.api import create_app
from search.demo import main
from search.models import Category, Product, QueryUnderstanding, Variant


def test_installed_package_and_runtime_dependencies():
    assert sys.version_info >= (3, 12)
    for module in (
        "search.models",
        "lxml.etree",
        "fastapi",
        "uvicorn",
        "rapidfuzz",
        "pymorphy3",
        "yaml",
        "httpx",
    ):
        assert importlib.import_module(module)
    with sqlite3.connect(":memory:") as connection:
        connection.execute("CREATE VIRTUAL TABLE probe USING fts5(name)")
        connection.execute("INSERT INTO probe VALUES ('synthetic')")
        assert connection.execute("SELECT name FROM probe WHERE probe MATCH 'synthetic'").fetchone()


def test_model_json_round_trip_preserves_repeated_params_and_unknown_price():
    product = Product(
        product_key="group:synthetic-42",
        name="Синтетическая лицензия Ω",
        category_ids=["test-category"],
        category_path=["Тесты", "Лицензии"],
        variants=[
            Variant(
                sku="synthetic-001",
                name="Версия 5.0",
                url="https://example.invalid/sku/001/",
                params=[
                    {"name": "ОС", "value": "Linux", "unit": None},
                    {"name": "ОС", "value": "Windows", "unit": None},
                    {"name": "Пользователи", "value": "17", "unit": "чел."},
                ],
                raw_fields={"delivery": "true", "original_price": "0"},
            )
        ],
    )
    encoded = json.dumps(product.to_dict(), ensure_ascii=False, allow_nan=False)
    restored = Product.from_dict(json.loads(encoded))
    assert restored == product
    assert isinstance(restored.variants[0], Variant)
    assert restored.variants[0].price is None
    assert restored.min_price is None
    assert [p["value"] for p in restored.variants[0].params] == ["Linux", "Windows", "17"]
    assert json.loads(encoded)["variants"][0]["price"] is None


def test_category_and_understanding_json_round_trip():
    category = Category("synthetic-leaf", "Тестовая категория", "synthetic-root")
    assert Category.from_dict(json.loads(json.dumps(category.to_dict()))) == category
    understanding = QueryUnderstanding(
        normalized="тест 5.0 на 17 человек",
        intent="product",
        entities=[{"kind": "product", "product_key": "group:synthetic-42"}],
        constraints={"version": "5.0", "users": 17, "os": ["Linux"]},
        mechanisms=["normalization", "exact"],
        sources=[{"source": "каталог", "date": "2026-11-26", "verified_by": "synthetic-test"}],
    )
    assert QueryUnderstanding.from_dict(json.loads(json.dumps(understanding.to_dict()))) == (
        understanding
    )


@pytest.mark.parametrize("price", [None, 0.01, 1900.5])
def test_known_positive_and_unknown_prices(price):
    variant = Variant("synthetic", "Synthetic", "https://example.invalid/", price=price)
    assert Variant.from_dict(variant.to_dict()).price == price
    assert Product("group:synthetic", "Synthetic", min_price=price).min_price == price


@pytest.mark.parametrize("price", [0, -1, float("inf"), float("nan"), True, "10"])
def test_invalid_prices_cannot_enter_models(price):
    with pytest.raises(ValueError, match="finite positive"):
        Variant("synthetic", "Synthetic", "https://example.invalid/", price=price)
    with pytest.raises(ValueError, match="finite positive"):
        Variant("synthetic", "Synthetic", "https://example.invalid/", oldprice=price)
    with pytest.raises(ValueError, match="finite positive"):
        Product("group:synthetic", "Synthetic", min_price=price)


def test_model_collections_and_snapshots_are_independent():
    first = Product("group:synthetic-1", "One", raw_fields={"nested": ["original"]})
    second = Product("group:synthetic-2", "Two")
    first.category_ids.append("only-first")
    snapshot = first.to_dict()
    snapshot["raw_fields"]["nested"].append("snapshot-only")
    assert second.category_ids == []
    assert first.raw_fields == {"nested": ["original"]}


def test_default_paths_do_not_depend_on_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert project_path("knowledge") == PROJECT_ROOT / "knowledge"
    assert project_path(tmp_path / "catalog.json") == tmp_path / "catalog.json"


def test_smoke_prints_real_landing_and_api_without_binding_socket(capsys, monkeypatch):
    def forbidden_server(*args, **kwargs):
        pytest.fail("--smoke must not create a server")

    monkeypatch.setattr("search.demo.uvicorn.run", forbidden_server)
    monkeypatch.setattr("socket.socket.bind", forbidden_server)
    with TestClient(create_app()) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert response.headers["Content-Type"] == "text/html; charset=utf-8"
        assert int(response.headers["Content-Length"]) == len(response.content)
    main(["--smoke", "--port", "8127"])
    output = capsys.readouterr().out
    assert "HTTP/1.1 200 OK" in output
    assert response.text in output
    assert "<title>Софтлайн · Умный поиск</title>" in output
    assert "GET /search?q=сервер: 200" in output
    assert "GET /suggest?q=аст: 200" in output
    assert "http://127.0.0.1:8127/" in output


def test_demo_script_forwards_smoke_from_another_directory(tmp_path):
    result = subprocess.run(
        ["bash", str(PROJECT_ROOT / "scripts/demo.sh"), "--smoke", "--port", "8127"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "HTTP/1.1 200 OK" in result.stdout
    assert "Сценарий:" in result.stdout
    assert "http://127.0.0.1:8127/" in result.stdout
    assert "GET /search?q=сервер: 200" in result.stdout
    assert "GET /suggest?q=аст: 200" in result.stdout


@pytest.mark.parametrize(
    ("path", "status"), [("/", 200), ("/?source=test", 200), ("/missing", 404)]
)
def test_landing_serves_real_asgi_request_then_closes(path, status):
    # The skeleton's stdlib HTTP transport is superseded by the real FastAPI app.
    with TestClient(create_app()) as client:
        response = client.get(path)
        assert response.status_code == status
        if status == 200:
            assert "<title>Софтлайн · Умный поиск</title>" in response.text
            assert response.headers["Content-Type"] == "text/html; charset=utf-8"
    assert client.portal is None


def test_asset_root_override_in_fresh_process(tmp_path):
    result = subprocess.run(
        [sys.executable, "-c", "from search import project_path; print(project_path('web'))"],
        cwd=tmp_path,
        env={**os.environ, "SEARCH_PROJECT_ROOT": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(tmp_path / "web")


@pytest.mark.parametrize(
    ("probe", "exit_code", "expected"),
    [
        ("def test_probe():\n    assert 3 * 7 == 21\n", 0, "1 passed"),
        ("def test_probe():\n    assert 3 * 7 == 20\n", 1, "1 failed"),
        ("", 5, "no tests ran"),
        ("import os\n", 1, "F401"),
    ],
)
def test_check_script_detects_failures_in_temporary_project(tmp_path, probe, exit_code, expected):
    # Reuse installed tools without resolution; only the copied project's tests are collected.
    (tmp_path / "scripts").mkdir()
    (tmp_path / "tests").mkdir()
    for name in ("pyproject.toml", "uv.lock", "scripts/check.sh"):
        shutil.copyfile(PROJECT_ROOT / name, tmp_path / name)
    (tmp_path / "tests/test_probe.py").write_text(probe, encoding="utf-8")
    environment = {
        **os.environ,
        "UV_PROJECT_ENVIRONMENT": str(Path(sys.prefix).resolve()),
        "UV_PYTHON": sys.executable,
        "UV_OFFLINE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    result = subprocess.run(
        ["bash", "scripts/check.sh"],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == exit_code, result.stdout + result.stderr
    assert expected in result.stdout + result.stderr


def test_gitignore_keeps_evaluation_data_versioned():
    paths = [
        "data/feed.xml",
        "data/index/products.json",
        "data/baseline/page.html",
        "data/eval/queries.csv",
    ]
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", *paths],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert result.stdout.splitlines() == paths[:3]
