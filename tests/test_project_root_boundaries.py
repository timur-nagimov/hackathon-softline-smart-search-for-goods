"""One-shot path audit with genuine feed fixtures; no deployment/performance claims."""

import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def run_python(cwd, *args, root=None, success=True):
    env = dict(os.environ)
    env.pop("SEARCH_PROJECT_ROOT", None)
    if root is not None:
        env["SEARCH_PROJECT_ROOT"] = str(root)
    result = subprocess.run(
        [sys.executable, *args], cwd=cwd, env=env,
        capture_output=True, text=True, timeout=90,
    )
    if success:
        assert result.returncode == 0, result.stdout + result.stderr
    else:
        assert result.returncode != 0, result.stdout + result.stderr
    return result


@pytest.fixture(scope="module")
def assets(tmp_path_factory):
    workspace = tmp_path_factory.mktemp("path boundaries Ω")
    root = workspace / "alternate checkout"
    caller = workspace / "unrelated cwd"
    root.mkdir()
    caller.mkdir()
    for directory in ("knowledge", "web"):
        shutil.copytree(REPO / directory, root / directory)
    (root / "tests/fixtures").mkdir(parents=True)
    shutil.copyfile(
        REPO / "tests/fixtures/feed_provenance.json",
        root / "tests/fixtures/feed_provenance.json",
    )
    # A cwd decoy must never supply default knowledge or index contents.
    (caller / "knowledge").mkdir()
    (caller / "knowledge/aliases.yaml").write_text("invalid: [", encoding="utf-8")
    (caller / "data/index").mkdir(parents=True)
    (caller / "data/index/products.json").write_text("[]", encoding="utf-8")
    shutil.copyfile(REPO / "tests/fixtures/feed_sample.xml", caller / "catalog Ω.xml")
    built = run_python(caller, "-m", "search.build", "catalog Ω.xml", root=root)
    stats = json.loads(built.stdout)
    digest = hashlib.sha256((caller / "catalog Ω.xml").read_bytes()).hexdigest()
    assert stats["source_sha256"] == digest
    assert stats["source"] == str(caller / "catalog Ω.xml")
    try:
        yield root, caller, stats
    finally:
        shutil.rmtree(workspace)


@pytest.mark.parametrize("override", [False, True])
def test_a1_fresh_import_resolves_all_asset_paths(assets, override):
    root, caller, _ = assets
    intended = root if override else REPO
    probe = """
import hashlib
import json
from search import PROJECT_ROOT, project_path
from search.knowledge import load_knowledge
print(json.dumps({
    'root': str(PROJECT_ROOT),
    'paths': [str(project_path(p)) for p in ('data/index', 'knowledge', 'web')],
    'knowledge_rows': len(load_knowledge()),
    'web_sha256': hashlib.sha256(project_path('web/index.html').read_bytes()).hexdigest(),
    'absolute': str(project_path('/absolute asset Ω')),
}))
"""
    report = json.loads(run_python(caller, "-c", probe, root=root if override else None).stdout)
    assert report["root"] == str(intended)
    assert report["paths"] == [str(intended / p) for p in ("data/index", "knowledge", "web")]
    assert report["knowledge_rows"] > 0
    expected_web = hashlib.sha256((intended / "web/index.html").read_bytes()).hexdigest()
    assert report["web_sha256"] == expected_web
    assert report["absolute"] == "/absolute asset Ω"


def test_a1_build_default_uses_root_data_and_knowledge(assets):
    root, caller, stats = assets
    index = root / "data/index"
    products = json.loads((index / "products.json").read_text())
    assert len(products) == stats["products"] > 4
    assert json.loads((caller / "data/index/products.json").read_text()) == []
    with sqlite3.connect(index / "search.sqlite3") as db:
        assert db.execute("SELECT count(*) FROM products_fts").fetchone()[0] == len(products)
        aliases = db.execute(
            "SELECT aliases FROM products_fts WHERE product_key='group:121231'"
        ).fetchone()[0]
        assert "astra linux" in aliases


@pytest.mark.parametrize("module", ["effect", "catalog_audit", "bench"])
def test_a1_public_consumers_use_alternate_default_index(assets, module):
    root, caller, stats = assets
    args = ["-m", f"search.{module}"]
    if module == "bench":
        args += ["--iterations", "1", "--warmup", "1", "--output", "timing/report.json"]
    report = json.loads(run_python(caller, *args, root=root).stdout)
    if module == "effect":
        assert report["input"]["index"] == str(root / "data/index")
        assert report["input"]["product_count"] == stats["products"]
    elif module == "catalog_audit":
        assert report["population"]["kind"] == "stratified_fixture"
        assert report["counts"]["products"] == stats["products"]
    else:
        assert report == json.loads((caller / "timing/report.json").read_text())
        assert report["catalogue"]["path"] == str(root / "data/index/products.json")
        assert report["catalogue"]["products"] == stats["products"]
        assert report["knowledge_sha256"] == {
            name: hashlib.sha256((root / "knowledge" / name).read_bytes()).hexdigest()
            for name in (
                "aliases.yaml", "intents.yaml", "relations.yaml", "promos.json", "prices.json"
            )
        }


