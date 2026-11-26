"""A1/A2: real CLI exports and explicitly synthetic hostile evidence."""

import hashlib
import json
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest
import yaml

from search.explore_knowledge import FILES, TYPES, explore

ROOT = Path(__file__).resolve().parents[1]


def run_cli(tmp_path, *extra, knowledge_dir=None):
    return subprocess.run(
        [sys.executable, "-m", "search.explore_knowledge", "--knowledge-dir",
         str(knowledge_dir or ROOT / "knowledge"), "--output", str(tmp_path / "browse.html"),
         "--json-output", str(tmp_path / "browse.json"), *extra],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )


def read_report(tmp_path):
    return json.loads((tmp_path / "browse.json").read_text(encoding="utf-8"))


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.text = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


def test_a1_committed_cli_retains_original_records_hashes_and_groups(tmp_path):
    result = run_cli(tmp_path)
    assert result.returncode == 0, result.stderr
    report = read_report(tmp_path)
    assert report["schema_version"] == 1
    assert report["matched_entries"] == report["total_entries"] == len(report["entries"])
    assert report["inputs"] == [
        {"path": name,
         "sha256": hashlib.sha256((ROOT / "knowledge" / name).read_bytes()).hexdigest()}
        for name in FILES
    ]
    expected = []
    for name in FILES:
        data = yaml.safe_load((ROOT / "knowledge" / name).read_text())
        expected.extend(data["entries"])
        expected.extend(data.get("unavailable_source_alternatives", []))
    assert [e["record"] for e in report["entries"]] == expected
    page_text = (tmp_path / "browse.html").read_text()
    page = Page(page_text)
    text = " ".join(page.text)
    for kind in TYPES:
        assert any(tag == "h2" for tag, _ in page.tags)
        assert f"{kind} (" in text
    rows = {e["record"]["id"]: e["record"] for e in report["entries"]}
    rename = rows["webinar-history-1"]
    assert (rename["source"], rename["target"], rename["type"], rename["effective_on"]) == (
        "Webinar", "vendor:МТС Линк", "former_name", "2023-10-19"
    )
    assert "retain historical SKU names" in text
    for key in ("webinar-history-1", "office_myoffice", "astra_myoffice", "kaspersky-successor"):
        row = rows[key]
        for field in ("direction", "verified_by", "source_url", "verified_on", "evidence_status"):
            assert row[field] in text
        assert row.get("note", row.get("caveat")) in text
    assert rows["astra_myoffice"]["type"] == "complements"
    assert rows["astra_myoffice"]["compatibility_badge_eligible"] is False
    assert rows["office_myoffice"]["type"] == "alternative"
    assert rows["kaspersky-successor"]["type"] == "successor"
    assert report["task_templates"] == yaml.safe_load(
        (ROOT / "knowledge/relations.yaml").read_text()
    )["task_templates"]
    assert "Task templates (unfiltered planning metadata)" in text
    assert not {tag for tag, _ in page.tags} & {"script", "iframe", "link", "img"}
    assert '<meta name="viewport"' in page_text
    assert "@media" in page_text
    original = (tmp_path / "browse.json").read_bytes()
    original_page = (tmp_path / "browse.html").read_bytes()
    assert run_cli(tmp_path).returncode == 0
    assert (tmp_path / "browse.json").read_bytes() == original
    assert (tmp_path / "browse.html").read_bytes() == original_page


def test_a1_filters_are_textual_and_preserve_direction(tmp_path):
    assert run_cli(tmp_path, "--query", "WEBINAR", "--type", "former_name").returncode == 0
    report = read_report(tmp_path)
    assert report["filter"] == {
        "query": "WEBINAR", "type": "former_name", "mode": "casefold_json_substring"
    }
    assert report["matched_entries"] == 3
    assert report["total_entries"] > 3
    assert all(e["record"]["type"] == "former_name" for e in report["entries"])
    assert all(e["record"]["direction"] == "source_to_target" for e in report["entries"])
    assert run_cli(tmp_path, "--query", "фыекф").returncode == 0
    assert read_report(tmp_path)["matched_entries"] == 0  # No layout correction or expansion.


def test_a2_empty_filter_has_actual_counts_and_does_not_inherit_success(tmp_path):
    assert run_cli(tmp_path).returncode == 0
    total = read_report(tmp_path)["total_entries"]
    query = 'nonexistent <script>alert("query")</script>'
    result = run_cli(tmp_path, "--query", query, "--type", "compatible_with")
    assert result.returncode == 0, result.stderr
    report = read_report(tmp_path)
    assert report["entries"] == []
    assert report["total_entries"] == total
    assert report["matched_entries"] == 0
    assert report["filter"]["query"] == query
    assert f"No matches; matched 0 of {total}" in result.stdout
    page = Page((tmp_path / "browse.html").read_text())
    assert "No matches / Нет совпадений." in " ".join(page.text)
    assert "script" not in {tag for tag, _ in page.tags}


