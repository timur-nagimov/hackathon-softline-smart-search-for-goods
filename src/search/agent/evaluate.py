"""Frozen agent/rules comparison; never changes labels or tunes the search engine.

Dev: python -m search.agent.evaluate --index data/index
Final: add --split all --final --feed data/feed.xml. Provider settings come from
SEARCH_LLM_*. A none/fake/replay run is explicitly not a live model measurement.
Use --main-split test with --split all to measure main test and both B2B splits
without repeating the larger main dev population.
"""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import shlex
import sqlite3
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from search import project_path
from search.agent.contracts import LLMResult
from search.agent.llm import cost_rub, get_provider
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache, prepare_catalogue, provider_identity
from search.build import load_products
from search.eval import corpus
from search.feed import normalize_vendor
from search.heap import release_long_lived, settle_long_lived
from search.metrics import evaluate, percentile95, safe_ratio
from search.normalize import lemmas, normalize
from search.rank import _capacity, _constraint_status, search

FEED_SHA256 = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
RULE_FIELDS = {
    "excluded_vendor_patterns",
    "exclude_product_keys",
    "required_product_type",
    "required_edition",
    "required_platform",
    "required_version",
    "base_licence_not_add_on",
    "license_type",
    "duration_months",
    "users",
    "devices",
    "budget_rub",
    "deduplicate_models",
    "require_complete_server",
    "absent_identity",
}
LIMITATIONS = [
    "Frozen authored/synthetic queries are not customer demand. No held-out tuning is performed.",
    "B2B positive labels are partial. Label Hit/Recall are lower bounds, not complete truth.",
    "Unknown relevance is neither suitable nor unsuitable. Machine guards apply independently.",
    "Unknown required SKU evidence fails verification and is reported separately from conflicts.",
    "Main/challenge use metrics.py strict retrieval semantics; B2B also scores displayed top-4.",
    "None/fake/replay results do not establish actual live model quality or network latency.",
    "Warm in-process timings exclude imports, catalogue loading and first calls; no HTTP overhead.",
    "The warmed catalogue heap is settled before measurement, matching application startup.",
    "Replay provider latency/tokens are recorded metadata, separate from measured offline latency.",
    "Zero configured token prices mean unconfigured accounting, not a free service.",
    "Intent scoring maps comparison to the legacy category labels and vendor-only product records "
    "to vendor; raw and mapped predictions are retained for every query.",
    "System order alternates per query; the second system can benefit from shared query caches.",
    "Comparison pair presence is separate from relevance/SKU suitability; unresolved named sides "
    "remain unknown rather than receiving credit.",
]


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _contains(text, phrase):
    return bool(re.search(r"(?<!\w)" + re.escape(normalize(phrase)) + r"(?!\w)", normalize(text)))


def _positive_phrase(text, phrase):
    """Negated evidence cannot certify an edition/platform."""
    pattern = r"(?<!\w)" + re.escape(normalize(phrase)) + r"(?!\w)"
    for match in re.finditer(pattern, normalize(text)):
        before = normalize(text)[: match.start()].split()[-3:]
        if not set(before) & {"не", "без", "кроме", "not", "no", "without", "except"}:
            return True
    return False


def load_b2b(directory):
    directory = Path(directory)
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("schema_version") != 2 or manifest.get("dataset_revision") != "2":
        raise ValueError("B2B requires explicit active v2; v1 is archival only")
    for name in ("queries.csv", "README.md", "catalogue_labels.json", "rule_evidence.json"):
        if digest(directory / name) != manifest["files"][name]:
            raise ValueError(f"Frozen B2B hash mismatch: {name}")
    parent = manifest["parent"]
    parent_path = directory / parent["manifest"]
    if digest(parent_path) != parent["sha256"]:
        raise ValueError("Frozen B2B parent manifest mismatch")
    old = json.loads(parent_path.read_text())
    for name, expected in old["files"].items():
        if digest(parent_path.parent / name) != expected:
            raise ValueError(f"Frozen B2B archival v1 mismatch: {name}")
    evidence = json.loads((directory / "rule_evidence.json").read_text())
    if evidence["catalogue_sha256"] != manifest["catalogue"]["sha256"]:
        raise ValueError("B2B evidence catalogue mismatch")
    with (directory / "queries.csv").open(newline="", encoding="utf-8") as stream:
        raw = list(csv.DictReader(stream))
    if len(raw) != manifest["row_count"] or len({r["id"] for r in raw}) != len(raw):
        raise ValueError("Frozen B2B population mismatch")
    rows = []
    for row in raw:
        memberships = [s for s, ids in manifest["splits"].items() if row["id"] in ids]
        if len(memberships) != 1:
            raise ValueError("B2B split membership must be unique")
        rules = json.loads(row["unsuitable_rules"])
        if set(rules) != RULE_FIELDS or "deduplicate_model" in rules:
            raise ValueError("B2B requires all v2 suitability rules")
        models = rules["deduplicate_models"]
        if models is not None and (not isinstance(models, list) or not models):
            raise ValueError("deduplicate_models requires a nonempty list or null")
        for model in models or []:
            if model not in evidence["model_family_groups"]:
                raise ValueError(f"Missing source model group: {model}")
        exact = json.loads(row["acceptable_product_keys"])
        analog = json.loads(row["acceptable_analog_keys"])
        rows.append(
            {
                **row,
                "query_id": row["id"],
                "split": memberships[0],
                "rules": rules,
                "exact": exact,
                "analog": analog,
                "answerable": bool(exact),
                "expected_product_keys": "|".join(exact),
                "phenomenon": row["category"],
            }
        )
    return (
        rows,
        {
            "path": str(directory),
            "dataset_version": manifest["dataset_revision"],
            "manifest_sha256": digest(manifest_path),
            "data_hashes": manifest["files"],
            "parent_manifest_sha256": parent["sha256"],
            "parent": parent,
            "relevance_judgments": manifest["relevance_judgments"],
            "catalogue_sha256": manifest["catalogue"]["sha256"],
        },
        evidence,
    )


