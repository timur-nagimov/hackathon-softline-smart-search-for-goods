"""Identity-only proposals through real business report and CLI entry points."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from search.agent.business import build_report, main
from search.events import append_event, build_event
from search.feed import parse_feed
from search.models import Product
from search.rank import search


def record(path, query, *, constraints=None, success=False):
    response = {"query": query, "understanding": {
        "intent": "product", "mechanisms": [], "constraints": constraints or {}},
        "results": [{"product_key": "group:3761", "relevant": True,
                     "constraint_status": {k: "match" for k in (constraints or {})}}]
        if success else [], "relevant_count": int(success)}
    append_event(path, build_event(query, response, 1, context={"source": "mock"}))


@pytest.mark.parametrize("success", [False, True])
@pytest.mark.parametrize("suffix,constraints", [
    ("10 пк на 2 года", {"devices": 10, "duration_months": 24}),
    ("для 25 пользователей на 6 месяцев", {"users": 25, "duration_months": 6}),
    ("for 8 users for 2 years on Windows", {"users": 8, "duration_months": 24,
                                                        "os": ["Windows"]}),
    ("for Linux", {"os": ["Linux"]}),
    ("for Windows", {"os": ["Windows"]}),
    ("for Ubuntu", {"os": "Ubuntu"}),
    ("special edition под Astra Linux", {"edition": "special edition",
                                         "os": ["Astra Linux"]}),
    ("Pro версия 5.0", {"edition": "Pro", "version": "5.0"}),
    ("license renewal for 3 devices for 18 months", {"devices": 3,
                                                   "duration_months": 18,
                                                   "license_type": "renewal"}),
])
def test_a1_residual_typo_only(tmp_path, suffix, constraints, success):
    path = tmp_path / "events.jsonl"
    query = f"купить пожалуйста kasperski small ofice {suffix}"
    record(path, query, constraints=constraints, success=success)
    report = build_report(path, [Product("group:3761", "Kaspersky Small Office Security")])
    proposals = report["content_manager"]["alias_proposals"]
    assert len(proposals) == 1
    assert proposals[0]["query_term"] == "kasperski small ofice"
    assert proposals[0]["target_product_keys"] == ["group:3761"]
    assert proposals[0]["source"] == "mock"
    assert proposals[0]["example_queries"] == [{"value": query, "count": 1}]
    assert bool(report["analyst"]["clusters"]) is not success


def test_a1_audit_events_and_cli(tmp_path):
    # These committed mock events were made by the contract's make_events.py.
    root = Path(__file__).resolve().parents[1]
    audit = root / "docs/qa/2026-11-27-1025/audit-events.jsonl"
    products = parse_feed(root / "tests/fixtures/feed_sample.xml")
    path, index, out = (tmp_path / name for name in ("events.jsonl", "products.json", "out"))
    path.write_bytes(audit.read_bytes())
    record(path, "kasperski small ofice 10 пк на 2 года")
    index.write_text(json.dumps([p.to_dict() for p in products]))
    assert main(["--events", str(path), "--index", str(index), "--out", str(out)]) == 0
    report = json.loads((out / "business_agents.json").read_text())
    terms = [p["query_term"] for p in report["content_manager"]["alias_proposals"]]
    assert "kasperski small ofice" in terms
    assert all(not re.search(r"\b\d+\s+(?:пк|год\w*|лет|месяц\w*|users?|devices?)\b", t)
               for t in terms)
    assert "kaspersky small office security 10 пк на 2 года" not in terms


def test_review_parsed_platforms_through_search_events_and_cli(tmp_path):
    root = Path(__file__).resolve().parents[1]
    products = parse_feed(root / "tests/fixtures/feed_sample.xml")
    path, index, out = (tmp_path / name for name in ("events.jsonl", "products.json", "out"))
    queries = []
    for identity in ("kaspersky small office security", "kasperski small ofice"):
        for platform in ("Linux", "Windows"):
            query = f"{identity} for {platform}"
            response = search(query, products)
            assert response["understanding"]["constraints"]["os"] == [platform]
            append_event(path, build_event(query, response, 1, context={"source": "mock"}))
            queries.append(query)
    index.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    result = subprocess.run([
        sys.executable, "-m", "search.agent.business", "--events", str(path),
        "--index", str(index), "--out", str(out),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((out / "business_agents.json").read_text())
    proposals = report["content_manager"]["alias_proposals"]
    assert len(proposals) == 2
    assert all(p["query_term"] == "kasperski small ofice" for p in proposals)
    assert all(p["target_product_keys"] == ["group:3761"] for p in proposals)
    assert {example["value"] for p in proposals for example in p["example_queries"]} == set(
        queries[2:])


@pytest.mark.parametrize("query", [
    "Kaspersky Small Office Security", "KASPERSKY-small-office-security",
    "купить Kaspersky Small Office Security 10 пк на 2 года",
    "каспер", "каспер на 12 месяцев", "касперский",
])
@pytest.mark.parametrize("success", [False, True])
def test_a2_known_names_and_aliases_suppressed(tmp_path, query, success):
    path = tmp_path / "events.jsonl"
    record(path, query, success=success)
    products = [Product("group:3761", "Kaspersky Small Office Security", vendor="Kaspersky")]
    report = build_report(path, products)
    assert report["content_manager"]["alias_proposals"] == []
    assert bool(report["analyst"]["clusters"]) is not success


@pytest.mark.parametrize("title,constraints", [
    ("Microsoft 365", {}), ("Windows Server", {}),
    ("Windows Server", {"os": ["Windows"]}),
    ("Windows Server for Windows", {"os": ["Windows"]}),
])
def test_identity_numbers_and_operating_system_products_survive(tmp_path, title, constraints):
    path = tmp_path / "events.jsonl"
    record(path, title, constraints=constraints)
    name = "Windows Server" if constraints else title
    report = build_report(path, [Product("group:3761", name)])
    assert report["content_manager"]["alias_proposals"] == []
    assert report["analyst"]["clusters"][0]["normalized_identity"] == ["group:3761"]
