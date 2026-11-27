"""Business-agent acceptance via synthetic schema-v1 events and the real CLI."""

import json
import subprocess
import sys
from datetime import UTC, datetime

import pytest
import yaml

from search.agent.business import PROPOSAL, build_report, main, render_html
from search.effect import catalogue_effect_scenarios
from search.events import append_event, build_event
from search.models import Product, Variant


@pytest.fixture
def catalogue():
    return [
        Product("group:1", "Kaspersky Endpoint", vendor="Kaspersky",
                category_path=["Security"], variants=[
                    Variant("sku-1", "Kaspersky Endpoint", "https://example.org/1", 100)]),
        Product("group:2", "МойОфис", vendor="Новые облачные технологии",
                category_path=["Office"], variants=[
                    Variant("sku-2", "МойОфис", "https://example.org/2", 200)]),
    ]


def record(path, query, *, source="fixture", day=1, relevant=None, constraints=None,
           relevant_count=None):
    rows = [] if relevant is None else [
        {"product_key": "group:1", "relevant": relevant,
         "constraint_status": {k: "unknown" for k in (constraints or {})}}
    ]
    response = {"query": query,
                "understanding": {"intent": "product", "mechanisms": [],
                                  "constraints": constraints or {}},
                "results": rows,
                "relevant_count": int(bool(relevant)) if relevant_count is None
                else relevant_count}
    event = build_event(query, response, 5, context={"source": source},
                        now=datetime(2026, 11, day, tzinfo=UTC))
    append_event(path, event)
    return event


def sample(path):
    for query in ("kasperski endpoint", "KASPERSKI ENDPOINT", "kasperski endpoin",
                  "мойофис", "мой офис"):
        record(path, query)


def test_a1_two_normalized_clusters_and_proposals(tmp_path, catalogue):
    path = tmp_path / "events.jsonl"
    sample(path)
    report = build_report(path, catalogue)
    clusters = report["analyst"]["clusters"]
    assert [c["count"] for c in clusters] == [3, 2]
    assert [c["normalized_identity"] for c in clusters] == [["group:1"], ["group:2"]]
    proposals = report["content_manager"]["alias_proposals"]
    assert {key for p in proposals for key in p["target_product_keys"]} == {
        "group:1", "group:2"}
    for proposal in proposals:
        assert proposal["status"] == PROPOSAL
        assert proposal["rationale"] and proposal["example_queries"]
        assert proposal["similarity"] >= 72
        assert proposal["evidence"]
    assert report["ecom"]["baseline_model"] == catalogue_effect_scenarios(catalogue)
    allocations = report["ecom"]["top_cluster_scenarios"]
    assert [a["assumed_share_of_failures"] for a in allocations] == [.6, .4]
    assert sum(a["model"]["daily_failed_queries"] for a in allocations) == 200


