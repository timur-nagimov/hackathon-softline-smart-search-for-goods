"""Bound archive memory and reuse verified setup without sharing mutable bodies."""

import fcntl
import gc
import json
import os
import pickle
import runpy
import shutil
import subprocess
import sys
import tempfile
import traceback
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
ARCHIVE_SCOPE = "retained_archive"

# Measured long phases (docs/check-performance.md), longest first. They start
# before short tests so none of them begins near the end and becomes the tail.
# Parametrized IDs match by function; unlisted tests keep collection order.
LONG_RUNNING_TESTS = (
    "tests/test_ranking_properties.py::"
    "test_all_corpus_and_seeded_random_queries_have_four_honest_cards",
    "tests/test_optical_range_review_retention.py::"
    "test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics",
    "tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact",
    "tests/test_negation_punctuation_retention.py::"
    "test_a1_complete_retained_official_evaluations_and_source_controls",
    "tests/test_genuine_site_evidence.py::"
    "test_committed_archive_restores_original_pages_and_real_parser",
    "tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip",
    "tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes",
    "tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations",
    "tests/test_deployed_api_root_audit.py::"
    "test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits",
    "tests/test_export_quantity_conditions.py::"
    "test_a1_genuine_cli_quantity_terms_and_complete_payload",
    "tests/test_deployed_api_root_audit.py::"
    "test_a1_external_api_assets_and_sourced_aliases_match_checkout_control",
)

# Modules whose module-scoped catalogue, index or app fixtures cost about a
# second or more to build (measured, docs/check-performance.md). Spread test by
# test, every worker that ran one of their tests built those fixtures again;
# scheduled whole, each module builds them once on one worker. Other modules
# keep one unit per test.
SHARED_SETUP_MODULES = frozenset({
    "tests/test_agent_absent_product_alternatives.py",
    "tests/test_agent_absent_product_server_regression.py",
    "tests/test_agent_bundle.py",
    "tests/test_agent_clarify.py",
    "tests/test_agent_evaluate.py",
    "tests/test_agent_loop.py",
    "tests/test_agent_parse.py",
    "tests/test_agent_parse_cache_identity.py",
    "tests/test_agent_parse_prompt.py",
    "tests/test_agent_parse_rules_intent.py",
    "tests/test_agent_profiles.py",
    "tests/test_agent_routes.py",
    "tests/test_agent_tools.py",
    "tests/test_agent_tools_filters.py",
    "tests/test_agent_verify.py",
    "tests/test_agent_verify_kind.py",
    "tests/test_analytics_readability.py",
    "tests/test_api.py",
    "tests/test_api_concurrent_isolation.py",
    "tests/test_api_corrupt_fts_startup.py",
    "tests/test_api_query_transport.py",
    "tests/test_api_site_default.py",
    "tests/test_audit_event_tail.py",
    "tests/test_audit_request_values.py",
    "tests/test_b2b_category_intents.py",
    "tests/test_base_software_sku_selection.py",
    "tests/test_bench_provenance.py",
    "tests/test_bundle_declined_roles.py",
    "tests/test_business_agent_routes.py",
    "tests/test_cli_index_diagnostics.py",
    "tests/test_context.py",
    "tests/test_deployed_api_root_audit.py",
    "tests/test_event_lf_framing.py",
    "tests/test_events.py",
    "tests/test_exact_sku_lookup.py",
    "tests/test_export_quantity_conditions.py",
    "tests/test_export_session.py",
    "tests/test_family_diversity_audit.py",
    "tests/test_fts_identity_boundaries.py",
    "tests/test_hardware_family_diversity.py",
    "tests/test_hardware_optical_measurement_identity.py",
    "tests/test_hardware_vendor_scope.py",
    "tests/test_heap_settle.py",
    "tests/test_identity_permutation_boundaries.py",
    "tests/test_inspect_product.py",
    "tests/test_known_query_regressions.py",
    "tests/test_model_boundary_audit.py",
    "tests/test_negation_retrieval.py",
    "tests/test_office_alternatives.py",
    "tests/test_office_application_year_identity.py",
    "tests/test_official_queries.py",
    "tests/test_price_availability_priority_audit.py",
    "tests/test_project_root_boundaries.py",
    "tests/test_qualified_brand_typo.py",
    "tests/test_rank_variant_identity.py",
    "tests/test_rank_version_precision.py",
    "tests/test_recommend.py",
    "tests/test_recommend_alternative_terms.py",
    "tests/test_recommend_purchase_clauses.py",
    "tests/test_replay_name_sample.py",
    "tests/test_router_intent.py",
    "tests/test_skeleton.py",
    "tests/test_sku_constraint_audit.py",
    "tests/test_suggest.py",
    "tests/test_suggest_categories.py",
    "tests/test_suggest_category_ranking.py",
    "tests/test_suggest_generic_scope.py",
    "tests/test_suggest_plan_identity.py",
    "tests/test_transliterated_product_specificity.py",
    "tests/test_unavailable_identity_retrieval.py",
    "tests/test_understand.py",
    "tests/test_understand_fractional_duration.py",
    "tests/test_understand_layout_punctuation.py",
    "tests/test_understand_named_server_products.py",
    "tests/test_understand_plan_identity.py",
    "tests/test_understand_scope_regressions.py",
    "tests/test_understand_switch_identity.py",
    "tests/test_unresolved_negative_identity.py",
    "tests/test_variant_discount_selection.py",
    "tests/test_web.py",
    "tests/test_web_quantity_conditions.py",
    "tests/test_web_unavailable_identity.py",
})

