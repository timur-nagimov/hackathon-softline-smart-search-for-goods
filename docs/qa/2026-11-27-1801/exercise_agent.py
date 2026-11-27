"""T-1689: one-shot exercise of the merged (not yet served) agent modules over data/index.

Run from the checkout root:
    uv run --offline --no-sync python docs/qa/2026-11-27-1801/exercise_agent.py
No network and no key: provider modes are none, replay (empty recordings) and fake.
"""

import json
import sys
import time
from pathlib import Path

from search.agent.bundle import build_bundle
from search.agent.clarify import apply_answers, clarifying_questions
from search.agent.contracts import TaskRecord, validate_llm_record
from search.agent.llm import FakeProvider, LLMError, get_provider
from search.agent.parse import parse_task, prepare_catalogue
from search.agent.profiles import PROFILES, apply_profile, profile_bias
from search.agent.telemetry import AgentTelemetry
from search.agent.tools import CatalogTools
from search.build import load_products

HERE = Path(__file__).resolve().parent
QUERIES = [
    "astra linux",
    "антивирус кроме Kaspersky",
    "антивирус, не касперский",
    "нужно защитить 10 ПК на Astra",
    "МойОфис или Р7-Офис",
    "офис на 10 человек до 100000 руб",
    "satra linux special edition",
    "макс патрол epp",
    "Microsoft Office 2019",
    "AnyDesk",
    "сервер",
    "рецепт торта",
    "",
    "!!!",
    "windows 10 pro",
    "drweb",
    "аналог teamviewer",
]


def record_summary(record):
    data = record.to_dict()
    return {
        key: data[key]
        for key in (
            "intent",
            "kind",
            "category",
            "vendors_include",
            "vendors_exclude",
            "family",
            "edition",
            "version",
            "constraints",
            "segment",
            "search_queries",
            "source",
            "confidence",
        )
    }


