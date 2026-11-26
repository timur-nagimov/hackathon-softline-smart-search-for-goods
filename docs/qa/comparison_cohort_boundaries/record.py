"""Record bounded synthetic public-CLI evidence; writes only beside this file."""

import copy
import json
import platform
import runpy
import socket
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    audit = runpy.run_path(str(ROOT / "tests/test_comparison_cohort_boundaries.py"))
    before = audit["measured_report"]()
    comparable = audit["measured_report"](True)
    audit["block"](comparable)["cases"].reverse()
    audit["sign"](comparable)
    scenarios = {"comparable-reordered": comparable}
    reasons = {
        "coherent-split-move": "query/cohort provenance differs: split_counts",
        "corpus-substitution": "Dataset cohorts differ",
        "equal-population-catalogue": "provenance differs: products.json",
        "source-snapshot-only": "Catalogue source/population/scope differs",
        "delimiter-field-collision": "query identities or labels differ",
    }
    scenarios.update({name: audit["incompatible_report"](name) for name in reasons})
    for location in ("per-query", "aggregate", "denominator", "coverage"):
        after = copy.deepcopy(comparable)
        system = audit["block"](after)["systems"]["engine"]
        target = {
            "per-query": next(iter(system["per_query"].values())),
            "aggregate": system["aggregate"],
            "denominator": system["aggregate"]["denominators"],
            "coverage": system["aggregate"]["metric_coverage"],
        }[location]
        del target["mrr"]
        name = f"omitted-{location}"
        reasons[name] = "Invalid measured report: 'mrr'"
        scenarios[name] = audit["sign"](after)

    expected = {
        "notice": "SYNTHETIC controls; no catalogue/search/website quality claim",
        "comparable-reordered": {
            "returncode": 0, "status": "comparable", "population": 2,
            "engine_before": [0, 0.5, 0.31546487678572875, 0.25, 0.5, 0.5, 0.5],
            "engine_after": [1, 1, 1, 1, 0, 1, 1],
            "engine_deltas": [1, 0.5, 0.6845351232142712, 0.75, -0.5, 0.5, 0.5],
            "metric_order": list(audit["FIELDS"]),
            "engine_denominators": [2, 2], "naive_deltas": [0] * 7,
            "website": "unavailable; zero denominators, no deltas",
        },
        "incompatible": {name: {"returncode": 1, "reason_contains": reason,
                                "quality_deltas": "absent"}
                         for name, reason in reasons.items()},
    }
    actual = {
        "python": sys.version, "platform": platform.platform(), "hostname": socket.gethostname(),
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
        ).strip(),
        "source_sha256": {name: audit["digest"]((ROOT / name).read_bytes()) for name in (
            "src/search/compare_reports.py", "src/search/metrics.py",
            "tests/test_comparison_cohort_boundaries.py",
        )},
        "cases": {},
    }
    for name, after in scenarios.items():
        directory = HERE / name
        directory.mkdir(exist_ok=True)
        process, text = audit["run_cli"](directory, before, after)
        actual["cases"][name] = {
            "command": [sys.executable, "-m", "search.compare_reports",
                        str(directory / "SYNTHETIC before.json"),
                        str(directory / "SYNTHETIC after.json"),
                        "--output", str(directory / "comparison.md")],
            "returncode": process.returncode, "stdout": process.stdout, "stderr": process.stderr,
            "input_bytes_unchanged": True,
            "files": {path.name: {"bytes": path.stat().st_size,
                                  "sha256": audit["digest"](path.read_bytes())}
                      for path in sorted(directory.iterdir())},
            "metric_rows": audit["metric_rows"](text),
        }
    for name, value in (("expected.json", expected), ("actual.json", actual)):
        (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    for name, reason in reasons.items():
        case = actual["cases"][name]
        assert case["returncode"] == 1 and not case["metric_rows"], name
        assert reason in (HERE / name / "comparison.md").read_text(), name
    comparable_actual = actual["cases"]["comparable-reordered"]
    assert comparable_actual["returncode"] == 0
    for field, left, right, delta in zip(
        audit["FIELDS"], expected["comparable-reordered"]["engine_before"],
        expected["comparable-reordered"]["engine_after"],
        expected["comparable-reordered"]["engine_deltas"], strict=True,
    ):
        row = comparable_actual["metric_rows"][f"engine / {field}"]
        assert row[:3] == [f"{left:.6f}", f"{right:.6f}", f"{delta:+.6f}"]
        assert row[3:] == ["2", "2", "measured"]
    print("Recorded 10 synthetic CLI comparisons; all expected outcomes matched; inputs unchanged.")


if __name__ == "__main__":
    main()