_REVIEW_PAIR_INPUT = "verified_review_pair_directory"
_CHILD_FLAG = "--verify-review-pair"


def _review_pair_directory():
    return Path(__file__).resolve().parents[1] / "docs/alternative-purchase-terms/review-fix"


@contextmanager
def _without_cyclic_gc():
    """Build many acyclic JSON objects without repeated whole-heap cycle scans.

    Reference counting still frees everything; only cycle detection pauses.
    """
    enabled = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if enabled:
            gc.enable()


class _BackgroundReviewPair:
    """Run the unmodified verifier in a child process while workers run other tests.

    The controller holds an exclusive lock that only the child inherits, so a
    worker's shared lock waits exactly until the child exits, however it ends.
    The child publishes its snapshot only after the complete verification passed.
    """

    def __init__(self):
        self.directory = Path(tempfile.mkdtemp(prefix="pytest-review-pair-"))
        self.process = None

    @property
    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self):
        if self.process is not None or not (_review_pair_directory() / "pack.py").is_file():
            return
        lock = os.open(self.directory / "running.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with (self.directory / "child.log").open("wb") as log:
                self.process = subprocess.Popen(
                    [sys.executable, str(Path(__file__).resolve()), _CHILD_FLAG,
                     str(self.directory)],
                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                    pass_fds=(lock,),
                )
        except OSError:
            # Without a running child, workers fall back to in-process verification.
            (self.directory / "running.lock").unlink(missing_ok=True)
        finally:
            os.close(lock)

    def close(self):
        if self.running:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        shutil.rmtree(self.directory, ignore_errors=True)


_BACKGROUND = pytest.StashKey[_BackgroundReviewPair]()


def _verify_review_pair_child(output):
    """Child entry point: verify once, then publish the snapshot and its count."""
    try:
        directory = _review_pair_directory()
        pack = runpy.run_path(str(directory / "pack.py"))
        with _without_cyclic_gc():
            before, after = pack["verify"](directory)
            _write_snapshot(output / "responses", before, after)
        published = output / "verified.json.tmp"
        published.write_text(json.dumps({"responses": len(before)}))
        os.replace(published, output / "verified.json")
        status = 0
    except BaseException:
        traceback.print_exc()
        status = 1
    sys.stdout.flush()
    sys.stderr.flush()
    # Exiting releases the workers' lock; skip freeing the decoded bodies first.
    os._exit(status)


def _background_review_pair(config):
    """Return the child's verified snapshot reader, or None to verify in-process."""
    directory = getattr(config, "workerinput", {}).get(_REVIEW_PAIR_INPUT)
    if directory is None:
        return None
    directory = Path(directory)
    try:
        lock = os.open(directory / "running.lock", os.O_RDONLY)
    except FileNotFoundError:
        return None
    try:
        fcntl.flock(lock, fcntl.LOCK_SH)
    finally:
        os.close(lock)
    published = directory / "verified.json"
    if not published.is_file():
        log = directory / "child.log"
        detail = log.read_text(errors="replace") if log.is_file() else "<no child output>"
        raise AssertionError(f"background review-pair verification failed:\n{detail[-6000:]}")
    count = json.loads(published.read_text())["responses"]
    return _snapshot_reader(directory / "responses", count)


class RetainedArchiveScheduling(LoadScopeScheduling):
    def __init__(self, config, log=None):
        super().__init__(config, log)
        self._ordered = False

    def _split_scope(self, nodeid):
        # Group by the collected ID directly. xdist 3.8's marker grouping writes
        # pytest's former private _nodeid field, which pytest 9.2 no longer reads.
        # Leave all IDs intact; listed modules run whole, and every other case
        # stays independently schedulable.
        if nodeid in RETAINED_ARCHIVE_TESTS:
            return ARCHIVE_SCOPE
        module = nodeid.split("::", 1)[0]
        return module if module in SHARED_SETUP_MODULES else nodeid

    def schedule(self):
        if self.collection is None and self.registered_collections:
            collected = next(iter(self.registered_collections.values()))
            background = self.config.stash.get(_BACKGROUND, None)
            if background is not None and not RETAINED_ARCHIVE_TESTS.isdisjoint(collected):
                background.start()
        super().schedule()

    def _assign_work_unit(self, node):
        if not self._ordered:
            # Stable: the archive unit first, then units holding measured long
            # tests, then the rest (xdist has put larger units first).
            rank = {nodeid: index for index, nodeid in enumerate(LONG_RUNNING_TESTS)}
            ordered = sorted(self.workqueue.items(), key=lambda item: (
                -1 if item[0] == ARCHIVE_SCOPE
                else min(rank.get(nodeid.split("[", 1)[0], len(rank)) for nodeid in item[1])
            ))
            self.workqueue.clear()
            self.workqueue.update(ordered)
            self._ordered = True
        background = self.config.stash.get(_BACKGROUND, None)
        held = None
        if (len(self.workqueue) > 1 and next(iter(self.workqueue)) == ARCHIVE_SCOPE
                and background is not None and background.running):
            # Workers keep running other tests while the child verifies; the
            # archive unit stays first and goes to the next request after it ends.
            held = self.workqueue.pop(ARCHIVE_SCOPE)
        try:
            super()._assign_work_unit(node)
        finally:
            if held is not None:
                self.workqueue[ARCHIVE_SCOPE] = held
                self.workqueue.move_to_end(ARCHIVE_SCOPE, last=False)


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_make_scheduler(config, log):
    if config.getoption("dist") == "loadgroup":
        return RetainedArchiveScheduling(config, log)
    return None


@pytest.hookimpl(optionalhook=True)
def pytest_configure_node(node):
    if node.config.getoption("dist") == "loadgroup":
        if _BACKGROUND not in node.config.stash:
            node.config.stash[_BACKGROUND] = _BackgroundReviewPair()
        node.workerinput[_REVIEW_PAIR_INPUT] = str(node.config.stash[_BACKGROUND].directory)


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session):
    # Workers have finished every test before the controller's session ends.
    background = session.config.stash.get(_BACKGROUND, None)
    if background is not None:
        background.close()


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


