"""Pure JSON-in/JSON-out ranking metrics; no engine, I/O or label changes.

``evaluate(rows, rankings, *, products=None)`` accepts CSV-schema row dictionaries
and query-id -> search response dictionaries (or None for unavailable evidence).
Optional ``products`` is a *complete* catalogue mapping key -> JSON product dict.
It supplies authoritative category metadata and, for category-only labels, IDCG.

Definitions:
* Expected product keys are acceptable alternatives. Hit@1 and Recall@4 are
  binary success at those cutoffs (Recall@4 is NOT full-set product recall).
  Explicit keys take precedence over expected_category, preserving vendor scope.
* Category-only labels match exact category_ids or category_path elements, never
  substrings in product names. Without a complete catalogue, Hit/Recall/MRR use
  card metadata, but nDCG is unavailable: the full category size is unknown.
* nDCG@10 uses binary gain, log2(rank+1) discount and an ideal ranking containing
  min(10, relevant-set size) relevant products. Explicit labels define that set;
  a complete catalogue defines it for category-only labels. Truncated rankings
  are not padded with invented hits. MRR uses the entire strict retrieved ranking.
* Results are deduplicated by product_key, first occurrence wins, BEFORE cutoffs.
  Input order is authoritative, including score ties; scores are not inspected.
* After deduplication, explicit relevant:false cards are display-only fallback.
  Remove them before quality scoring and number remaining candidates from 1:
  Hit@1 uses rank 1, Recall@4 ranks 1–4, nDCG@10 ranks 1–10, MRR all ranks.
  Missing relevant flags retain judged-label behavior for baseline observations;
  relevant:true permits judgment, but does not itself establish a label match.
  Section strings never determine relevance. Cardinality uses all displayed cards.
* No-answer rows have no relevance metrics, but count for cardinality and intent.
  Missing/None responses have no metrics, unlike observed empty results.
  Missing intent/category evidence and zero denominators produce None, not 1.
* Summaries are macro means over available per-query values. Each metric has an
  explicit denominator and coverage against eligible rows; overlapping phenomenon
  tags each receive a row once, without duplicating the aggregate population.

Inputs are not mutated. Output contains only JSON types and finite numbers.
"""

from collections.abc import Iterable, Mapping, Sequence
from math import ceil, fsum, isfinite, log2
from typing import Any

QUALITY = ("hit_at_1", "recall_at_4", "ndcg_at_10", "mrr")
METRICS = (*QUALITY, "empty_rate", "four_card_rate", "intent_accuracy")
DEFINITIONS = {
    "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
    "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
    "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
    "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
    "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
    "retrieval": (
        "After deduplication remove explicit relevant:false cards; "
        "compress remaining ranks from 1. "
        "Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. "
        "Unflagged cards remain eligible for label judgment; sections are ignored."
    ),
    "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
    "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
    "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
    "unavailable": "Missing/None observation is excluded from every metric denominator.",
    "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
    "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None.",
}


def safe_ratio(numerator: float, denominator: int) -> float | None:
    """Return None for a zero denominator, never an invented perfect score."""
    return numerator / denominator if denominator else None


def percentile95(values: Iterable[float]) -> float | None:
    """Nearest-rank p95 of finite nonnegative numeric latencies, in input units.

    Reject invalid samples rather than silently dropping them. Booleans and
    numeric strings are not latency measurements. An empty sample is unavailable.
    """
    samples = list(values)
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
        or value < 0
        for value in samples
    ):
        raise ValueError("latencies must be finite nonnegative numbers")
    samples.sort()
    return float(samples[ceil(0.95 * len(samples)) - 1]) if samples else None


def _parts(value: str) -> list[str]:
    return list(dict.fromkeys(part.strip() for part in value.split("|") if part.strip()))


def _category_match(card: Mapping[str, Any], category: str) -> bool | None:
    fields = [card[field] for field in ("category_ids", "category_path") if field in card]
    if not fields:
        return None
    for field in fields:
        if not isinstance(field, list) or any(not isinstance(item, str) for item in field):
            raise ValueError("category_ids/category_path must be lists of strings")
    return any(category in field for field in fields)


def _unique_cards(response: Mapping[str, Any]) -> tuple[list[dict], int]:
    if not isinstance(response, Mapping):
        raise ValueError("observed response must be an object or None")
    cards = response.get("results")
    if not isinstance(cards, list):
        raise ValueError("observed response requires a results list; use None if unavailable")
    unique = {}
    for card in cards:
        if not isinstance(card, dict) or not isinstance(card.get("product_key"), str):
            raise ValueError("each result requires a string product_key")
        if not card["product_key"].strip():
            raise ValueError("product_key must not be blank")
        unique.setdefault(card["product_key"], card)
    return list(unique.values()), len(cards)


def _predicted_intent(response: Mapping[str, Any]) -> str | None:
    understanding = response.get("understanding")
    if understanding is None:
        return None
    if not isinstance(understanding, Mapping):
        raise ValueError("understanding must be an object or None")
    predicted = understanding.get("intent")
    if predicted is not None and not isinstance(predicted, str):
        raise ValueError("predicted intent must be a string or None")
    return predicted or None


