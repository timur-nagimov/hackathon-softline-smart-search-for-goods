"""Serve the actual independently owned UI through its production API routes."""

import os
import re
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.demo import main
from search.feed import parse_feed


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def test_ui_served_with_same_query_toggle_and_license_fields(products, tmp_path):
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        page = client.get("/")
        assert page.status_code == 200
        for fragment in ('value="smart"', 'value="site"', "/app.js", "/style.css"):
            assert fragment in page.text
        assert "Наш поиск" in page.text and "Как сейчас на сайте" in page.text
        for asset, content_type in (("/app.js", "javascript"), ("/style.css", "text/css")):
            response = client.get(asset)
            assert response.status_code == 200
            assert content_type in response.headers["content-type"]
            assert response.content == project_path("web" + asset).read_bytes()
        data = client.get("/search", params={"q": "крипто про csp 5.0"}).json()
        card = data["results"][0]
        assert card["product_key"] == "group:22268"
        assert card["explanation"] and len(card["variants"]) > 1
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        assert selected["price"] == card["price"]
        assert selected["url"] == card["url"]
        # Some genuine SKUs encode the version in their original name, not params.
        assert "5.0" in selected["name"] or any(
            "5.0" in str(p["value"]) for p in selected["params"]
        )
        assert card["constraint_status"]["version"] == "match"
        unavailable = client.get("/search", params={"q": data["query"], "mode": "site"}).json()
        assert unavailable["query"] == data["query"]
        assert unavailable["baseline"]["status"].startswith("unavailable_")
        assert unavailable["results"] == []


@pytest.mark.parametrize(
    "path",
    [
        "/products.json",
        "/knowledge/aliases.yaml",
        "/data/index/products.json",
        "/%2e%2e/pyproject.toml",
        "/web/../pyproject.toml",
    ],
)
def test_asset_allowlist_does_not_expose_checkout(products, path):
    with TestClient(create_app(products=products)) as client:
        assert client.get(path).status_code == 404


def test_symlink_asset_escape_rejected(products, tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "app.js").symlink_to(project_path("pyproject.toml"))
    (web / "index.html").symlink_to(project_path("pyproject.toml"))
    with TestClient(create_app(products=products, web_root=web)) as client:
        assert client.get("/app.js").status_code == 404
        assert client.get("/").status_code == 404


def test_fixture_fallback_is_labeled_on_page_and_api(tmp_path, monkeypatch):
    from search import api

    monkeypatch.delenv("SEARCH_INDEX_DIR", raising=False)
    original = api.project_path
    monkeypatch.setattr(
        api, "project_path", lambda p: tmp_path / "absent" if p == "data/index" else original(p)
    )
    with TestClient(create_app()) as client:
        assert "Демонстрационная выборка фида" in client.get("/").text
        data = client.get("/search", params={"q": "сервер"}).json()
        assert data["catalog"]["fixture"] is True
        assert data["catalog"]["count"] >= 4


def test_normal_demo_runs_real_asgi_app_and_forwards_options(monkeypatch, capsys, products):
    calls = []

    def serve(app, *, host, port):
        calls.append((host, port))
        with TestClient(app) as client:
            assert client.get("/").status_code == 200
            assert client.get("/suggest", params={"q": "аст"}).json()["products"]
            assert client.get("/search", params={"q": "сервер"}).json()["results"]

    monkeypatch.setattr("search.demo.uvicorn.run", serve)
    monkeypatch.setattr("search.demo.create_app", lambda: create_app(products=products))
    main(["--host", "0.0.0.0", "--port", "8129"])
    assert calls == [("0.0.0.0", 8129)]
    output = capsys.readouterr().out
    assert "http://0.0.0.0:8129/" in output
    timings = re.findall(
        r"^\| (\d+:\d+–\d+:\d+) \|",
        project_path("docs/pitch.md").read_text(encoding="utf-8"),
        flags=re.MULTILINE,
    )
    assert f"Сценарий: {timings[0]} → {timings[-1]}" in output
    assert "0–1 мин" not in output


@pytest.mark.parametrize("port", ["-1", "0", "65536"])
def test_invalid_port_is_rejected(port):
    with pytest.raises(SystemExit):
        main(["--port", port])


def test_actual_api_and_assets_use_project_root_from_unrelated_cwd(tmp_path):
    root = tmp_path / "deployed assets Ω"
    caller = tmp_path / "unrelated caller"
    caller.mkdir()
    for directory in ("knowledge", "web", "tests/fixtures"):
        shutil.copytree(project_path(directory), root / directory)
    # Distinguish deployed assets from both checkout assets and cwd decoys.
    with (root / "web/index.html").open("a") as page:
        page.write("<!-- deployed-root-marker -->")
    (caller / "web").mkdir()
    (caller / "web/index.html").write_text("wrong cwd assets")
    (caller / "data/index").mkdir(parents=True)
    (caller / "data/index/products.json").write_text("[]")
    probe = """
from fastapi.testclient import TestClient
from search import PROJECT_ROOT
from search.api import create_app
from search.build import build_index
build_index(PROJECT_ROOT / 'tests/fixtures/feed_sample.xml')
with TestClient(create_app()) as client:
    page = client.get('/')
    assert page.status_code == 200
    assert 'deployed-root-marker' in page.text
    for asset in ('app.js', 'style.css'):
        response = client.get('/' + asset)
        assert response.status_code == 200
        assert response.content == (PROJECT_ROOT / 'web' / asset).read_bytes()
    result = client.get('/search', params={'q': 'астра линукс'}).json()
    assert result['results'][0]['product_key'] == 'group:121231'
    assert result['recommendations']
    assert not result['catalog']['fixture']
    assert client.app.state.index == (PROJECT_ROOT / 'data/index/products.json').resolve().parent
    assert client.get('/suggest', params={'q': 'аст'}).json()['products']
    site = client.get('/search', params={'q': result['query'], 'mode': 'site'}).json()
    assert site['baseline']['status'] == 'available'
    assert site['baseline']['source'].startswith('https://store.softline.ru/search/')
    assert site['results']
    missing = client.get('/search', params={'q': 'нет снимка 1595', 'mode': 'site'}).json()
    assert missing['baseline']['status'] == 'unavailable_missing'
    assert missing['results'] == []
print('Actual API, index, knowledge and web assets use deployed root')
"""
    env = {**os.environ, "SEARCH_PROJECT_ROOT": str(root)}
    for name in ("SEARCH_INDEX_DIR", "SEARCH_BASELINE_DIR"):
        env.pop(name, None)
    result = subprocess.run(
        [sys.executable, "-c", probe], cwd=caller, env=env,
        capture_output=True, text=True, timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Actual API, index, knowledge and web assets use deployed root" in result.stdout
