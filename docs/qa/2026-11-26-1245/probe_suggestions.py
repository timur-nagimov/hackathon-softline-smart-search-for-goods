"""One-shot genuine fixture suggestions and independent archived timing inspection."""

import hashlib
import json
import math
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.build import load_products
from search.suggest import suggest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    products = load_products(ROOT / "data/index")
    queries = [
        "аст", "фыек", "каспер", "криптоп", "мдае", "серв", "а",
        "асрта", "anydsek", "вин", "офис", "р7", "windows ser",
        "max patrol vm", "maxpatrol vm", "Astra Linux Common Edition",
        "", "   ", "☃??", "рецепт торта", "<script>alert(1)</script>",
    ]
    archive = json.loads((ROOT / "reports/bench.json").read_text())
    samples = sorted(
        value for stats in archive["suggest"]["per_query"].values()
        for value in stats["samples_ms"]
    )
    audit = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "captured_at": datetime.now(UTC).isoformat(),
        "population": "genuine committed fixture, not full catalogue",
        "products": len(products),
        "suggestions": [{"query": q, "response": suggest(q, products)} for q in queries],
        "archive": {
            "path": "reports/bench.json", "measured_at": archive["measured_at"],
            "catalogue": archive["catalogue"],
            "sample_count": len(samples),
            "recomputed_p95_ms": samples[math.ceil(len(samples) * .95) - 1],
            "recorded_p95_ms": archive["suggest"]["p95_ms"],
            "cold_first_call_ms": archive["suggest"]["cold_first_call_ms"],
            "implementation_hash_matches": {
                name: hashlib.sha256((ROOT / "src/search" / name).read_bytes()).hexdigest() == sha
                for name, sha in archive["implementation_sha256"].items()
            },
            "knowledge_hash_matches": {
                name: hashlib.sha256((ROOT / "knowledge" / name).read_bytes()).hexdigest() == sha
                for name, sha in archive["knowledge_sha256"].items()
            },
            "search": archive["search"],
            "scope": "Archived genuine full-index measurement; not rerun as full-index QA here",
        },
    }
    (HERE / "suggestion-observations.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(audit["archive"], ensure_ascii=False, indent=2))
    print([(r["query"], len(r["response"]["products"])) for r in audit["suggestions"]])


if __name__ == "__main__":
    main()
