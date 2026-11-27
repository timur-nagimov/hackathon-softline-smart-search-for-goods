"""The printed demo follows the maintained pitch, including root overrides."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import search
from search.api import create_app
from search.demo import main, scenario_guide
from search.feed import parse_feed

REPO = Path(__file__).resolve().parents[1]


def pitch_queries(text):
    # Independently read only the query column of timed presentation rows.
    return [
        query
        for line in text.splitlines()
        if re.match(r"\| \d+:\d+", line)
        for query in re.findall(r"`([^`]+)`", line.split("|")[2])
    ]


@pytest.mark.parametrize("changed", [False, True])
def test_smoke_prints_pitch_queries_in_order(tmp_path, changed):
    root = tmp_path / "project with spaces"
    for asset in ("knowledge", "web"):
        shutil.copytree(REPO / asset, root / asset)
    fixture = root / "tests/fixtures/feed_sample.xml"
    fixture.parent.mkdir(parents=True)
    shutil.copyfile(REPO / "tests/fixtures/feed_sample.xml", fixture)
    pitch = (REPO / "docs/pitch.md").read_text(encoding="utf-8")
    original = pitch_queries(pitch)
    assert len(original) == 15
    if changed:
        # A new phrase absent from both code and landing-page assets.
        pitch = pitch.replace(f"`{original[-1]}`", "`подбор офиса для 17 сотрудников Ω`")
    (root / "docs").mkdir()
    (root / "docs/pitch.md").write_text(pitch, encoding="utf-8")
    env = {**os.environ, "SEARCH_PROJECT_ROOT": str(root)}
    for name in ("SEARCH_INDEX_DIR", "SEARCH_BASELINE_DIR"):
        env.pop(name, None)
    result = subprocess.run(
        ["bash", str(REPO / "scripts/demo.sh"), "--smoke"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    guide, landing = result.stdout.split("HTTP/1.1 200 OK", 1)
    assert pitch_queries(guide) == pitch_queries(pitch)
    assert landing.count("<!doctype html>") == 1
    assert "GET /search?q=сервер: 200" in landing
    assert "GET /suggest?q=аст: 200" in landing
    if changed:
        assert original[-1] not in guide


def test_smoke_never_starts_server(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("smoke must not start a server or bind a socket")

    monkeypatch.setattr(search, "PROJECT_ROOT", REPO)
    products = parse_feed(REPO / "tests/fixtures/feed_sample.xml")
    monkeypatch.setattr("search.demo.create_app", lambda: create_app(products=products))
    monkeypatch.setattr("search.demo.uvicorn.run", forbidden)
    monkeypatch.setattr("socket.socket.bind", forbidden)
    main(["--smoke"])
    assert capsys.readouterr().out.count("HTTP/1.1 200 OK") == 1


def test_guide_reads_each_time_and_allows_deployment_without_docs(tmp_path, monkeypatch):
    monkeypatch.setattr(search, "PROJECT_ROOT", tmp_path)
    assert "файл отсутствует" in scenario_guide()
    pitch = tmp_path / "docs/pitch.md"
    pitch.parent.mkdir()
    pitch.write_text(
        "## Сценарий на пять минут\n`новый запрос`\n## Далее\nскрыто", encoding="utf-8"
    )
    assert "`новый запрос`" in scenario_guide()
    assert "скрыто" not in scenario_guide()
    pitch.write_text("## Сценарий на пять минут\n`ещё запрос`", encoding="utf-8")
    assert "`ещё запрос`" in scenario_guide()
