"""Small controls for archive instance isolation and real pytest teardown."""

import copy
import gzip
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

SOURCE = Path(__file__).with_name("conftest.py")


def test_interleaved_compressors_keep_private_complete_keys(exact_byte_compressor):
    calls = []

    def compress(raw):
        calls.append(bytes(raw))
        return gzip.compress(raw, mtime=0)

    first, second = [exact_byte_compressor(compress) for _ in range(2)]
    producer = bytearray(b"AAAA")
    assert gzip.decompress(first(producer)) == b"AAAA"
    producer[:] = b"BBBB"
    assert gzip.decompress(second(producer)) == b"BBBB"
    assert gzip.decompress(first(b"AAAA")) == b"AAAA"
    assert gzip.decompress(second(b"BBBB")) == b"BBBB"
    assert calls == [b"AAAA", b"BBBB"]
    assert gzip.decompress(first(b"BBBB")) == b"BBBB"
    assert gzip.decompress(second(b"BBBB")) == b"BBBB"
    assert calls == [b"AAAA", b"BBBB", b"BBBB"]


def test_two_nested_snapshots_isolate_producers_and_consumers(response_snapshot):
    producer = [{"nested": [{"value": "A"}]}]
    expected_a = copy.deepcopy(producer)
    first = response_snapshot(producer, producer)
    producer[0]["nested"][0]["value"] = "B"
    expected_b = copy.deepcopy(producer)
    second = response_snapshot(producer, producer)
    producer.clear()
    left, right = first()
    left[0]["nested"].append({"value": "consumer"})
    right.clear()
    second()[0][0]["nested"][0]["value"] = "changed"
    assert first() == (expected_a, expected_a)
    assert second() == (expected_b, expected_b)


def _run_lifecycle(tmp_path, *, request, mode="pass", override=None):
    suite = tmp_path / "suite"
    suite.mkdir()
    (suite / "pytest.ini").write_text("[pytest]\n")
    (suite / "conftest.py").write_text(f'''
import runpy
from pathlib import Path
from search import project_path

namespace = runpy.run_path({str(SOURCE)!r})
globals().update({{k: v for k, v in namespace.items() if not k.startswith("__")}})

def tiny_pack(path):
    assert Path(path).parent == project_path("docs/alternative-purchase-terms/review-fix")
    def verify(directory):
        assert directory == Path(path).parent
        return [{{"nested": ["before"]}}], [{{"nested": ["after"]}}]
    return {{"verify": verify}}

runpy.run_path = tiny_pack
''')
    (suite / "test_lifetime.py").write_text('''
import gzip
import os
from pathlib import Path
import pytest

@pytest.fixture
def consumer(exact_byte_compressor, response_snapshot, verified_review_pair, tmp_path_factory):
    first = exact_byte_compressor(gzip.compress)
    second = exact_byte_compressor(gzip.compress)
    first(b"AAAA")
    second(b"BBBB")
    read = response_snapshot([{"nested": [1]}], [{"nested": [2]}])
    other = response_snapshot([{"nested": [3]}], [{"nested": [4]}])
    base = tmp_path_factory.getbasetemp()
    files = list(base.rglob("archive-fixture-*/*"))
    assert len(files) == 5
    assert all(path.is_file() and path.stat().st_size for path in files)
    (base.parent / "witness").write_text("alive")
    if os.environ["LIFECYCLE_MODE"] == "setup-error":
        # zip(strict=True) fails after writing a partial snapshot.
        response_snapshot([{"nested": [5]}, {"nested": [6]}], [{}])
    yield
    assert all(path.exists() for path in files)
    assert read()[0][0]["nested"] == [1]
    assert other()[0][0]["nested"] == [3]
    assert verified_review_pair()[0][0]["nested"] == ["before"]
    assert gzip.decompress(first(b"AAAA")) == b"AAAA"

def test_consumer(consumer):
    assert os.environ["LIFECYCLE_MODE"] != "fail", "intentional lifecycle failure"
''')
    env = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "LIFECYCLE_MODE": mode}
    if override is not None:
        env["SEARCH_PROJECT_ROOT"] = str(override)
    else:
        env.pop("SEARCH_PROJECT_ROOT", None)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-c", str(suite / "pytest.ini"),
         "--confcutdir", str(suite), "--basetemp", str(tmp_path / "scratch"), str(suite)],
        cwd=suite, env=env, capture_output=True, text=True, timeout=30,
    )
    request.node.user_properties.append((
        "archive_child_diagnostic",
        f"command: {result.args!r}\ncwd: {suite}\n"
        f"SEARCH_PROJECT_ROOT: {env.get('SEARCH_PROJECT_ROOT', '<unset>')}\n"
        f"PYTEST_ADDOPTS: {env.get('PYTEST_ADDOPTS', '<unset>')}\n"
        f"exitcode: {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}",
    ))
    assert not list((tmp_path / "scratch").rglob("archive-fixture-*"))
    return result


@pytest.mark.parametrize("mode", ["pass", "fail", "setup-error"])
def test_scratch_lives_until_teardown_and_is_removed_on_failure(tmp_path, mode, request):
    result = _run_lifecycle(tmp_path, request=request, mode=mode)
    assert result.returncode == (0 if mode == "pass" else 1), result.stdout + result.stderr
    assert (tmp_path / "witness").read_text() == "alive", result.stdout + result.stderr
    if mode == "fail":
        assert "intentional lifecycle failure" in result.stdout, result.stdout + result.stderr
    elif mode == "setup-error":
        assert "zip() argument 2 is shorter" in result.stdout, result.stdout + result.stderr


