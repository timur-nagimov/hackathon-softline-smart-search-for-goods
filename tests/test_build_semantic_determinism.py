"""Repeated genuine-fixture builds through the public CLI, without source mutation."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"
ALIASES = ROOT / "knowledge/aliases.yaml"
ARTIFACTS = ("products.json", "search.sqlite3", "metadata.json")
# Only build-location/resource observations are excluded. Catalog dates, source
# hashes, counts, weights, and any future metadata fields must still compare.
OBSERVATIONS = {"source", "elapsed_seconds", "peak_rss_bytes"}
QUERIES = (
    "vendor:Microsoft",
    "name:office OR name:linux",
    '"Rack" OR "СХД"',
    "description:лицензия",
    "aliases:Webinar",
    "zzunmatched1098zz",
)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@pytest.fixture(scope="module")
def independent_builds(tmp_path_factory):
    destination = tmp_path_factory.mktemp("semantic determinism")
    provenance = json.loads((FIXTURE.parent / "feed_provenance.json").read_text())
    source_hashes = {str(p.relative_to(ROOT)): sha256(p) for p in (FIXTURE, ALIASES)}
    assert sha256(FIXTURE) == provenance["fixture_sha256"]
    runs = []
    for number, (cwd, source, seed) in enumerate(
        ((ROOT, str(FIXTURE), "11"), (FIXTURE.parent, "../fixtures/feed_sample.xml", "29"))
    ):
        output = destination / f"build {number}"
        command = [sys.executable, "-m", "search.build", source, "--output", str(output)]
        result = subprocess.run(
            command,
            cwd=cwd,
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )
        generation = (output / ".current").resolve(strict=True)
        metadata = json.loads((generation / "metadata.json").read_text())
        assert metadata == json.loads(result.stdout)
        runs.append(
            {
                "output": output,
                "generation": generation,
                "metadata": metadata,
                "hashes": {name: sha256(generation / name) for name in ARTIFACTS},
                "command": command,
                "cwd": str(cwd),
                "seed": seed,
            }
        )
    assert source_hashes == {str(p.relative_to(ROOT)): sha256(p) for p in (FIXTURE, ALIASES)}
    evidence = {
        "sources": source_hashes,
        "python": sys.version,
        "sqlite": sqlite3.sqlite_version,
        "runs": [{k: v for k, v in run.items() if k != "output"} for run in runs],
    }
    evidence_path = destination / "evidence.json"
    evidence_path.write_text(json.dumps(evidence, default=str, ensure_ascii=False, indent=2))
    print(f"\nBuild determinism evidence: {evidence_path}")
    print(json.dumps(evidence, default=str, ensure_ascii=False))
    return runs


def test_a1_complete_serialized_product_and_sku_evidence(independent_builds):
    left, right = independent_builds
    products = [
        json.loads((run["generation"] / "products.json").read_text()) for run in independent_builds
    ]
    keyed = [{p["product_key"]: p for p in rows} for rows in products]
    assert keyed[0].keys() == keyed[1].keys(), "Product identities differ"
    for key in keyed[0]:
        a, b = keyed[0][key], keyed[1][key]
        variants = [{v["sku"]: v for v in p["variants"]} for p in (a, b)]
        assert variants[0].keys() == variants[1].keys(), (key, "SKU identities")
        for sku in variants[0]:
            assert variants[0][sku] == variants[1][sku], (key, sku)
        assert a == b, key  # Includes prices, ordered params, raw XML evidence.
    assert products[0] == products[1], "Product/variant order differs"
    assert left["hashes"]["products.json"] == right["hashes"]["products.json"]
    assert len(products[0]) == left["metadata"]["products"] > 4
    assert sum(len(p["variants"]) for p in products[0]) == 2263


def test_a1_fts_content_scores_and_order(independent_builds):
    snapshots = []
    for run in independent_builds:
        database = run["generation"] / "search.sqlite3"
        with sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True) as db:
            assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            rows = db.execute("SELECT rowid,* FROM products_fts ORDER BY rowid").fetchall()
            rankings = {
                query: db.execute(
                    "SELECT product_key,bm25(products_fts,0,10,5,3,2,1) AS score "
                    "FROM products_fts WHERE products_fts MATCH ? ORDER BY score",
                    (query,),
                ).fetchall()
                for query in QUERIES
            }
        assert len(rows) == run["metadata"]["products"]
        assert all(rankings[q] for q in QUERIES[:-1]), "Query unexpectedly has no matches"
        assert len(rankings[QUERIES[0]]) > 1  # Actually exercise ordering.
        assert rankings[QUERIES[-1]] == []
        snapshots.append((rows, rankings))
    assert snapshots[0][0] == snapshots[1][0], "FTS row content/insertion order differs"
    for query in QUERIES:
        assert snapshots[0][1][query] == snapshots[1][1][query], query
    print("\nFTS rankings:", json.dumps(snapshots[0][1], ensure_ascii=False))


def test_a2_generation_and_observational_metadata(independent_builds):
    left, right = independent_builds
    assert left["generation"] != right["generation"]
    assert left["generation"].parent == left["output"].parent
    assert right["generation"].parent == right["output"].parent
    for run in independent_builds:
        metadata = run["metadata"]
        assert Path(metadata["source"]).resolve(strict=True) == FIXTURE
        assert metadata["source_sha256"] == sha256(FIXTURE)
        assert metadata["source_bytes"] == FIXTURE.stat().st_size
        assert metadata["elapsed_seconds"] > 0
        assert metadata["peak_rss_bytes"] > 0
        assert metadata["catalog_date"] == "2026-11-25 14:12"
    assert {k: v for k, v in left["metadata"].items() if k not in OBSERVATIONS} == {
        k: v for k, v in right["metadata"].items() if k not in OBSERVATIONS
    }
