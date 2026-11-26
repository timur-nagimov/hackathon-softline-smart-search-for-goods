"""One-shot QA evidence integrity check; does not add a product test."""

import json
import re
import struct
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(name):
    return json.loads((HERE / name).read_text())


def main():
    status = (ROOT / "docs/STATUS.md").read_text()
    rows = [line.split("|") for line in status.splitlines() if line.startswith("|")]
    requirements = [r for r in rows if r[2].strip() in {"working", "broken", "missing"}]
    acceptance = {r[1].strip() for r in requirements if r[1].strip().startswith("AC-")}
    assert acceptance == {f"AC-{n}" for n in range(1, 14)}
    missing_links = []
    for path in [ROOT / "docs/STATUS.md", HERE / "README.md"]:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if "://" not in target and not (path.parent / target.split("#")[0]).exists():
                missing_links.append(str(path) + ": " + target)
    assert not missing_links, missing_links
    captures = read("demo-observations.json")
    images = []
    for screen in captures["screenshots"]:
        content = (HERE / screen["file"]).read_bytes()
        assert content.startswith(b"\x89PNG\r\n\x1a\n")
        images.append({"name": screen["file"], "size": struct.unpack(">II", content[16:24])})
    assert len(images) == 12 and captures["server_exit"] is not None
    ranked = read("ranked-observations.json")
    queries = ranked["queries"]
    assert len(queries) == 64
    assert all(q["unique_results"] >= 4 for q in queries)
    assert all(
        c["selected_price_and_url_match"] and c["section"] and c["explanation"]
        for q in queries for c in q["cards"]
    )
    assert all(
        not c["relevant"] and "Популярное" in c["section"]
        for q in queries if q["query"] in {"рецепт торта", "cve-99999-модель?!"}
        for c in q["cards"]
    )
    for name in ("data/feed.xml", "data/index/products.json", "data/index/search.sqlite3"):
        assert (ROOT / name).resolve().is_relative_to(ROOT)
    changes = subprocess.check_output(
        ["git", "diff", "--name-only", "origin/main"], cwd=ROOT, text=True
    ).splitlines()
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, text=True
    ).splitlines()
    changed_paths = sorted(set(changes + untracked))
    assert all(p == "docs/STATUS.md" or p.startswith("docs/qa/") or p == "scripts/demo.sh"
               for p in changed_paths)
    subprocess.run(["git", "diff", "--check"], cwd=ROOT, check=True)
    report = {
        "captured_at": datetime.now(UTC).isoformat(),
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "requirement_rows": len(requirements),
        "status_counts": dict(Counter(r[2].strip() for r in requirements)),
        "all_thirteen_acceptance_rows": True, "missing_local_links": missing_links,
        "screenshots": images, "http_requests": len(captures["responses"]),
        "server_exit": captures["server_exit"],
        "manual_ranked_cases": len(queries),
        "all_four_distinct_and_explained": True,
        "all_selected_price_url_bindings_match": True,
        "authored_paths_relative_to_main": changed_paths,
        "only_owned_authored_paths": True,
    }
    (HERE / "audit-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
