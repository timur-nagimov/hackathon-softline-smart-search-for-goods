"""Exercise the offline check's worker bound and complete, isolated execution."""

import json
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def check_project(tmp_path):
    project = tmp_path / "project with spaces"
    (project / "scripts").mkdir(parents=True)
    (project / "tests").mkdir()
    for name in ("pyproject.toml", "uv.lock", "scripts/check.sh"):
        shutil.copyfile(ROOT / name, project / name)
    shutil.copyfile(ROOT / "tests/conftest.py", project / "tests/conftest.py")
    return project


def test_parallel_check_runs_every_case_once_with_bounded_workers(check_project, tmp_path):
    results = check_project / "results"
    results.mkdir()
    (check_project / "tests/test_probe.py").write_text(
        "import json\nimport os\nfrom pathlib import Path\n\nimport pytest\n\n\n"
        "@pytest.mark.parametrize('number', range(16))\n"
        "def test_probe(number):\n"
        "    path = Path('results') / str(number)\n"
        "    with path.open('x') as output:\n"
        "        json.dump([os.environ['PYTEST_XDIST_WORKER'], os.getpid()], output)\n"
        "    assert number * number >= 0\n",
        encoding="utf-8",
    )
    for module, function, label in (
        ("test_evidence_gzip_portability",
         "test_original_complete_pair_retains_exact_historical_hashes", "archive-first"),
        ("test_recommend_alternative_terms",
         "test_a3_review_pair_reconstructs_both_complete_artifacts", "archive-second"),
    ):
        (check_project / f"tests/{module}.py").write_text(
            "import json\nimport os\nfrom pathlib import Path\n\n\n"
            f"def {function}():\n"
            f"    with (Path('results') / '{label}').open('x') as output:\n"
            "        json.dump([os.environ['PYTEST_XDIST_WORKER'], os.getpid()], output)\n",
            encoding="utf-8",
        )
    environment = {
        **os.environ,
        "UV_PROJECT_ENVIRONMENT": str(Path(sys.prefix).resolve()),
        "UV_PYTHON": sys.executable,
        "UV_OFFLINE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    result = subprocess.run(
        ["bash", str(check_project / "scripts/check.sh"), "-q"],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "18 passed" in result.stdout
    assert {path.name for path in results.iterdir()} == (
        {str(number) for number in range(16)} | {"archive-first", "archive-second"}
    )
    observations = [json.loads(path.read_text()) for path in results.iterdir()]
    assert {worker for worker, _ in observations} == {"gw0", "gw1", "gw2"}
    assert len({pid for _, pid in observations}) == 3
    assert json.loads((results / "archive-first").read_text()) == json.loads(
        (results / "archive-second").read_text()
    )


def test_check_keeps_offline_tools_and_forwards_arguments(check_project, tmp_path):
    """Loaded-run validation (2026-11-27): 20/20 runs passed, 108 tests each.

    Method: keep 12 Python subprocesses executing ``while True: pass`` alive
    throughout a 20-iteration loop of ``uv run --offline --no-sync pytest -q
    -n 0 tests/test_agent_llm.py tests/test_check_parallelism.py``; terminate
    and join the load processes in finally. No retries or skips were used.

    The subprocess bound is a hang guard, not a performance requirement: allow
    interpreter startup under contention, then check every argument exactly.
    """
    binaries = tmp_path / "bin"
    binaries.mkdir()
    calls = tmp_path / "calls.jsonl"
    uv = binaries / "uv"
    uv.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "with open(os.environ['CHECK_CALLS'], 'a') as output:\n"
        "    output.write(json.dumps(sys.argv[1:]) + '\\n')\n",
        encoding="utf-8",
    )
    uv.chmod(0o755)
    result = subprocess.run(
        ["bash", str(check_project / "scripts/check.sh"), "-q", "tests/path with spaces.py"],
        cwd=tmp_path,
        env={**os.environ, "PATH": str(binaries) + os.pathsep + os.environ["PATH"],
             "CHECK_CALLS": str(calls)},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert [json.loads(line) for line in calls.read_text().splitlines()] == [
        ["run", "--offline", "--no-sync", "ruff", "check", "."],
        ["run", "--offline", "--no-sync", "pytest", "-p", "xdist", "-n", "3",
         "--dist", "loadgroup", "--durations=40", "-q", "tests/path with spaces.py"],
    ]


class _Node:
    def __init__(self, sent, number):
        self.sent = sent
        self.gateway = type("Gateway", (), {"id": f"gw{number}"})()
        self.shutting_down = False

    def send_runtest_some(self, indexes):
        self.sent.append(indexes)

    def shutdown(self):
        self.shutting_down = True


class _Config:
    def __init__(self):
        self.stash = pytest.Stash()
        self.option = type("Option", (), {"loadscopereorder": True})()

    def getvalue(self, name):
        assert name == "tx"
        return ["3*popen"]


class _Background:
    running = True
    starts = 0

    def start(self):
        self.starts += 1


CONFTEST = runpy.run_path(str(ROOT / "tests/conftest.py"))
ARCHIVE_SECOND, ARCHIVE_FIRST = sorted(CONFTEST["RETAINED_ARCHIVE_TESTS"], reverse=True)
LONGEST, SECOND_LONGEST = CONFTEST["LONG_RUNNING_TESTS"][:2]
COLLECTION = [
    "tests/test_a.py::test_short[0]", f"{SECOND_LONGEST}[x]", ARCHIVE_SECOND,
    "tests/test_b.py::test_short", LONGEST, f"{SECOND_LONGEST}[y]",
    "tests/test_c.py::test_short", ARCHIVE_FIRST, "tests/test_d.py::test_short",
]


def _scheduled(collection, background=None):
    config = _Config()
    if background is not None:
        config.stash[CONFTEST["_BACKGROUND"]] = background
    scheduler = CONFTEST["RetainedArchiveScheduling"](config)
    sent = []
    nodes = [_Node(sent, number) for number in range(3)]
    for node in nodes:
        scheduler.add_node(node)
    for node in nodes:
        scheduler.add_node_collection(node, collection)
    scheduler.schedule()
    return scheduler, nodes, sent


def _names(sent, collection=COLLECTION):
    return [[collection[index] for index in unit] for unit in sent]


def test_scheduler_starts_archive_then_measured_long_tests_then_collection_order():
    scheduler, nodes, sent = _scheduled(COLLECTION)
    assert _names(sent) == [
        [ARCHIVE_SECOND, ARCHIVE_FIRST], [LONGEST], [f"{SECOND_LONGEST}[x]"],
        [f"{SECOND_LONGEST}[y]"], ["tests/test_a.py::test_short[0]"],
        ["tests/test_b.py::test_short"],
    ]
    assert list(scheduler.workqueue) == [
        "tests/test_c.py::test_short", "tests/test_d.py::test_short",
    ]
    assert not any(node.shutting_down for node in nodes)


def test_scheduler_holds_archive_while_background_verifies_then_assigns_it_next():
    background = _Background()
    scheduler, nodes, sent = _scheduled(COLLECTION, background)
    assert background.starts == 1
    assert [ARCHIVE_SECOND, ARCHIVE_FIRST] not in _names(sent)
    assert len(sent) == 6
    assert next(iter(scheduler.workqueue)) == "retained_archive"
    background.running = False
    scheduler._assign_work_unit(nodes[0])
    assert _names(sent)[-1] == [ARCHIVE_SECOND, ARCHIVE_FIRST]
    # The only remaining unit is assigned even while verification runs; its
    # worker then waits for the child instead of the queue running dry.
    short = ["tests/test_a.py::test_short", ARCHIVE_FIRST]
    _, _, sent = _scheduled(short, _Background())
    assert _names(sent, short) == [["tests/test_a.py::test_short"], [ARCHIVE_FIRST]]


def test_scheduler_does_not_start_background_without_collected_archive():
    background = _Background()
    _scheduled(["tests/test_a.py::test_short", "tests/test_b.py::test_short"], background)
    assert background.starts == 0


SHARED = CONFTEST["SHARED_SETUP_MODULES"]
LONG_SHARED = next(
    test for test in CONFTEST["LONG_RUNNING_TESTS"] if test.split("::")[0] in SHARED
)
LONG_MODULE = LONG_SHARED.split("::")[0]
PLAIN_MODULE = next(module for module in sorted(SHARED) if not any(
    test.startswith(f"{module}::") for test in CONFTEST["LONG_RUNNING_TESTS"]
))


def test_scheduler_runs_each_shared_setup_module_as_one_unit():
    collection = [
        "tests/test_a.py::test_short[0]", f"{PLAIN_MODULE}::test_one",
        "tests/test_a.py::test_short[1]", f"{PLAIN_MODULE}::test_two[x]",
        f"{LONG_MODULE}::test_short", f"{LONG_SHARED}[p]", "tests/test_b.py::test_short",
    ]
    _, _, sent = _scheduled(collection)
    # A listed module's tests share one worker, so its module fixtures are built
    # once; a unit holding a measured long test starts first. Unlisted modules
    # stay one unit per test, as before.
    assert _names(sent, collection) == [
        [f"{LONG_MODULE}::test_short", f"{LONG_SHARED}[p]"],
        [f"{PLAIN_MODULE}::test_one", f"{PLAIN_MODULE}::test_two[x]"],
        ["tests/test_a.py::test_short[0]"], ["tests/test_a.py::test_short[1]"],
        ["tests/test_b.py::test_short"],
    ]


def test_shared_setup_modules_exist_and_never_absorb_the_archive_tests():
    assert all((ROOT / module).is_file() for module in SHARED)
    scheduler = CONFTEST["RetainedArchiveScheduling"](_Config())
    for test in CONFTEST["RETAINED_ARCHIVE_TESTS"]:
        assert scheduler._split_scope(test) == "retained_archive"
    assert scheduler._split_scope(f"{PLAIN_MODULE}::test_one") == PLAIN_MODULE
    assert scheduler._split_scope("tests/test_a.py::test_short") == "tests/test_a.py::test_short"


def _background_project(check_project, tmp_path, verify_body):
    """Real check entry point with a tiny archive verified by the controller's child."""
    review = check_project / "docs/alternative-purchase-terms/review-fix"
    review.mkdir(parents=True)
    (review / "pack.py").write_text(
        "import json\nimport os\nimport time\nfrom pathlib import Path\n\n\n"
        "def verify(directory):\n"
        "    results = Path(os.environ['CHECK_RESULTS'])\n"
        "    with (results / 'verify').open('x') as output:\n"
        "        json.dump([os.getpid(), os.environ.get('PYTEST_XDIST_WORKER')], output)\n"
        f"{verify_body}",
        encoding="utf-8",
    )
    results = tmp_path / "results"
    results.mkdir()
    (check_project / "tests/test_probe.py").write_text(
        "import json\nimport os\nimport time\nfrom pathlib import Path\n\nimport pytest\n\n\n"
        "@pytest.mark.parametrize('number', range(16))\n"
        "def test_probe(number):\n"
        "    results = Path(os.environ['CHECK_RESULTS'])\n"
        "    with (results / f'probe-{number}').open('x') as output:\n"
        "        json.dump([os.environ['PYTEST_XDIST_WORKER'], os.getpid()], output)\n"
        "    deadline = time.monotonic() + 30\n"
        "    while not (results / 'verified-at').exists() and time.monotonic() < deadline:\n"
        "        time.sleep(0.02)\n",
        encoding="utf-8",
    )
    for module, function, label in (
        ("test_evidence_gzip_portability",
         "test_original_complete_pair_retains_exact_historical_hashes", "archive-first"),
        ("test_recommend_alternative_terms",
         "test_a3_review_pair_reconstructs_both_complete_artifacts", "archive-second"),
    ):
        (check_project / f"tests/{module}.py").write_text(
            "import json\nimport os\nimport time\nfrom pathlib import Path\n\nimport pytest\n\n\n"
            "@pytest.fixture(scope='session')\n"
            "def requested_at():\n"
            "    return time.time()\n\n\n"
            f"def {function}(requested_at, verified_review_pair):\n"
            "    before, after = verified_review_pair()\n"
            "    before[0]['nested'].append('consumer mutation')\n"
            f"    with (Path(os.environ['CHECK_RESULTS']) / '{label}').open('x') as output:\n"
            "        json.dump([os.environ['PYTEST_XDIST_WORKER'], os.getpid(), requested_at,\n"
            "                   before, after], output)\n",
            encoding="utf-8",
        )
    temporary = tmp_path / "tmp"
    temporary.mkdir()
    environment = {
        # An enclosing distributed run's worker identity must not leak inward.
        **{k: v for k, v in os.environ.items() if not k.startswith("PYTEST_XDIST_")},
        "UV_PROJECT_ENVIRONMENT": str(Path(sys.prefix).resolve()),
        "UV_PYTHON": sys.executable,
        "UV_OFFLINE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "SEARCH_PROJECT_ROOT": str(check_project),
        "CHECK_RESULTS": str(results),
        "TMPDIR": str(temporary),
    }
    result = subprocess.run(
        ["bash", str(check_project / "scripts/check.sh"), "-q", "-p", "no:cacheprovider"],
        cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=120,
    )
    # The controller removes the child's snapshot directory when the session ends.
    assert not list(temporary.glob("pytest-review-pair-*")), result.stdout + result.stderr
    return results, result


def test_background_child_verifies_once_while_workers_run_other_tests(check_project, tmp_path):
    results, result = _background_project(check_project, tmp_path, (
        "    deadline = time.monotonic() + 30\n"
        "    while len(list(results.glob('probe-*'))) < 3 and time.monotonic() < deadline:\n"
        "        time.sleep(0.02)\n"
        "    (results / 'verified-at').write_text(repr(time.time()))\n"
        "    before = [{'query': 'q', 'nested': ['before']}]\n"
        "    return before, [before[0]]\n"
    ))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "18 passed" in result.stdout
    probes = [json.loads((results / f"probe-{number}").read_text()) for number in range(16)]
    archive = [json.loads((results / label).read_text())
               for label in ("archive-first", "archive-second")]
    verifier_pid, verifier_worker = json.loads((results / "verify").read_text())
    # One separate controller child ran the verifier, never a worker.
    assert verifier_worker is None
    assert verifier_pid not in {pid for _, pid in probes} | {entry[1] for entry in archive}
    assert {worker for worker, _ in probes} == {"gw0", "gw1", "gw2"}
    # Probes ran during verification; the archive unit was assigned only after it.
    verified_at = float((results / "verified-at").read_text())
    assert all(entry[2] > verified_at for entry in archive)
    assert archive[0][:2] == archive[1][:2]
    # Every consumer reads its own fresh copy of the verified pair.
    mutated = [{"query": "q", "nested": ["before", "consumer mutation"]}]
    assert [entry[3:] for entry in archive] == [[mutated, mutated]] * 2


def test_background_verification_failure_errors_both_consumers(check_project, tmp_path):
    results, result = _background_project(check_project, tmp_path, (
        "    (results / 'verified-at').write_text(repr(time.time()))\n"
        "    raise AssertionError('tampered retained bytes')\n"
    ))
    assert result.returncode == 1, result.stdout + result.stderr
    assert "16 passed, 2 errors" in result.stdout, result.stdout + result.stderr
    assert "background review-pair verification failed" in result.stdout
    assert "tampered retained bytes" in result.stdout
    assert not (results / "archive-first").exists()
    assert not (results / "archive-second").exists()


# T-1713's focused fixture CPU profile confirmed duplicate setup in these modules.
T1713_SHARED_MODULES = (
    "test_agent_absent_product_alternatives",
    "test_agent_absent_product_server_regression",
    "test_agent_bundle",
    "test_agent_clarify",
    "test_agent_evaluate",
    "test_agent_parse",
    "test_agent_parse_cache_identity",
    "test_agent_parse_prompt",
    "test_agent_parse_rules_intent",
    "test_agent_profiles",
    "test_agent_routes",
    "test_agent_tools",
    "test_agent_verify",
    "test_agent_verify_kind",
    "test_analytics_readability",
    "test_api_concurrent_isolation",
    "test_api_corrupt_fts_startup",
    "test_api_site_default",
    "test_audit_request_values",
    "test_b2b_category_intents",
    "test_base_software_sku_selection",
    "test_bundle_declined_roles",
    "test_business_agent_routes",
    "test_context",
    "test_event_lf_framing",
    "test_events",
    "test_exact_sku_lookup",
    "test_export_session",
    "test_hardware_family_diversity",
    "test_identity_permutation_boundaries",
    "test_known_query_regressions",
    "test_model_boundary_audit",
    "test_office_application_year_identity",
    "test_price_availability_priority_audit",
    "test_qualified_brand_typo",
    "test_replay_name_sample",
    "test_router_intent",
    "test_sku_constraint_audit",
    "test_suggest",
    "test_suggest_generic_scope",
    "test_suggest_plan_identity",
    "test_transliterated_product_specificity",
    "test_understand_layout_punctuation",
    "test_understand_named_server_products",
    "test_understand_plan_identity",
    "test_understand_switch_identity",
    "test_unresolved_negative_identity",
    "test_variant_discount_selection",
    "test_web",
)


def test_new_shared_modules_build_once_and_run_every_case_through_check(check_project, tmp_path):
    """Exercise real xdist dispatch, including a parametrized module fixture."""
    results = check_project / "results"
    results.mkdir()
    expected_setups, expected_cases = set(), set()
    for module in T1713_SHARED_MODULES:
        assert f"tests/{module}.py" in SHARED
        modes = ["memory", "fts"] if module == "test_b2b_category_intents" else ["memory"]
        for mode in modes:
            expected_setups.add(f"setup-{module}-{mode}")
            expected_cases.update(f"case-{module}-{mode}-{number}" for number in range(4))
        (check_project / f"tests/{module}.py").write_text(
            "import json\nimport os\nfrom pathlib import Path\n\nimport pytest\n\n\n"
            f"@pytest.fixture(scope='module', params={modes!r})\n"
            "def shared(request):\n"
            "    label = Path(__file__).stem + '-' + request.param\n"
            "    identity = [os.environ['PYTEST_XDIST_WORKER'], os.getpid()]\n"
            "    with (Path('results') / ('setup-' + label)).open('x') as output:\n"
            "        json.dump(identity, output)\n"
            "    return label, identity\n\n\n"
            "@pytest.mark.parametrize('number', range(4))\n"
            "def test_case(shared, number):\n"
            "    label, identity = shared\n"
            "    with (Path('results') / f'case-{label}-{number}').open('x') as output:\n"
            "        json.dump(identity, output)\n",
            encoding="utf-8",
        )
    result = subprocess.run(
        ["bash", str(check_project / "scripts/check.sh"), "-q"], cwd=tmp_path,
        env={
            **{k: v for k, v in os.environ.items() if not k.startswith("PYTEST_XDIST_")},
            "UV_PROJECT_ENVIRONMENT": str(Path(sys.prefix).resolve()),
            "UV_PYTHON": sys.executable,
            "UV_OFFLINE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        },
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"{len(expected_cases)} passed" in result.stdout
    assert {path.name for path in results.iterdir()} == expected_setups | expected_cases
    observations = {path.name: json.loads(path.read_text()) for path in results.iterdir()}
    for case in expected_cases:
        setup = "setup-" + case.removeprefix("case-").rsplit("-", 1)[0]
        assert observations[case] == observations[setup]
    for module in T1713_SHARED_MODULES:
        assert len({tuple(value) for name, value in observations.items()
                    if name.startswith(f"setup-{module}-")}) == 1
    assert {value[0] for value in observations.values()} == {"gw0", "gw1", "gw2"}
