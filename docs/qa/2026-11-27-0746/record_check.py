"""Summarise the canonical check runs made after T-1443 merged; does not rerun them."""

import json
import os
import platform
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
# docs/check-performance.md, final three-worker acceptance run by T-1443.
T1443_WALL_SECONDS = 259.270
T1443_ARCHIVE_TEST_SECONDS = 162.74
HUB_TIMEOUT_SECONDS = 600
RUNS = {
    "check-after-T1443": {"origin_main": "71407ba (Merge T-1443)",
                          # Sampled with uptime right after the run; not written to its meta.
                          "load_after": [13.03, 23.77, 18.37]},
    "check-after-T1347": {"origin_main": "fccfcd5 (Merge T-1347)"},
    "check-after-T1465": {"origin_main": "b4cad61 (Merge T-1465)"},
}


def summarise(name, known):
    log = (HERE / f"{name}.log").read_text()
    meta_text = (HERE / f"{name}.meta").read_text()
    meta = dict(re.findall(r"(\w+)=(\S+)", meta_text))
    load = known.get("load_after") or [
        float(value) for value in re.search(r"load_after=([\d. ]+)", meta_text).group(1).split()]
    final = re.search(r"=+ (\d+) passed, (\d+) warnings in ([\d.]+)s", log)
    slowest = [{"seconds": float(seconds), "phase": phase, "test": test}
               for seconds, phase, test in re.findall(r"^([\d.]+)s (call|setup|teardown)\s+(\S+)",
                                                      log, re.M)]
    wall = float(meta["wall_seconds"])
    archive = next(row for row in slowest if row["test"].endswith(
        "test_original_complete_pair_retains_exact_historical_hashes"))
    return {
        "command": "bash scripts/check.sh",
        "runs": 1,
        "filtered": False,
        "head": meta_text.split()[-1],
        "origin_main": known["origin_main"],
        "start_utc": meta["start"],
        "end_utc": meta["end"],
        "exit_code": int(meta["exit"]),
        "ruff": "All checks passed!" if log.startswith("All checks passed!") else "failed",
        "workers": int(re.search(r"created: (\d+)/\d+ workers", log).group(1)),
        "collected": int(re.search(r"\d+ workers \[(\d+) items\]", log).group(1)),
        "passed": int(final.group(1)) if final else 0,
        "warnings": int(final.group(2)) if final else None,
        "pytest_seconds": float(final.group(3)) if final else None,
        "wall_seconds": wall,
        "hub_timeout_seconds": HUB_TIMEOUT_SECONDS,
        "margin_seconds": round(HUB_TIMEOUT_SECONDS - wall, 3),
        "t1443_reported_wall_seconds": T1443_WALL_SECONDS,
        "archive_test_seconds": archive["seconds"],
        "t1443_archive_test_seconds": T1443_ARCHIVE_TEST_SECONDS,
        "slowest_5": slowest[:5],
        "load_average_sampled_after_run": load,
        "machine": {"logical_cpus": os.cpu_count(),
                    "memory_bytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
                    "platform": platform.platform(),
                    "python": re.search(r"Python ([\d.]+)", log).group(1)},
    }


def main():
    for name, known in RUNS.items():
        result = summarise(name, known)
        (HERE / f"{name}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
        print(name, {key: result[key] for key in
                     ("exit_code", "collected", "passed", "pytest_seconds", "wall_seconds",
                      "margin_seconds", "archive_test_seconds")})


if __name__ == "__main__":
    main()