def _quality(row: Mapping[str, Any], cards: list[dict], products: Mapping | None) -> dict:
    expected = set(_parts(row.get("expected_product_keys", "")))
    category = row.get("expected_category", "").strip()
    if expected:
        relevant = [card["product_key"] in expected for card in cards]
        size = len(expected)
        target = "product_keys"
    elif category:
        metadata = [products.get(c["product_key"], c) if products is not None else c for c in cards]
        relevant = [_category_match(card, category) for card in metadata]
        if any(value is None for value in relevant):
            return {"relevance_status": "missing_category_metadata", "target": "category"}
        universe = (
            [_category_match(product, category) for product in products.values()]
            if products is not None
            else None
        )
        size = sum(universe) if universe is not None and None not in universe else None
        if size is not None and any(
            hit and card["product_key"] not in products
            for card, hit in zip(cards, relevant, strict=True)
        ):
            raise ValueError("complete catalogue omits a returned relevant category product")
        target = "category"
    else:
        return {"relevance_status": "missing_target", "target": None}

    first = next((rank for rank, hit in enumerate(relevant, 1) if hit), None)
    dcg = fsum(1 / log2(rank + 1) for rank, hit in enumerate(relevant[:10], 1) if hit)
    ideal = fsum(1 / log2(rank + 1) for rank in range(1, min(10, size or 0) + 1))
    return {
        "relevance_status": "available",
        "target": target,
        "relevant_set_size": size,
        "hit_at_1": float(first == 1),
        "recall_at_4": float(first is not None and first <= 4),
        "ndcg_at_10": dcg / ideal if ideal else None,
        "mrr": 1 / first if first else 0.0,
    }


def _summary(records: Sequence[dict]) -> dict:
    denominators = {key: sum(record[key] is not None for record in records) for key in METRICS}
    answerable = sum(record["answerable"] for record in records)
    eligible = {key: answerable if key in QUALITY else len(records) for key in METRICS}
    eligible["intent_accuracy"] = sum(bool(record["expected_intent"]) for record in records)
    observed = sum(record["observed"] for record in records)
    return {
        **{
            key: safe_ratio(fsum(record[key] for record in records if record[key] is not None), n)
            for key, n in denominators.items()
        },
        "counts": {
            "queries": len(records),
            "observed": observed,
            "unavailable": len(records) - observed,
            "answerable": answerable,
            "no_answer": len(records) - answerable,
            "answerable_observed": sum(r["answerable"] and r["observed"] for r in records),
        },
        "denominators": denominators,
        "coverage": safe_ratio(observed, len(records)),
        "metric_coverage": {key: safe_ratio(n, eligible[key]) for key, n in denominators.items()},
    }


def evaluate(
    rows: Iterable[Mapping[str, Any]],
    rankings: Mapping[str, dict | None],
    *,
    products: Mapping[str, dict] | None = None,
) -> dict:
    """Return per_query, aggregate, per_phenomenon and definitions JSON objects.

    Rows require unique nonblank query_id and answerable (CSV 'true'/'false' or
    JSON bool). Optional intent, phenomenon, expected_product_keys/category are
    strings. Missing rankings and explicit None both mean unavailable evidence.
    Malformed observed responses raise ValueError instead of becoming false zeros.
    ``products`` must describe the complete evaluated catalogue, not just hits.
    """
    if not isinstance(rankings, Mapping):
        raise ValueError("rankings must map query_id to a response or None")
    if products is not None:
        if not isinstance(products, Mapping):
            raise ValueError("products must map product_key to JSON product objects")
        for key, product in products.items():
            if (
                not isinstance(key, str)
                or not key.strip()
                or not isinstance(product, dict)
                or product.get("product_key", key) != key
            ):
                raise ValueError("catalogue keys must agree with JSON product identities")
    per_query = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("each row must be a CSV-schema object")
        for field in ("intent", "phenomenon", "expected_product_keys", "expected_category"):
            if not isinstance(row.get(field, ""), str):
                raise ValueError(f"{field} must be a string")
        query_id = row.get("query_id")
        if not isinstance(query_id, str) or not query_id.strip() or query_id in per_query:
            raise ValueError("query_id must be a unique nonblank string")
        answerable = row.get("answerable")
        if isinstance(answerable, str):
            answerable = {"true": True, "false": False}.get(answerable.strip().lower())
        if not isinstance(answerable, bool):
            raise ValueError("answerable must be true or false")
        response = rankings.get(query_id)
        record = {
            "query_id": query_id,
            "answerable": answerable,
            "observed": response is not None,
            "expected_intent": row.get("intent", ""),
            "phenomena": _parts(row.get("phenomenon", "")),
            "relevance_status": "unavailable" if response is None else "no_answer",
            "target": None,
            "relevant_set_size": None,
            "result_count": None,
            "raw_result_count": None,
            "duplicate_count": None,
            **dict.fromkeys(METRICS),
        }
        if response is not None:
            cards, raw_count = _unique_cards(response)
            record.update(
                result_count=len(cards),
                raw_result_count=raw_count,
                duplicate_count=raw_count - len(cards),
                empty_rate=float(not cards),
                four_card_rate=float(len(cards) >= 4),
            )
            predicted = _predicted_intent(response)
            if predicted is not None and record["expected_intent"]:
                record["intent_accuracy"] = float(predicted == record["expected_intent"])
            if answerable:
                retrieved = [card for card in cards if card.get("relevant") is not False]
                record.update(_quality(row, retrieved, products))
        per_query[query_id] = record

    groups: dict[str, list[dict]] = {}
    for record in per_query.values():
        for tag in record["phenomena"]:
            groups.setdefault(tag, []).append(record)
    return {
        "per_query": per_query,
        "aggregate": _summary(list(per_query.values())),
        "per_phenomenon": {tag: _summary(group) for tag, group in sorted(groups.items())},
        "definitions": dict(DEFINITIONS),
    }
