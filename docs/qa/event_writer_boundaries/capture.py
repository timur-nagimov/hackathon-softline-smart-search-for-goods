"""Capture bounded synthetic writer evidence; no production data or server."""

import argparse
import base64
import hashlib
import json
import platform
import runpy
import socket
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

from search.event_analytics import load_events
from search.events import append_event

ROOT = Path(__file__).resolve().parents[3]
CONTROLS = runpy.run_path(str(ROOT / "tests/test_event_writer_boundaries.py"))


def encoded(raw):
    return {"byte_count": len(raw), "base64": base64.b64encode(raw).decode("ascii")}


def capture():
    observation = CONTROLS["observation"]
    existing, attempted = observation("existing"), observation("attempted")
    result = {
        "scope": "Explicitly synthetic writer controls; no real traffic or catalogue measurement",
        "captured_at": datetime.now(UTC).isoformat(),
        "hostname": socket.gethostname(),
        "python": platform.python_version(),
        "production_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
        ).strip(),
        "source_sha256": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in ("src/search/events.py", "src/search/event_analytics.py")
        },
        "existing_event": existing,
        "attempted_event": attempted,
        "faults": [],
    }
    with tempfile.TemporaryDirectory(prefix="writer-audit-") as temporary:
        directory = Path(temporary)
        for fault in ("write", "partial", "flush", "close", "short", "zero"):
            path = directory / (fault + ".jsonl")
            append_event(path, existing)
            before = path.read_bytes()
            returned, error = False, None
            with pytest.MonkeyPatch.context() as patch:
                CONTROLS["inject_fault"](patch, path, fault)
                try:
                    append_event(path, attempted)
                except OSError as exc:
                    error = {"type": type(exc).__name__, "errno": exc.errno, "text": str(exc)}
                else:
                    returned = True
            after = path.read_bytes()
            events, diagnostics = load_events(path)
            result["faults"].append({
                "fault": fault,
                "expected": "Raise OSError or complete the entire appended record before success",
                "returned_normally": returned,
                "exception": error,
                "before": encoded(before),
                "after": encoded(after),
                "complete_success_bytes": encoded(before + CONTROLS["payload"](attempted)),
                "contract_met": error is not None or (
                    after == before + CONTROLS["payload"](attempted)
                ),
                "reconstructed_event_ids": [event["event_id"] for event in events],
                "reader_diagnostics": diagnostics,
            })
        query = CONTROLS["QUERY"]
        event = observation(query)
        path = directory / "unicode.jsonl"
        append_event(path, event)
        result["unicode"] = {
            "expected_event": event,
            "actual_event": json.loads(path.read_bytes()),
            "query_codepoints": [f"U+{ord(char):04X}" for char in query],
            "raw": encoded(path.read_bytes()),
            "physical_lf_count": path.read_bytes().count(b"\n"),
            "reader": load_events(path),
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence = capture()
    args.output.write_text(json.dumps(evidence, ensure_ascii=True, indent=2) + "\n")
    failures = [case["fault"] for case in evidence["faults"] if not case["contract_met"]]
    print(json.dumps({"observed_contract_failures": failures, "output": str(args.output)}))
