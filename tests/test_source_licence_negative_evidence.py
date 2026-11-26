"""Strict synthetic source-side audit; queries contain only positive licence types.

Run as a script with --record PATH to retain exact inputs and public responses.
This records defects without changing the pytest oracle or production behaviour.
"""

import argparse
import hashlib
import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.context import apply_context
from search.models import Product, Variant
from search.rank import search
from search.recommend import recommend

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)
NONMATCH = ("conflict", "unknown")
MATCH = ("match",)

# Explicit independent source oracles, never derived with a production parser.
# Tuple: id, ordered licence field values, SKU title, expected new, expected renewal.
CASES = [
    ("ru-new-not-renewal", ["Новая лицензия, не продление"],
     "Synthetic licence", MATCH, NONMATCH),
    ("ru-renewal-not-new", ["Продление, не новая лицензия"],
     "Synthetic licence", NONMATCH, MATCH),
    ("en-new-not-renewal", ["New licence; not a renewal"],
     "Synthetic licence", MATCH, NONMATCH),
    ("en-renewal-not-new", ["Renewal; not a new licence"],
     "Synthetic licence", NONMATCH, MATCH),
    ("ru-negative-only-renewal", ["Без продления"],
     "Synthetic licence", NONMATCH, NONMATCH),
    ("en-negative-only-new", ["Not a new licence"],
     "Synthetic licence", NONMATCH, NONMATCH),
    ("repeated-new-then-renewal", ["Полная", "Продление"],
     "Synthetic licence", NONMATCH, NONMATCH),
    ("repeated-renewal-then-new", ["Продление", "Полная"],
     "Synthetic licence", NONMATCH, NONMATCH),
    ("param-new-title-renewal", ["Полная"],
     "Synthetic licence renewal", NONMATCH, NONMATCH),
    ("param-renewal-title-new", ["Продление"],
     "Synthetic new licence", NONMATCH, NONMATCH),
    ("title-new-not-renewal", [],
     "Synthetic new licence, not renewal", MATCH, NONMATCH),
    ("family-only-no-entitlement", [],
     "Synthetic licence", NONMATCH, NONMATCH),
    ("positive-new-control", ["Полная"],
     "Synthetic licence", MATCH, NONMATCH),
    ("positive-renewal-control", ["Продление"],
     "Synthetic licence", NONMATCH, MATCH),
]
REQUESTS = {"new": "новая лицензия", "renewal": "продление"}


def synthetic_product(case):
    """All titles, prices and clauses here are synthetic, not catalogue evidence."""
    case_id, values, title, _, _ = case
    return Product(
        "synthetic:source-licence", "Synthetic Ledger",
        category_ids=["synthetic:licence-category"], available=True,
        raw_fields={"catalog_date": "2026-11-25", "synthetic": True},
        variants=[Variant(
            case_id, title, "https://example.test/synthetic/" + case_id,
            price=11, available=True,
            params=[{"name": "Тип лицензии", "value": value, "unit": None}
                    for value in values]
            + [{"name": "К-во пользователей до", "value": "7", "unit": None}],
        )],
    )


def canonical_hash(value):
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode()).hexdigest()