def _base_status(variant, license_type):
    licence_params = [
        p["value"] for p in variant.params if re.search(r"тип лиценз", p["name"], re.I)
    ]
    base_entitlement = any(
        re.search(r"полная версия|новая лицензи|full version|new licen[cs]e", value, re.I)
        for value in licence_params
    )
    # Repeated licence-type fields can describe a base licence AND its included support.
    # A full/new entitlement is evidence of a base purchase, not support-only.
    if base_entitlement:
        licence_params = [
            re.sub(r"техподдерж\w*|(?:техническ\w*\s+)?поддержк\w*|support", "", value, flags=re.I)
            for value in licence_params
        ]
    description = variant.description
    if base_entitlement:
        description = re.sub(
            r"техподдерж\w*|(?:техническ\w*\s+)?поддержк\w*|support", "", description, flags=re.I
        )
    text = " ".join([variant.name, description] + licence_params)
    normalized = normalize(text)
    # Included maintenance and platform support are not support-only purchases.
    support = re.sub(
        r"(?:с|со|with|including|включая)\s+(?:техническ\w*\s+)?"
        r"(?:поддержк\w*|техподдержк\w*|support)\b|"
        r"(?:windows|linux|astra)\s+support\b|support\s+(?:included|windows|linux)\b",
        " ",
        normalized,
    )
    if re.search(
        r"\b(?:техподдерж\w*|поддержк\w*|support|training|обучени\w*|"
        r"дополнительн\w*|add on|addon|additional|upgrade|обновлени\w*|апгрейд\w*)\b",
        support,
    ):
        return "conflict"
    if re.search(r"\b(?:продлени\w*|renewal|renew)\b", normalized):
        return "match" if license_type == "renewal" else "conflict"
    if base_entitlement or re.search(
        r"\b(?:лицензи\w*|license|licence|подписк\w*|subscription)\b", normalized
    ):
        return "match"
    return "unknown"


def audit_cards(row, cards, by_key, evidence):
    """Audit every displayed top-four SKU; never trust a card's claimed checks."""
    rules = row["rules"]
    seen = set()
    records = []
    for position, card in enumerate(cards[:4], 1):
        key = card["product_key"]
        product = by_key.get(key)
        checks = {}
        family = key
        if product is None:
            checks["catalogue_identity"] = "conflict"
            variant = None
        else:
            checks["product_type"] = (
                "match" if product.product_type == rules["required_product_type"] else "conflict"
            )
            vendors = product.vendor + " " + str(product.raw_fields.get("vendor", ""))
            vendors += " " + normalize_vendor(product.vendor)
            checks["excluded_vendor"] = (
                "conflict"
                if any(re.search(p, vendors, re.I) for p in rules["excluded_vendor_patterns"])
                else "match"
            )
            checks["excluded_product_key"] = (
                "conflict" if key in rules["exclude_product_keys"] else "match"
            )
            if rules["require_complete_server"]:
                category = " ".join(product.category_path)
                complete = (
                    re.search(r"rack.сервер|микросервер|microserver", category, re.I)
                    and re.search(
                        r"^(?:(?:rack|tower|стоечный) )?(?:сервер|server|микросервер)\b",
                        product.name,
                        re.I,
                    )
                    and not re.search(
                        r"рабочая станция|workstation|шасси|chassis|опци|option|кабель|модуль",
                        product.name,
                        re.I,
                    )
                )
                checks["complete_server"] = "match" if complete else "conflict"
            for model in rules["deduplicate_models"] or []:
                if key in evidence["model_family_groups"][model] or _contains(product.name, model):
                    family = "model:" + model
                    break
            variant = next((v for v in product.variants if v.sku == card.get("selected_sku")), None)
        checks["selected_sku"] = "match" if variant else "unknown"
        checks["distinct_family"] = "conflict" if family in seen else "match"
        seen.add(family)
        if variant is not None:
            text = " ".join(
                [variant.name, variant.description]
                + [p["name"] + " " + p["value"] for p in variant.params]
            )
            for edition in rules["required_edition"]:
                aliases = evidence["edition_aliases"].get(edition, {}).get("aliases", [])
                checks["edition:" + edition] = (
                    "match"
                    if any(_positive_phrase(text, term) for term in [edition, *aliases])
                    else "unknown"
                )
            constraints = {
                name: rules[name]
                for name in ("users", "devices", "duration_months")
                if rules[name] is not None
            }
            for version in rules["required_version"]:
                field = "year" if re.fullmatch(r"20\d{2}", version) else "version"
                checks["version:" + version] = _constraint_status(variant, {field: version})[field]
            checks.update(_constraint_status(variant, constraints))
            # Fixed packs can cover a smaller requested installation. A catalogue
            # sales range is not a fixed pack; retain the core range checks there.
            for name in ("users", "devices"):
                if rules[name] is not None:
                    capacity = _capacity(variant, name)
                    if capacity and capacity[0] == capacity[1] and capacity[1] >= rules[name]:
                        checks[name] = "match"
            for requested in rules["required_platform"]:
                platforms = {
                    "Astra Linux": ["Astra Linux", "Астра Линукс"],
                    "Linux": ["Linux", "Линукс", "Astra", "Астра", "РЕД ОС", "Альт"],
                    "Windows": ["Windows", "Виндовс"],
                }
                checks["platform:" + requested] = (
                    "match"
                    if any(
                        _positive_phrase(text, term)
                        for term in platforms.get(requested, [requested])
                    )
                    else "unknown"
                )
            license_type = rules["license_type"]
            if license_type == "perpetual":
                checks["license_type"] = (
                    "match" if re.search(r"бессроч|perpetual", text, re.I) else "unknown"
                )
            elif license_type is not None:
                checks.update(_constraint_status(variant, {"license_type": license_type}))
            if rules["base_licence_not_add_on"] and product.product_type == "софт":
                checks["base_licence"] = _base_status(variant, license_type)
            if rules["budget_rub"] is not None:
                # A capacity lower bound above the requested quantity is not a purchasable price.
                price = variant.price
                checks["budget_rub"] = (
                    "unknown"
                    if price is None
                    or variant.currency.upper() not in {"RUR", "RUB"}
                    or any(checks.get(k) != "match" for k in ("users", "devices") if rules[k])
                    else "match"
                    if price <= rules["budget_rub"]
                    else "conflict"
                )
                ranged_capacity = any(
                    (capacity := _capacity(variant, name)) and capacity[0] != capacity[1]
                    for name in ("users", "devices")
                    if rules[name] is not None
                )
                if ranged_capacity:
                    checks["budget_rub"] = "unknown"
        if rules["absent_identity"]:
            exact = card.get("role") == "exact" or card.get("section") == "Точное совпадение"
            checks["absent_exact_claim"] = "conflict" if exact else "match"
        if key in row["analog"]:
            disclosed = card.get("role") == "analog" or card.get("section") == "Альтернатива"
            caveat = card.get("reasons") or card.get("explanation")
            checks["analog_disclosure"] = "match" if disclosed and caveat else "conflict"
        violations = [name for name, value in checks.items() if value != "match"]
        records.append(
            {
                "position": position,
                "product_key": key,
                "selected_sku": card.get("selected_sku"),
                "family": family,
                "checks": checks,
                "violations": violations,
                "conflicts": [k for k, v in checks.items() if v == "conflict"],
                "unknown_requirements": [k for k, v in checks.items() if v == "unknown"],
                "unsuitable": bool(violations),
                "label": "exact"
                if key in row["exact"]
                else "analog"
                if key in row["analog"]
                else "unlabelled",
            }
        )
    return records


