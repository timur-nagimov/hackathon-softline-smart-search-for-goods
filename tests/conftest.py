"""Bound archive memory and reuse verified setup without sharing mutable bodies."""

import pickle
import runpy
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from xdist.scheduler import LoadScopeScheduling

# The serial profile records 259 s and most of the suite's 5.23 GiB peak here.
# Schedule both complete historical checks on one worker.
RETAINED_ARCHIVE_TESTS = frozenset({
    "tests/test_evidence_gzip_portability.py::"
    "test_original_complete_pair_retains_exact_historical_hashes",
    "tests/test_recommend_alternative_terms.py::"
    "test_a3_review_pair_reconstructs_both_complete_artifacts",
})


class RetainedArchiveScheduling(LoadScopeScheduling):
    def _split_scope(self, nodeid):
        # Group by the collected ID directly. xdist 3.8's marker grouping writes
        # pytest's former private _nodeid field, which pytest 9.2 no longer reads.
        # Leave all IDs intact and every other case independently schedulable.
        return "retained_archive" if nodeid in RETAINED_ARCHIVE_TESTS else nodeid


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_make_scheduler(config, log):
    if config.getoption("dist") == "loadgroup":
        return RetainedArchiveScheduling(config, log)
    return None


def pytest_terminal_summary(terminalreporter):
    # Runner tails can omit the first traceback. Retain only these synthetic
    # child diagnostics, never the complete inherited environment.
    for report in terminalreporter.stats.get("failed", []):
        for name, detail in report.user_properties:
            if name == "archive_child_diagnostic":
                path = Path(__file__).resolve().parents[1] / (
                    "docs/archive-fixture-subprocess-failure.log"
                )
                with path.open("a") as stream:
                    stream.write(f"\n{report.nodeid}\n{detail}\n")
                terminalreporter.write_line(f"{report.nodeid}:\n{detail[-1800:]}")


class _ExactByteCompressor:
    """Keep one compression result, comparing actual bytes before every reuse.

    The complete historical JSON exceeds 1 GiB. Keep its cache key on disk so
    holding the key does not double a consumer's peak raw-JSON memory.
    """

    def __init__(self, path, compress):
        self._path = path
        self._compress = compress
        self._compressed = None

    def __call__(self, raw):
        if self._compressed is not None and self._matches(raw):
            return self._compressed
        compressed = self._compress(raw)
        self._path.write_bytes(raw)
        self._compressed = compressed
        return compressed

    def _matches(self, raw):
        if self._path.stat().st_size != len(raw):
            return False
        with self._path.open("rb") as cached:
            for offset in range(0, len(raw), 1024 * 1024):
                if cached.read(1024 * 1024) != raw[offset:offset + 1024 * 1024]:
                    return False
        return True


@contextmanager
def _scratch_files(parent):
    """Own instance files, including partially written setup failures."""
    with TemporaryDirectory(dir=parent, prefix="archive-fixture-") as directory:
        directory = Path(directory)
        sequence = 0

        def allocate(label):
            nonlocal sequence
            sequence += 1
            return directory / f"{sequence}-{label}"

        yield allocate


@pytest.fixture
def exact_byte_compressor(tmp_path):
    with _scratch_files(tmp_path) as allocate:
        yield lambda compress: _ExactByteCompressor(allocate("raw-cache"), compress)


def _response_snapshot(path, before, after):
    """Serialize per response to bound pickle's memo; expose only a fresh reader.

    Snapshot bytes stay private. Each reader restores every complete body into
    its own objects, including nested lists/dicts. Never cache mutable responses.
    """
    with path.open("wb") as stream:
        for pair in zip(before, after, strict=True):
            pickle.dump(pair, stream, protocol=pickle.HIGHEST_PROTOCOL)
    count = len(before)

    def read():
        left, right = [], []
        with path.open("rb") as stream:
            for _ in range(count):
                a, b = pickle.load(stream)
                left.append(a)
                right.append(b)
            assert stream.read(1) == b""
        return left, right

    return read


@pytest.fixture
def response_snapshot(tmp_path):
    with _scratch_files(tmp_path) as allocate:
        yield lambda before, after: _response_snapshot(allocate("responses"), before, after)


@pytest.fixture(scope="session")
def verified_review_pair(tmp_path_factory):
    from search import project_path

    # Run the unmodified verifier once, including retained bytes, manifests,
    # complete response hashes, delta completeness and official metrics.
    directory = Path(__file__).resolve().parents[1] / "docs/alternative-purchase-terms/review-fix"
    if project_path("docs/alternative-purchase-terms/review-fix").resolve() != directory:
        raise pytest.UsageError(
            "verified_review_pair requires SEARCH_PROJECT_ROOT to resolve to the checkout; "
            "archive consumers also load the checkout's pack.py"
        )
    pack = runpy.run_path(str(directory / "pack.py"))
    before, after = pack["verify"](directory)
    with _scratch_files(tmp_path_factory.getbasetemp()) as allocate:
        read = _response_snapshot(allocate("responses"), before, after)
        del before, after
        yield read
