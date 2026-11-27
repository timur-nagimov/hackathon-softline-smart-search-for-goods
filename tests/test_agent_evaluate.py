"""Evaluator acceptance: real fixture CLI, independent suitability guards and bounds."""

import csv
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from search.agent import evaluate as ev
from search.agent.contracts import (
    TASK_RECORD_JSON_SCHEMA,
    AgentCard,
    AgentResult,
    AgentTrace,
    LLMResult,
    TaskRecord,
)
from search.build import build_index, load_products
from search.models import Product, Variant

DATA = Path("data/eval/agent_b2b")


def rules(**overrides):
    result = json.loads(next(csv.DictReader((DATA / "queries.csv").open()))["unsuitable_rules"])
    result.update(excluded_vendor_patterns=[], exclude_product_keys=[])
    result.update(overrides)
    return result


def row(**overrides):
    result = {
        "rules": rules(),
        "exact": ["p"],
        "analog": [],
        "query_id": "own-dev",
        "query": "own synthetic query",
        "split": "dev",
        "answerable": True,
        "expected_product_keys": "p",
        "intent": "product",
    }
    result.update(overrides)
    return result


@pytest.fixture(scope="module")
def evidence():
    return ev.load_b2b(DATA)[2]


def product(key="p", name="Лицензия на ПО", **kwargs):
    variant = kwargs.pop("variant", Variant("sku", name, "https://example.test/item", price=100))
    return Product(key, name, variants=[variant], **kwargs)


def card(key="p", **kwargs):
    return {"product_key": key, "selected_sku": "sku", "role": "exact", **kwargs}


def test_a1_all_displayed_cards_are_checked_including_excluded_vendor(evidence):
    products = {
        str(i): product(str(i), vendor="Kaspersky" if i == 3 else "Other") for i in range(4)
    }
    cards = [card(str(i), section="Популярное в категории", relevant=False) for i in range(4)]
    records = ev.audit_cards(
        row(rules=rules(excluded_vendor_patterns=["kaspersky|каспер"])), cards, products, evidence
    )
    assert len(records) == 4
    assert records[3]["checks"]["excluded_vendor"] == "conflict"
    assert sum(r["unsuitable"] for r in records) == 1


@pytest.mark.parametrize("key", ["group:34031", "group:65615", "group:123659"])
def test_a1_third_party_brands_remain_excluded_even_when_positively_labelled(key, evidence):
    p = product(key, vendor="Other vendor")
    r = row(exact=[key], rules=rules(exclude_product_keys=[key]))
    record = ev.b2b_record(r, [card(key)], {key: p}, evidence)
    assert record["audit"][0]["checks"]["excluded_product_key"] == "conflict"
    assert record["success_lower"] == 0


def test_a1_all_depo_models_collapse_source_membership_and_workstations_fail(evidence):
    models = list(evidence["model_family_groups"])
    for model in models:
        keys = evidence["model_family_groups"][model]
        p = {
            key: product(
                key,
                name="Сервер: сокращённое имя",
                product_type="электроника",
                category_path=["Rack-серверы"],
            )
            for key in keys
        }
        r = row(
            rules=rules(
                required_product_type="электроника",
                deduplicate_models=models,
                require_complete_server=True,
            )
        )
        records = ev.audit_cards(r, [card(k) for k in keys], p, evidence)
        assert {a["family"] for a in records} == {"model:" + model}
        assert sum("distinct_family" in a["conflicts"] for a in records) == len(keys) - 1
    key = "url:https://store.softline.ru/depo/depo-race-st918-535372/"
    p = product(
        key,
        "Рабочая станция DEPO Race ST918",
        product_type="электроника",
        category_path=["Rack-серверы"],
    )
    r = row(
        rules=rules(
            required_product_type="электроника",
            require_complete_server=True,
            exclude_product_keys=[key],
        )
    )
    audit = ev.audit_cards(r, [card(key)], {key: p}, evidence)[0]
    assert {"complete_server", "excluded_product_key"} <= set(audit["conflicts"])