def _agent_intent(record, legacy):
    if not legacy:
        return record.intent
    if record.intent in {"category", "comparison"}:
        return "hardware_category" if record.kind == "hardware" else "software_category"
    if (
        record.intent == "product"
        and record.vendors_include
        and not record.family
        and not record.category
    ):
        return "vendor"
    return {"nonsense": "unknown"}.get(record.intent, record.intent)


class ObservedProvider:
    """Keep only safe usage metadata; never serialize requests, model URI or secrets."""

    def __init__(self, inner):
        self.inner = inner
        self.name = inner.name
        self.model = inner.model
        self.cache_identity = provider_identity(inner)
        self.results = []
        self.errors = 0

    def complete_json(self, **kwargs):
        try:
            result = self.inner.complete_json(**kwargs)
        except Exception:
            self.errors += 1
            raise
        self.results.append(
            {
                "latency_ms": result.latency_ms,
                "prompt_tokens": result.prompt_tokens,
                "completion_tokens": result.completion_tokens,
                "cached_tokens": result.cached_tokens,
                "cached": result.cached,
            }
        )
        return result


def _latencies(values):
    ordered = sorted(values)
    return {
        "samples": len(values),
        "p50_ms": ordered[math.ceil(0.5 * len(values)) - 1] if values else None,
        "p95_ms": percentile95(values),
        "max_ms": max(values) if values else None,
    }


def _configured_prices():
    prices = {k: os.environ.get(f"SEARCH_LLM_PRICE_{k}_RUB_PER_1K", "0")
              for k in ("IN", "OUT")}
    prices["CACHED"] = os.environ.get("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", prices["IN"])
    # Use the provider's validator even for fake/replay runs and empty measurements.
    cost_rub(LLMResult({}, "validation", 0, 0, 0, True),
             prices["IN"], prices["OUT"], prices["CACHED"])
    return prices


