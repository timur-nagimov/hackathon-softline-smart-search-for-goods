"""Tiny fixture subsets and synthetic corruptions; never full-feed evidence."""

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from search import project_path
from search.build import build_index

ROOT = project_path("")
SECRET = "PRIVATE_TOKEN=doctor-secret-729104"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root):
    return {
        str(path.relative_to(root)): ("link", os.readlink(path))
        if path.is_symlink()
        else ("file", sha(path))
        for path in root.rglob("*")
        if path.is_file() or path.is_symlink()
    }


@pytest.fixture(scope="module")
def feed(tmp_path_factory):
    folder = tmp_path_factory.mktemp("doctor-tiny-fixture")
    tree = ET.parse(ROOT / "tests/fixtures/feed_sample.xml")
    offers = tree.find("./shop/offers")
    selected = {}
    for offer in offers:
        identity = offer.get("group_id") or offer.findtext("url")
        selected.setdefault(identity, offer)
        if len(selected) == 4:
            break
    for offer in list(offers):
        if offer not in selected.values():
            offers.remove(offer)
    path = folder / "tiny.xml"
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return path


@pytest.fixture
def local(tmp_path, feed):
    # A deployment copy with independently readable local assets and no runtime
    # dependency on the builder's original directory name.
    source = tmp_path / "fixture subset.xml"
    shutil.copyfile(feed, source)
    output = tmp_path / "index"
    build_index(source, output)
    generation = (output / ".current").resolve()
    flat = tmp_path / "renamed input ? # ü"
    shutil.copytree(generation, flat)
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "aliases.yaml").write_text("schema_version: 1\nentries: []\n")
    return tmp_path, output, flat, knowledge


def cli(index=None, knowledge=None, *, cwd=None, env=None, code=None, extra=()):
    environment = dict(os.environ)
    environment.pop("SEARCH_INDEX_DIR", None)
    environment["SEARCH_PROJECT_ROOT"] = str(ROOT)
    environment["PYTHONPATH"] = str(ROOT / "src")
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment.update(env or {})
    args = [sys.executable, "-B"]
    args += ["-c", code] if code else ["-m", "search.doctor"]
    if index is not None:
        args += ["--index", str(index)]
    if knowledge is not None:
        args += ["--knowledge", str(knowledge)]
    return subprocess.run(
        args + ["--json", *extra],
        env=environment,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )


def report(process, ready=True):
    assert process.returncode == (0 if ready else 2), (process.stdout, process.stderr)
    assert process.stderr == ""
    assert SECRET not in process.stdout
    data = json.loads(process.stdout)
    assert data["ready"] is ready
    assert data["source_scope"] == "unknown" and not data["source_verified"]
    assert "whole-field FTS fidelity" in data["limitations"]
    return data


def checks(data):
    return {row["name"]: row for row in data["checks"]}


def error(process, stage):
    data = report(process, False)
    row = checks(data)[stage]
    assert row["status"] == "error"
    assert row["diagnostic"] and row["action"]
    return data


@pytest.mark.parametrize("mode", ["managed", "flat", "file", "symlink", "environment"])
def test_a1_actual_cli_ready_counts_hashes_and_unknown_source(local, mode):
    root, output, flat, knowledge = local
    index = output if mode == "managed" else flat
    if mode == "file":
        index = output / "products.json"
    if mode == "symlink":
        index = root / "index alias"
        index.symlink_to(output, target_is_directory=True)
    kwargs = {"env": {"SEARCH_INDEX_DIR": str(index)}} if mode == "environment" else {}
    before = snapshot(root)
    data = report(cli(None if mode == "environment" else index, knowledge, **kwargs))
    assert data["mode"] == "json+fts"
    assert data["counts"] == {"products": 4, "variants": 4}
    assert data["input_sha256"]["products.json"] == sha(flat / "products.json")
    assert data["input_sha256"]["search.sqlite3"] == sha(flat / "search.sqlite3")
    assert data["input_sha256"]["metadata.json"] == sha(flat / "metadata.json")
    assert checks(data)["fts"]["status"] == "ok"
    assert "unverified" in checks(data)["metadata"]["diagnostic"]
    assert snapshot(root) == before


@pytest.mark.parametrize("kind", ["absent", "broken-pointer", "dangling-products", "loop"])
def test_a1_missing_path_safe_and_no_fallback(local, kind):
    root, _, flat, knowledge = local
    path = root / "missing"
    if kind == "broken-pointer":
        path.mkdir()
        (path / ".current").symlink_to("missing-generation")
    elif kind == "dangling-products":
        path = flat / "products.json"
        path.unlink()
        path.symlink_to("absent")
    elif kind == "loop":
        path.symlink_to("missing")
    before = snapshot(root)
    error(cli(path, knowledge), "index_path")
    assert snapshot(root) == before