def test_different_project_root_fails_before_loading_archive(tmp_path, request):
    result = _run_lifecycle(tmp_path, request=request, override=tmp_path / "different-root")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "requires SEARCH_PROJECT_ROOT to resolve to the checkout" in result.stdout, (
        result.stdout + result.stderr
    )
    assert not (tmp_path / "witness").exists()


def test_explicit_checkout_root_uses_consistent_archive_source(tmp_path, request):
    result = _run_lifecycle(tmp_path, request=request, override=SOURCE.resolve().parents[1])
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "witness").read_text() == "alive"


def test_lifecycle_ignores_parent_pytest_configuration(tmp_path, request):
    (tmp_path / "pytest.ini").write_text("[pytest]\naddopts = --archive-parent-option\n")
    (tmp_path / "conftest.py").write_text(
        "raise RuntimeError('archive lifecycle must not load parent conftest')\n"
    )
    result = _run_lifecycle(tmp_path, request=request)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "witness").read_text() == "alive"


def _diagnostic_suite(tmp_path):
    suite = tmp_path / "diagnostic-suite"
    suite.mkdir()
    (suite / "tests").mkdir()
    shutil.copyfile(SOURCE, suite / "tests/conftest.py")
    shutil.copyfile(SOURCE.parents[1] / ".gitignore", suite / ".gitignore")
    (suite / "pytest.ini").write_text("[pytest]\n")
    (suite / "tests/test_diagnostic.py").write_text(f'''
import os
import runpy

run_lifecycle = runpy.run_path({str(Path(__file__).resolve())!r})["_run_lifecycle"]

def test_failing_lifecycle(tmp_path, request):
    result = run_lifecycle(tmp_path, request=request, mode="fail")
    name, detail = request.node.user_properties.pop()
    request.node.user_properties.append((name, detail + "\\n" + os.environ["RUN_MARKER"]))
    assert result.returncode == 0, "deliberate parent failure after lifecycle child"
''')
    return suite


def _run_diagnostic_suite(suite, marker):
    env = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTEST_ADDOPTS": "",
           "RUN_MARKER": marker}
    env.pop("SEARCH_PROJECT_ROOT", None)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-c", str(suite / "pytest.ini"),
         "--confcutdir", str(suite), str(suite / "tests")],
        cwd=suite, env=env, capture_output=True, text=True, timeout=60,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    summary = output.split("tests/test_diagnostic.py::test_failing_lifecycle:\n", 1)[1]
    assert marker in summary, output
    assert "intentional lifecycle failure" in summary, output
    assert "INTERNALERROR" not in output
    assert "FileNotFoundError" not in output
    return result


@pytest.mark.parametrize("foreign_git_environment", [False, True])
def test_failure_diagnostics_are_ignored_and_replaced_per_run(
    tmp_path, monkeypatch, foreign_git_environment,
):
    if foreign_git_environment:
        monkeypatch.setenv("GIT_DIR", str(tmp_path / "foreign-repository"))
        monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path / "foreign-worktree"))
        monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "foreign-index"))
    # A runner may itself use a temporary index or worktree. This checkout's
    # cleanliness must be measured with its own Git state and ignore rules.
    git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def git(*args):
        result = subprocess.run(
            ["git", *args], cwd=suite, env=git_env, capture_output=True,
        )
        assert result.returncode == 0, result.stderr.decode(errors="replace")
        return result.stdout

    suite = _diagnostic_suite(tmp_path)
    for args in (["init", "-q"], ["add", "."]):
        git(*args)
    git(
        "-c", "user.name=Fixture Test", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", "Track mini suite",
    )
    baseline = git("status", "--porcelain")
    assert baseline == b""
    log = suite / "data/check-diagnostics/archive-fixture-subprocess-failure.log"
    for marker in ("first diagnostic run", "second diagnostic run"):
        _run_diagnostic_suite(suite, marker)
        assert not (suite / "docs").exists()
        content = log.read_text()
        assert marker in content
        assert content.count("tests/test_diagnostic.py::test_failing_lifecycle:") == 1
        assert len(content) < 2000
        assert git("status", "--porcelain") == baseline
        git("check-ignore", str(log))
    assert "first diagnostic run" not in content
    # A successful run clears an earlier failure as well.
    (suite / "tests/test_diagnostic.py").write_text("def test_pass():\n    pass\n")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-c", str(suite / "pytest.ini"),
         "--confcutdir", str(suite), str(suite / "tests")],
        cwd=suite, env={**os.environ, "PYTEST_ADDOPTS": "",
                       "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert log.read_text() == ""


@pytest.mark.parametrize("blocker", [
    "data", "data/check-diagnostics/archive-fixture-subprocess-failure.log",
])
def test_failure_summary_survives_unwritable_diagnostic_path(tmp_path, blocker):
    suite = _diagnostic_suite(tmp_path)
    path = suite / blocker
    path.parent.mkdir(parents=True, exist_ok=True)
    if blocker == "data":
        path.write_text("parent is a file")
    else:
        path.mkdir()
    _run_diagnostic_suite(suite, "unwritable diagnostic run")


def test_diagnostic_hook_survives_reporter_failure():
    hook = runpy.run_path(str(SOURCE))["pytest_terminal_summary"]

    def broken_terminal(entry):
        raise RuntimeError("terminal closed")

    hook(SimpleNamespace(stats={"failed": [SimpleNamespace(
        nodeid="synthetic", user_properties=[("archive_child_diagnostic", "detail")],
    )]}, write_line=broken_terminal))


def test_committed_diagnostic_is_a_portable_synthetic_example():
    example = (SOURCE.parents[1] / "docs/archive-fixture-subprocess-failure.log").read_text()
    assert example.startswith("Synthetic parent-configuration reproduction")
    assert "<checkout>/" in example
    assert all(path not in example for path in ("/Users/", "/home/", str(Path.home())))
