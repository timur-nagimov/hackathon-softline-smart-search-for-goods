"""Public CLI checks using the genuine feed fixture and isolated asset roots."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "tests/fixtures/feed_sample.xml"


def run_build(root, *args):
    return subprocess.run(
        [sys.executable, "-m", "search.build", str(FEED), *map(str, args)],
        env={**os.environ, "SEARCH_PROJECT_ROOT": str(root)},
        capture_output=True,
        text=True,
    )


def published(root, result):
    assert result.returncode == 0, result.stderr
    stats = json.loads(result.stdout)
    output = root / "data/index"
    assert stats == json.loads((output / "metadata.json").read_text())
    assert stats["variants"] == 2263
    assert stats["products"] == len(json.loads((output / "products.json").read_text()))
    return stats, output


def fts_rows(output):
    with sqlite3.connect(output / "search.sqlite3") as db:
        return db.execute("SELECT * FROM products_fts ORDER BY product_key").fetchall()


@pytest.mark.parametrize("directory_exists", [False, True])
def test_a1_missing_default_aliases_are_explicit(tmp_path, directory_exists):
    if directory_exists:
        (tmp_path / "knowledge").mkdir()
    stats, output = published(tmp_path, run_build(tmp_path))
    assert stats["knowledge"] == {
        "path": str(tmp_path / "knowledge/aliases.yaml"),
        "status": "missing",
        "aliases_available": False,
        "alias_count": 0,
        "indexed_alias_count": 0,
    }
    assert all(row[3] == "" for row in fts_rows(output))


def test_a1_explicit_missing_alias_path_is_reported(tmp_path):
    missing = tmp_path / "uninstalled/custom.yaml"
    stats, _ = published(tmp_path, run_build(tmp_path, "--aliases", missing))
    assert stats["knowledge"]["path"] == str(missing)
    assert stats["knowledge"]["status"] == "missing"
    assert stats["knowledge"]["aliases_available"] is False


@pytest.mark.parametrize("document", [{"schema_version": 1, "entries": []}, {"entries": []}])
def test_a1_intentionally_empty_aliases_differ_from_missing(tmp_path, document):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "aliases.yaml").write_text(yaml.safe_dump(document))
    stats, output = published(tmp_path, run_build(tmp_path))
    assert stats["knowledge"]["status"] == "empty"
    assert stats["knowledge"]["aliases_available"] is False
    assert stats["knowledge"]["alias_count"] == 0
    assert stats["knowledge"]["indexed_alias_count"] == 0
    assert all(row[3] == "" for row in fts_rows(output))


def test_a2_valid_root_preserves_catalog_and_alias_content(tmp_path):
    control = tmp_path / "control"
    baseline, output = published(control, run_build(ROOT, "--output", control / "data/index"))
    isolated = tmp_path / "isolated"
    (isolated / "knowledge").mkdir(parents=True)
    shutil.copyfile(ROOT / "knowledge/aliases.yaml", isolated / "knowledge/aliases.yaml")
    stats, copied = published(isolated, run_build(isolated))
    assert (copied / "products.json").read_bytes() == (output / "products.json").read_bytes()
    assert fts_rows(copied) == fts_rows(output)
    assert stats["products"] == baseline["products"]
    assert stats["variants"] == baseline["variants"]
    diagnostics = stats["knowledge"]
    assert diagnostics["status"] == "loaded"
    assert diagnostics["aliases_available"] is True
    records = yaml.safe_load((ROOT / "knowledge/aliases.yaml").read_text())["entries"]
    eligible = [
        row
        for row in records
        if row["type"] in {"alias", "slang", "former_name"} and row["evidence_status"] != "proposed"
    ]
    assert diagnostics["alias_count"] == len(eligible) > 0
    association_count = 0
    for row in fts_rows(copied):
        expected = [
            alias["source"]
            for target in (row[0], f"vendor:{row[2]}")
            for alias in eligible
            if alias["target"] == target
        ]
        assert row[3] == " ".join(expected)
        association_count += len(expected)
    assert diagnostics["indexed_alias_count"] == association_count > 0
    assert any("astra linux" in row[3] for row in fts_rows(copied))


def legacy_entry(**changes):
    """Synthetic alias evidence; no claim of external verification."""
    return {
        "type": "alias",
        "direction": "source_to_target",
        "source": "RemoteBanana",
        "target": "group:306539",
        "source_url": "catalog",
        "verified_on": "2026-11-26",
        "verified_by": "synthetic-test",
        **changes,
    }


def test_a2_legacy_and_ineligible_records_remain_supported(tmp_path):
    aliases = tmp_path / "legacy.yaml"
    aliases.write_text(yaml.safe_dump({"entries": [legacy_entry()]}))
    stats, output = published(tmp_path, run_build(tmp_path, "--aliases", aliases))
    assert stats["knowledge"]["alias_count"] == 1
    assert stats["knowledge"]["indexed_alias_count"] == 1
    assert [row[0] for row in fts_rows(output) if row[3]] == ["group:306539"]
    aliases.write_text(yaml.safe_dump({"entries": [legacy_entry(evidence_status="proposed")]}))
    stats, output = published(tmp_path, run_build(tmp_path, "--aliases", aliases))
    assert stats["knowledge"]["status"] == "loaded"
    assert stats["knowledge"]["alias_count"] == 0
    assert stats["knowledge"]["aliases_available"] is False
    assert all(row[3] == "" for row in fts_rows(output))


@pytest.mark.parametrize(
    ("document", "error"),
    [
        ("", "expected a knowledge mapping"),
        ("[]", "expected a knowledge mapping"),
        ("entries: {}", "entries must be a list"),
        ("entries: [null]", "incomplete sourced knowledge entry"),
        ("entries: [{type: alias}]", "incomplete sourced knowledge entry"),
        (yaml.safe_dump({"entries": [legacy_entry(source="")]}), "nonempty strings"),
        (yaml.safe_dump({"entries": [legacy_entry(direction="reverse")]}), "unsupported relation"),
        (yaml.safe_dump({"entries": [legacy_entry(target="untyped")]}), "untyped target"),
        (
            yaml.safe_dump({"entries": [legacy_entry(verified_on="tomorrow")]}),
            "invalid verified_on",
        ),
        ("schema_version: 2\nentries: []", "expected schema_version 1"),
        (yaml.safe_dump({"schema_version": 1, "entries": [legacy_entry()]}), "incomplete sourced"),
        ("entries: [", "ParserError"),
    ],
)
def test_a2_malformed_supplied_knowledge_preserves_generation(tmp_path, document, error):
    _, output = published(tmp_path, run_build(tmp_path))
    generation = (output / ".current").resolve()
    before = {
        name: (output / name).read_bytes()
        for name in ("products.json", "search.sqlite3", "metadata.json")
    }
    aliases = tmp_path / "supplied.yaml"
    aliases.write_text(document)
    entries = set(tmp_path.iterdir())
    result = run_build(tmp_path, "--aliases", aliases)
    assert result.returncode != 0
    assert result.stdout == ""
    assert error in result.stderr
    assert str(aliases) in result.stderr
    assert (output / ".current").resolve() == generation
    assert set(tmp_path.iterdir()) == entries
    assert all((output / name).read_bytes() == content for name, content in before.items())


def test_a2_malformed_default_knowledge_does_not_publish(tmp_path):
    (tmp_path / "knowledge").mkdir()
    aliases = tmp_path / "knowledge/aliases.yaml"
    aliases.write_text("schema_version: 1\nentries: invalid")
    result = run_build(tmp_path)
    assert result.returncode != 0
    assert str(aliases) in result.stderr
    assert "entries must be a list" in result.stderr
    assert not (tmp_path / "data/index/.current").exists()
