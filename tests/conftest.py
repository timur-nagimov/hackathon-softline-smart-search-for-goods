"""Keep complete retained-archive reconstructions from overlapping in memory."""

import pytest
from xdist.scheduler import LoadScopeScheduling

# The serial profile records 259 s and most of the suite's 5.23 GiB peak here.
# Schedule both complete historical checks on one worker; never cache their results.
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
