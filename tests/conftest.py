"""Keep complete retained-archive reconstructions from overlapping in memory."""

import pytest

# The serial profile records 259 s and most of the suite's 5.23 GiB peak here.
# Schedule both complete historical checks on one worker; never cache their results.
RETAINED_ARCHIVE_TESTS = frozenset({
    "tests/test_evidence_gzip_portability.py::"
    "test_original_complete_pair_retains_exact_historical_hashes",
    "tests/test_recommend_alternative_terms.py::"
    "test_a3_review_pair_reconstructs_both_complete_artifacts",
})


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    # Run before xdist appends group suffixes. This changes placement only: the
    # original collection, test bodies, fixtures and assertions remain intact.
    for item in items:
        if item.nodeid in RETAINED_ARCHIVE_TESTS:
            item.add_marker(pytest.mark.xdist_group("retained_archive"))