def _operations(traces):
    fast = [t["latency_ms"] for t in traces if t["fast_path"]]
    agent = [t["latency_ms"] for t in traces if not t["fast_path"]]
    provider_results = [r for t in traces for r in t.get("provider_results", [])]
    prices = _configured_prices()
    price_in, price_out, price_cached = (float(prices[k]) for k in ("IN", "OUT", "CACHED"))
    recorded_cost = sum(
        cost_rub(
            LLMResult(
                data={}, model="recorded-usage", prompt_tokens=r["prompt_tokens"],
                completion_tokens=r["completion_tokens"], latency_ms=r["latency_ms"],
                cached=False, cached_tokens=r.get("cached_tokens", 0),
            ),
            price_in, price_out, price_cached,
        )
        for r in provider_results
    )
    return {
        "queries": len(traces),
        "fast_path_share": safe_ratio(len(fast), len(traces)),
        "fast_path": _latencies(fast),
        "agent_path": _latencies(agent),
        **{
            k: sum(t.get(k, 0) for t in traces)
            for k in ("llm_calls", "prompt_tokens", "completion_tokens", "cost_rub", "cache_hits")
        },
        "cost_per_query_rub": safe_ratio(sum(t.get("cost_rub", 0) for t in traces), len(traces)),
        "observed_provider_latency_metadata": _latencies(
            [r["latency_ms"] for r in provider_results]
        ),
        "provider_errors": sum(t.get("provider_errors", 0) for t in traces),
        "successful_provider_responses": len(provider_results),
        "uncached_provider_responses": sum(not r["cached"] for r in provider_results),
        "recorded_usage_cost_rub": recorded_cost,
        "recorded_usage_cost_per_query_rub": safe_ratio(recorded_cost, len(traces)),
        "token_prices_configured": bool(
            price_in or price_out or (price_cached and float(price_cached))
        ),
    }


def provider_mode(provider):
    """A replay wrapper with a live inner provider can make network calls."""
    if provider is None:
        return "none"
    if provider.name == "replay" and getattr(provider, "inner", None) is not None:
        inner = provider_mode(provider.inner)
        return inner + ("_record" if provider.record else "_readthrough")
    return provider.name


def _b2b_summary(records):
    audits = [a for r in records for a in r["audit"]]
    pairs = [r["comparison_pair"] for r in records if r.get("comparison_pair") is not None]
    return {
        "queries": len(records),
        "displayed_top4_cards": len(audits),
        "unsuitable_count": sum(a["unsuitable"] for a in audits),
        "conflicting_cards": sum(bool(a["conflicts"]) for a in audits),
        "unknown_requirement_cards": sum(bool(a["unknown_requirements"]) for a in audits),
        "violations_by_rule": dict(Counter(v for a in audits for v in a["violations"])),
        "unlabelled_top4": sum(a["label"] == "unlabelled" for a in audits),
        "unjudged_top1": sum(r["hit_upper"] > r["hit_lower"] for r in records),
        "judgment_coverage_top4": safe_ratio(
            sum(a["label"] != "unlabelled" for a in audits), len(audits)
        ),
        "judgment_coverage_top1": safe_ratio(
            sum(r["hit_upper"] == r["hit_lower"] for r in records), len(records)
        ),
        "displayed_hit_at_1_lower": safe_ratio(sum(r["hit_lower"] for r in records), len(records)),
        "displayed_hit_at_1_upper": safe_ratio(sum(r["hit_upper"] for r in records), len(records)),
        "suitable_success_at_4_lower": safe_ratio(
            sum(r["success_lower"] for r in records), len(records)
        ),
        "suitable_success_at_4_upper": safe_ratio(
            sum(r["success_upper"] for r in records), len(records)
        ),
        "analog_success_at_4": safe_ratio(sum(r["analog_success"] for r in records), len(records)),
        "shortage_queries": sum(r["distinct_verified_families"] < 4 for r in records),
        "four_distinct_verified_rate": safe_ratio(
            sum(r["distinct_verified_families"] >= 4 for r in records), len(records)
        ),
        "comparison_pairs": {
            "queries": len(pairs),
            "judged_pairs": sum(p["both_named_families"] is not None for p in pairs),
            "unknown_pairs": sum(p["both_named_families"] is None for p in pairs),
            "both_named_families_shown": sum(p["both_named_families"] is True for p in pairs),
            "both_named_families_sku_verified": sum(
                p["both_named_families_sku_verified"] is True for p in pairs
            ),
        },
    }


def comparison_pair(row, audit, by_key):
    """Separate presence of both named sides; unresolved catalogue evidence stays unknown."""
    if row.get("category") != "comparison":
        return None
    parts = re.split(r"\b(?:или|и)\b", normalize(row["query"]), maxsplit=1)
    parts = [re.split(r"\b(?:для|вместо)\b", p, maxsplit=1)[0] for p in parts]
    tokens = [set(lemmas(re.sub(r"\bсравнить\b", "", p)).split()) for p in parts]
    groups = [[], []]
    if len(tokens) == 2:
        # Only source-labelled identities may ground the named sides. A missing side
        # (e.g. an absent vendor) cannot be inferred from arbitrary returned products.
        for key in row["exact"]:
            product = by_key.get(key)
            if product is None:
                continue
            identity = set(lemmas(product.name + " " + product.vendor).split())
            scores = [
                sum(
                    any(t == word or (len(t) >= 5 and word.startswith(t[:5])) for word in identity)
                    for t in side
                )
                for side in tokens
            ]
            if max(scores) > 0 and scores[0] != scores[1]:
                groups[0 if scores[0] > scores[1] else 1].append(key)
    known = all(groups)
    shown = {a["product_key"] for a in audit}
    verified = {a["product_key"] for a in audit if not a["unsuitable"]}
    return {
        "named_sides": parts,
        "catalogue_groups": groups,
        "grounding": "unique name/vendor token evidence within frozen positive identities",
        "both_named_families": all(shown.intersection(g) for g in groups) if known else None,
        "both_named_families_sku_verified": all(verified.intersection(g) for g in groups)
        if known
        else None,
    }


