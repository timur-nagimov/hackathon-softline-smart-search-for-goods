"""Synthetic replay plans over a copied, real fixture-built index; no full-feed claims."""

import gzip
import json
import shutil
import subprocess
import sys

import pytest

from search import project_path
from search.build import build_index
from search.replay_name_sample import ARCHIVE, CANONICAL, digest, read, replay, write


@pytest.fixture(scope="module")
def producer(tmp_path_factory):
    root = tmp_path_factory.mktemp("producer")
    feed = root / "feed.xml"
    shutil.copyfile(project_path("tests/fixtures/feed_sample.xml"), feed)
    build_index(feed, root / "index")
    generation = (root / "index/.current").resolve(strict=True)
    expected = {"feed.xml": digest(feed)}
    expected.update({"index/" + name: digest(generation / name) for name in CANONICAL})
    return feed, generation, expected


@pytest.fixture
def local(tmp_path, producer):
    feed, generation, expected = producer
    # Expectations are recorded at the producer before copying, not inferred from the copy.
    write(tmp_path / "expected.json", expected)
    local = tmp_path / "consumer with spaces"
    local.mkdir()
    shutil.copyfile(feed, local / "feed.xml")
    shutil.copytree(generation, local / "index", symlinks=False)
    products = sorted(read(local / "index/products.json"), key=lambda p: p["product_key"])
    plan = {
        "synthetic": True, "index": "/unavailable/author/workspace/index",
        "offsets": [0, 10], "limit": 2, "population": len(products), "selected": 4,
        "order": "product_key ascending (lexicographic)",
        "code_revision": "synthetic historical revision",
        "verification": {"expected": expected, "catalogue_date": "synthetic test scenario"},
        "names": [{"product_key": p["product_key"], "query": p["name"]}
                  for offset in (0, 10) for p in products[offset:offset + 2]],
    }
    write(tmp_path / "plan.json", plan)
    return local


def run_cli(local, tmp_path, *, output=None):
    cwd = tmp_path / "unrelated cwd"
    cwd.mkdir(exist_ok=True)
    return subprocess.run([
        sys.executable, "-m", "search.replay_name_sample", "--index", str(local / "index"),
        "--feed", str(local / "feed.xml"), "--output", str(output or tmp_path / "replay"),
        "--plan", str(tmp_path / "plan.json"), "--expected", str(tmp_path / "expected.json"),
    ], cwd=cwd, capture_output=True, text=True, timeout=120)


def test_a1_unrelated_cwd_copied_real_index_and_new_observations(local, tmp_path):
    plan_bytes = (tmp_path / "plan.json").read_bytes()
    archived = {p.name: digest(p) for p in ARCHIVE.iterdir() if p.is_file()}
    result = run_cli(local, tmp_path)
    assert result.returncode == 0, result.stderr
    replay = read(tmp_path / "replay/replay.json")
    assert replay["plan"]["sha256"] == digest(tmp_path / "plan.json")
    assert replay["plan"]["historical_verification"]["catalogue_date"] == "synthetic test scenario"
    assert replay["selection"] == {"offsets": [0, 10], "limit": 2,
                                    "population": read(tmp_path / "plan.json")["population"],
                                    "selected": 4}
    assert replay["local_verification"]["index_generation"] == str(local / "index")
    assert replay["local_verification"]["physical_inputs"]["feed.xml"]["path"] == str(
        local / "feed.xml")
    assert (tmp_path / "plan.json").read_bytes() == plan_bytes
    for i, offset in enumerate((0, 10)):
        report = read(tmp_path / f"replay/report-{offset}.json")
        raw = json.loads(gzip.decompress((tmp_path / f"replay/raw-{offset}.json.gz").read_bytes()))
        assert report["status"] == "observed" and report["stable_inputs"]
        assert report["catalogue"]["path"] == str(local / "index")
        assert report["selection"]["offset"] == offset
        assert report["selection"]["count"] == 2
        assert raw["observed_at"] == report["observed_at"] >= replay["started_at"]
        assert raw["provenance"] == report["provenance"]
        assert len(raw["records"]) == 2
        assert all(r["response"]["results"] for r in raw["records"])
        assert [{k: r[k] for k in ("product_key", "query")} for r in raw["records"]] == read(
            tmp_path / "plan.json")["names"][i * 2:i * 2 + 2]
        for name in CANONICAL:
            assert report["provenance"]["before"]["files"]["catalogue"][name]["sha256"] == (
                replay["local_verification"]["expected"]["index/" + name])
        assert report["provenance"]["before"]["files"]["runtime"]["rank.py"]["sha256"] == digest(
            project_path("src/search/rank.py"))
        assert replay["commands"][i]["PYTHONHASHSEED"] == "0"
    assert {p.name: digest(p) for p in ARCHIVE.iterdir() if p.is_file()} == archived


