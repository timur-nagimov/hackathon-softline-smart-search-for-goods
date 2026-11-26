"""One-shot real full-feed build evidence; leaves generated data ignored."""

import hashlib
import json
import sqlite3
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.build import load_products

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    expected = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    before = hashlib.file_digest((ROOT / "data/feed.xml").open("rb"), "sha256").hexdigest()
    if before != expected:
        raise ValueError("Full source SHA mismatch; refusing measurement")
    command = [
        "uv", "run", "--offline", "--no-sync", "python", "-m", "search.build", "data/feed.xml",
    ]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=600)
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "captured_at": datetime.now(UTC).isoformat(),
        "source_sha256_before_use": before,
        "source_copy": "durable owned regular file; cp -L from lead backup",
        "command": command, "exit": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr,
    }
    if result.returncode == 0:
        report["build"] = json.loads(result.stdout)
        digest = hashlib.sha256()
        with (ROOT / "data/feed.xml").open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        products = load_products(ROOT / "data/index")
        report["source_sha256_independent"] = digest.hexdigest()
        report["products_loaded"] = len(products)
        report["distinct_keys"] = len({p.product_key for p in products})
        report["variants_loaded"] = sum(len(p.variants) for p in products)
        with sqlite3.connect(ROOT / "data/index/search.sqlite3") as db:
            report["fts_rows"] = db.execute("SELECT count(*) FROM products_fts").fetchone()[0]
            report["fts_anydesk"] = db.execute(
                "SELECT product_key,name,bm25(products_fts,0,10,5,3,2,1) "
                "FROM products_fts WHERE products_fts MATCH 'AnyDesk' ORDER BY 3 LIMIT 4"
            ).fetchall()
        csp = next(p for p in products if p.product_key == "group:22268")
        report["csp"] = {
            "name": csp.name, "variants": len(csp.variants),
            "has_4_0": any("4.0" in v.name for v in csp.variants),
            "has_5_0": any("5.0" in v.name for v in csp.variants),
            "min_price": csp.min_price,
        }
    (HERE / "full-build-observations.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