@pytest.mark.parametrize(
    ("edition", "title"),
    [
        ("workstation", "Лицензия КриптоПро на рабочем месте"),
        ("server", "Лицензия КриптоПро на сервере"),
        ("Home and Business", "Office для дома и бизнеса 2024 бессрочная лицензия"),
        ("Special Edition", "Astra Linux Special Edition лицензия"),
        ("EPP", "Лицензия MaxPatrol Endpoint Protection Platform"),
    ],
)
def test_a1_source_edition_aliases_require_selected_sku(edition, title, evidence):
    p = product(name=title)
    r = row(rules=rules(required_edition=[edition]))
    audit = ev.audit_cards(r, [card()], {"p": p}, evidence)[0]
    assert audit["checks"]["edition:" + edition] == "match"
    p.variants[0].name = "Лицензия без " + title
    audit = ev.audit_cards(r, [card()], {"p": p}, evidence)[0]
    # Use an adjacent negation; a negation five tokens away is not a scope parser.
    p.variants[0].name = "Лицензия без " + evidence["edition_aliases"][edition]["aliases"][0]
    assert ev.audit_cards(r, [card()], {"p": p}, evidence)[0]["unsuitable"]
    p.variants[0].name = "Сертификат технической поддержки " + title
    assert "base_licence" in ev.audit_cards(r, [card()], {"p": p}, evidence)[0]["conflicts"]


@pytest.mark.parametrize(
    ("overrides", "title", "failed"),
    [
        ({"required_version": ["2019"]}, "Office 20190 лицензия", "version:2019"),
        ({"required_version": ["5.0"]}, "КриптоПро CSP 4.0 лицензия", "version:5.0"),
        ({"required_platform": ["Astra Linux"]}, "Лицензия для Linux", "platform:Astra Linux"),
        ({"required_platform": ["Windows"]}, "Лицензия без Windows", "platform:Windows"),
        ({"duration_months": 12}, "Лицензия на 24 месяца", "duration_months"),
        ({"users": 10}, "Лицензия на 5 пользователей", "users"),
        ({"devices": 10}, "Лицензия на 1 ПК", "devices"),
        ({"license_type": "new"}, "Продление лицензии", "license_type"),
        ({"license_type": "perpetual"}, "Лицензия на год", "license_type"),
        ({"base_licence_not_add_on": True}, "AnyDesk Additional Channel лицензия", "base_licence"),
        ({"absent_identity": "Office 2099"}, "Office 2024 лицензия", "absent_exact_claim"),
        ({"budget_rub": 50}, "Лицензия", "budget_rub"),
    ],
)
def test_a1_selected_sku_guards(overrides, title, failed, evidence):
    audit = ev.audit_cards(
        row(rules=rules(**overrides)), [card()], {"p": product(name=title)}, evidence
    )[0]
    assert failed in audit["violations"]


def test_a1_budget_unknown_and_currency_and_missing_sku(evidence):
    r = row(rules=rules(budget_rub=500))
    for price, currency in ((None, "RUB"), (100, "USD")):
        p = product(
            variant=Variant(
                "sku", "Лицензия", "https://example.test", price=price, currency=currency
            )
        )
        assert (
            ev.audit_cards(r, [card()], {"p": p}, evidence)[0]["checks"]["budget_rub"] == "unknown"
        )
    assert ev.audit_cards(r, [card(selected_sku="absent")], {"p": product()}, evidence)[0][
        "unsuitable"
    ]