@pytest.fixture
def synthetic(tmp_path):
    """Explicitly synthetic records, never catalogue or source observations."""
    directory = tmp_path / "synthetic-knowledge"
    directory.mkdir()
    row = {
        "id": "synthetic", "source": "Synthetic input", "target": "family:Synthetic target",
        "type": "alias", "direction": "source_to_target", "source_url": "https://example.org/",
        "verified_on": "2026-11-01", "verified_by": "synthetic test",
        "evidence_status": "synthetic", "scope": "Synthetic scope", "note": "Synthetic note",
    }
    for name, rows in (("aliases.yaml", [row]), ("intents.yaml", []), ("relations.yaml", [])):
        (directory / name).write_text(yaml.safe_dump({"schema_version": 1, "entries": rows}))
    return directory, row


def test_a1_a2_hostile_fields_and_compatibility_remain_inert_original_evidence(tmp_path, synthetic):
    directory, row = synthetic
    hostile = '<script>alert("x")</script><img src=x onerror=alert(1)>'
    row.update(source=hostile, source_url="javascript:alert(1)", scope=hostile, note=hostile)
    (directory / "aliases.yaml").write_text(yaml.safe_dump({"schema_version": 1, "entries": [row]}))
    compatibility = {
        **row, "id": "synthetic-compatibility", "type": "compatible_with",
        "reason": hostile, "caveat": "Synthetic unverified; check exact configuration",
        "compatibility_badge_eligible": False,
    }
    (directory / "relations.yaml").write_text(yaml.safe_dump({
        "schema_version": 1, "entries": [compatibility],
        "task_templates": [{"id": hostile, "reason": hostile, "entry_ids": ["synthetic"]}],
    }))
    result = run_cli(tmp_path, knowledge_dir=directory)
    assert result.returncode == 0, result.stderr
    report = read_report(tmp_path)
    assert [e["record"] for e in report["entries"]] == [row, compatibility]
    page = Page((tmp_path / "browse.html").read_text())
    assert hostile in " ".join(page.text)
    assert "compatible_with (1)" in " ".join(page.text)
    assert not {tag for tag, _ in page.tags} & {"script", "img", "iframe"}
    assert not any("href" in attrs for _, attrs in page.tags)
    assert not any(key.startswith("on") for _, attrs in page.tags for key in attrs)


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("corruption", [None, "[broken", "[]", "schema_version: 2\nentries: []"])
def test_a2_missing_or_corrupt_knowledge_is_cli_failure(tmp_path, synthetic, name, corruption):
    directory, _ = synthetic
    if corruption is None:
        (directory / name).unlink()
    else:
        (directory / name).write_text(corruption)
    result = run_cli(tmp_path, knowledge_dir=directory)
    assert result.returncode != 0
    assert "Knowledge export failed:" in result.stderr
    assert not (tmp_path / "browse.html").exists()
    assert not (tmp_path / "browse.json").exists()


@pytest.mark.parametrize(
    "collection", ["entries", "unavailable_source_alternatives", "task_templates"]
)
@pytest.mark.parametrize("rows", ["not a list", ["not an object"]])
def test_a2_invalid_relation_collections_fail(tmp_path, synthetic, collection, rows):
    directory, _ = synthetic
    data = {"schema_version": 1, "entries": [], collection: rows}
    (directory / "relations.yaml").write_text(yaml.safe_dump(data))
    result = run_cli(tmp_path, knowledge_dir=directory)
    assert result.returncode == 2
    assert collection in result.stderr


def test_a2_incomplete_relation_evidence_and_empty_input_fail(tmp_path, synthetic):
    directory, _ = synthetic
    (directory / "relations.yaml").write_text(yaml.safe_dump({
        "schema_version": 1, "entries": [{"type": "complements"}],
    }))
    assert run_cli(tmp_path, knowledge_dir=directory).returncode == 2
    for name in FILES:
        (directory / name).write_text("schema_version: 1\nentries: []\n")
    result = run_cli(tmp_path, knowledge_dir=directory)
    assert result.returncode == 2
    assert "no directed entries" in result.stderr


def test_inputs_cannot_be_overwritten_and_mutable_exports_are_independent(tmp_path, synthetic):
    directory, _ = synthetic
    original = (directory / "aliases.yaml").read_bytes()
    result = run_cli(tmp_path, "--output", str(directory / "aliases.yaml"), knowledge_dir=directory)
    assert result.returncode == 2
    assert (directory / "aliases.yaml").read_bytes() == original
    report = explore(directory)
    report["entries"][0]["record"]["scope"] = "edited"
    assert explore(directory)["entries"][0]["record"]["scope"] == "Synthetic scope"


def test_invalid_extra_fields_cannot_hide_behind_type_filter(tmp_path, synthetic):
    directory, row = synthetic
    row["extra"] = {"nested": float("nan")}
    (directory / "aliases.yaml").write_text(yaml.safe_dump({"schema_version": 1, "entries": [row]}))
    result = run_cli(tmp_path, "--type", "complements", knowledge_dir=directory)
    assert result.returncode == 2
    assert "Knowledge export failed" in result.stderr


def test_changing_inputs_fail_instead_of_attaching_wrong_hash(synthetic, monkeypatch):
    from search import explore_knowledge

    directory, _ = synthetic
    original_reader = explore_knowledge.load_relations

    def changing_reader(path):
        data = original_reader(path)
        with (directory / "relations.yaml").open("a") as stream:
            stream.write("\n# synthetic concurrent change\n")
        return data

    monkeypatch.setattr(explore_knowledge, "load_relations", changing_reader)
    with pytest.raises(ValueError, match="knowledge changed while reading"):
        explore(directory)
