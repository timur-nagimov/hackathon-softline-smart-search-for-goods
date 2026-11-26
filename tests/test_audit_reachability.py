"""Genuine fixture CLI evidence and explicitly synthetic diagnostic controls."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import search.audit_reachability as audit
from search import PROJECT_ROOT
from search.build import build_index, load_products
from search.models import Product
from search.rank import search


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root):
    return {str(p.relative_to(root)): digest(p) for p in root.rglob("*") if p.is_file()}


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    root = tmp_path_factory.mktemp("genuine-reachability")
    knowledge = root / "knowledge"
    shutil.copytree(PROJECT_ROOT / "knowledge", knowledge)
    feed = PROJECT_ROOT / "tests/fixtures/feed_sample.xml"
    provenance = json.loads((feed.parent / "feed_provenance.json").read_text())
    assert digest(feed) == provenance["fixture_sha256"]
    index = root / "index"
    build_index(feed, index, aliases_path=knowledge / "aliases.yaml")
    return index, knowledge


def run_cli(index, output, *args):
    return subprocess.run(
        [sys.executable, "-m", "search.audit_reachability", "--index", str(index),
         "--output", str(output), *map(str, args)],
        cwd=output.parent, capture_output=True, text=True,
    )


def test_a1_genuine_cli_original_names_raw_calls_hashes_and_denominators(genuine, tmp_path):
    index, knowledge = genuine
    output, raw_output = tmp_path / "report.json", tmp_path / "raw.json"
    before = {"index": tree_hashes(index), "knowledge": tree_hashes(knowledge)}
    command = run_cli(
        index, output, "--knowledge-dir", knowledge, "--source-population", "stratified_fixture",
        "--offset", 1, "--limit", 3, "--raw-output", raw_output,
    )
    assert command.returncode == 0, command.stderr
    report, raw = json.loads(output.read_text()), json.loads(raw_output.read_text())
    assert report["schema_version"] == raw["schema_version"] == 1
    assert report["observed_at"] == raw["observed_at"]
    assert report["status"] == "observed" and report["stable_inputs"]
    assert report["diagnostic_only"]
    products = sorted(load_products(index), key=lambda p: p.product_key)
    assert report["catalogue"]["products"] == len(products)
    assert report["catalogue"]["variants"] == 2263
    assert report["catalogue"]["population_kind"] == "stratified_fixture"
    assert report["selection"] == {
        "order": "product_key ascending (lexicographic)", "offset": 1,
        "requested_limit": 3, "maximum_limit": 200, "count": 3,
        "coverage_fraction": 3 / len(products), "partial_catalogue": True,
    }
    assert [(r["product_key"], r["query"]) for r in report["rows"]] == [
        (p.product_key, p.name) for p in products[1:4]
    ]
    for row, snapshot in zip(report["rows"], raw["records"], strict=True):
        actual = search(row["query"], products, index_dir=(index / ".current").resolve(),
                        knowledge_dir=knowledge, limit=4)
        assert snapshot == {"product_key": row["product_key"], "query": row["query"],
                            "response": actual, "status": "observed"}
        top = actual["results"][:4]
        assert row["observed_first_key"] == (top[0]["product_key"] if top else None)
        assert row["observed_top4_keys"] == [c["product_key"] for c in top]
        assert row["relevant_top4_keys"] == [c["product_key"] for c in top if c["relevant"]]
        assert row["self_hit1"] == bool(
            top and top[0]["product_key"] == row["product_key"] and top[0]["relevant"]
        )
        assert row["self_recall4"] == (row["product_key"] in row["relevant_top4_keys"])
    for name in ("self_hit1", "self_recall4"):
        assert report["summary"][name] == {
            "numerator": sum(r[name] for r in report["rows"]), "denominator": 3,
            "rate": sum(r[name] for r in report["rows"]) / 3,
        }
    assert report["summary"]["observed_rows"] == 3
    assert report["summary"]["unscored_rows"] == 0
    inventories = report["provenance"]
    assert inventories["before"] == inventories["after"] == raw["provenance"]["before"]
    for group, files in inventories["before"]["files"].items():
        for record in files.values():
            assert record["sha256"] == digest(Path(record["path"]))
        expected = hashlib.sha256(json.dumps(
            {name: record["sha256"] for name, record in files.items()}, sort_keys=True,
        ).encode()).hexdigest()
        assert inventories["before"]["sha256"][group] == expected
    assert {"rank.py", "understand.py", "normalize.py", "knowledge.py", "audit_reachability.py"} \
        <= inventories["before"]["files"]["runtime"].keys()
    assert before == {"index": tree_hashes(index), "knowledge": tree_hashes(knowledge)}
    assert any("not frozen-test" in text for text in report["limitations"])


def synthetic(tmp_path, products):
    """Tiny explicitly synthetic canonical JSON, with no invented source evidence."""
    index, knowledge = tmp_path / "synthetic-index", tmp_path / "knowledge"
    index.mkdir()
    knowledge.mkdir()
    (index / "products.json").write_text(json.dumps([p.to_dict() for p in products]))
    return index, knowledge


def test_a2_real_engine_synthetic_duplicate_name_ambiguity(tmp_path):
    index, knowledge = synthetic(tmp_path, [
        Product("group:b", "Shared widget"), Product("group:a", "Shared widget"),
    ])
    report, raw = audit.audit_reachability(index, knowledge_dir=knowledge,
                                          source_population="synthetic")
    assert [r["product_key"] for r in report["rows"]] == ["group:a", "group:b"]
    assert [r["query"] for r in report["rows"]] == ["Shared widget", "Shared widget"]
    assert report["catalogue"]["name_collision_groups"] == {
        "Shared widget": ["group:a", "group:b"],
    }
    assert report["catalogue"]["name_collision_products"] == 2
    assert report["summary"]["selected_collision_rows"] == 2
    assert report["summary"]["self_hit1"] == {"numerator": 1, "denominator": 2, "rate": .5}
    # The real engine resolves just one identity; the other is present as fallback.
    assert report["summary"]["self_recall4"] == {"numerator": 1, "denominator": 2, "rate": .5}
    assert raw["records"][1]["response"]["results"][1]["relevant"] is False
    assert report["summary"]["unambiguous_self_recall4"] == {
        "numerator": 0, "denominator": 0, "rate": None,
    }
    assert all("ambiguous" in r["explanation"][0] for r in report["rows"])
    assert raw["records"][0]["response"] == raw["records"][1]["response"]
    # Ambiguity is determined against the population, including unselected rows.
    sliced, _ = audit.audit_reachability(index, knowledge_dir=knowledge, offset=1, limit=1)
    assert sliced["summary"]["selected_collision_rows"] == 1


def test_a2_synthetic_unknown_fallback_is_observed_miss_and_raw_is_complete(tmp_path, monkeypatch):
    index, knowledge = synthetic(tmp_path, [Product("group:a", "Qxz original?!")])
    response = {
        "query": "Qxz original?!", "understanding": {"intent": "unknown"},
        "results": [{"product_key": "group:a", "relevant": False,
                     "explanation": "Synthetic fallback"}],
        "recommendations": [{"synthetic": True}], "extra": {"retain": [1, 2, 3]},
    }
    calls = []

    def unknown(query, products, **kwargs):
        calls.append((query, [p.product_key for p in products], kwargs))
        return response

    monkeypatch.setattr(audit, "search", unknown)
    report, raw = audit.audit_reachability(index, knowledge_dir=knowledge)
    row = report["rows"][0]
    assert calls == [("Qxz original?!", ["group:a"], {
        "index_dir": index.resolve(), "knowledge_dir": knowledge, "limit": 4,
    })]
    assert row["observed_top4_keys"] == ["group:a"] and row["relevant_top4_keys"] == []
    assert row["self_hit1"] is False and row["self_recall4"] is False
    assert any("unknown intent" in text for text in row["explanation"])
    assert raw["records"][0]["response"] == response
    response["extra"]["retain"].append(4)
    assert raw["records"][0]["response"]["extra"]["retain"] == [1, 2, 3]


@pytest.mark.parametrize("control", ["error", "missing_relevance", "malformed", "empty", "blank"])
def test_a2_missing_evidence_is_not_a_failed_retrieval(tmp_path, monkeypatch, control):
    name = "" if control == "blank" else "Synthetic product"
    index, knowledge = synthetic(tmp_path, [Product("group:a", name)])

    def controlled(query, *args, **kwargs):
        if control in {"error", "blank"}:
            raise RuntimeError("synthetic unavailable search")
        return {
            "query": query, "results": [] if control == "empty" else [
                {"product_key": "group:absent" if control == "malformed" else "group:a"},
            ],
        }

    monkeypatch.setattr(audit, "search", controlled)
    report, raw = audit.audit_reachability(index, knowledge_dir=knowledge)
    if control == "empty":
        assert report["status"] == "observed"
        assert report["summary"]["self_recall4"] == {
            "numerator": 0, "denominator": 1, "rate": 0,
        }
        assert raw["records"][0]["response"]["results"] == []
    else:
        assert report["status"] == "partial"
        assert report["rows"][0]["self_hit1"] is None
        assert report["rows"][0]["self_recall4"] is None
        assert report["summary"]["self_recall4"] == {
            "numerator": 0, "denominator": 0, "rate": None,
        }
        assert report["summary"]["unscored_rows"] == 1
        if control in {"error", "blank"}:
            assert raw["records"][0]["response"] is None
        if control == "blank":
            assert raw["records"][0]["status"] == "missing_observation"


@pytest.mark.parametrize("change", ["catalogue", "knowledge", "publication", "runtime"])
def test_a2_changed_inputs_are_preliminary(tmp_path, monkeypatch, change):
    index, knowledge = synthetic(tmp_path, [Product("group:a", "Synthetic name")])
    if change == "runtime":
        package = tmp_path / "synthetic-runtime"
        package.mkdir()
        source = package / "audit_reachability.py"
        source.write_text("# synthetic source inventory control\n")
        monkeypatch.setattr(audit, "__file__", str(source))

    def changing(query, *args, **kwargs):
        if change == "catalogue":
            path = index / "products.json"
            path.write_text(path.read_text() + "\n")
        elif change == "knowledge":
            (knowledge / "new.yaml").write_text("synthetic change")
        elif change == "publication":
            replacement = tmp_path / "new-generation"
            replacement.mkdir()
            (index / ".current").symlink_to(replacement, target_is_directory=True)
        else:
            source.write_text("# changed synthetic runtime\n")
        return {"query": query, "results": [{"product_key": "group:a", "relevant": True}]}

    monkeypatch.setattr(audit, "search", changing)
    report, raw = audit.audit_reachability(index, knowledge_dir=knowledge)
    assert report["status"] == raw["status"] == "preliminary"
    assert not report["stable_inputs"]
    assert report["provenance"]["before"] != report["provenance"]["after"]


@pytest.mark.parametrize("offset,products,status", [
    (0, [], "empty_catalogue"), (2, [Product("group:a", "Synthetic")], "empty_selection"),
])
def test_a2_empty_cli_controls_have_no_success_rate(tmp_path, offset, products, status):
    index, knowledge = synthetic(tmp_path, products)
    output = tmp_path / "empty.json"
    process = run_cli(index, output, "--knowledge-dir", knowledge, "--offset", offset)
    assert process.returncode == 1, process.stderr
    report = json.loads(output.read_text())
    assert report["status"] == status
    assert report["rows"] == [] and report["summary"]["selected_rows"] == 0
    assert report["summary"]["self_hit1"]["denominator"] == 0
    assert report["summary"]["self_hit1"]["rate"] is None


@pytest.mark.parametrize("args", [("--limit", "201"), ("--limit", "0"), ("--offset", "-1")])
def test_a1_cli_bounds_reject_invalid_selection(tmp_path, args):
    index, _ = synthetic(tmp_path, [])
    output = tmp_path / "invalid.json"
    process = run_cli(index, output, *args)
    assert process.returncode == 2 and not output.exists()


def test_a2_output_cannot_overwrite_inputs_or_labels(tmp_path):
    index, knowledge = synthetic(tmp_path, [])
    for output in (index / "products.json", knowledge / "aliases.yaml",
                   PROJECT_ROOT / "data/eval/never-created.json"):
        with pytest.raises(ValueError, match="must not overwrite"):
            audit._check_outputs([output], index, knowledge)
    with pytest.raises(ValueError, match="different files"):
        audit._check_outputs([tmp_path / "same.json"] * 2, index, knowledge)


def test_a2_failing_cli_exits_nonzero_and_keeps_raw_record(tmp_path, monkeypatch):
    index, knowledge = synthetic(tmp_path, [Product("group:a", "Synthetic failure")])
    output, raw = tmp_path / "failure.json", tmp_path / "failure-raw.json"

    def failing(*args, **kwargs):
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(audit, "search", failing)
    with pytest.raises(SystemExit) as exc:
        audit.main(["--index", str(index), "--output", str(output),
                    "--raw-output", str(raw), "--knowledge-dir", str(knowledge)])
    assert exc.value.code == 1
    assert json.loads(output.read_text())["summary"]["self_hit1"]["denominator"] == 0
    assert json.loads(raw.read_text())["records"][0]["error"] == "RuntimeError: synthetic failure"


def test_a1_top_four_positions_and_hard_upper_bound(tmp_path, monkeypatch):
    products = [Product(f"group:{i:03}", f"Synthetic {i}") for i in range(201)]
    index, knowledge = synthetic(tmp_path, products)
    calls = []

    def five_cards(query, *args, **kwargs):
        calls.append(query)
        return {"query": query, "results": [
            {"product_key": f"group:{i:03}", "relevant": True} for i in [1, 2, 3, 4, 0]
        ]}

    monkeypatch.setattr(audit, "search", five_cards)
    report, raw = audit.audit_reachability(index, knowledge_dir=knowledge, limit=200)
    assert len(calls) == len(report["rows"]) == 200
    assert calls == [p.name for p in products[:200]]
    row = report["rows"][0]
    assert row["self_recall4"] is False  # Fifth position is never promoted into top four.
    assert row["relevant_top4_keys"] == [f"group:{i:03}" for i in [1, 2, 3, 4]]
    assert len(raw["records"][0]["response"]["results"]) == 5


@pytest.mark.parametrize("content_change", [False, True])
def test_a2_read_access_time_is_ignored_but_content_change_is_detected(tmp_path, content_change):
    path = tmp_path / "synthetic-input"
    path.write_text("synthetic bytes")
    stat = path.stat()
    fields = {name: getattr(stat, name) for name in (
        "st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns", "st_atime_ns",
    )}
    before = SimpleNamespace(**fields)
    after = SimpleNamespace(**{**fields, "st_atime_ns": stat.st_atime_ns + 1_000_000,
                               "st_mtime_ns": stat.st_mtime_ns + int(content_change)})
    wrapped = Mock(wraps=path)
    wrapped.stat.side_effect = [before, after]
    record = audit._file_record(wrapped)
    assert record["stable_read"] is (not content_change)
    assert record["sha256"] == digest(path)
