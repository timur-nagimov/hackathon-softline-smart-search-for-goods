"""Bound archive memory and reuse verified setup without sharing mutable bodies."""

import pickle
import runpy
from pathlib import Path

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


@pytest.fixture
def exact_byte_compressor(tmp_path):
    return lambda compress: _ExactByteCompressor(tmp_path / "raw-cache", compress)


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
    return lambda before, after: _response_snapshot(tmp_path / "responses", before, after)


@pytest.fixture(scope="session")
def verified_review_pair(tmp_path_factory):
    # Run the unmodified verifier once, including retained bytes, manifests,
    # complete response hashes, delta completeness and official metrics.
    directory = Path(__file__).resolve().parents[1] / "docs/alternative-purchase-terms/review-fix"
    pack = runpy.run_path(str(directory / "pack.py"))
    before, after = pack["verify"](directory)
    return _response_snapshot(
        tmp_path_factory.mktemp("verified-review-pair") / "responses", before, after,
    )
