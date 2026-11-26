"""Real CLI source preservation using copied genuine knowledge and synthetic links."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest
import yaml

from search.explore_knowledge import FILES, explore

ROOT = Path(__file__).resolve().parents[1]
SENTINEL = b"synthetic existing output: keep these bytes\n"


@pytest.fixture
def knowledge(tmp_path):
    directory = tmp_path / "Знания № 13 — 東京 с пробелами"
    shutil.copytree(ROOT / "knowledge", directory)
    return directory


def hashes(directory):
    return {name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in FILES}


def cli(directory, output, json_output=None):
    command = [
        sys.executable, "-m", "search.explore_knowledge", "--knowledge-dir", str(directory),
        "--output", str(output), "--query", "WEBINAR", "--type", "former_name",
    ]
    if json_output is not None:
        command.extend(["--json-output", str(json_output)])
    return subprocess.run(
        command, cwd=directory.parent, capture_output=True, text=True, check=False, timeout=30,
    )


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("link", ["direct", "symlink", "hardlink"])
@pytest.mark.parametrize("destination", ["html", "json"])
@pytest.mark.parametrize("peer_exists", [False, True])
def test_a1_source_alias_rejected_before_either_write(
    tmp_path, knowledge, name, link, destination, peer_exists,
):
    before = hashes(knowledge)
    source = knowledge / name
    alias = tmp_path / "別名 назначения с пробелами"
    if link == "direct":
        alias = source
    elif link == "symlink":
        alias.symlink_to(source)
    else:
        os.link(source, alias)
    peer = tmp_path / "другой результат.json"
    if peer_exists:
        peer.write_bytes(SENTINEL)
    output, json_output = (alias, peer) if destination == "html" else (peer, alias)

    result = cli(knowledge, output, json_output)

    assert result.returncode == 2, (result.stdout, result.stderr)
    assert result.stdout == ""
    assert "Knowledge export failed:" in result.stderr
    assert "output" in result.stderr and "knowledge input" in result.stderr
    assert str(source) in result.stderr and str(alias) in result.stderr
    assert hashes(knowledge) == before
    assert alias.read_bytes() == source.read_bytes()
    if peer_exists:
        assert peer.read_bytes() == SENTINEL
    else:
        assert not peer.exists()


@pytest.mark.parametrize("name", FILES)
def test_a1_html_only_hardlink_to_symlinked_consumed_source(tmp_path, knowledge, name):
    source = knowledge / name
    actual = tmp_path / f"実際の入力 {name}"
    source.rename(actual)
    source.symlink_to(actual)
    before = hashes(knowledge)
    output = tmp_path / "hardlink.html"
    os.link(actual, output)

    result = cli(knowledge, output)

    assert result.returncode == 2, (result.stdout, result.stderr)
    assert "knowledge input" in result.stderr
    assert hashes(knowledge) == before
    assert output.read_bytes() == actual.read_bytes()


@pytest.mark.parametrize("link,exists", [
    ("direct", False), ("direct", True), ("symlink", False), ("symlink", True),
    ("hardlink", True), ("parent_symlink", False), ("parent_symlink", True),
    ("normalized", False), ("normalized", True),
])
def test_a2_output_aliases_rejected_without_mutation(tmp_path, knowledge, link, exists):
    before = hashes(knowledge)
    output = tmp_path / "экспорт final.html"
    if exists:
        output.write_bytes(SENTINEL)
    alias = tmp_path / "второй результат.json"
    if link == "direct":
        alias = output
    elif link == "symlink":
        alias.symlink_to(output)
    elif link == "hardlink":
        os.link(output, alias)
    elif link == "parent_symlink":
        parent = tmp_path / "目录 ссылка"
        parent.symlink_to(tmp_path, target_is_directory=True)
        alias = parent / output.name
    else:
        child = tmp_path / "подкаталог"
        child.mkdir()
        alias = child / ".." / output.name

    result = cli(knowledge, output, alias)

    assert result.returncode == 2, (result.stdout, result.stderr)
    assert result.stdout == ""
    assert "output paths must be distinct" in result.stderr
    assert hashes(knowledge) == before
    if exists:
        assert output.read_bytes() == alias.read_bytes() == SENTINEL
    else:
        assert not output.exists()
        assert not alias.exists()


class JsonBlocks(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.blocks = []
        self.current = None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "pre":
            self.blocks.append(json.loads("".join(self.current)))
            self.current = None


@pytest.mark.parametrize("destinations", ["missing", "existing", "symlinks", "dangling_symlinks"])
def test_a2_separate_outputs_preserve_original_records_api_and_source_hashes(
    tmp_path, knowledge, destinations,
):
    before = hashes(knowledge)
    expected = []
    for name in FILES:
        data = yaml.safe_load((knowledge / name).read_text(encoding="utf-8"))
        for collection in ("entries", "unavailable_source_alternatives"):
            expected.extend(
                row for row in data.get(collection, [])
                if row["type"] == "former_name" and "webinar" in json.dumps(
                    row, ensure_ascii=False, sort_keys=True,
                ).casefold()
            )
    templates = yaml.safe_load((knowledge / "relations.yaml").read_text(encoding="utf-8"))[
        "task_templates"
    ]
    html_dir, json_dir = tmp_path / "HTML 出力", tmp_path / "JSON результаты"
    html_dir.mkdir()
    json_dir.mkdir()
    output, json_output = html_dir / "выдача.html", json_dir / "история.json"
    if destinations in {"existing", "symlinks"}:
        output.write_bytes(SENTINEL)
        json_output.write_bytes(SENTINEL)
    if destinations in {"symlinks", "dangling_symlinks"}:
        html_link, json_link = tmp_path / "ссылка.html", tmp_path / "ссылка.json"
        html_link.symlink_to(output)
        json_link.symlink_to(json_output)
        output, json_output = html_link, json_link

    result = cli(knowledge, output, json_output)

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    report = json.loads(json_output.read_text(encoding="utf-8"))
    assert [entry["record"] for entry in report["entries"]] == expected
    assert expected and all(row["direction"] == "source_to_target" for row in expected)
    assert report["inputs"] == [{"path": name, "sha256": before[name]} for name in FILES]
    assert report["task_templates"] == templates
    assert report == explore(knowledge, query="WEBINAR", relation_type="former_name")
    blocks = JsonBlocks(output.read_text(encoding="utf-8")).blocks
    assert len(blocks) == len(expected) + len(templates) + 1
    assert all(row in blocks for row in expected + templates)
    assert report["inputs"] in blocks
    assert hashes(knowledge) == before
    if destinations in {"symlinks", "dangling_symlinks"}:
        assert output.is_symlink() and json_output.is_symlink()
