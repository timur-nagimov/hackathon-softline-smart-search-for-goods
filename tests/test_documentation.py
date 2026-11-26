"""Documentation contracts; numeric fixtures here are synthetic, never published."""

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "readme_metrics", ROOT / "scripts/update_readme_metrics.py"
)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def run(*args, **kwargs):
    return subprocess.run(
        args, cwd=ROOT, text=True, capture_output=True, timeout=90, check=True, **kwargs
    )


def synthetic_report():
    systems = {}
    for name, value, n in (("engine", .8125, 16), ("naive", .25, 16), ("website", None, 0)):
        systems[name] = {"aggregate": {
            **dict.fromkeys((key for key, _ in generator.METRICS), value),
            "denominators": dict.fromkeys((key for key, _ in generator.METRICS), n),
        }}
    return {"schema_version": 1, "quality": {
        "catalogue": {"products": 23, "variants": 41, "scope": "synthetic_test_only"},
        "datasets": {"v1": {"splits": {"test": {"systems": systems}}}},
    }, "latency": {"p95_ms": 999}}


def test_readme_regenerates_from_current_evidence():
    run(sys.executable, "scripts/update_readme_metrics.py", "--check")
    report = ROOT / "reports/metrics.json"
    if report.exists():
        data = json.loads(report.read_text())
        assert (ROOT / "reports/metrics.md").is_file()
        assert data["quality"]["artifacts"]
        assert generator.render(data) in (ROOT / "README.md").read_text()
    else:
        assert generator.PENDING in (ROOT / "README.md").read_text()


def test_synthetic_metrics_exact_source_and_missing_values(tmp_path):
    report = synthetic_report()
    rendered = generator.render(report)
    assert "0.812500 (n=16) | 0.250000 (n=16) | недоступно (n=0)" in rendered
    assert "23 продуктов, 41 SKU" in rendered
    assert "synthetic_test_only" in rendered
    report["latency"]["p95_ms"] = 123
    assert generator.render(report) == rendered
    report["quality"]["datasets"]["v1"]["splits"]["test"]["systems"]["engine"][
        "aggregate"]["hit_at_1"] = .75
    assert generator.render(report) != rendered
    readme = tmp_path / "README.md"
    readme.write_text("prefix\n<!-- metrics:start -->\nstale\n<!-- metrics:end -->\nsuffix\n")
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps(report))
    run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(path),
        "--readme", str(readme))
    run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(path),
        "--readme", str(readme), "--check")
    assert readme.read_text().startswith("prefix\n")
    assert readme.read_text().endswith("suffix\n")
    readme.write_text(readme.read_text().replace("0.750000", "0.999999"))
    with pytest.raises(subprocess.CalledProcessError):
        run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(path),
            "--readme", str(readme), "--check")


@pytest.mark.parametrize("value", [True, "0.9", -1, 1.1, float("nan"), float("inf")])
def test_invalid_metric_never_published(value):
    with pytest.raises(ValueError):
        generator.number(value)


def test_synthetic_zero_denominator_and_schema_rejected():
    report = synthetic_report()
    report["schema_version"] = 2
    with pytest.raises(ValueError, match="unsupported"):
        generator.render(report)
    report["schema_version"] = 1
    report["quality"]["datasets"]["v1"]["splits"]["test"]["systems"]["website"][
        "aggregate"]["hit_at_1"] = 0
    with pytest.raises(ValueError, match="null"):
        generator.render(report)


def test_real_fixture_documented_entry_commands(tmp_path):
    readme = (ROOT / "README.md").read_text()
    first = re.findall(r"```bash\n(.*?)```", readme, re.S)[0].strip().splitlines()
    assert len(first) == 3
    assert first[0] == "bash scripts/install.sh"
    assert first[1] == (
        "uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml"
    )
    assert first[2] == "bash scripts/demo.sh"
    # The same CLI, with isolated output so tests cannot replace a user's full index.
    index = tmp_path / "index"
    built = run(*first[1].split(), "--output", str(index))
    assert json.loads(built.stdout)["variants"] == 2263
    env = {**os.environ, "SEARCH_INDEX_DIR": str(index)}
    env.pop("OPENAI_API_KEY", None)
    env.pop("SEARCH_LLM_API_KEY", None)
    smoke = run("bash", "scripts/demo.sh", "--smoke", env=env)
    assert "200" in smoke.stdout
    assert "Умный поиск" in smoke.stdout or "Softline" in smoke.stdout
    tracked = run("git", "ls-files", "data/feed.xml", "data/index").stdout
    assert not tracked


def test_fetch_entry_preserves_genuine_fixture_bytes(tmp_path):
    # Exercise the actual downloader and validator without another external acquisition.
    fixture = ROOT / "tests/fixtures/feed_sample.xml"
    destination = tmp_path / "feed.xml"
    env = {**os.environ, "FEED_URL": fixture.as_uri()}
    run("bash", "scripts/fetch_data.sh", str(destination), env=env)
    assert destination.read_bytes() == fixture.read_bytes()


def test_pitch_scenario_and_evidence_links():
    pitch = (ROOT / "docs/pitch.md").read_text()
    queries = (
        "astra linux", "Microsoft Office для дома и бизнеса", "kaspersky small office security",
        "крипто про csp 5.0", "anydesk", "кибер бэкап", "сканер-вс", "мтс", "max patrol", "365",
        "сервер", "фыекф дштгч", "мдаемон", "антивирь", "офис на 10 человек на линуксе",
    )
    for query in queries:
        assert f"`{query}`" in pitch
    assert "```mermaid" in pitch
    assert "4:10–5:00" in pitch
    assert "T-1036" in pitch
    for path in (ROOT / "README.md", ROOT / "docs/pitch.md"):
        text = path.read_text()
        assert "STATUS.md" in text and "qa.md" in text
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if "://" not in target:
                assert (path.parent / target.split("#")[0]).exists(), target