def test_a1_unknown_labels_have_no_credit_and_can_reverse_comparison(evidence):
    by_key = {k: product(k) for k in ("p", "u")}
    labelled = ev.b2b_record(row(), [card()], by_key, evidence)
    unlabelled = ev.b2b_record(row(), [card("u")], by_key, evidence)
    empty = ev.b2b_record(row(), [], by_key, evidence)
    assert unlabelled["success_lower"] == 0 and unlabelled["success_upper"] == 1
    assert not unlabelled["audit"][0]["unsuitable"]
    assert (
        ev.paired_comparison({"a": labelled, "b": empty}, {"a": empty, "b": unlabelled})["status"]
        == "indeterminate"
    )
    summary = ev._b2b_summary([labelled, unlabelled, empty])
    assert summary["unlabelled_top4"] == summary["unjudged_top1"] == 1
    assert summary["judgment_coverage_top4"] == 0.5
    assert summary["shortage_queries"] == 3
    p = ev.paired_comparison({"a": labelled}, {"a": empty})
    assert p["status"] == "pass" and p["shared_judged_population"] == 1


def test_a1_analog_is_separate_and_requires_disclosure(evidence):
    r = row(exact=[], analog=["p"], rules=rules(absent_identity="Product 2099"))
    by_key = {"p": product()}
    assert ev.b2b_record(r, [card()], by_key, evidence)["success_lower"] == 0
    result = ev.b2b_record(
        r, [card(role="analog", reasons=["Older version; check differences"])], by_key, evidence
    )
    assert result["hit_lower"] == 0 and result["analog_success"]


def test_a1_operations_preserve_trace_economics_and_recorded_latency():
    measured = ev._operations(
        [
            {"latency_ms": 10, "fast_path": True, "llm_calls": 0},
            {
                "latency_ms": 20,
                "fast_path": False,
                "llm_calls": 2,
                "prompt_tokens": 200,
                "completion_tokens": 50,
                "cost_rub": 0.2,
                "cache_hits": 1,
                "provider_results": [
                    {
                        "latency_ms": 1700,
                        "prompt_tokens": 100,
                        "completion_tokens": 25,
                        "cached": False,
                    },
                    {
                        "latency_ms": 1800,
                        "prompt_tokens": 100,
                        "completion_tokens": 25,
                        "cached": True,
                    },
                ],
                "provider_errors": 1,
            },
        ]
    )
    assert measured["fast_path_share"] == 0.5
    assert measured["fast_path"] == {"samples": 1, "p50_ms": 10, "p95_ms": 10, "max_ms": 10}
    assert measured["agent_path"]["p95_ms"] == 20
    assert measured["observed_provider_latency_metadata"]["p95_ms"] == 1800
    assert measured["prompt_tokens"] == 200 and measured["completion_tokens"] == 50
    assert measured["cost_per_query_rub"] == 0.1 and measured["cache_hits"] == 1
    assert measured["llm_calls"] == 2 and measured["provider_errors"] == 1


def test_a1_fixed_pack_can_cover_fewer_devices_but_range_cannot_prove_budget(evidence):
    p = product(name="Лицензия на 20 ПК")
    r = row(rules=rules(devices=10, budget_rub=200))
    assert not ev.audit_cards(r, [card()], {"p": p}, evidence)[0]["unsuitable"]
    p.variants[0].name = "Лицензия на 10-20 ПК"
    assert ev.audit_cards(r, [card()], {"p": p}, evidence)[0]["checks"]["budget_rub"] == "unknown"


