"""Exercise the offline check's worker bound and complete, isolated execution."""

import json
import os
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
    assert "16 passed" in result.stdout
    assert {path.name for path in results.iterdir()} == {str(number) for number in range(16)}
    observations = [json.loads(path.read_text()) for path in results.iterdir()]
    assert {worker for worker, _ in observations} == {"gw0", "gw1", "gw2", "gw3"}
    assert len({pid for _, pid in observations}) == 4


def test_check_keeps_offline_tools_and_forwards_arguments(check_project, tmp_path):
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
        timeout=10,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert [json.loads(line) for line in calls.read_text().splitlines()] == [
        ["run", "--offline", "--no-sync", "ruff", "check", "."],
        ["run", "--offline", "--no-sync", "pytest", "-p", "xdist", "-n", "4",
         "--durations=40", "-q", "tests/path with spaces.py"],
    ]