def test_a2_real_cli_outputs_and_assumptions(tmp_path, catalogue):
    events, index, out = [tmp_path / name for name in ("events.jsonl", "index", "out")]
    sample(events)
    index.mkdir()
    (index / "products.json").write_text(
        json.dumps([p.to_dict() for p in catalogue]), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "search.agent.business", "--events", str(events),
         "--index", str(index), "--out", str(out)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((out / "business_agents.json").read_text())
    html = (out / "business_agents.html").read_text()
    for section in ("analyst", "content_manager", "product_manager", "ecom"):
        assert section in report and f'id="{section}"' in html
    assert "Money assumptions" in result.stdout
    assert '"searches_per_day": 500.0' in result.stdout
    assert '"conversion_range": [0.05, 0.1]' in result.stdout
    assert "viewport" in html and "<script" not in html


def test_missing_events_exits_two_with_production_instructions(tmp_path, capsys):
    with pytest.raises(SystemExit) as caught:
        main(["--events", str(tmp_path / "absent")])
    assert caught.value.code == 2
    message = capsys.readouterr().err
    assert "Events file missing" in message
    assert "build_event" in message and "append_event" in message


def test_sources_trends_and_padding_do_not_invent_demand(tmp_path, catalogue):
    path = tmp_path / "events.jsonl"
    record(path, "kasperski endpoint", day=1)
    record(path, "kasperski endpoint", source="observed_demo", day=2)
    record(path, "Kaspersky Endpoint", relevant=True, day=2)
    record(path, "nonsense", relevant=False, day=2)
    report = build_report(path, catalogue)
    assert len(report["analyst"]["clusters"]) == 3
    fixture = report["product_manager"]["fixture"]
    assert fixture["event_count"] == 3
    assert fixture["vendors"] == [{"value": "Kaspersky", "count": 1}]
    assert fixture["categories"] == [{"value": "Security", "count": 1}]
    assert [d["event_count"] for d in fixture["by_day"]] == [1, 2]
    assert fixture["by_day"][0]["vendors"] == []
    assert len(report["content_manager"]["catalogue_gaps"]) == 1
    assert "clicks" in report["analyst"]["limitations"]


def test_weak_constraints_and_missing_identity_are_review_signals(tmp_path, catalogue):
    path = tmp_path / "events.jsonl"
    record(path, "Kaspersky Endpoint 99", relevant=True, constraints={"version": "99"})
    record(path, "Unknown edition", constraints={"unavailable_identity": "unknown edition"})
    report = build_report(path, catalogue)
    reasons = {r["value"] for c in report["analyst"]["clusters"] for r in c["reasons"]}
    assert "weak_constraint_evidence" in reasons
    assert report["content_manager"]["catalogue_gaps"][0]["missing_targets"] == [
        "unknown edition"]


def test_knowledge_alias_resolves_real_product_only(tmp_path, catalogue):
    path = tmp_path / "events.jsonl"
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    entry = {"type": "alias", "source": "защита рабочих мест", "target": "group:1",
             "direction": "source_to_target", "source_url": "https://example.org/source",
             "verified_on": "2026-11-01", "verified_by": "synthetic test",
             "evidence_status": "synthetic", "scope": "test", "note": "test"}
    (knowledge / "aliases.yaml").write_text(yaml.safe_dump(
        {"schema_version": 1, "entries": [entry, {**entry, "source": "no catalogue key",
                                                       "target": "group:missing"}]}))
    record(path, "защита рабочих мест")
    report = build_report(path, catalogue, knowledge_dir=knowledge)
    proposal = report["content_manager"]["alias_proposals"][0]
    assert proposal["target_product_keys"] == ["group:1"]
    assert proposal["evidence"][0]["source"] == "https://example.org/source"
    assert proposal["evidence"][0]["date"] == "2026-11-01"


def test_validation_dedup_and_escaped_untrusted_queries(tmp_path, catalogue):
    path = tmp_path / "events.jsonl"
    event = record(path, '<script>alert("x")</script>')
    append_event(path, event)
    with path.open("ab") as stream:
        stream.write(b"broken\n")
    report = build_report(path, catalogue)
    assert report["status"] == "partial"
    assert report["analyst"]["clusters"][0]["count"] == 1
    assert report["diagnostics"]["duplicate_events"] == 1
    html = render_html(report)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_empty_log_and_unknown_prices_do_not_claim_revenue(tmp_path):
    path = tmp_path / "events.jsonl"
    path.touch()
    report = build_report(path, [Product("group:1", "Example")])
    assert report["status"] == "unavailable_no_events"
    assert report["analyst"]["clusters"] == []
    assert report["ecom"]["top_cluster_scenarios"] == []
    model = report["ecom"]["baseline_model"]
    assert model["scenarios"][0]["modeled_incremental_revenue"]["daily"] is None
    assert model["assumptions"]["measured_order_data_available"] is False


def test_qualified_typo_matches_long_catalogue_title_without_short_token_expansion(tmp_path):
    path = tmp_path / "events.jsonl"
    products = [Product("group:1", "Kaspersky Endpoint Security для бизнеса Стандартный")]
    record(path, "kasperski endpoint")
    record(path, "для")
    report = build_report(path, products)
    proposals = report["content_manager"]["alias_proposals"]
    assert len(proposals) == 1
    assert proposals[0]["target_product_keys"] == ["group:1"]
    assert proposals[0]["similarity_method"] == "qualified_query_partial_ratio"
    assert report["content_manager"]["catalogue_gaps"][0]["queries"] == [
        {"value": "для", "count": 1}]


def test_partial_cli_writes_diagnostics_and_empty_cli_is_not_success(tmp_path, catalogue):
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in catalogue]))
    path, out = tmp_path / "events.jsonl", tmp_path / "out"
    record(path, "мойофис")
    with path.open("ab") as stream:
        stream.write(b"invalid\n")
    args = ["--events", str(path), "--index", str(index), "--out", str(out)]
    assert main(args) == 1
    assert json.loads((out / "business_agents.json").read_text())["status"] == "partial"
    path.write_text("")
    assert main(args) == 1
    assert json.loads((out / "business_agents.json").read_text())["status"] == (
        "unavailable_no_events")


def test_cli_refuses_to_overwrite_event_evidence(tmp_path, catalogue, capsys):
    path, index = tmp_path / "business_agents.json", tmp_path / "products.json"
    sample(path)
    original = path.read_bytes()
    index.write_text(json.dumps([p.to_dict() for p in catalogue]))
    with pytest.raises(SystemExit) as caught:
        main(["--events", str(path), "--index", str(index), "--out", str(tmp_path)])
    assert caught.value.code == 2
    assert "Input and output paths" in capsys.readouterr().err
    assert path.read_bytes() == original
