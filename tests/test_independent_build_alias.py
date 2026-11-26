"""Independent tiny-feed publication audit through the public build CLI."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from search.build import load_products

# Hand-derived synthetic catalogue, unrelated to frozen evaluation inputs.
FEED = """<?xml version="1.0" encoding="UTF-8"?>
<yml_catalog date="2026-11-24 09:17"><shop><categories>
<category id="734">Лабораторные приборы</category></categories><offers>
<offer id="alias-47" available="true"><name>QuartzScope 47</name>
<vendor>Audit Instruments</vendor><url>https://example.test/quartz/47/</url>
<categoryId>734</categoryId><price>734.25</price>
<param name="Тип продукта">электроника</param></offer>
</offers></shop></yml_catalog>
""".encode()
FILES = ("products.json", "search.sqlite3", "metadata.json")
KEY = "url:https://example.test/quartz/47/"


def invoke(root, feed, output):
    """Relative CLI paths must resolve in a cwd outside the checkout."""
    return subprocess.run(
        [sys.executable, "-m", "search.build", os.path.relpath(feed, root),
         "--output", os.path.relpath(output, root), "--aliases", "empty aliases.yaml"],
        cwd=root,
        env={**os.environ, "SEARCH_PROJECT_ROOT": str(root)},
        capture_output=True,
        text=True,
        timeout=20,
    )


def usable(output):
    products = load_products(output)
    assert [(p.product_key, p.name, p.min_price) for p in products] == [
        (KEY, "QuartzScope 47", 734.25)
    ]
    assert products[0].variants[0].sku == "alias-47"
    with sqlite3.connect(f"{(output / 'search.sqlite3').as_uri()}?mode=ro", uri=True) as db:
        assert db.execute(
            "SELECT product_key FROM products_fts WHERE products_fts MATCH 'QuartzScope'"
        ).fetchall() == [(KEY,)]


def published(result, output):
    assert result.returncode == 0, result.stderr
    stats = json.loads(result.stdout)
    assert stats["products"] == stats["variants"] == 1
    assert stats["source_sha256"] == hashlib.sha256(FEED).hexdigest()
    assert stats["source_bytes"] == len(FEED)
    assert stats == json.loads((output / "metadata.json").read_text())
    usable(output)


def snapshot(root):
    """Capture every byte and symlink, including unpublished sibling generations."""
    return {
        str(path.relative_to(root)): (
            ("link", os.readlink(path)) if path.is_symlink()
            else ("dir",) if path.is_dir() else ("file", path.read_bytes())
        )
        for path in root.rglob("*")
    }


@pytest.fixture
def workspace(tmp_path):
    root = tmp_path / "unrelated working directory"
    root.mkdir()
    (root / "empty aliases.yaml").write_text("entries: []\n")
    source = root / "incoming catalogue.xml"
    source.write_bytes(FEED)
    return root, source


@pytest.mark.parametrize("placement", ["same", "symlink", "hardlink", "inside", "via-parent"])
def test_a1_refused_alias_leaves_entire_workspace_unchanged(workspace, placement):
    root, source = workspace
    previous = root / "previous index"
    published(invoke(root, source, previous), previous)
    if placement == "same":
        output = source
    elif placement in {"symlink", "hardlink"}:
        output = root / "alias destination"
        if placement == "symlink":
            output.symlink_to(source.name)
        else:
            output.hardlink_to(source)
        assert output.samefile(source)
    else:
        directory = root / "occupied destination"
        directory.mkdir()
        nested = directory / "products.json"
        nested.hardlink_to(source)
        assert nested.samefile(source)
        output = directory
        source = nested
        if placement == "via-parent":
            parent_alias = root / "directory alias"
            parent_alias.symlink_to(directory.name, target_is_directory=True)
            source = parent_alias / nested.name
    before = snapshot(root)
    identity = source.stat().st_ino
    result = invoke(root, source, output)
    assert result.returncode == 1
    assert result.stdout == ""
    assert (
        "Output must be a real directory" if placement in {"same", "symlink", "hardlink"}
        else "Output is nonempty and not a managed index"
    ) in result.stderr
    assert snapshot(root) == before
    assert source.read_bytes() == FEED and source.stat().st_ino == identity
    usable(previous)


@pytest.mark.parametrize("source_link", ["direct", "symlink", "hardlink"])
def test_a1_source_inside_managed_output_survives_rebuild(workspace, source_link):
    root, original = workspace
    output = root / "published index"
    published(invoke(root, original, output), output)
    old_generation = (output / ".current").resolve(strict=True)
    old_bytes = {name: (old_generation / name).read_bytes() for name in FILES}
    source = output / "retained source.xml"
    if source_link == "direct":
        source.write_bytes(FEED)
    elif source_link == "symlink":
        source.symlink_to(Path("..") / original.name)
    else:
        source.hardlink_to(original)
    identity = source.stat().st_ino
    published(invoke(root, source, output), output)
    assert (output / ".current").resolve() != old_generation
    assert source.read_bytes() == original.read_bytes() == FEED
    assert source.stat().st_ino == identity
    assert {name: (old_generation / name).read_bytes() for name in FILES} == old_bytes
    usable(old_generation)


@pytest.mark.parametrize("destination_link", ["directory", "parent"])
def test_a1_destination_symlink_preserves_existing_generation(workspace, destination_link):
    root, source = workspace
    parent = root / "storage"
    parent.mkdir()
    previous = parent / "published"
    published(invoke(root, source, previous), previous)
    alias = root / "storage alias"
    alias.symlink_to(parent.name, target_is_directory=True)
    output = alias / previous.name
    if destination_link == "directory":
        output = root / "published alias"
        output.symlink_to(previous.relative_to(root), target_is_directory=True)
    before = snapshot(root)
    old_generation = (previous / ".current").resolve(strict=True)
    old_bytes = {name: (old_generation / name).read_bytes() for name in FILES}
    result = invoke(root, source, output)
    if destination_link == "directory":
        assert result.returncode == 1
        assert "Output must be a real directory" in result.stderr
        assert result.stdout == ""
        assert snapshot(root) == before
    else:
        published(result, output)
        assert (previous / ".current").resolve() != old_generation
    assert source.read_bytes() == FEED
    assert {name: (old_generation / name).read_bytes() for name in FILES} == old_bytes
    usable(previous)
    usable(old_generation)


@pytest.mark.parametrize("source_link", ["symlink", "hardlink"])
def test_a1_unmanaged_destination_contains_input_alias(workspace, source_link):
    root, original = workspace
    output = root / "unmanaged"
    output.mkdir()
    source = output / "search.sqlite3"
    if source_link == "symlink":
        source.symlink_to(Path("..") / original.name)
    else:
        source.hardlink_to(original)
    assert source.samefile(original)
    before = snapshot(root)
    result = invoke(root, original, output)
    assert result.returncode == 1
    assert "Output is nonempty and not a managed index" in result.stderr
    assert result.stdout == ""
    assert snapshot(root) == before
    assert original.read_bytes() == source.read_bytes() == FEED
