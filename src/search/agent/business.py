"""Offline business agents over validated local search observations.

Run python -m search.agent.business --events events.jsonl --index data/index
--out reports/business_agents. No knowledge file is changed by a proposal.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

from rapidfuzz import fuzz, process

from search import project_path
from search.build import load_products
from search.catalogue_prices import catalogue_price_population
from search.effect import catalogue_effect_scenarios, effect_scenarios
from search.event_analytics import load_events
from search.knowledge import evidence, load_knowledge
from search.normalize import compact, normalize
from search.understand import _EDITION, _family_member, _identity, _without_platform

PROPOSAL = "proposal, needs human check"
SECTIONS = {
    "analyst": "Failed-search analyst",
    "content_manager": "Content manager",
    "product_manager": "Product manager",
    "ecom": "E-com money estimate",
}


def _counts(values):
    return [{"value": key, "count": n} for key, n in
            sorted(Counter(values).items(), key=lambda item: (-item[1], item[0]))]


def _vocabulary(products, knowledge_dir):
    """Resolve only identity vocabulary; relationships are never treated as aliases."""
    terms = defaultdict(lambda: {"keys": set(), "evidence": []})

    def add(label, keys, proof):
        term = compact(label)
        if term and keys:
            terms[term]["keys"].update(keys)
            terms[term]["evidence"].append({"label": label, **proof})

    keys = {p.product_key for p in products}
    catalogue_names = {compact(p.name) for p in products}
    for product in products:
        add(product.name, [product.product_key], {"source": "catalogue title"})
        add(product.vendor, [product.product_key], {"source": "catalogue vendor"})
    for row in load_knowledge(knowledge_dir):
        if row["type"] not in {"alias", "slang", "former_name"}:
            continue
        target = row["target"]
        resolved = {target} & keys
        if target.startswith("vendor:"):
            resolved = {p.product_key for p in products
                        if compact(p.vendor) == compact(target[7:])}
        elif target.startswith("family:"):
            resolved = {p.product_key for p in products if _family_member(p, target[7:])}
            if "product_keys" in row:
                resolved &= set(row["product_keys"])
            # The canonical family spelling and its sourced aliases share the
            # same identity, even when catalogue titles append edition labels.
            if compact(target[7:]) not in catalogue_names:
                add(target[7:], resolved, evidence(row))
        # Surviving literal catalogue identities outrank historical renames.
        if compact(row["source"]) in catalogue_names:
            continue
        add(row["source"], resolved, evidence(row))
    return dict(terms)


def _match(query, vocabulary):
    term = compact(query)
    if not term or not vocabulary:
        return None
    # Historical names are directed whole identities, not fuzzy prefixes for
    # other plans (e.g. Azure AD B2C). Keep the committed scope in the evidence.
    choices = sorted(label for label, entry in vocabulary.items()
                     if label == term or any(proof.get("relation") != "former_name"
                                             for proof in entry["evidence"]))
    # Full-string similarity avoids promoting a short shared token to an identity.
    best = process.extractOne(term, choices, scorer=fuzz.ratio, score_cutoff=72)
    method = "full_string_ratio"
    if best is None and len(term) >= 10:
        # Feed titles often append long edition names. A qualified query can be a
        # fuzzy prefix of one, but short generic words must not unlock this path.
        choices = [label for label in choices if len(label) >= len(term)]
        best = process.extractOne(term, choices, scorer=fuzz.partial_ratio, score_cutoff=90)
        method = "qualified_query_partial_ratio"
    if best is None:
        return None
    label, similarity, _ = best
    return {"matched_term": label, "similarity": round(similarity, 2),
            "similarity_method": method,
            "target_product_keys": sorted(vocabulary[label]["keys"]),
            "evidence": vocabulary[label]["evidence"]}


def _alias_identity(query, constraints=None):
    """Keep the observed spelling, removing purchase and platform syntax."""
    text = normalize(query)
    platforms = (constraints or {}).get("os", [])
    if not isinstance(platforms, list):
        platforms = [platforms]
    for platform in platforms:
        if isinstance(platform, str) and normalize(platform):
            # Remove the requirement clause, preserving OS words in identities
            # such as Windows Server even when Windows is also a parsed constraint.
            text = re.sub(
                rf"\b(?:for|on|under|для|под|на)\s+{re.escape(normalize(platform))}(?!\w)",
                " ", text,
            )
    text = _identity(_without_platform(text))
    text = re.sub(_EDITION, " ", text)
    # Agent-parsed editions need not include the explicit 'edition' marker.
    for key in ("edition", "os_edition"):
        value = (constraints or {}).get(key)
        if isinstance(value, str) and normalize(value):
            text = re.sub(rf"(?<!\w){re.escape(normalize(value))}(?!\w)", " ", text)
    filler = {"куплю", "хочу", "пожалуйста", "нужно", "лицензии", "лицензию", "лицензий",
              "buy", "need", "please", "for", "on", "under", "license", "licenses"}
    return " ".join(word for word in text.split() if word not in filler)


def _known_alias(term, match, vocabulary):
    """A spelling already known for a proposed target needs no new alias."""
    keys = set(match["target_product_keys"])
    return any(
        keys & entry["keys"] and any(
            compact(_alias_identity(proof["label"])) == compact(term)
            for proof in entry["evidence"]
        )
        for entry in vocabulary.values()
    )


def _failure(event):
    rows = event["result_observations"]
    reasons = []
    if not rows:
        reasons.append("empty_results")
    if event["actual_relevant_count"] == 0:
        reasons.append("zero_relevant")
    elif not any(row["relevant"] for row in rows):
        reasons.append("no_relevant_displayed_card")
    if any(status != "match" for row in rows if row["relevant"]
           for status in row["constraint_status"].values()):
        reasons.append("weak_constraint_evidence")
    return reasons


def _demand(events, products):
    by_key = {p.product_key: p for p in products}

    def summarize(rows):
        categories, vendors = [], []
        for event in rows:
            # Count each dimension once per query; fallback cards are not demand.
            matched = [by_key[r["product_key"]] for r in event["result_observations"]
                       if r["relevant"] and r["product_key"] in by_key]
            categories.extend(sorted({c for p in matched for c in p.category_path}))
            vendors.extend(sorted({p.vendor for p in matched if p.vendor}))
        return {"event_count": len(rows),
                "intents": _counts(e["observed_intent"] for e in rows),
                "categories": _counts(categories), "vendors": _counts(vendors)}

    days = sorted({e["observed_at"][:10] for e in events})
    return {**summarize(events), "by_day": [
        {"day": day, **summarize([e for e in events if e["observed_at"][:10] == day])}
        for day in days],
        "interpretation": "Local query counts, not customer demand or popularity. "
        "Categories/vendors are inferred from relevant displayed families only; "
        "unresolved queries are not assigned a category/vendor. No events on an "
        "unlisted day does not prove zero traffic."}


def build_report(events_path, products, *, knowledge_dir="knowledge"):
    """Return four reviewable sections; count sources separately, never as traffic."""
    products = list(products)
    events, diagnostics = load_events(events_path)
    vocabulary = _vocabulary(products, knowledge_dir)
    identities = {e["query"]: _alias_identity(e["query"], e["explicit_constraints"])
                  for e in events}
    matches = {query: _match(term, vocabulary) for query, term in identities.items()}
    grouped = defaultdict(list)
    for event in events:
        if _failure(event):
            match = matches[event["query"]]
            identity = (tuple(match["target_product_keys"]) if match
                        else (compact(event["query"]),))
            grouped[(event["context"]["source"], event["observed_intent"], identity)].append(event)
    clusters, proposals, gaps = [], [], []
    for (source, intent, identity), rows in sorted(grouped.items()):
        examples = _counts(e["query"] for e in rows)
        cluster_id = f"cluster-{len(clusters) + 1}"
        cluster = {"id": cluster_id, "source": source, "intent": intent,
                   "normalized_identity": list(identity), "count": len(rows),
                   "examples": examples,
                   "reasons": _counts(reason for e in rows for reason in _failure(e))}
        clusters.append(cluster)
        missing = sorted({t for e in rows for t in e["missing_targets"]})
        if missing or not matches[rows[0]["query"]]:
            gaps.append({"cluster_id": cluster_id, "source": source, "count": len(rows),
                         "queries": examples, "missing_targets": missing, "status": PROPOSAL,
                         "reason": "Observed missing identity or no sufficiently similar "
                         "catalogue/alias term. A review signal, not proof of catalogue absence."})
    # Successful searches can reveal new spellings without a failed-search cluster.
    cluster_for_query = {(c["source"], example["value"]): c["id"]
                         for c in clusters for example in c["examples"]}
    observations = defaultdict(list)
    for event in events:
        observations[(event["context"]["source"], event["query"])].append(event)
    for (source, query), rows in sorted(observations.items()):
        term, match = identities[query], matches[query]
        if not match or _known_alias(term, match, vocabulary):
            continue
        proposals.append({"cluster_id": cluster_for_query.get((source, query)),
                          "source": source, "query_term": term, "status": PROPOSAL, **match,
                          "rationale": "Residual identity spelling has fuzzy similarity to "
                          "catalogue identity or sourced alias; not verified equivalence. "
                          "Purchase constraints removed; review target scope first.",
                          "example_queries": _counts(e["query"] for e in rows)})
    clusters.sort(key=lambda c: (-c["count"], c["id"]))
    model = catalogue_effect_scenarios(products)
    population = catalogue_price_population(products)
    allocations = []
    for cluster in clusters[:10]:
        total = sum(c["count"] for c in clusters if c["source"] == cluster["source"])
        share = cluster["count"] / total
        scenario = effect_scenarios(
            population.prices, failure_rate=model["assumptions"]["failure_rate"] * share)
        scenario["assumptions"]["price_unit"] = "RUB"
        allocations.append({"cluster_id": cluster["id"], "source": cluster["source"],
                            "assumed_share_of_failures": share, "model": scenario})
    incomplete = any(diagnostics[k] for k in
                     ("malformed_lines", "duplicate_events", "conflicting_event_ids"))
    return {
        "schema_version": 1,
        "status": "unavailable_no_events" if not events else "partial" if incomplete
        else "available",
        "diagnostics": diagnostics,
        "source_counts": _counts(e["context"]["source"] for e in events),
        "analyst": {"clusters": clusters,
                    "limitations": "Schema-v1 events do not record exact sections, scores or "
                    "clicks. No click-free or no-exact-card claim is inferred. Relevance is "
                    "engine evidence, not human quality judgment."},
        "content_manager": {"alias_proposals": proposals, "catalogue_gaps": gaps},
        "product_manager": {source: _demand(
            [e for e in events if e["context"]["source"] == source], products)
            for source in sorted({e["context"]["source"] for e in events})},
        "ecom": {"baseline_model": model, "top_cluster_scenarios": allocations,
                 "allocation_assumption": "Within each source, assume the observed failed "
                 "cluster shares represent the model's 40% failures. Sources are independent "
                 "alternative scenarios: never add them. Synthetic counts are not traffic. "
                 "Recovery/conversion and 500 searches/day remain assumptions. Fixing an "
                 "alias is not demonstrated to recover a search or produce a sale."},
    }


def render_html(report):
    """Standalone, inert, responsive report with all dynamic content escaped."""
    # Lazy import because analytics also uses the unchanged report builder.
    from search.analytics import (
        BUSINESS_SECTIONS,
        _business_analyst,
        _business_content,
        _business_demand,
        _business_money,
        _details,
        _table,
    )

    titles = dict(BUSINESS_SECTIONS)
    titles.update(status="Статус", source_counts="Источники событий", diagnostics="Диагностика")
    renderers = dict(
        zip(
            SECTIONS,
            (_business_analyst, _business_content, _business_demand, _business_money),
            strict=True,
        )
    )
    parts = [
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>Агенты для бизнеса</title><style>",
        "body{font:16px system-ui;max-width:1000px;margin:auto;padding:1rem;"
        "overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;"
        "font:14px system-ui}section{border-top:1px solid #aaa;padding:1rem 0}",
        ".scroll{overflow:auto}td,th{padding:8px;text-align:left}",
        "</style></head><body><h1>Агенты для бизнеса</h1>",
        "<p>Локальные наблюдения и предложения требуют проверки человеком. "
        "Финансовые сценарии — допущения, а не измеренные продажи.</p>",
    ]
    for key in ("status", "source_counts", "diagnostics", *SECTIONS):
        title = titles[key]
        payload = escape(json.dumps(report[key], ensure_ascii=False, indent=2), quote=True)
        if key in renderers:
            overview = renderers[key](report[key])
        elif key == "status":
            overview = _table(["Отчёт", "Статус"], [("События поиска", report[key])])
        elif key == "source_counts":
            overview = _table(
                ["Источник", "Событий"], [(row["value"], row["count"]) for row in report[key]]
            )
        else:
            overview = _table(
                ["Показатель", "Значение"],
                [
                    ("Нечитаемые строки", report[key].get("malformed_lines", 0)),
                    ("Повторные события", report[key].get("duplicate_events", 0)),
                    ("Конфликты идентификаторов", report[key].get("conflicting_event_ids", 0)),
                ],
            )
        # Preserve the direct raw payload for existing report consumers; the
        # expandable evidence gives people the same unchanged machine values.
        parts.append(
            f'<section id="{key}"><h2>{title}</h2>{overview}<pre hidden>{payload}</pre>'
            + _details("Исходные данные JSON", report[key])
            + "</section>"
        )
    return "\n".join([*parts, "</body></html>"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", required=True, type=Path)
    parser.add_argument("--index", type=Path, default=project_path("data/index"))
    parser.add_argument("--knowledge", type=Path, default=project_path("knowledge"))
    parser.add_argument("--out", type=Path, default=Path("reports/business_agents"))
    args = parser.parse_args(argv)
    if not args.events.is_file():
        parser.error(f"Events file missing: {args.events}. Produce a JSONL log with "
                     "search.events.build_event and append_event from search responses; "
                     "label synthetic records context.source='fixture' or 'mock'.")
    try:
        outputs = [args.out / f"business_agents.{suffix}" for suffix in ("json", "html")]
        inputs = {args.events.resolve(), args.index.resolve(),
                  (args.index / "products.json").resolve()}
        if any(path.resolve() in inputs for path in outputs):
            raise ValueError("Input and output paths must be different")
        report = build_report(args.events, load_products(args.index), knowledge_dir=args.knowledge)
        args.out.mkdir(parents=True, exist_ok=True)
        outputs[0].write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
                              + "\n", encoding="utf-8")
        outputs[1].write_text(render_html(report), encoding="utf-8")
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    print(f"{report['status']}: wrote {outputs[0]} and {outputs[1]}")
    print("Money assumptions: " + json.dumps(report["ecom"]["baseline_model"]["assumptions"],
                                            ensure_ascii=False, allow_nan=False))
    return 0 if report["status"] == "available" else 1


if __name__ == "__main__":
    raise SystemExit(main())