def b2b_record(row, cards, by_key, evidence):
    audit = audit_cards(row, cards, by_key, evidence)

    def known(a):
        return a["label"] in {"exact", "analog"} and not a["unsuitable"]

    def unknown(a):
        return a["label"] == "unlabelled" and not a["conflicts"]

    # Exact hit and analog success remain separate; absent requests use analog success@4.
    hit = bool(audit and audit[0]["label"] == "exact" and not audit[0]["unsuitable"])
    upper = bool(hit or (audit and unknown(audit[0])))
    success = any(known(a) for a in audit)
    return {
        "audit": audit,
        "comparison_pair": comparison_pair(row, audit, by_key),
        "hit_lower": int(hit),
        "hit_upper": int(upper),
        "success_lower": int(success),
        "success_upper": int(success or any(map(unknown, audit))),
        "analog_success": any(a["label"] == "analog" and not a["unsuitable"] for a in audit),
        "distinct_verified_families": len({a["family"] for a in audit if not a["unsuitable"]}),
    }


def paired_comparison(agent, rules):
    """Paired bounds: unknown outcomes can reverse a naive difference of label scores."""
    ids = sorted(set(agent) & set(rules))
    shared = [
        i
        for i in ids
        if all(rows[i]["success_lower"] == rows[i]["success_upper"] for rows in (agent, rules))
    ]
    low = safe_ratio(
        sum(agent[i]["success_lower"] - rules[i]["success_upper"] for i in ids), len(ids)
    )
    high = safe_ratio(
        sum(agent[i]["success_upper"] - rules[i]["success_lower"] for i in ids), len(ids)
    )
    return {
        "metric": "suitable exact-or-analog success@4 on displayed cards",
        "population": len(ids),
        "shared_judged_population": len(shared),
        "shared_judged_ids": shared,
        "shared_judged_coverage": safe_ratio(len(shared), len(ids)),
        "agent_shared_accuracy": safe_ratio(
            sum(agent[i]["success_lower"] for i in shared), len(shared)
        ),
        "rules_shared_accuracy": safe_ratio(
            sum(rules[i]["success_lower"] for i in shared), len(shared)
        ),
        "agent_minus_rules_lower": low,
        "agent_minus_rules_upper": high,
        "status": "unavailable"
        if low is None
        else "pass"
        if low > 0
        else "fail"
        if high <= 0
        else "indeterminate",
    }


def evaluate_population(rows, products, *, index, knowledge, provider, evidence=None):
    by_key = {p.product_key: p for p in products}
    metadata = {
        k: {"category_ids": p.category_ids, "category_path": p.category_path}
        for k, p in by_key.items()
    }
    rankings = {s: {} for s in ("agent", "rules")}
    records = {s: {} for s in rankings}
    traces = {s: [] for s in rankings}
    for number, row in enumerate(rows, 1):
        qid, query = row["query_id"], row["query"]

        def run_rules(query=query):
            started = perf_counter()
            response = search(query, products, index_dir=index, knowledge_dir=knowledge)
            return response, {"latency_ms": (perf_counter() - started) * 1000, "fast_path": True}

        order = ["agent", "rules"] if number % 2 else ["rules", "agent"]
        if order[0] == "rules":
            response, rule_trace = run_rules()
        if provider:
            provider.results.clear()
            provider.errors = 0
        result = agent_search(
            query, products, index_dir=index, knowledge_dir=knowledge, provider=provider
        )
        agent_cards = [c.to_dict() for c in result.cards]
        # Preserve legacy metrics.py's strict retrieval population.
        rankings["agent"][qid] = {
            "results": [{**c, "relevant": c["role"] == "exact"} for c in agent_cards],
            "understanding": {"intent": _agent_intent(result.trace.understood, True)},
        }
        trace = result.trace.to_dict()
        trace.pop("tool_calls")
        trace["provider_results"] = list(provider.results) if provider else []
        trace["provider_errors"] = provider.errors if provider else 0
        traces["agent"].append(trace)
        if order[0] == "agent":
            response, rule_trace = run_rules()
        rankings["rules"][qid] = {
            "results": [
                {"product_key": c["product_key"], "relevant": c.get("relevant")}
                for c in response["results"]
            ],
            "understanding": {"intent": response["understanding"]["intent"]},
        }
        traces["rules"].append(rule_trace)
        for system, cards, timing in (
            ("agent", agent_cards, trace),
            ("rules", response["results"], rule_trace),
        ):
            record = {
                "query_id": qid,
                "query": query,
                "split": row["split"],
                "expected_intent": row["intent"],
                "predicted_intent": result.trace.understood.intent
                if system == "agent"
                else response["understanding"]["intent"],
                "predicted_label_intent": rankings[system][qid]["understanding"]["intent"],
                "measurement_order": order,
                "top4": [
                    {
                        k: c.get(k)
                        for k in ("product_key", "selected_sku", "role", "section", "relevant")
                    }
                    for c in cards[:4]
                ],
                "trace": timing,
            }
            if evidence is not None:
                record.update(b2b_record(row, cards, by_key, evidence))
            records[system][qid] = record
        if number % 25 == 0:
            print(f"  {number}/{len(rows)} queries measured", file=sys.stderr, flush=True)
    systems = {}
    for system in rankings:
        quality = evaluate(rows, rankings[system], products=metadata)
        for qid, metric in quality["per_query"].items():
            records[system][qid]["metrics"] = metric
        systems[system] = {
            "quality": quality["aggregate"],
            "per_phenomenon": quality["per_phenomenon"],
            "operations": _operations(traces[system]),
            "per_query": records[system],
        }
        if evidence is not None:
            systems[system]["b2b"] = _b2b_summary(list(records[system].values()))
    result = {"population": len(rows), "systems": systems}
    if evidence is not None:
        result["comparison"] = paired_comparison(records["agent"], records["rules"])
    return result