def synthetic_set(tmp_path, products):
    """A deliberately authored tiny v2-shaped dataset, not production labels."""
    p = tmp_path / "b2b"
    p.mkdir()
    (p / "v1").mkdir()
    (p / "v1/manifest.json").write_text(json.dumps({"files": {}}))
    (p / "README.md").write_text("Synthetic partial labels for evaluator tests")
    (p / "catalogue_labels.json").write_text("{}")
    evidence = json.loads((DATA / "rule_evidence.json").read_text())
    (p / "rule_evidence.json").write_text(json.dumps(evidence))
    # One global vendor pattern must catch every rules top4 card, including fallback.
    queries = ["astra linux", "AnyDesk", "сервер", "для работы с документами"]
    fields = [
        "id",
        "query",
        "category",
        "intent",
        "acceptable_product_keys",
        "acceptable_analog_keys",
        "unsuitable_rules",
        "full_catalogue_only_keys",
        "label_note",
    ]
    with (p / "queries.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for i, query in enumerate(queries):
            writer.writerow(
                dict(
                    zip(
                        fields,
                        [
                            f"own-{i}",
                            query,
                            "synthetic",
                            "product",
                            json.dumps([products[0].product_key]),
                            "[]",
                            json.dumps(rules(excluded_vendor_patterns=[".*"])),
                            "[]",
                            "Synthetic test only",
                        ],
                        strict=True,
                    )
                )
            )
    manifest = {
        "schema_version": 2,
        "dataset_revision": "2",
        "row_count": 4,
        "catalogue": {"sha256": evidence["catalogue_sha256"]},
        "parent": {"manifest": "v1/manifest.json", "sha256": ev.digest(p / "v1/manifest.json")},
        "splits": {"dev": [f"own-{i}" for i in range(4)], "test": []},
        "relevance_judgments": {"coverage": "partial"},
        "files": {
            name: ev.digest(p / name)
            for name in ("queries.csv", "README.md", "catalogue_labels.json", "rule_evidence.json")
        },
    }
    (p / "manifest.json").write_text(json.dumps(manifest))
    return p


class StubProvider:
    name = model = "fake"

    def complete_json(self, *, schema, **kwargs):
        if schema == TASK_RECORD_JSON_SCHEMA:
            data = {k: None for k in schema["properties"]}
            data.update(
                intent="task",
                vendors_include=[],
                vendors_exclude=[],
                constraints={k: None for k in schema["properties"]["constraints"]["properties"]},
                search_queries=["офис"],
            )
        else:
            data = {"items": []}
        return LLMResult(data, "synthetic", 100, 20, 12.5, True)


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    root = tmp_path_factory.mktemp("agent-evaluate")
    build_index("tests/fixtures/feed_sample.xml", root / "index")
    return root / "index"


def test_a1_a2_real_four_query_cli_outputs_metrics_and_provenance(tmp_path, index, monkeypatch):
    b2b = synthetic_set(tmp_path, load_products(index))
    monkeypatch.setattr(ev, "get_provider", lambda: StubProvider())
    out = tmp_path / "metrics"
    assert (
        ev.main(
            [
                "--index",
                str(index),
                "--out",
                str(out),
                "--b2b",
                str(b2b),
                "--datasets",
                "b2b",
                "--feed",
                "tests/fixtures/feed_sample.xml",
                "--expected-feed-sha256",
                ev.digest("tests/fixtures/feed_sample.xml"),
            ]
        )
        == 0
    )
    report = json.loads(out.with_suffix(".json").read_text())
    assert report["provider"]["mode"] == "fake" and not report["provider"]["live_model_evidence"]
    assert len(report["git_sha"]) == 40
    assert (
        report["catalogue"]["feed_verified"] and not report["catalogue"]["verified_full_catalogue"]
    )
    assert len(report["catalogue"]["data_hashes"]) == 4
    b = report["datasets"]["b2b"]
    assert b["provenance"]["dataset_version"] == "2"
    assert len(b["provenance"]["parent_manifest_sha256"]) == 64
    for result in b["splits"]["dev"]["systems"].values():
        assert {"hit_at_1", "recall_at_4", "intent_accuracy"} <= result["quality"].keys()
        assert {
            "fast_path",
            "agent_path",
            "fast_path_share",
            "llm_calls",
            "prompt_tokens",
            "completion_tokens",
            "cost_per_query_rub",
            "cache_hits",
        } <= result["operations"].keys()
        assert len(result["per_query"]) == 4
        assert all(
            {"predicted_intent", "predicted_label_intent", "expected_intent", "measurement_order"}
            <= record.keys()
            for record in result["per_query"].values()
        )
    assert b["splits"]["dev"]["systems"]["rules"]["b2b"]["unsuitable_count"] > 0
    markdown = out.with_suffix(".md").read_text()
    for expected in (
        "Provider: **fake**",
        "Hit@1",
        "Recall@4",
        "Intent",
        "Unsuitable",
        "lower bounds",
        "cache_hits",
        "fast_path_share",
        "parent_manifest_sha256",
    ):
        assert expected in markdown


@pytest.mark.parametrize("split", ["test", "all"])
def test_a2_frozen_cli_gate_runs_before_index_loading(tmp_path, split):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "search.agent.evaluate",
            "--index",
            "missing",
            "--split",
            split,
            "--out",
            str(tmp_path / "out"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0 and "--final is required" in result.stderr
    assert not (tmp_path / "out.json").exists()


def test_a2_v2_freeze_and_archive_rejected_on_tampering(tmp_path, index):
    p = synthetic_set(tmp_path, load_products(index))
    m = json.loads((p / "manifest.json").read_text())
    m["schema_version"] = 1
    (p / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(ValueError, match="explicit active v2"):
        ev.load_b2b(p)
    m["schema_version"] = 2
    (p / "manifest.json").write_text(json.dumps(m))
    (p / "v1/manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="parent manifest mismatch"):
        ev.load_b2b(p)


@pytest.mark.parametrize("main_split", [None, "test"])
def test_a3_final_cli_includes_main_test_challenge_and_b2b(
    tmp_path, index, monkeypatch, main_split
):
    products = load_products(index)
    b2b = synthetic_set(tmp_path, products)
    fields = [
        "query_id",
        "query",
        "expected_product_keys",
        "expected_category",
        "intent",
        "phenomenon",
        "split",
        "rationale",
        "answerable",
        "family",
    ]
    for name in ("main.csv", "challenge.csv"):
        with (tmp_path / name).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerow(
                dict(
                    zip(
                        fields,
                        [
                            "own-final",
                            "astra linux",
                            "group:121231",
                            "",
                            "product",
                            "synthetic",
                            "test",
                            "Own test",
                            "true",
                            "own",
                        ],
                        strict=True,
                    )
                )
            )
    monkeypatch.setattr(ev, "get_provider", lambda: None)
    # An invalid dev input must never be executed when selecting main test only.
    if main_split:
        with (tmp_path / "main.csv").open("a", newline="") as stream:
            csv.DictWriter(stream, fieldnames=fields).writerow(
                dict(query_id="own-dev", query="dev sentinel", split="dev", answerable="false")
            )
    else:
        with (tmp_path / "main.csv").open("a", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            for qid in ("dev-c", "dev-a", "dev-b"):
                writer.writerow(
                    dict(
                        query_id=qid,
                        query="astra linux",
                        split="dev",
                        answerable="true",
                        expected_product_keys="group:121231",
                        intent="product",
                        phenomenon="own-dev",
                    )
                )
    out = tmp_path / "final"
    ev.main(
        [
            "--index",
            str(index),
            "--out",
            str(out),
            "--split",
            "all",
            "--final",
            "--main-dev-per-phenomenon",
            "2",
            "--queries",
            str(tmp_path / "main.csv"),
            "--challenge",
            str(tmp_path / "challenge.csv"),
            "--b2b",
            str(b2b),
            *(["--main-split", main_split] if main_split else []),
        ]
    )
    report = json.loads(out.with_suffix(".json").read_text())
    assert report["final"] and report["provider"]["mode"] == "none"
    for dataset in ("main", "challenge"):
        assert report["datasets"][dataset]["splits"]["test"]["population"] == 1
    if main_split:
        assert set(report["datasets"]["main"]["splits"]) == {"test"}
    else:
        main = report["datasets"]["main"]
        assert main["splits"]["dev"]["population"] == 2
        assert main["provenance"]["dev_sampling"]["available_population"] == 3
        assert main["provenance"]["dev_sampling"]["selected_query_ids"] == ["dev-a", "dev-b"]
    assert report["datasets"]["b2b"]["splits"]["dev"]["population"] == 4
    assert report["target_status"]["main_test_agent_hit_at_1"]["status"] in {"pass", "fail"}
    assert report["target_status"]["challenge_agent_intent_accuracy"]["status"] in {"pass", "fail"}
    assert report["catalogue"]["verified_full_catalogue"] is False


@pytest.mark.parametrize("main_split", ["test", "all"])
def test_a2_main_split_override_cannot_bypass_final(main_split):
    with pytest.raises(SystemExit) as error:
        ev.main(["--index", "missing", "--main-split", main_split])
    assert error.value.code == 2


def test_a3_provenance_rejects_wrong_hash_and_targets_are_measured(index):
    products = load_products(index)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        ev.catalogue_provenance(index.resolve(), products, Path("tests/fixtures/feed_sample.xml"))
    missing = ev.target_status({})
    assert all(t["status"] == "unavailable" for t in missing.values())
    q = {"hit_at_1": 0.94, "recall_at_4": 0.96, "intent_accuracy": 0.91}
    result = {"quality": q, "per_query": {"x": {"trace": {"fast_path": True, "latency_ms": 1001}}}}
    datasets = {"main": {"splits": {"test": {"systems": {"agent": result, "rules": result}}}}}
    targets = ev.target_status(datasets)
    assert targets["main_test_agent_hit_at_1"]["status"] == "fail"
    assert targets["main_test_agent_recall_at_4"]["status"] == "pass"
    assert targets["agent_fast_path_max_ms"]["status"] == "fail"
    assert targets["agent_agent_path_p95_ms"]["status"] == "unavailable"
    before = deepcopy(datasets)
    ev.target_status(datasets)
    assert datasets == before


def test_a2_recording_wrapper_is_distinct_from_offline_replay(tmp_path):
    from search.agent.llm import ReplayProvider

    class Live:
        name = "openai"
        model = "private-model-uri"

    assert ev.provider_mode(None) == "none"
    assert ev.provider_mode(ReplayProvider(tmp_path)) == "replay"
    assert ev.provider_mode(ReplayProvider(tmp_path, Live(), record=True)) == "openai_record"
    assert ev.provider_mode(ReplayProvider(tmp_path, Live())) == "openai_readthrough"


def test_a1_recorded_economics_are_separate_from_incremental_replay_cost(monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "2")
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "3")
    trace = {
        "fast_path": False,
        "latency_ms": 1,
        "cost_rub": 0,
        "provider_results": [
            {"latency_ms": 250, "prompt_tokens": 100, "completion_tokens": 20, "cached": True}
        ],
    }
    measured = ev._operations([trace])
    assert measured["cost_rub"] == 0
    assert measured["recorded_usage_cost_rub"] == pytest.approx(0.26)
    assert measured["recorded_usage_cost_per_query_rub"] == pytest.approx(0.26)
    assert measured["observed_provider_latency_metadata"]["p95_ms"] == 250
    assert measured["uncached_provider_responses"] == 0
    assert measured["successful_provider_responses"] == 1


def test_a3_latency_target_uses_raw_values():
    result = {
        "quality": {},
        "per_query": {"x": {"trace": {"fast_path": True, "latency_ms": 999.6}}},
    }
    datasets = {"main": {"splits": {"test": {"systems": {"agent": result, "rules": result}}}}}
    assert ev.target_status(datasets)["agent_fast_path_max_ms"]["status"] == "pass"


def test_a3_cli_releases_settled_heap_on_measurement_failure(tmp_path, index, monkeypatch):
    b2b = synthetic_set(tmp_path, load_products(index))
    calls = []
    monkeypatch.setattr(ev, "get_provider", lambda: None)
    monkeypatch.setattr(ev, "settle_long_lived", lambda: calls.append("settle"))
    monkeypatch.setattr(ev, "release_long_lived", lambda: calls.append("release"))

    def fail(*args, **kwargs):
        raise RuntimeError("synthetic measurement failure")

    monkeypatch.setattr(ev, "evaluate_population", fail)
    with pytest.raises(RuntimeError, match="synthetic measurement failure"):
        ev.main(["--index", str(index), "--datasets", "b2b", "--b2b", str(b2b)])
    assert calls == ["settle", "release"]


@pytest.mark.parametrize(
    ("intent", "kwargs", "expected"),
    [
        ("comparison", {"kind": "software"}, "software_category"),
        ("comparison", {"kind": "hardware"}, "hardware_category"),
        ("product", {"vendors_include": ["Own vendor"]}, "vendor"),
        ("product", {"vendors_include": ["Own vendor"], "family": "Own suite"}, "product"),
        ("product", {"family": "Own suite"}, "product"),
        ("category", {"kind": "software"}, "software_category"),
        ("task", {}, "task"),
        ("nonsense", {}, "unknown"),
    ],
)
def test_review_intent_mapping_uses_prediction_without_reading_expected_label(
    intent, kwargs, expected
):
    record = TaskRecord("own new query", intent, **kwargs)
    assert ev._agent_intent(record, True) == expected
    assert ev._agent_intent(record, False) == intent


def test_review_population_scores_taxonomy_retains_predictions_and_alternates_order(monkeypatch):
    rows = [
        row(query_id="vendor", query="own vendor", intent="vendor"),
        row(query_id="compare", query="compare own suites", intent="software_category"),
        row(query_id="named", query="own named suite", intent="product"),
        row(query_id="layout", query="jdy cyfnbxtcrfz hfrkflrf", intent="product"),
    ]
    predictions = [
        TaskRecord(rows[0]["query"], "product", vendors_include=["Own vendor"]),
        TaskRecord(rows[1]["query"], "comparison", kind="software"),
        TaskRecord(rows[2]["query"], "product", family="Own suite"),
        TaskRecord(rows[3]["query"], "nonsense", source="llm"),
    ]
    by_query = {r["query"]: (r, p) for r, p in zip(rows, predictions, strict=True)}
    order = []

    def fake_agent(query, *args, **kwargs):
        order.append("agent")
        record = by_query[query][1]
        return AgentResult(
            query,
            None,
            [] if record.intent == "nonsense" else [AgentCard("p", "exact", "Own", "sku")],
            [],
            [],
            AgentTrace(record, False, latency_ms=12),
        )

    def fake_rules(query, *args, **kwargs):
        order.append("rules")
        return {
            "understanding": {"intent": by_query[query][0]["intent"]},
            "results": [card(relevant=True)],
        }

    monkeypatch.setattr(ev, "agent_search", fake_agent)
    monkeypatch.setattr(ev, "search", fake_rules)
    measured = ev.evaluate_population(rows, [product()], index=None, knowledge=None, provider=None)
    assert order == ["agent", "rules", "rules", "agent"] * 2
    agent = measured["systems"]["agent"]
    assert agent["quality"]["intent_accuracy"] == 0.75  # Only the genuine nonsense miss.
    for qid in ("vendor", "compare", "named"):
        record = agent["per_query"][qid]
        assert record["metrics"]["intent_accuracy"] == 1
        assert record["trace"]["understood"]["intent"] == record["predicted_intent"]
    findings = ev.dev_shortfalls({"main": {"splits": {"dev": measured}}})
    regression = next(f for f in findings if f["system"] == "agent")
    assert regression["query_id"] == "layout"
    assert regression["cause"] == "live_llm_nonsense_overrides_rules_recognition"
    assert regression["rules_hit_at_1"] == 1
    assert "identity/layout evidence" in regression["module_and_fix"]
    assert not any(f["query_id"] == "compare" for f in findings)


@pytest.mark.parametrize("sku", ["418697", "222702"])
def test_review_real_base_licence_with_repeated_support_type_is_not_support_only(index, sku):
    variant = next(v for p in load_products(index) for v in p.variants if v.sku == sku)
    assert ev._base_status(variant, "new") == "match"


@pytest.mark.parametrize(
    "name", ["Сертификат технической поддержки", "Additional Channel лицензия", "Upgrade лицензия"]
)
def test_review_base_entitlement_param_cannot_hide_explicit_support_or_addon(name):
    variant = Variant(
        "own",
        name,
        "https://example.test",
        params=[{"name": "Тип лицензии", "value": "Полная версия", "unit": None}],
    )
    assert ev._base_status(variant, "new") == "conflict"


def test_review_base_entitlement_keeps_addon_params_while_accepting_included_support():
    variant = Variant(
        "own",
        "Лицензия с техподдержкой",
        "https://example.test",
        description="Тип лицензии: полная версия, техподдержка",
        params=[
            {"name": "Тип лицензии", "value": "Полная версия", "unit": None},
            {"name": "Тип лицензии", "value": "Техподдержка", "unit": None},
        ],
    )
    assert ev._base_status(variant, "new") == "match"
    variant.params.append({"name": "Тип лицензии", "value": "Дополнительный канал", "unit": None})
    assert ev._base_status(variant, "new") == "conflict"


def test_review_comparison_pair_presence_is_separate_from_sku_verification(evidence):
    products = {
        "a": product("a", "Лицензия OwnAlpha Suite"),
        "b": product("b", "Лицензия OwnBeta Suite"),
    }
    r = row(
        query="сравнить OwnAlpha и OwnBeta для команды", category="comparison", exact=["a", "b"]
    )
    both = ev.b2b_record(r, [card("a"), card("b")], products, evidence)
    assert both["comparison_pair"]["both_named_families"] is True
    assert both["comparison_pair"]["both_named_families_sku_verified"] is True
    missing = ev.b2b_record(r, [card("a")], products, evidence)
    assert missing["comparison_pair"]["both_named_families"] is False
    products["b"].variants = []
    invalid_sku = ev.b2b_record(r, [card("a"), card("b")], products, evidence)
    assert invalid_sku["comparison_pair"]["both_named_families"] is True
    assert invalid_sku["comparison_pair"]["both_named_families_sku_verified"] is False
    r["exact"] = ["a"]  # Frozen labels cannot ground the absent second side.
    unknown = ev.b2b_record(r, [card("a")], products, evidence)
    assert unknown["comparison_pair"]["both_named_families"] is None
    summary = ev._b2b_summary([both, missing, invalid_sku, unknown])["comparison_pairs"]
    assert summary == dict(
        queries=4,
        judged_pairs=3,
        unknown_pairs=1,
        both_named_families_shown=2,
        both_named_families_sku_verified=1,
    )


def test_review_default_dev_cli_preserves_final_report(tmp_path, index, monkeypatch):
    b2b = synthetic_set(tmp_path, load_products(index))
    (tmp_path / "reports").mkdir()
    final = tmp_path / "reports/agent_metrics.json"
    final.write_text("previous final report")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(ev, "get_provider", lambda: None)
    monkeypatch.setattr(
        ev.subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(
            args, 0, "a" * 40 if "rev-parse" in args else ""
        ),
    )
    assert ev.main(["--index", str(index), "--datasets", "b2b", "--b2b", str(b2b)]) == 0
    assert final.read_text() == "previous final report"
    report = json.loads((tmp_path / "data/agent_metrics_dev.json").read_text())
    assert report["final"] is False
    assert report["measurement_order"].startswith("alternating")
