"""Small controls for archive instance isolation and real pytest teardown."""

import copy
import gzip
import os
import subprocess
import sys
from pathlib import Path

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


def _run_lifecycle(tmp_path, *, mode="pass", override=None):
    suite = tmp_path / "suite"
    suite.mkdir()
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
        [sys.executable, "-m", "pytest", "-q", "--basetemp", str(tmp_path / "scratch"),
         str(suite)], env=env, capture_output=True, text=True, timeout=30,
    )
    assert not list((tmp_path / "scratch").rglob("archive-fixture-*"))
    return result


@pytest.mark.parametrize("mode", ["pass", "fail", "setup-error"])
def test_scratch_lives_until_teardown_and_is_removed_on_failure(tmp_path, mode):
    result = _run_lifecycle(tmp_path, mode=mode)
    assert result.returncode == (0 if mode == "pass" else 1), result.stdout + result.stderr
    assert (tmp_path / "witness").read_text() == "alive"
    if mode == "fail":
        assert "intentional lifecycle failure" in result.stdout
    elif mode == "setup-error":
        assert "zip() argument 2 is shorter" in result.stdout


def test_different_project_root_fails_before_loading_archive(tmp_path):
    result = _run_lifecycle(tmp_path, override=tmp_path / "different-root")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "requires SEARCH_PROJECT_ROOT to resolve to the checkout" in result.stdout
    assert not (tmp_path / "witness").exists()


def test_explicit_checkout_root_uses_consistent_archive_source(tmp_path):
    result = _run_lifecycle(tmp_path, override=SOURCE.resolve().parents[1])
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "witness").read_text() == "alive"