@pytest.mark.parametrize(
    "kind",
    [
        "bad-json",
        "encoding",
        "object",
        "empty",
        "duplicate",
        "blank-key",
        "no-variants",
        "bad-price",
        "bad-type",
        "duplicate-field",
        "nan",
    ],
)
def test_a1_invalid_products_are_safe_and_readonly(local, kind):
    root, _, flat, knowledge = local
    path = flat / "products.json"
    rows = json.loads(path.read_text())
    if kind == "duplicate":
        rows.append(rows[0])
    elif kind == "blank-key":
        rows[0]["product_key"] = " "
    elif kind == "no-variants":
        rows[0]["variants"] = []
    elif kind == "bad-price":
        rows[0]["variants"][0]["price"] = -1
    elif kind == "bad-type":
        rows[0]["category_path"] = SECRET
    contents = {
        "bad-json": '{"' + SECRET,
        "object": "{}",
        "empty": "[]",
        "duplicate-field": '[{"name": 1, "name": 2}]',
        "nan": "[NaN]",
    }.get(kind, json.dumps(rows))
    path.write_bytes(b"\xff" if kind == "encoding" else contents.encode())
    before = snapshot(root)
    error(cli(flat, knowledge), "products")
    assert snapshot(root) == before


@pytest.mark.parametrize(
    "kind",
    [
        "garbage",
        "ordinary-table",
        "wrong-columns",
        "wrong-tokenizer",
        "indexed-key",
        "comment-tokenizer",
        "missing-key",
        "duplicate-key",
        "foreign-key",
        "broken-link",
        "outside-generation",
        "wal",
        "journal",
    ],
)
def test_a2_present_invalid_fts_never_json_fallback(local, kind):
    root, _, flat, knowledge = local
    path = flat / "search.sqlite3"
    if kind in {
        "garbage",
        "ordinary-table",
        "wrong-columns",
        "broken-link",
        "outside-generation",
        "wrong-tokenizer",
        "indexed-key",
        "comment-tokenizer",
    }:
        path.unlink()
        if kind == "garbage":
            path.write_text(SECRET)
        elif kind == "broken-link":
            path.symlink_to("missing.sqlite3")
        elif kind == "outside-generation":
            target = root / "other.sqlite3"
            shutil.copyfile((local[1] / "search.sqlite3").resolve(), target)
            path.symlink_to(target)
        else:
            with sqlite3.connect(path) as db:
                sql = (
                    "CREATE TABLE products_fts("
                    "product_key,name,vendor,aliases,category,description)"
                )
                if kind == "wrong-columns":
                    sql = "CREATE VIRTUAL TABLE products_fts USING fts5(product_key,name)"
                elif kind in {"wrong-tokenizer", "indexed-key", "comment-tokenizer"}:
                    key = "product_key" if kind == "indexed-key" else "product_key UNINDEXED"
                    tokenizer = "porter" if kind != "indexed-key" else "unicode61"
                    comment = " /* tokenize='unicode61' */" if kind == "comment-tokenizer" else ""
                    sql = (
                        f"CREATE VIRTUAL TABLE products_fts USING fts5({key},"
                        f"name,vendor,aliases,category,description,tokenize='{tokenizer}'{comment})"
                    )
                db.execute(sql)
                if kind in {"wrong-tokenizer", "indexed-key", "comment-tokenizer"}:
                    rows = json.loads((flat / "products.json").read_text())
                    for row in rows:
                        db.execute(
                            "INSERT INTO products_fts VALUES(?,?,?,?,?,?)",
                            (row["product_key"], row["name"], "", "", "", ""),
                        )
    elif kind in {"wal", "journal"}:
        Path(str(path) + ("-wal" if kind == "wal" else "-journal")).write_text(SECRET)
    else:
        with sqlite3.connect(path) as db:
            if kind == "missing-key":
                db.execute("DELETE FROM products_fts WHERE rowid=1")
            elif kind == "duplicate-key":
                db.execute("INSERT INTO products_fts SELECT * FROM products_fts LIMIT 1")
            else:
                db.execute("UPDATE products_fts SET product_key=? WHERE rowid=1", (SECRET,))
    before = snapshot(root)
    data = error(cli(flat, knowledge), "fts")
    assert data["mode"] == "unavailable"
    assert snapshot(root) == before


def test_a2_json_only_renamed_readonly_unrelated_cwd(local):
    root, _, flat, knowledge = local
    (flat / "search.sqlite3").unlink()
    (flat / "metadata.json").unlink()
    unrelated = root / "unrelated"
    unrelated.mkdir()
    before = snapshot(root)
    for path in flat.iterdir():
        path.chmod(0o444)
    flat.chmod(0o555)
    try:
        data = report(cli(flat / "products.json", knowledge, cwd=unrelated))
        assert data["mode"] == "json-only"
        assert checks(data)["fts"]["status"] == "warning"
        assert checks(data)["metadata"]["status"] == "warning"
        assert snapshot(root) == before
    finally:
        flat.chmod(0o755)
        for path in flat.iterdir():
            path.chmod(0o644)


