"""Offline integrity checks for the dated primary-source dictionary audit."""

import hashlib
import json
import re
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs/audits/source-evidence-20261126/manifest.json"
CAPTURES = ROOT / "data/source-evidence-20261126"
DICTIONARIES = ("knowledge/aliases.yaml", "knowledge/intents.yaml")
HINTS = ("product_type", "vendor", "category_id", "product_keys")
MAPPING = ("source", "target", "type", "direction", "scope", "evidence_status", "source_url")
VERDICTS = {"supported", "partial", "unsupported", "unavailable"}


def validate(manifest, dictionaries, captures=None):
    sources = manifest["sources"]
    used = set()
    for source in sources.values():
        for field in ("url", "final_url"):
            url = urlsplit(source.get(field) or "")
            assert url.scheme == "https" and url.hostname, "source URL"
        retrieved = datetime.fromisoformat(source["retrieved_at"])
        assert retrieved.utcoffset() == timedelta(0), "retrieval time must be UTC"
        status = source["http_status"]
        if status is None:
            assert source["sha256"] is None and source["capture"] is None, "transport failure"
            continue
        assert type(status) is int and 100 <= status < 600, "HTTP status"
        assert re.fullmatch(r"[a-f0-9]{64}", source.get("sha256") or ""), "capture SHA-256"
        path = PurePosixPath(source.get("capture") or "")
        assert path.parts and not path.is_absolute() and ".." not in path.parts, "capture path"
        if captures is not None:
            assert hashlib.sha256((captures / path).read_bytes()).hexdigest() == source["sha256"]

    records = manifest["records"]
    assert 12 <= len(records) <= 20, "audit coverage"
    keys = set()
    for record in records:
        key = (record["knowledge_file"], record["id"])
        assert key in dictionaries and key not in keys, "dictionary record"
        keys.add(key)
        original = dictionaries[key]
        assert all(record[field] == original[field] for field in MAPPING), "relation mapping"
        assert record["catalog_hints"] == {k: original[k] for k in HINTS if k in original}
        assert record["verdict"] in VERDICTS and record["finding"].strip(), "verdict and scope"
        assert record["citations"], "source citation"
        has_primary_observation = False
        for citation in record["citations"]:
            ref = citation["ref"]
            assert ref in sources, "unknown source"
            used.add(ref)
            assert citation.get("evidence", "").strip(), "source evidence"
            status = sources[ref]["http_status"]
            if status is not None and 200 <= status < 300:
                has_primary_observation = True
        if record["verdict"] != "unavailable":
            assert has_primary_observation, "accessible primary source"
    assert used == set(sources), "unreferenced sources"


@pytest.fixture(scope="module")
def report():
    return json.loads(AUDIT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def dictionary():
    return {
        (filename, row["id"]): row
        for filename in DICTIONARIES
        for row in yaml.safe_load((ROOT / filename).read_text(encoding="utf-8"))["entries"]
    }


def test_dated_report_matches_real_dictionary(report, dictionary):
    validate(report, dictionary, captures=CAPTURES if CAPTURES.is_dir() else None)


def test_public_search_identifies_the_audited_relation(report, tmp_path):
    from fastapi.testclient import TestClient

    from search.api import create_app
    from search.feed import parse_feed

    records = {record["id"]: record for record in report["records"]}
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    queries = {
        "ВИНДА": ("windows-slang",),
        "серверная лицензия": ("server-license",),
        "купить сервер": ("server-hardware-buy", "server-hardware"),
        "удалённый доступ": ("remote-access",),
    }
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        for query, record_ids in queries.items():
            expected = {
                tuple(records[row_id][k] for k in ("source", "target", "type", "evidence_status"))
                for row_id in record_ids
            }
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            observed = {
                (edge["from"], edge["to"], edge["relation"], edge["evidence_status"])
                for edge in response.json()["understanding"]["sources"]
            }
            assert expected & observed, query


@pytest.mark.parametrize(
    ("defect", "message"),
    [
        ("missing-citation", "source citation"),
        ("missing-evidence", "source evidence"),
        ("unknown-source", "unknown source"),
        ("missing-url", "source URL"),
        ("missing-hash", "capture SHA-256"),
        ("error-response", "accessible primary source"),
        ("wrong-target", "relation mapping"),
    ],
)
def test_unsupported_assertions_fail_offline(report, dictionary, defect, message):
    changed = deepcopy(report)
    record = next(row for row in changed["records"] if row["verdict"] == "supported")
    citation = record["citations"][0]
    if defect == "missing-citation":
        record["citations"] = []
    elif defect == "missing-evidence":
        citation.pop("evidence")
    elif defect == "unknown-source":
        citation["ref"] = "missing-source"
    elif defect == "missing-url":
        changed["sources"][citation["ref"]].pop("url")
    elif defect == "missing-hash":
        changed["sources"][citation["ref"]]["sha256"] = None
    elif defect == "error-response":
        for item in record["citations"]:
            changed["sources"][item["ref"]]["http_status"] = 403
    else:
        record["target"] = "category:unrelated"
    with pytest.raises(AssertionError, match=message):
        validate(changed, dictionary)