def main():
    report = {
        "provider_env": {},
        "parse": [],
        "fallbacks": {},
        "tools": {},
        "clarify": [],
        "bundle": [],
        "profiles": {},
        "telemetry": {},
    }
    fixture = "--fixture" in sys.argv
    if fixture:
        from search.feed import parse_feed

        products = parse_feed(Path("tests/fixtures/feed_sample.xml"))
    else:
        products = load_products(Path("data/index/products.json"))
    report["catalogue_products"] = len(products)
    for label, env in (
        ("none", {}),
        ("bogus", {"SEARCH_LLM_PROVIDER": "bogus"}),
        ("openai-without-key", {"SEARCH_LLM_PROVIDER": "openai"}),
        ("replay", {"SEARCH_LLM_PROVIDER": "replay"}),
    ):
        try:
            provider = get_provider(env)
            report["provider_env"][label] = type(provider).__name__ if provider else None
        except LLMError as error:
            report["provider_env"][label] = f"LLMError: {error}"
    started = time.perf_counter()
    prepare_catalogue(products)
    report["prepare_catalogue_s"] = round(time.perf_counter() - started, 3)

    replay = get_provider({"SEARCH_LLM_PROVIDER": "replay"})
    for query in QUERIES:
        for mode, provider in (("none", None), ("replay-empty", replay)):
            record, meta = parse_task(query, products, provider=provider)
            report["parse"].append(
                {
                    "query": query,
                    "provider": mode,
                    "fast_path": meta["fast_path"],
                    "error": meta["error"],
                    "notes": meta["notes"],
                    "latency_ms": round(meta["latency_ms"], 1),
                    "record": record_summary(record),
                }
            )

    # Provider failure modes must fall back to the rules record.
    query = "нужно защитить 10 ПК на Astra"

    def slow(**_):
        time.sleep(2.0)
        raise LLMError("slow")

    def broken(**_):
        raise RuntimeError("boom")

    rules_record, _ = parse_task(query, products)
    valid = {
        k: v
        for k, v in rules_record.to_dict().items()
        if k not in {"query", "source", "confidence"}
    } | {"intent": "task", "kind": "software", "category": "Антивирусы", "vendors_exclude": []}
    report["fallbacks"]["llm_schema_errors_for_rules_record"] = validate_llm_record(valid)
    for label, provider, timeout in (
        ("timeout", FakeProvider(slow), 0.5),
        ("error", FakeProvider(broken), 3.0),
        ("invalid", FakeProvider(lambda **_: {"intent": 5}), 3.0),
        ("valid", FakeProvider(lambda **_: valid), 3.0),
    ):
        started = time.perf_counter()
        record, meta = parse_task(query, products, provider=provider, timeout_s=timeout)
        report["fallbacks"][label] = {
            "wall_s": round(time.perf_counter() - started, 3),
            "fast_path": meta["fast_path"],
            "error": meta["error"],
            "notes": meta["notes"],
            "source": record.source,
            "intent": record.intent,
        }

    tools = CatalogTools(products, index_dir=None if fixture else Path("data/index"))

    def short(rows):
        return [
            [row.get("product_key"), row.get("title"), row.get("vendor"), row.get("section")]
            for row in rows
        ]

    report["tools"]["search_antivirus_exclude_kaspersky"] = short(
        tools.search_catalog("антивирус", {"vendors_exclude": ["Kaspersky"]}, limit=6)
    )
    report["tools"]["search_antivirus_kind_hardware"] = short(
        tools.search_catalog("антивирус", {"kind": "hardware"}, limit=4)
    )
    report["tools"]["search_limit_zero"] = tools.search_catalog("антивирус", limit=0)
    product = tools.get_product("group:3761")
    report["tools"]["get_product_ksos"] = {
        "title": product.get("title"),
        "variants": len(product.get("variants", [])),
    }
    report["tools"]["get_product_unknown"] = tools.get_product("group:nope")
    report["tools"]["select_sku_ksos_10_devices_24m"] = tools.select_sku(
        "group:3761", {"devices": 10, "duration_months": 24, "budget_rub": 50000}
    )
    report["tools"]["select_sku_csp_v40"] = tools.select_sku("group:22268", {"os": "Windows"})
    report["tools"]["select_sku_unknown"] = tools.select_sku("group:nope", {"users": 5})
    report["tools"]["analogs_office"] = short(tools.find_analogs("group:391338"))
    report["tools"]["analogs_anydesk"] = short(tools.find_analogs("group:306539"))
    report["tools"]["cross_sell_astra"] = short(tools.cross_sell(["group:121231"]))
    report["tools"]["cross_sell_unknown"] = tools.cross_sell(["group:nope"])
    report["tools"]["calls"] = [
        [call.tool, call.result_count, round(call.latency_ms, 1)] for call in tools.calls
    ]

    for query, answers in (
        ("нужно защитить ПК", {"os": "Astra Linux", "devices": "10"}),
        ("офис для компании", {"os": "Linux", "users": "-3"}),
        ("офис на 10 человек на линуксе", {}),
        ("astra linux", {}),
    ):
        record, _ = parse_task(query, products)
        questions = clarifying_questions(record)
        row = {
            "query": query,
            "intent": record.intent,
            "questions": [[q["id"], q["text"]] for q in questions],
        }
        try:
            row["applied"] = apply_answers(record, answers).constraints.to_dict()
        except (ValueError, TypeError) as error:
            row["applied"] = f"{type(error).__name__}: {error}"
        report["clarify"].append(row)

    for query, anchors in (
        ("нужно защитить 10 ПК на Astra", ["group:121231"]),
        ("рабочее место на astra linux", ["group:121231"]),
        ("электронная подпись", ["group:22268"]),
        ("рецепт торта", []),
    ):
        record, _ = parse_task(query, products)
        kit = build_bundle(record, anchors, products)
        report["bundle"].append(
            {
                "query": query,
                "intent": record.intent,
                "items": [
                    {
                        key: item.get(key)
                        for key in (
                            "role",
                            "product_key",
                            "title",
                            "selected_sku",
                            "price",
                            "why_together",
                            "checks",
                        )
                    }
                    for item in kit
                ],
            }
        )

    record, _ = parse_task("антивирус", products)
    candidates = tools.search_catalog("антивирус", limit=8)
    report["profiles"]["ids"] = sorted(PROFILES)
    for profile_id in ("gov", "smb", "enterprise", None):
        profiled = apply_profile(record, profile_id)
        report["profiles"][str(profile_id)] = {
            "constraints": profiled.constraints.to_dict(),
            "segment": profiled.segment,
            "order": [c["title"] for c in profile_bias(candidates, profile_id)][:4],
        }
    try:
        apply_profile(record, "unknown-profile")
        report["profiles"]["unknown"] = "accepted"
    except (KeyError, ValueError) as error:
        report["profiles"]["unknown"] = f"{type(error).__name__}: {error}"

    telemetry = AgentTelemetry(max_samples=3)
    for latency, fast in ((120.0, True), (2500.0, False), (900.0, False), (40.0, True)):
        telemetry.observe(
            {
                "fast_path": fast,
                "latency_ms": latency,
                "cost_rub": 0.02,
                "cache_hits": 0,
                "llm_calls": int(not fast),
                "prompt_tokens": 100,
                "completion_tokens": 20,
            }
        )
    try:
        telemetry.observe({"fast_path": "yes"})
    except ValueError as error:
        report["telemetry"]["malformed"] = str(error)
    report["telemetry"]["snapshot"] = telemetry.snapshot()
    report["task_record_roundtrip"] = TaskRecord.from_dict(record.to_dict()) == record
    (HERE / ("fixture-agent-modules.json" if fixture else "agent-modules.json")).write_text(
        json.dumps(report, ensure_ascii=False, indent=1, default=str) + "\n"
    )
    for row in report["parse"]:
        if row["provider"] == "none":
            rec = row["record"]
            print(
                f"{row['query'][:32]:32} fast={row['fast_path']!s:5} {rec['intent']:9} "
                f"kind={rec['kind']} cat={str(rec['category'])[:24]} "
                f"inc={rec['vendors_include'][:2]} exc={rec['vendors_exclude']} "
                f"fam={rec['family']} ver={rec['version']} q={rec['search_queries'][:2]}"
            )
    print(
        json.dumps(
            {
                key: report[key]
                for key in ("provider_env", "fallbacks", "clarify", "profiles", "telemetry")
            },
            ensure_ascii=False,
            default=str,
        )[:6000]
    )


if __name__ == "__main__":
    main()