def catalogue_provenance(index, products, feed=None, expected_feed=FEED_SHA256, expected_path=None):
    hashes = {
        "index/" + name: digest(index / name)
        for name in ("products.json", "search.sqlite3", "metadata.json")
    }
    metadata = json.loads((index / "metadata.json").read_text())
    verified_feed = False
    if feed is not None:
        hashes["feed.xml"] = digest(feed)
        if hashes["feed.xml"] != expected_feed or metadata["source_sha256"] != expected_feed:
            raise ValueError("Expected feed/index source SHA-256 mismatch")
        verified_feed = True
    expected = None
    if expected_path:
        expected = json.loads(expected_path.read_text())
        if set(expected) != {
            "feed.xml",
            "index/products.json",
            "index/search.sqlite3",
            "index/metadata.json",
        } or any(hashes.get(k) != v for k, v in expected.items()):
            raise ValueError("Independent handoff hashes mismatch or incomplete")
    with sqlite3.connect((index / "search.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("Index integrity check failed")
        count = db.execute("SELECT count(*) FROM products_fts").fetchone()[0]
    variants = sum(len(p.variants) for p in products)
    if (
        count != len(products)
        or metadata["products"] != len(products)
        or metadata["variants"] != variants
    ):
        raise ValueError("Index catalogue counts mismatch")
    full = (
        verified_feed
        and expected_feed == FEED_SHA256
        and len(products) == 12538
        and variants == 136040
    )
    return {
        "index": str(index),
        "feed": str(feed) if feed else None,
        "data_hashes": hashes,
        "expected_feed_sha256": expected_feed,
        "feed_verified": verified_feed,
        "expected_hashes": expected,
        "handoff_manifest_sha256": digest(expected_path) if expected_path else None,
        "build_mode": "independent_handoff" if expected_path else "consumer_local_build",
        "products": len(products),
        "variants": variants,
        "verified_full_catalogue": full,
        "catalogue_date": metadata.get("catalog_date"),
        "source": metadata.get("source"),
        "knowledge_at_build": metadata.get("knowledge"),
    }


def target_status(datasets):
    targets = {}

    def threshold(name, value, bound, relation="ge"):
        good = value is not None and (value >= bound if relation == "ge" else value < bound)
        targets[name] = {
            "value": value,
            "target": bound,
            "relation": relation,
            "status": "unavailable" if value is None else "pass" if good else "fail",
        }

    main = datasets.get("main", {}).get("splits", {}).get("test", {})
    challenge = datasets.get("challenge", {}).get("splits", {}).get("test", {})
    for system in ("agent", "rules"):
        quality = main.get("systems", {}).get(system, {}).get("quality", {})
        for metric in ("hit_at_1", "recall_at_4"):
            threshold(f"main_test_{system}_{metric}", quality.get(metric), 0.95)
        quality = challenge.get("systems", {}).get(system, {}).get("quality", {})
        threshold(f"challenge_{system}_intent_accuracy", quality.get("intent_accuracy"), 0.90)
    b2b = datasets.get("b2b", {}).get("splits", {})
    for split in ("dev", "test"):
        measured = b2b.get(split, {})
        targets[f"b2b_{split}_agent_better_than_rules"] = measured.get(
            "comparison", {"status": "unavailable", "reason": "Split not measured"}
        )
        for system in ("agent", "rules"):
            value = (
                measured.get("systems", {}).get(system, {}).get("b2b", {}).get("unsuitable_count")
            )
            targets[f"b2b_{split}_{system}_unsuitable_zero"] = {
                "value": value,
                "target": 0,
                "status": "unavailable" if value is None else "pass" if value == 0 else "fail",
            }
    for system in ("agent", "rules"):
        all_traces = [
            r["trace"]
            for d in datasets.values()
            for s in d["splits"].values()
            for r in s["systems"][system]["per_query"].values()
        ]
        operations = _operations(all_traces)
        threshold(f"{system}_fast_path_max_ms", operations["fast_path"]["max_ms"], 1000, "lt")
        threshold(f"{system}_agent_path_p95_ms", operations["agent_path"]["p95_ms"], 4000, "lt")
    return targets


def dev_shortfalls(datasets):
    findings = []
    for dataset, info in datasets.items():
        split = info["splits"].get("dev", {})
        for system, measured in split.get("systems", {}).items():
            for record in measured["per_query"].values():
                metric = record["metrics"]
                violations = [v for a in record.get("audit", []) for v in a["violations"]]
                paired = (
                    split["systems"]
                    .get("rules", {})
                    .get("per_query", {})
                    .get(record["query_id"], {})
                )
                understood = record["trace"].get("understood", {})
                nonsense_override = (
                    system == "agent"
                    and record.get("predicted_intent") == "nonsense"
                    and understood.get("source") == "llm"
                    and not record["top4"]
                    and paired.get("metrics", {}).get("hit_at_1") == 1
                )
                slow = record["trace"]["latency_ms"] >= (
                    1000 if record["trace"]["fast_path"] else 4000
                )
                if violations or metric["hit_at_1"] == 0 or metric["intent_accuracy"] == 0 or slow:
                    findings.append(
                        {
                            "dataset": dataset,
                            "system": system,
                            "query_id": record["query_id"],
                            "query": record["query"],
                            "violations": sorted(set(violations)),
                            "hit_at_1": metric["hit_at_1"],
                            "intent_accuracy": metric["intent_accuracy"],
                            "predicted_intent": record.get("predicted_intent"),
                            "predicted_label_intent": record.get("predicted_label_intent"),
                            "expected_intent": record.get("expected_intent"),
                            "latency_ms": record["trace"]["latency_ms"],
                            "latency_bound_exceeded": slow,
                            "rules_hit_at_1": paired.get("metrics", {}).get("hit_at_1"),
                            "cause": "live_llm_nonsense_overrides_rules_recognition"
                            if nonsense_override
                            else "sku_guard_failure"
                            if violations
                            else "intent_miss"
                            if metric["intent_accuracy"] == 0
                            else "label_lower_bound_miss"
                            if metric["hit_at_1"] == 0
                            else "latency_overrun",
                            "module_and_fix": "search.agent.parse/loop: preserve recognized rules "
                            "identity/layout evidence before accepting a live LLM nonsense verdict"
                            if nonsense_override
                            else "search.agent.verify/tools: enforce SKU guards"
                            if violations and system == "agent"
                            else "search.rank/understand: enforce SKU guards; retrieve family"
                            if system == "rules"
                            else "search.agent.loop/tools/search.rank: bound warm tool execution "
                            "within the wall budget"
                            if slow
                            and not violations
                            and metric["intent_accuracy"] != 0
                            and metric["hit_at_1"] != 0
                            else "search.agent.parse/loop: inspect dev intent and family retrieval",
                        }
                    )
    return findings


def render_markdown(report):
    lines = [
        "# Agent versus rules evaluation",
        "",
        f"Provider: **{report['provider']['mode']}**. Git: `{report['git_sha']}`.",
        f"Verified full catalogue: **{report['catalogue']['verified_full_catalogue']}**.",
        f"Timing order: {report['measurement_order']}.",
        f"Intent mapping: `{json.dumps(report['intent_taxonomy'])}`.",
        "Main dev sampling, when requested, is recorded in provenance with the exact selected IDs. "
        "The frozen challenge source has test rows only; diagnostic examples come from dev, "
        "never relabelled challenge rows.",
        "",
        "Reproduce:",
        "",
        "```sh",
        report["command"],
        "```",
        "",
        "| Dataset/split | System | N | Hit@1 | Recall@4 | Intent | Unsuitable | Unknown top4 |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, dataset in report["datasets"].items():
        for split, measured in dataset["splits"].items():
            for system, result in measured["systems"].items():
                q = result["quality"]
                b = result.get("b2b", {})
                lines.append(
                    f"| {name}/{split} | {system} | {measured['population']} | "
                    f"{q['hit_at_1']} | {q['recall_at_4']} | {q['intent_accuracy']} | "
                    f"{b.get('unsuitable_count', 'n/a')} | "
                    f"{b.get('unlabelled_top4', 'n/a')} |"
                )
    lines += ["", "B2B label metrics are lower bounds; unknown labels receive no credit.", ""]
    for split, measured in report["datasets"].get("b2b", {}).get("splits", {}).items():
        lines += [f"B2B {split} paired comparison: `{json.dumps(measured['comparison'])}`.", ""]
        for system, result in measured["systems"].items():
            lines += [f"{system} B2B coverage/shortages: `{json.dumps(result['b2b'])}`.", ""]
    lines += ["## Targets", "", "| Target | Status | Measured |", "|---|---|---|"]
    for name, target in report["target_status"].items():
        lines.append(
            f"| {name} | {target['status']} | {target.get('value', target.get('metric'))} |"
        )
    lines += ["", "## Latency and economics", ""]
    for name, dataset in report["datasets"].items():
        for split, measured in dataset["splits"].items():
            for system, result in measured["systems"].items():
                lines += [f"{name}/{split}/{system}: `{json.dumps(result['operations'])}`.", ""]
    lines += ["## Reproducible dev shortfalls (never tuning examples from test)", ""]
    for finding in report["dev_shortfalls"]:
        lines += [
            f"- {finding['dataset']}/{finding['system']}/{finding['query_id']}: "
            f"{finding['query']} — {finding['cause']}; "
            f"raw={finding['predicted_intent']}, mapped={finding['predicted_label_intent']}, "
            f"expected={finding['expected_intent']}; {finding['latency_ms']:.2f} ms; "
            f"guards={','.join(finding['violations']) or 'none'}; "
            f"{finding['module_and_fix']}."
        ]
    lines += [
        "",
        "## Provenance",
        "",
        "```json",
        json.dumps(
            {
                "catalogue": report["catalogue"],
                "knowledge_hashes": report["knowledge_hashes"],
                "datasets": {n: d["provenance"] for n, d in report["datasets"].items()},
            },
            ensure_ascii=False,
            indent=2,
        ),
        "```",
        "",
        "## Limits",
        "",
    ]
    lines.extend("- " + line for line in report["limitations"])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--split", choices=("dev", "test", "all"), default="dev")
    parser.add_argument(
        "--main-split", choices=("dev", "test", "all"), help="Override --split for main only"
    )
    parser.add_argument(
        "--main-dev-per-phenomenon",
        type=int,
        help="Main dev only: first N query IDs per phenomenon (test/B2B are never sampled)",
    )
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--queries", type=Path, default=project_path("data/eval/queries.csv"))
    parser.add_argument("--challenge", type=Path, default=project_path("data/eval/challenge.csv"))
    parser.add_argument("--b2b", type=Path, default=project_path("data/eval/agent_b2b"))
    parser.add_argument(
        "--datasets",
        nargs="+",
        choices=("main", "challenge", "b2b"),
        default=["main", "challenge", "b2b"],
    )
    parser.add_argument("--knowledge", type=Path, default=project_path("knowledge"))
    parser.add_argument("--feed", type=Path)
    parser.add_argument("--expected-feed-sha256", default=FEED_SHA256)
    parser.add_argument("--expected-hashes", type=Path)
    args = parser.parse_args(argv)
    if (args.split in {"test", "all"} or args.main_split in {"test", "all"}) and not args.final:
        parser.error("test/all splits are frozen; --final is required (never tune on test)")
    if args.main_dev_per_phenomenon is not None and args.main_dev_per_phenomenon < 1:
        parser.error("--main-dev-per-phenomenon must be positive")
    if args.out is None:
        args.out = Path("reports/agent_metrics" if args.final else "data/agent_metrics_dev")
    prices = _configured_prices()
    # Pin a single generation before reading any canonical file.
    index = (args.index / "products.json").resolve(strict=True).parent
    products = load_products(index)
    provenance = catalogue_provenance(
        index, products, args.feed, args.expected_feed_sha256, args.expected_hashes
    )
    raw_provider = get_provider()
    provider = ObservedProvider(raw_provider) if raw_provider else None
    mode = provider_mode(raw_provider)
    datasets = {}
    loaded = []
    for name, path in (("main", args.queries), ("challenge", args.challenge), ("b2b", args.b2b)):
        if name not in args.datasets:
            continue
        if name == "b2b":
            rows, info, evidence = load_b2b(path)
            if provenance["verified_full_catalogue"] and info["catalogue_sha256"] != FEED_SHA256:
                raise ValueError("B2B source differs from measured full catalogue")
        else:
            rows, info = corpus(path)
            evidence = None
        loaded.append((name, rows, info, evidence))
    # Warm an independent organiser query with no provider; never pre-call held-out LLM inputs.
    prepare_catalogue(products)
    search("astra linux", products, index_dir=index, knowledge_dir=args.knowledge)
    agent_search("astra linux", products, index_dir=index, knowledge_dir=args.knowledge)
    clear_response_cache()
    settle_long_lived()
    try:
        for name, rows, info, evidence in loaded:
            splits = {}
            selected_split = (args.main_split or args.split) if name == "main" else args.split
            for split in ("dev", "test"):
                if selected_split != "all" and split != selected_split:
                    continue
                population = [r for r in rows if r["split"] == split]
                if name == "main" and split == "dev" and args.main_dev_per_phenomenon:
                    counts = Counter()
                    selected = []
                    for row in sorted(population, key=lambda r: r["query_id"]):
                        if counts[row["phenomenon"]] < args.main_dev_per_phenomenon:
                            selected.append(row)
                            counts[row["phenomenon"]] += 1
                    info = {
                        **info,
                        "dev_sampling": {
                            "rule": "first query IDs per exact phenomenon; outcome-independent",
                            "per_phenomenon": args.main_dev_per_phenomenon,
                            "available_population": len(population),
                            "selected_query_ids": [r["query_id"] for r in selected],
                        },
                    }
                    population = selected
                if not population:
                    continue
                print(
                    f"Evaluating {name}/{split}: {len(population)} queries ({mode})",
                    file=sys.stderr,
                    flush=True,
                )
                splits[split] = evaluate_population(
                    population,
                    products,
                    index=index,
                    knowledge=args.knowledge,
                    provider=provider,
                    evidence=evidence,
                )
            datasets[name] = {"provenance": info, "splits": splits}
    finally:
        release_long_lived()
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    report = {
        "schema_version": 2,
        "generated_at": datetime.now(UTC).isoformat(),
        "git_sha": revision,
        "git_dirty": bool(dirty),
        "final": args.final,
        "measurement_order": "alternating: odd queries agent/rules, even queries rules/agent",
        "intent_taxonomy": {
            "category_and_comparison": "hardware_category for hardware; else software_category",
            "vendor_only_product": "vendor if vendors_include nonempty and family/category empty",
            "nonsense": "unknown",
            "other": "unchanged; mapping is prediction-only, independent of expected labels",
        },
        "command": shlex.join(
            [
                "uv",
                "run",
                "--offline",
                "--no-sync",
                "python",
                "-m",
                "search.agent.evaluate",
                *(argv if argv is not None else sys.argv[1:]),
            ]
        ),
        "provider": {
            "mode": mode,
            "live_model_evidence": mode.startswith("openai")
            and any(
                s["systems"]["agent"]["operations"]["uncached_provider_responses"] > 0
                for d in datasets.values()
                for s in d["splits"].values()
            ),
            "configured_mode": os.environ.get("SEARCH_LLM_PROVIDER", "none"),
            "prices_rub_per_1k": prices,
        },
        "machine": {"platform": platform.platform(), "python": platform.python_version()},
        "catalogue": provenance,
        "knowledge_hashes": {
            str(p.relative_to(args.knowledge)): digest(p)
            for p in sorted(args.knowledge.rglob("*"))
            if p.is_file()
        },
        "datasets": datasets,
        "target_status": target_status(datasets),
        "dev_shortfalls": dev_shortfalls(datasets),
        "limitations": LIMITATIONS,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    args.out.with_suffix(".md").write_text(render_markdown(report))
    print(f"Wrote {args.out.with_suffix('.json')} and {args.out.with_suffix('.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