@pytest.mark.parametrize("damage", [
    "missing_index", "missing_fts", "products", "fts", "metadata", "feed", "expected",
    "incomplete_expected", "selection", "counts", "source_binding", "collision", "archive",
])
def test_a2_invalid_inputs_fail_without_new_output_or_overwriting(local, tmp_path, damage):
    output = tmp_path / "replay"
    prior = tmp_path / "prior-output.json"
    prior.write_text("prior observation")
    if damage == "missing_index":
        shutil.rmtree(local / "index")
    elif damage == "missing_fts":
        (local / "index/search.sqlite3").unlink()
    elif damage in {"products", "fts", "metadata", "feed"}:
        path = {"products": "index/products.json", "fts": "index/search.sqlite3",
                "metadata": "index/metadata.json", "feed": "feed.xml"}[damage]
        with (local / path).open("ab") as stream:
            stream.write(b"tampered")
    elif damage in {"expected", "incomplete_expected"}:
        expected = read(tmp_path / "expected.json")
        if damage == "expected":
            expected["index/products.json"] = "0" * 64
        else:
            expected.pop("feed.xml")
        write(tmp_path / "expected.json", expected)
    elif damage in {"selection", "counts"}:
        plan = read(tmp_path / "plan.json")
        if damage == "selection":
            plan["names"][0]["query"] = "synthetic incorrect original name"
        else:
            plan["selected"] += 1
        write(tmp_path / "plan.json", plan)
    elif damage == "source_binding":
        metadata = read(local / "index/metadata.json")
        metadata["source_sha256"] = "0" * 64
        write(local / "index/metadata.json", metadata)
        # Even matching producer-style file hashes cannot conceal a wrong feed binding.
        expected = read(tmp_path / "expected.json")
        expected["index/metadata.json"] = digest(local / "index/metadata.json")
        write(tmp_path / "expected.json", expected)
        plan = read(tmp_path / "plan.json")
        plan["verification"]["expected"] = expected
        write(tmp_path / "plan.json", plan)
    elif damage == "collision":
        output.mkdir()
        (output / "report-0.json").write_text("old report")
    else:
        output = ARCHIVE / "forbidden-new-replay"
    result = run_cli(local, tmp_path, output=output)
    assert result.returncode != 0
    assert "error:" in result.stderr and "Traceback" not in result.stderr
    if damage == "collision":
        assert (output / "report-0.json").read_text() == "old report"
        assert list(output.iterdir()) == [output / "report-0.json"]
    else:
        assert not output.exists()
    assert prior.read_text() == "prior observation"
    assert not list(tmp_path.glob(".name-replay-*"))


def test_a2_default_archive_integrity_and_documented_interface():
    plan = read(ARCHIVE / "plan.json")
    assert plan["offsets"] == [0, 2000, 4000, 6000, 8000, 10000, 12000]
    assert (plan["limit"], plan["population"], plan["selected"]) == (10, 12538, 70)
    for name, expected in read(ARCHIVE / "manifest.json").items():
        assert digest(ARCHIVE / name) == expected
    doc = project_path("docs/replay-name-sample.md").read_text()
    assert "search.replay_name_sample" in doc
    assert all(option in doc for option in ("--index", "--feed", "--output", "--expected"))


def test_a1_one_generation_pinned_across_fresh_cli_processes(local, tmp_path, monkeypatch):
    old = local / "generation-old"
    (local / "index").rename(old)
    publication = local / "index"
    publication.mkdir()
    (publication / ".current").symlink_to(old, target_is_directory=True)
    new = local / "generation-new"
    shutil.copytree(old, new)
    # Synthetic concurrent publication must never be paired with retained old JSON/FTS.
    (new / "products.json").write_text("[]")
    actual_run = subprocess.run
    commands = []

    def publish_after_first(command, **kwargs):
        result = actual_run(command, **kwargs)
        commands.append(command)
        if len(commands) == 1:
            (publication / ".current").unlink()
            (publication / ".current").symlink_to(new, target_is_directory=True)
        return result

    monkeypatch.setattr(subprocess, "run", publish_after_first)
    provenance = replay(index=publication, feed=local / "feed.xml", output=tmp_path / "replay",
                        plan_path=tmp_path / "plan.json", expected_path=tmp_path / "expected.json")
    assert len(commands) == 2
    assert all(command[command.index("--index") + 1] == str(old) for command in commands)
    assert provenance["local_verification"]["index_generation"] == str(old)
    assert (publication / ".current").resolve() == new
    for offset in (0, 10):
        assert read(tmp_path / f"replay/report-{offset}.json")["catalogue"]["path"] == str(old)