def _write_snapshot(path, before, after):
    # Serialize per response to bound pickle's memo.
    with path.open("wb") as stream:
        for pair in zip(before, after, strict=True):
            pickle.dump(pair, stream, protocol=pickle.HIGHEST_PROTOCOL)


def _snapshot_reader(path, count):
    def read():
        left, right = [], []
        with path.open("rb") as stream, _without_cyclic_gc():
            for _ in range(count):
                a, b = pickle.load(stream)
                left.append(a)
                right.append(b)
            assert stream.read(1) == b""
        return left, right

    return read


def _response_snapshot(path, before, after):
    """Serialize per response to bound pickle's memo; expose only a fresh reader.

    Snapshot bytes stay private. Each reader restores every complete body into
    its own objects, including nested lists/dicts. Never cache mutable responses.
    """
    _write_snapshot(path, before, after)
    return _snapshot_reader(path, len(before))


@pytest.fixture
def response_snapshot(tmp_path):
    with _scratch_files(tmp_path) as allocate:
        yield lambda before, after: _response_snapshot(allocate("responses"), before, after)


@pytest.fixture(scope="session")
def verified_review_pair(tmp_path_factory, pytestconfig):
    from search import project_path

    # Run the unmodified verifier once, including retained bytes, manifests,
    # complete response hashes, delta completeness and official metrics.
    directory = _review_pair_directory()
    if project_path("docs/alternative-purchase-terms/review-fix").resolve() != directory:
        raise pytest.UsageError(
            "verified_review_pair requires SEARCH_PROJECT_ROOT to resolve to the checkout; "
            "archive consumers also load the checkout's pack.py"
        )
    # Under the distributed check the controller's child already ran it.
    background = _background_review_pair(pytestconfig)
    if background is not None:
        yield background
        return
    pack = runpy.run_path(str(directory / "pack.py"))
    with _without_cyclic_gc():
        before, after = pack["verify"](directory)
    with _scratch_files(tmp_path_factory.getbasetemp()) as allocate:
        read = _response_snapshot(allocate("responses"), before, after)
        del before, after
        yield read


if __name__ == "__main__" and sys.argv[1:2] == [_CHILD_FLAG]:
    _verify_review_pair_child(Path(sys.argv[2]))