@pytest.mark.parametrize("kind", ["invalid", "count", "type", "forged-source"])
def test_a1_metadata_is_not_source_proof(local, kind):
    root, _, flat, knowledge = local
    path = flat / "metadata.json"
    data = json.loads(path.read_text())
    if kind == "invalid":
        path.write_text(SECRET)
    else:
        data.update({"products": 5} if kind == "count" else {})
        data.update({"variants": True} if kind == "type" else {})
        data.update(
            source_population="full_catalog",
            source=SECRET,
            source_sha256="27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148",
        )
        path.write_text(json.dumps(data))
    before = snapshot(root)
    process = cli(flat, knowledge)
    if kind == "forged-source":
        report(process)
    else:
        error(process, "metadata")
    assert snapshot(root) == before


@pytest.mark.parametrize("kind", ["missing", "yaml", "shape", "broken-link"])
def test_a1_knowledge_loader_failures_are_safe(local, kind):
    root, _, flat, knowledge = local
    if kind == "missing":
        knowledge = root / "missing knowledge"
    else:
        path = knowledge / "aliases.yaml"
        if kind == "broken-link":
            path.unlink()
            path.symlink_to("missing")
        else:
            path.write_text("[" + SECRET if kind == "yaml" else "schema_version: 99\nentries: []")
    before = snapshot(root)
    error(cli(flat, knowledge), "knowledge")
    assert snapshot(root) == before


def test_a2_pin_retained_across_pointer_move(local):
    root, output, flat, knowledge = local
    replacement = root / "new generation"
    shutil.copytree(flat, replacement)
    # A competing generation is deliberately broken: a crossed read must fail.
    (replacement / "search.sqlite3").write_text(SECRET)
    code = """
import os
import sys
from pathlib import Path
from search import doctor
real = doctor._products
def switch(path):
    result = real(path)
    pointer = Path(os.environ['DOCTOR_POINTER'])
    pointer.unlink()
    pointer.symlink_to(os.environ['DOCTOR_REPLACEMENT'], target_is_directory=True)
    return result
doctor._products = switch
sys.exit(doctor.main())
"""
    before = {
        name: sha(flat / name) for name in ("products.json", "search.sqlite3", "metadata.json")
    }
    data = report(
        cli(
            output,
            knowledge,
            code=code,
            env={
                "DOCTOR_POINTER": str(output / ".current"),
                "DOCTOR_REPLACEMENT": str(replacement),
            },
        )
    )
    assert all(data["input_sha256"][name] == digest for name, digest in before.items())
    error(cli(output, knowledge), "fts")
    assert {name: sha(flat / name) for name in before} == before


def test_a2_hostile_loader_exception_is_not_disclosed(local):
    root, _, flat, knowledge = local
    before = snapshot(root)
    code = """
import sys
from search import doctor
def fail(*args):
    raise RuntimeError('PRIVATE_TOKEN=doctor-secret-729104 /private/customer/data')
doctor.load_knowledge = fail
sys.exit(doctor.main())
"""
    process = cli(flat, knowledge, code=code)
    error(process, "knowledge")
    assert "/private/customer/data" not in process.stdout
    assert snapshot(root) == before


def test_a2_fts_key_check_does_not_claim_field_fidelity(local):
    root, _, flat, knowledge = local
    with sqlite3.connect(flat / "search.sqlite3") as db:
        db.execute("UPDATE products_fts SET name='synthetic stale field'")
    before = snapshot(root)
    data = report(cli(flat, knowledge))
    assert "whole-field fidelity not verified" in checks(data)["fts"]["diagnostic"]
    assert snapshot(root) == before


def test_a2_managed_generation_product_cannot_escape(local):
    root, output, flat, knowledge = local
    path = (output / ".current").resolve() / "products.json"
    path.unlink()
    path.symlink_to(flat / "products.json")
    before = snapshot(root)
    error(cli(output, knowledge), "index_path")
    assert snapshot(root) == before


def test_a1_configured_project_root_and_explicit_index_precedence(local):
    root, output, flat, knowledge = local
    (root / "data").mkdir()
    (root / "data/index").symlink_to(flat, target_is_directory=True)
    shutil.copytree(ROOT / "web", root / "web")
    before = snapshot(root)
    report(cli(env={"SEARCH_PROJECT_ROOT": str(root)}, cwd=root.parent))
    report(
        cli(
            output,
            knowledge,
            env={"SEARCH_PROJECT_ROOT": str(root), "SEARCH_INDEX_DIR": str(root / "missing")},
        )
    )
    (root / "web/app.js").unlink()
    error(cli(flat, knowledge, env={"SEARCH_PROJECT_ROOT": str(root)}), "web")
    after = snapshot(root)
    assert after == {key: value for key, value in before.items() if key != "web/app.js"}


def test_a1_text_output_and_missing_default_do_not_use_fixture(local):
    root, _, flat, knowledge = local
    process = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "search.doctor",
            "--index",
            str(flat),
            "--knowledge",
            str(knowledge),
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert process.returncode == 0 and "READY: json+fts" in process.stdout
    assert "Input SHA-256:" in process.stdout and "Source scope is unknown" in process.stdout
    before = snapshot(root)
    error(cli(knowledge=knowledge, env={"SEARCH_PROJECT_ROOT": str(root)}), "index_path")
    assert snapshot(root) == before