def observe(case, requested, directory):
    """Exercise real public callers and retain complete response bodies."""
    product = synthetic_product(case)
    # A family title never establishes the selected variant's licence entitlement.
    if case[0] == "family-only-no-entitlement":
        product.name = "Synthetic Ledger Full"
    query = product.name + " " + REQUESTS[requested]
    original = product.to_dict()
    response = search(query, [product], knowledge_dir=directory)
    profile = {
        "schema_version": 1, "id": "synthetic-audit", "label": "Synthetic audit",
        "synthetic": True, "users": 7,
    }
    contextual = apply_context(response, [product], profile)
    source = Product(
        "synthetic:unavailable", "Synthetic Unavailable",
        category_ids=product.category_ids, available=False,
        raw_fields={"catalog_date": "2026-11-25", "synthetic": True},
        variants=[Variant("unavailable", "Synthetic source",
                          "https://example.test/synthetic/unavailable", price=1)],
    )
    recommended = recommend(
        source.name + " " + REQUESTS[requested], [source, product],
        [source.product_key], directory, now=NOW,
    )
    assert len(recommended) == 1, "Synthetic unavailable source must have one alternative"
    recommendation_context = apply_context(
        {"understanding": {"constraints": {"license_type": requested}},
         "results": [], "recommendations": recommended}, [source, product], profile,
    )
    params = {"product_key": product.product_key, "sku": product.variants[0].sku, "q": query}
    with TestClient(create_app(
        products=[product], knowledge_dir=directory, baseline_dir=directory,
    )) as client:
        # Direct selection interprets q; the second selection reuses cached search constraints.
        direct = client.get("/variant-badges", params=params)
        api_search = client.get("/search", params={"q": query})
        cached = client.get("/variant-badges", params=params)
    assert [direct.status_code, api_search.status_code, cached.status_code] == [200, 200, 200]
    assert response["understanding"]["constraints"] == {"license_type": requested}
    assert api_search.json()["understanding"]["constraints"] == {"license_type": requested}
    assert product.to_dict() == original, "Public evaluation must preserve original source fields"
    return {
        "case_id": case[0], "requested": requested, "query": query,
        "allowed": list(case[3 if requested == "new" else 4]),
        "source": original, "source_sha256": canonical_hash(original),
        "recommendation_source": source.to_dict(),
        "responses": {
            "search": response, "context": contextual,
            "recommend": recommended, "recommend_context": recommendation_context,
            "api_search": api_search.json(), "api_selection_direct": direct.json(),
            "api_selection_cached": cached.json(),
        },
    }


def cards(observation):
    responses = observation["responses"]
    return {
        "search": responses["search"]["results"][0],
        "context": responses["context"]["results"][0],
        "recommend": responses["recommend"][0],
        "recommend_context": responses["recommend_context"]["recommendations"][0],
        "api_search": responses["api_search"]["results"][0],
        "api_selection_direct": responses["api_selection_direct"],
        "api_selection_cached": responses["api_selection_cached"],
    }


@pytest.mark.parametrize("case", CASES, ids=[case[0] for case in CASES])
@pytest.mark.parametrize("requested", REQUESTS)
def test_selected_source_licence_polarity(case, requested, tmp_path):
    observation = observe(case, requested, tmp_path)
    selected = synthetic_product(case).variants[0]
    failures = {}
    for surface, card in cards(observation).items():
        verdict = card["constraint_status"]["license_type"]
        if verdict not in observation["allowed"]:
            failures[surface] = verdict
        if surface.startswith("api_selection"):
            assert card["sku"] == selected.sku
        else:
            assert card["selected_sku"] == selected.sku
            assert (card["price"], card["url"]) == (selected.price, selected.url)
            assert card["variants"][0]["params"] == selected.params
        if surface in {"context", "recommend_context"}:
            assert card["context_evidence"]["params"] == selected.params
            assert card["context_status"] == {"users": "match"}
    assert not failures, (
        f"{case[0]} request={requested}, expected={observation['allowed']}, "
        f"actual={failures}, source_sha256={observation['source_sha256']}"
    )


def record(path):
    observations = []
    with tempfile.TemporaryDirectory() as directory:
        for case in CASES:
            for requested in REQUESTS:
                observations.append(observe(case, requested, Path(directory)))
    runtime = {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in [Path(__file__).resolve()] + [ROOT / "src/search" / name for name in (
            "rank.py", "understand.py", "recommend.py", "context.py", "api.py", "models.py",
        )]
    }
    payload = {"synthetic": True, "runtime_sha256": runtime, "observations": observations}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failures = [
        {"case": row["case_id"], "requested": row["requested"], "surface": surface,
         "allowed": row["allowed"], "actual": card["constraint_status"]["license_type"]}
        for row in observations for surface, card in cards(row).items()
        if card["constraint_status"]["license_type"] not in row["allowed"]
    ]
    print(json.dumps({"observations": len(observations), "surface_failures": len(failures),
                      "failures": failures}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, type=Path)
    record(parser.parse_args().record)
