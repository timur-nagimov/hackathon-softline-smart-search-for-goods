"""Actual checkout API under an external asset root; no wheel or full-feed claim."""

import hashlib
import html
import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
QUERIES = ("анидеск", "мдаемон", "купить сервер", "Qzxv 774!? Ω")
PROBE = """
import hashlib, json
from fastapi.testclient import TestClient
from search.api import create_app
report = {}
try:
    with TestClient(create_app()) as client:
        report['assets'] = {}
        for path in ('/', '/app.js', '/style.css'):
            r = client.get(path)
            report['assets'][path] = {
                'status': r.status_code, 'type': r.headers['content-type'],
                'sha256': hashlib.sha256(r.content).hexdigest(), 'text': r.text,
            }
        report['search'] = {}
        for query in QUERIES:
            r = client.get('/search', params={'q': query})
            assert r.status_code == 200, r.text
            report['search'][query] = r.json()
        r = client.get('/suggest', params={'q': 'мдае'})
        assert r.status_code == 200, r.text
        report['suggest'] = r.json()
except Exception as error:
    report['error'] = {'type': type(error).__name__, 'message': str(error)}
print(json.dumps(report, ensure_ascii=False))
"""


def run(cwd, root, *args, index=None):
    env = dict(os.environ)
    # Inherited operator overrides must not substitute unrelated catalogue/cache data.
    for key in ("SEARCH_INDEX_DIR", "SEARCH_BASELINE_DIR", "PYTHONPATH"):
        env.pop(key, None)
    env["SEARCH_PROJECT_ROOT"] = str(root)
    if index is not None:
        env["SEARCH_INDEX_DIR"] = index
    # Keep the requested port reserved but non-listening through the one-shot command.
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
        args = [str(port) if arg == "AUDIT_PORT" else arg for arg in args]
        result = subprocess.run(
            [sys.executable, *args], cwd=cwd, env=env,
            capture_output=True, text=True, timeout=90,
        )
        with socket.socket() as connection:
            connection.settimeout(1)
            assert connection.connect_ex(("127.0.0.1", port)) != 0
    return result


def probe(cwd, root, *, index=None):
    result = run(cwd, root, "-c", f"QUERIES = {QUERIES!r}\n" + PROBE, index=index)
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout)


@pytest.fixture(scope="module")
def deployment(tmp_path_factory):
    workspace = tmp_path_factory.mktemp("API external root Ω")
    root, caller = workspace / "copied assets", workspace / "unrelated cwd"
    caller.mkdir()
    for name in ("knowledge", "web"):
        shutil.copytree(REPO / name, root / name)
    feed = REPO / "tests/fixtures/feed_sample.xml"
    result = run(caller, root, "-m", "search.build", str(feed))
    assert result.returncode == 0, result.stdout + result.stderr
    stats = json.loads(result.stdout)
    assert stats["source_sha256"] == hashlib.sha256(feed.read_bytes()).hexdigest()
    # A usable same-cwd root is a stronger fallback trap than an empty directory.
    for name in ("knowledge", "web", "data/index"):
        shutil.copytree(root / name, caller / name)
    (caller / "web/index.html").write_text("CWD DECOY", encoding="utf-8")
    yield root, caller, stats
    shutil.rmtree(workspace)


def test_a1_external_api_assets_and_sourced_aliases_match_checkout_control(deployment):
    root, caller, stats = deployment
    control = probe(REPO, root)
    actual = probe(caller, root)
    assert "error" not in actual, actual
    assert actual == control
    for path, content_type in (("/", "text/html"), ("/app.js", "javascript"),
                               ("/style.css", "text/css")):
        asset = actual["assets"][path]
        assert asset["status"] == 200 and content_type in asset["type"]
        filename = "index.html" if path == "/" else path[1:]
        expected = (root / "web" / filename).read_text(encoding="utf-8")
        if path == "/":
            label = html.escape("Снимок каталога: охват источника не подтверждён")
            expected = expected.replace(
                "<main>", f'<main><p role="note" class="catalog-note">{label}</p>', 1,
            )
        assert asset["sha256"] == hashlib.sha256(expected.encode()).hexdigest()
    rows = yaml.safe_load((root / "knowledge/aliases.yaml").read_text())["entries"]
    for query, key in (("анидеск", "group:306539"), ("мдаемон", "group:16940")):
        response = actual["search"][query]
        assert response["results"][0]["product_key"] == key
        row = next(row for row in rows if row["source"] == query)
        assert any(
            source["source"] == (
                "каталог" if row["source_url"] == "catalog" else row["source_url"]
            )
            and source["date"] == row["verified_on"]
            and source["verified_by"] == row["verified_by"]
            for source in response["understanding"]["sources"]
        )
    for response in actual["search"].values():
        assert response["catalog"] == {
            "label": "Снимок каталога: охват источника не подтверждён", "fixture": False,
            "count": stats["products"],
            "source_population": "unknown", "source_sha256": None,
            "source_scope_evidence": "unavailable",
        }
        assert len({card["product_key"] for card in response["results"]}) >= 4
    assert actual["suggest"]["products"]


