"""T-1587: write mock-labelled search events from this audit's own walk queries.

The demo API records no events yet (T-1221), so the business agents need a JSONL log.
These are audit interactions, labelled context.source='mock', never customer demand.
Run from the checkout root:
    uv run --offline --no-sync python docs/qa/2026-11-27-1215/make_events.py
"""

import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from search.api import create_app
from search.events import append_event, build_event

HERE = Path(__file__).resolve().parent


def main():
    walk = json.loads((HERE / "full-observations.json").read_text())
    probes = json.loads((HERE / "full-probes.json").read_text())
    queries = [flow["query"] for flow in walk["flows"]
               if flow["http_status"] == 200 and flow["mode"] == "smart" and flow["query"].strip()]
    queries += [row["query"] for row in probes]
    target = HERE / "audit-events.jsonl"
    target.unlink(missing_ok=True)
    written = 0
    with TestClient(create_app()) as client:
        for query in dict.fromkeys(queries):
            started = time.perf_counter()
            response = client.get("/search", params={"q": query}).json()
            elapsed = (time.perf_counter() - started) * 1000
            append_event(target, build_event(query, response, elapsed,
                                             context={"source": "mock"}))
            written += 1
    print(f"wrote {written} mock events to {target}")


if __name__ == "__main__":
    main()
