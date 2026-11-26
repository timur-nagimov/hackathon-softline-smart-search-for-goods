"""Real fixture benchmarks; byte provenance checks make no latency claims."""

import hashlib
import json
import os
import shutil
import subprocess
import sys

import pytest
import yaml

import search.bench as bench
from search import PROJECT_ROOT
from search.build import build_index


def digest(path):
    # Independent of the benchmark's streaming hash helper.
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_bench(index, knowledge, *, package=None):
    env = os.environ.copy()
    if package:
        env["PYTHONPATH"] = str(package)
    return subprocess.run(
        [
            sys.executable, "-m", "search.bench", "--index", str(index),
            "--knowledge-dir", str(knowledge), "--iterations", "2", "--warmup", "1",
        ],
        cwd=index.parent,
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def inputs(tmp_path):
    knowledge = tmp_path / "knowledge"
    shutil.copytree(PROJECT_ROOT / "knowledge", knowledge)
    index = tmp_path / "index"
    build_index(
        PROJECT_ROOT / "tests/fixtures/feed_sample.xml", index,
        aliases_path=knowledge / "aliases.yaml",
    )
    return index, knowledge


def check_samples(report):
    for component in ("suggest", "search"):
        result = report[component]
        assert result["status"] == "measured"
        queries = report["config"][f"{component}_queries"]
        assert result["samples"] == 2 * len(queries)
        samples = []
        for query in queries:
            row = result["per_query"][query]
            assert row["samples"] == len(row["samples_ms"]) == 2
            assert bench._stats(row["samples_ms"]) == {
                key: value for key, value in row.items() if key != "samples_ms"
            }
            samples.extend(row["samples_ms"])
        assert bench._stats(samples) == {key: result[key] for key in bench._stats(samples)}
        assert result["cold_first_call_ms"] >= 0


def test_a1_built_fixture_cli_hashes_and_samples(inputs):
    index, knowledge = inputs
    before = {p: digest(p) for p in index.iterdir() if p.is_file()}
    process = run_bench(index, knowledge)
    assert process.returncode == 0, process.stderr
    report = json.loads(process.stdout)
    assert report["catalogue"]["products"] > 4
    assert report["catalogue"]["variants"] == 2263
    assert report["catalogue"]["sha256"] == digest(index / "products.json")
    assert report["catalogue"]["sqlite"] == {
        "path": str((index / "search.sqlite3").resolve()),
        "status": "present",
        "sha256": digest(index / "search.sqlite3"),
    }
    # Independent expected names prevent silent dependency omissions.
    modules = {
        "__init__.py", "bench.py", "build.py", "catalog_audit.py", "feed.py",
        "knowledge.py", "models.py", "normalize.py", "rank.py", "suggest.py",
        "understand.py", "recommend.py", "badges.py",
    }
    assert set(report["implementation_sha256"]) == modules
    for name in modules:
        assert report["implementation_sha256"][name] == digest(PROJECT_ROOT / "src/search" / name)
    names = {"aliases.yaml", "intents.yaml", "relations.yaml", "promos.json", "prices.json"}
    assert set(report["knowledge_sha256"]) == names
    for name in names:
        assert report["knowledge_sha256"][name] == digest(knowledge / name)
    check_samples(report)
    assert before == {p: digest(p) for p in before}


def test_a2_isolated_semantic_dependency_changes(inputs, tmp_path):
    index, knowledge = inputs
    copied_src = tmp_path / "src"
    shutil.copytree(PROJECT_ROOT / "src/search", copied_src / "search")
    first = run_bench(index, knowledge, package=copied_src)
    assert first.returncode == 0, first.stderr
    original = json.loads(first.stdout)
    relation = knowledge / "relations.yaml"
    data = yaml.safe_load(relation.read_text())
    data["entries"][0]["reason"] += " Isolated provenance regression observation."
    relation.write_text(yaml.safe_dump(data, allow_unicode=True))
    second = run_bench(index, knowledge, package=copied_src)
    assert second.returncode == 0, second.stderr
    changed_knowledge = json.loads(second.stdout)
    assert changed_knowledge["knowledge_sha256"]["relations.yaml"] == digest(relation)
    assert {
        name for name, value in original["knowledge_sha256"].items()
        if changed_knowledge["knowledge_sha256"][name] != value
    } == {"relations.yaml"}
    assert changed_knowledge["implementation_sha256"] == original["implementation_sha256"]
    normalize = copied_src / "search/normalize.py"
    normalize.write_text(normalize.read_text() + "\n# Isolated provenance regression marker.\n")
    third = run_bench(index, knowledge, package=copied_src)
    assert third.returncode == 0, third.stderr
    changed_module = json.loads(third.stdout)
    assert changed_module["implementation_sha256"]["normalize.py"] == digest(normalize)
    assert {
        name for name, value in changed_knowledge["implementation_sha256"].items()
        if changed_module["implementation_sha256"][name] != value
    } == {"normalize.py"}
    assert changed_module["knowledge_sha256"] == changed_knowledge["knowledge_sha256"]
    assert original["catalogue"] == changed_knowledge["catalogue"] == changed_module["catalogue"]


def test_a2_json_only_and_absent_optional_knowledge(inputs, tmp_path):
    built, _ = inputs
    index = tmp_path / "json-only"
    index.mkdir()
    shutil.copyfile(built / "products.json", index / "products.json")
    knowledge = tmp_path / "empty-knowledge"
    knowledge.mkdir()
    process = run_bench(index / "products.json", knowledge)
    assert process.returncode == 0, process.stderr
    report = json.loads(process.stdout)
    assert report["catalogue"]["sqlite"] == {
        "path": str(index / "search.sqlite3"), "status": "absent", "sha256": None,
    }
    assert report["knowledge_sha256"] == dict.fromkeys(bench.KNOWLEDGE_FILES)
    assert sorted(p.name for p in index.iterdir()) == ["products.json"]
    check_samples(report)


@pytest.mark.parametrize("payload", ["[]", "{}", "[null]", "invalid json"])
def test_a2_empty_or_invalid_catalogue_is_non_success(tmp_path, payload):
    index = tmp_path / "products.json"
    index.write_text(payload)
    process = run_bench(index, PROJECT_ROOT / "knowledge")
    assert process.returncode != 0
    assert not process.stdout
    assert "invalid index" in process.stderr
    assert not (tmp_path / "search.sqlite3").exists()
