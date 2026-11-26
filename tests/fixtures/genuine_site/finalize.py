"""Offline finalization after reviewed T-1347 and T-1349 merge into main.

Historical draft imports remain unchanged. No requests are made here.
"""

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.capture_baseline import parse_results, robots_policy  # noqa: E402
from scripts.import_baseline import import_authorized  # noqa: E402
from search.baseline_cache import validate_cached_record  # noqa: E402

ROOT = Path("data/baseline/authorized-A1355")
OUTPUT = Path("docs/evidence")
EXPECTED_SQLITE = "68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6"


def main():
    draft = ROOT / "draft"
    draft.mkdir(exist_ok=True)
    for name in ("site_results.json", "site_results_manifest.json"):
        target = draft / name
        if not target.exists():
            target.write_bytes((OUTPUT / name).read_bytes())
    records = json.loads((draft / "site_results.json").read_text())
    manifest = json.loads((draft / "site_results_manifest.json").read_text())
    sources = {s["query"]: s for s in manifest["original_responses"]}
    sqlite = Path("data/site-mapping/search.sqlite3")
    with sqlite.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == EXPECTED_SQLITE
    with sqlite3.connect(sqlite.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        products = [{"product_key": key, "name": name} for key, name in connection.execute(
            "SELECT product_key,name FROM products_fts"
        )]
    robots_meta = json.loads((ROOT / "2026-11-26/robots.metadata.json").read_text())
    robots_raw = (ROOT / "2026-11-26/robots.raw").read_bytes()
    assert hashlib.sha256(robots_raw).hexdigest() == robots_meta["sha256"]
    authorization = {
        "kind": "user_instruction",
        "reference": "person:3210",
        "authorized_by": "person:3210",
        "scope": "https://store.softline.ru/search/",
    }
    robots = {k: robots_meta[k] for k in ("source_url", "fetched_at", "sha256", "raw_size")}
    robots.update(allowed=False, decision="disallowed_search_user_authorized_override")
    final = []
    for record in records:
        source = sources[record["query"]]
        raw = Path(source["original_path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source["sha256"]
        assert robots_policy(robots_raw.decode(), source["source_url"])[0] is False
        status, parsed = parse_results(raw)
        expected = [{"name": r["name"], "url": r["url"]} for r in record["results"]]
        assert status == "ok", (source["query_id"], status)
        assert [{"name": r["name"], "url": r["url"]} for r in parsed] == expected
        final_cache = ROOT / "authorized-imported"
        folder = final_cache / source["fetched_at"][:10]
        target = folder / (hashlib.sha256(record["query"].encode()).hexdigest() + ".json")
        if target.exists():
            imported = json.loads(target.read_text())
            validate_cached_record(
                imported, query=record["query"], day=folder.name, folder=folder
            )
            assert imported["provenance"] == "automated_authorized"
            assert imported["authorization"] == authorization
            assert imported["robots"] == robots
        else:
            imported = import_authorized(
                Path(source["original_path"]),
                query=record["query"],
                source_url=source["source_url"],
                fetched_at=source["fetched_at"],
                collector="agent:A-1355 (authorized automated HTTP acquisition)",
                robots=robots,
                authorization=authorization,
                http_status=200,
                root=final_cache,
                products=products,
            )
        assert imported["results"] == record["results"]
        assert imported["sha256"] == source["sha256"]
        assert imported["fetched_at"] == source["fetched_at"]
        final.append(imported)
    manifest.update(
        import_cache=str(ROOT / "authorized-imported"),
        final_provenance="automated_authorized",
        authorization=authorization,
        robots=robots,
        mapping_sqlite_sha256=EXPECTED_SQLITE,
        full_response_parser_matches=len(final),
        selector_validation={
            "result_full_response_matches": len(final),
            "genuine_empty_observed": False,
            "empty_blocker": "No genuine empty page was observed in the captured cohort. "
            "qzxvplm123 and !!!??? each returned five actual AI-assisted product cards; "
            "synthetic empty controls do not establish genuine empty markup.",
            "repair_task": "T-1347",
            "initial_failure": "Global SmartCaptcha references caused unavailable_captcha; "
            "the real result-anchor selector was missing. "
            "Exact original and repro sent for repair.",
        },
        integrated_revision=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        note="Final authorized automated imports preserve actual robots disallow. Import raw SHA "
        "covers the complete original HTTP response bytes, also retained per query. "
        "Reviewed parser reproduced every row from complete original response bytes. "
        "Historical offline-import drafts remain unchanged under data/baseline/authorized-A1355.",
    )
    (OUTPUT / "site_results.json").write_text(
        json.dumps(final, ensure_ascii=False, indent=2) + "\n"
    )
    (OUTPUT / "site_results_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps({"final_authorized_imports": len(final), "full_response_matches": len(final)}))


if __name__ == "__main__":
    main()
