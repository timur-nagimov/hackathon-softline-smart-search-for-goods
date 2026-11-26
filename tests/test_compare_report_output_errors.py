"""Real comparison CLI destination failures preserve copied inputs."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from search import compare_reports, project_path


@pytest.fixture
def inputs(tmp_path):
    content = project_path("reports/metrics.json").read_bytes()
    before, after = tmp_path / "before.json", tmp_path / "after.json"
    before.write_bytes(content)
    # Distinct serialization verifies hashes come from the exact input bytes.
    after.write_text(json.dumps(json.loads(content), ensure_ascii=False), encoding="utf-8")
    return before, after


def run_cli(inputs, output):
    return subprocess.run(
        [sys.executable, "-m", "search.compare_reports", *map(str, inputs),
         "--output", str(output)],
        capture_output=True, text=True, check=False,
    )


def assert_failure_preserves_inputs(inputs, output, cause):
    originals = [path.read_bytes() for path in inputs]
    process = run_cli(inputs, output)
    assert process.returncode != 0
    assert "error:" in process.stderr
    assert str(output) in process.stderr
    assert cause in process.stderr
    assert "Traceback" not in process.stderr
    assert process.stdout == ""
    assert [path.read_bytes() for path in inputs] == originals


def test_regular_file_blocks_output_parent(inputs, tmp_path):
    parent = tmp_path / "sentinel файл"
    sentinel = b"preserve sentinel\x00\xff"
    parent.write_bytes(sentinel)
    assert_failure_preserves_inputs(inputs, parent / "result.md", "Not a directory")
    assert parent.read_bytes() == sentinel


def test_directory_output(inputs, tmp_path):
    output = tmp_path / "directory"
    output.mkdir()
    sentinel = output / "keep"
    sentinel.write_bytes(b"keep directory contents")
    assert_failure_preserves_inputs(inputs, output, "Is a directory")
    assert sentinel.read_bytes() == b"keep directory contents"


def test_missing_parent_is_reported_without_creating_it(inputs, tmp_path):
    parent = tmp_path / "missing" / "nested"
    assert_failure_preserves_inputs(inputs, parent / "comparison.md", "No such file or directory")
    assert not parent.exists()


def test_permission_denial(inputs, tmp_path):
    parent = tmp_path / "readonly"
    parent.mkdir()
    parent.chmod(0o500)
    try:
        if os.access(parent, os.W_OK):
            pytest.skip("This platform/user bypasses directory write permissions")
        assert_failure_preserves_inputs(inputs, parent / "comparison.md", "Permission denied")
        assert list(parent.iterdir()) == []
    finally:
        parent.chmod(0o700)


def test_unicode_spaced_destination_matches_complete_comparison(inputs, tmp_path):
    original = [path.read_bytes() for path in inputs]
    result = compare_reports.compare_reports(*(json.loads(content) for content in original))
    assert result["status"] == "comparable"
    result["input_sha256"] = {
        side: hashlib.sha256(content).hexdigest()
        for side, content in zip(("before", "after"), original, strict=True)
    }
    parent = tmp_path / "Отчёты сравнения"
    parent.mkdir()
    output = parent / "результат 1.md"
    output.write_text("replace existing output", encoding="utf-8")
    process = run_cli(inputs, output)
    assert process.returncode == 0, process.stderr
    assert process.stderr == process.stdout == ""
    assert output.read_text(encoding="utf-8") == compare_reports.render_comparison(result)
    assert [path.read_bytes() for path in inputs] == original


@pytest.mark.parametrize("stage", ["render", "write", "validate"])
def test_unexpected_programmer_errors_propagate(inputs, tmp_path, monkeypatch, stage):
    output = tmp_path / "comparison.md"
    output.write_bytes(b"original output")

    def broken(*args, **kwargs):
        raise RuntimeError("unexpected programmer error")

    if stage == "render":
        monkeypatch.setattr(compare_reports, "render_comparison", broken)
    elif stage == "write":
        monkeypatch.setattr(Path, "write_text", broken)
    else:
        monkeypatch.setattr(Path, "resolve", broken)
    with pytest.raises(RuntimeError, match="unexpected programmer error"):
        compare_reports.main([*map(str, inputs), "--output", str(output)])
    assert output.read_bytes() == b"original output"


@pytest.mark.parametrize("alias", ["direct", "symlink", "hardlink"])
def test_cli_source_alias_guards_remain_active(inputs, tmp_path, alias):
    output = inputs[0]
    if alias != "direct":
        output = tmp_path / "alias.md"
        if alias == "symlink":
            output.symlink_to(inputs[1])
        else:
            os.link(inputs[1], output)
    originals = [path.read_bytes() for path in inputs]
    process = run_cli(inputs, output)
    assert process.returncode != 0
    assert "must not overwrite an input report" in process.stderr
    assert "Traceback" not in process.stderr
    assert [path.read_bytes() for path in inputs] == originals