@pytest.mark.parametrize("absolute", [False, True])
def test_a2_build_explicit_feed_output_and_aliases_are_caller_paths(assets, absolute):
    root, caller, stats = assets
    # Empty test document verifies the override without fabricating source evidence.
    (caller / "empty aliases.yaml").write_text("schema_version: 1\nentries: []\n")
    output = Path(f"explicit index {absolute}")
    feed = Path("catalog Ω.xml")
    aliases = Path("empty aliases.yaml")
    if absolute:
        output, feed, aliases = (caller / p for p in (output, feed, aliases))
    report = json.loads(run_python(
        caller, "-m", "search.build", str(feed), "--output", str(output),
        "--aliases", str(aliases), root=root,
    ).stdout)
    assert report["source_sha256"] == stats["source_sha256"]
    destination = output if absolute else caller / output
    assert (destination / "products.json").is_file()
    with sqlite3.connect(destination / "search.sqlite3") as db:
        count = db.execute("SELECT count(*) FROM products_fts WHERE aliases != ''").fetchone()[0]
        assert count == 0
    assert not (root / output.name).exists()


@pytest.mark.parametrize("module", ["effect", "catalog_audit", "bench"])
@pytest.mark.parametrize("absolute", [False, True])
def test_a2_explicit_index_bypasses_invalid_default_root(assets, module, absolute):
    root, caller, stats = assets
    index = root / "data/index/products.json"
    if not absolute:
        index = Path(os.path.relpath(index, caller))
    args = ["-m", f"search.{module}", "--index", str(index)]
    if module == "bench":
        args += ["--knowledge-dir", str(root / "knowledge"), "--iterations", "1", "--warmup", "1"]
    report = json.loads(run_python(caller, *args, root=caller / "missing root").stdout)
    if module == "effect":
        assert report["input"]["product_count"] == stats["products"]
    elif module == "catalog_audit":
        assert report["counts"]["products"] == stats["products"]
    else:
        assert report["catalogue"]["products"] == stats["products"]
        assert report["knowledge_sha256"]["aliases.yaml"] == hashlib.sha256(
            (root / "knowledge/aliases.yaml").read_bytes()
        ).hexdigest()


@pytest.mark.parametrize("root_kind", ["missing", "file"])
@pytest.mark.parametrize("module", ["effect", "catalog_audit", "bench"])
def test_a2_invalid_root_consumer_diagnostics(assets, module, root_kind):
    _, caller, _ = assets
    invalid = caller / f"invalid root {root_kind}"
    if root_kind == "file":
        invalid.write_text("This is not an asset directory.")
    result = run_python(caller, "-m", f"search.{module}", root=invalid, success=False)
    assert str(invalid / "data/index") in result.stderr
    assert "No such file" in result.stderr or "Not a directory" in result.stderr
    assert result.stdout == ""
    assert not invalid.is_dir()


def test_a2_missing_explicit_feed_reports_caller_path(assets):
    root, caller, _ = assets
    result = run_python(
        caller, "-m", "search.build", "absent feed.xml", "--output", "unused index",
        root=root, success=False,
    )
    assert "absent feed.xml" in result.stderr
    assert "No such file" in result.stderr
    assert not (caller / "unused index").exists()


@pytest.mark.parametrize("knowledge", ["knowledge", "absent knowledge"])
def test_a2_bench_explicit_relative_knowledge_is_rooted_at_project(assets, knowledge):
    root, caller, _ = assets
    args = [
        "-m", "search.bench", "--knowledge-dir", knowledge,
        "--iterations", "1", "--warmup", "1",
    ]
    if knowledge == "knowledge":
        report = json.loads(run_python(caller, *args, root=root).stdout)
        assert report["knowledge_sha256"]["aliases.yaml"] == hashlib.sha256(
            (root / "knowledge/aliases.yaml").read_bytes()
        ).hexdigest()
    else:
        result = run_python(caller, *args, root=root, success=False)
        assert str(root / knowledge) in result.stderr
        assert "FileNotFoundError" in result.stderr


def test_a2_build_missing_knowledge_currently_publishes_without_aliases(assets):
    root, caller, stats = assets
    # Audit observation: build treats absent knowledge as optional, unlike bench.
    missing_root = caller / "empty asset root"
    report = json.loads(run_python(
        caller, "-m", "search.build", "catalog Ω.xml", root=missing_root,
    ).stdout)
    assert report["products"] == stats["products"]
    with sqlite3.connect(missing_root / "data/index/search.sqlite3") as db:
        count = db.execute("SELECT count(*) FROM products_fts WHERE aliases != ''").fetchone()[0]
        assert count == 0
    assert not (missing_root / "knowledge").exists()
    assert (root / "data/index/products.json").is_file()


def test_a2_demo_smoke_is_one_shot_with_actual_assets_and_occupied_port(assets):
    root, caller, _ = assets
    # Smoke must use ASGI in-process even when its requested service port is occupied.
    with socket.socket() as occupied:
        occupied.bind(("127.0.0.1", 0))
        occupied.listen()
        result = run_python(
            caller, "-m", "search.demo", "--smoke", "--port",
            str(occupied.getsockname()[1]), root=root,
        )
    assert "<html" in result.stdout
    assert "Софтлайн · Умный поиск" in result.stdout
    assert "GET /search?q=сервер: 200" in result.stdout
    assert "GET /suggest?q=аст: 200" in result.stdout
    assert '"fixture": false' in result.stdout


def test_a2_demo_smoke_fails_when_actual_web_assets_are_missing(assets):
    root, caller, _ = assets
    missing = caller / "missing web root"
    # Retain valid startup dependencies so failure specifically exercises GET /.
    for directory in ("knowledge", "data/index"):
        shutil.copytree(root / directory, missing / directory)
    result = run_python(
        caller, "-m", "search.demo", "--smoke", root=missing, success=False,
    )
    assert "404 Not Found" in result.stderr
    assert "http://testserver/" in result.stderr
    assert "GET /search" not in result.stdout