@pytest.mark.parametrize("kind", ["missing", "file", "empty", "missing-index", "corrupt-index"])
def test_a2_wrong_root_or_index_never_uses_cwd_catalogue(deployment, tmp_path, kind):
    root, caller, _ = deployment
    invalid = tmp_path / kind
    if kind == "file":
        invalid.write_text("Not a project root")
    elif kind in ("empty", "missing-index", "corrupt-index"):
        invalid.mkdir()
        if kind != "empty":
            for name in ("knowledge", "web"):
                shutil.copytree(root / name, invalid / name)
        if kind == "corrupt-index":
            (invalid / "data/index").mkdir(parents=True)
            (invalid / "data/index/products.json").write_text("{invalid")
    report = probe(caller, invalid)
    assert "search" not in report, report
    assert report["error"]["type"] == (
        "JSONDecodeError" if kind == "corrupt-index" else
        "NotADirectoryError" if kind == "file" else "FileNotFoundError"
    )
    if kind != "corrupt-index":
        assert str(invalid / "tests/fixtures/feed_sample.xml") in report["error"]["message"]


def test_a2_explicit_missing_index_fails_even_with_valid_default(deployment):
    root, caller, _ = deployment
    report = probe(caller, root, index="data/absent-index")
    assert "search" not in report
    assert report["error"]["type"] == "FileNotFoundError"
    assert str(root / "data/absent-index") in report["error"]["message"]


def test_a2_invalid_selected_root_knowledge_does_not_use_valid_cwd_copy(deployment, tmp_path):
    root, caller, _ = deployment
    for name in ("knowledge", "web", "data/index"):
        shutil.copytree(root / name, tmp_path / name)
    (tmp_path / "knowledge/aliases.yaml").write_text("invalid: [", encoding="utf-8")
    report = probe(caller, tmp_path)
    assert "search" not in report
    assert report["error"]["type"] == "ValueError"
    assert str(tmp_path / "knowledge/aliases.yaml") in report["error"]["message"]


@pytest.mark.parametrize("filename,path", [
    ("index.html", "/"), ("app.js", "/app.js"), ("style.css", "/style.css"),
])
def test_a2_missing_asset_returns_404_without_cwd_substitution(
    deployment, tmp_path, filename, path,
):
    root, caller, _ = deployment
    for name in ("knowledge", "web", "data/index"):
        shutil.copytree(root / name, tmp_path / name)
    (tmp_path / "web" / filename).unlink()
    report = probe(caller, tmp_path)
    assert "error" not in report, report
    assert report["assets"][path]["status"] == 404
    assert report["assets"][path]["text"] == '{"detail":"Not Found"}'
    assert report["search"]["анидеск"]["catalog"]["label"] == (
        "Снимок каталога: охват источника не подтверждён"
    )


def test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits(deployment, tmp_path):
    root, caller, stats = deployment
    for name in ("knowledge", "web"):
        shutil.copytree(root / name, tmp_path / name)
    (tmp_path / "tests/fixtures").mkdir(parents=True)
    shutil.copyfile(REPO / "tests/fixtures/feed_sample.xml",
                    tmp_path / "tests/fixtures/feed_sample.xml")
    report = probe(caller, tmp_path)
    assert "error" not in report, report
    catalog = report["search"]["анидеск"]["catalog"]
    assert catalog["fixture"] is True and catalog["count"] == stats["products"]
    assert catalog["label"] in report["assets"]["/"]["text"]
    result = run(caller, tmp_path, "-m", "search.demo", "--smoke", "--port", "AUDIT_PORT")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "GET /search?q=сервер: 200" in result.stdout
    assert "GET /suggest?q=аст: 200" in result.stdout
    assert '"fixture": true' in result.stdout
