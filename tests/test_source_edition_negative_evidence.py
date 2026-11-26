"""Strict public selected-SKU edition audit; every catalogue row is synthetic.

One-shot evidence: uv run --offline --no-sync python
tests/test_source_edition_negative_evidence.py --record OUTPUT.json
"""

import argparse
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
KEY = "synthetic:orchid-ledger"
FAMILY = "Orchid Ledger"


def case(identifier, values=(), *, title=FAMILY, requested="Special Edition",
         allowed=("conflict", "unknown"), acceptance="A1", reason):
    return {
        "id": identifier,
        "query": f"{FAMILY} {requested}",
        "requested_edition": requested.lower(),
        "allowed_statuses": list(allowed),
        "acceptance": acceptance,
        "reason": reason,
        "variant": Variant(
            identifier, title, f"https://example.invalid/synthetic/{identifier}",
            price=37, available=True,
            params=[{"name": "Редакция", "value": value, "unit": None} for value in values],
        ).to_dict(),
    }


CASES = [
    case("positive-special", ["Special Edition"], allowed=("match",),
         reason="An affirmative edition field proves the ordinary positive control."),
    case("positive-common", ["Common Edition"], requested="Common Edition", allowed=("match",),
         reason="The opposite ordinary edition also works without a family alias."),
    case("positive-title", title=f"{FAMILY} Special Edition", allowed=("match",),
         reason="An affirmative purchased-SKU title is valid when no field is present."),
    case("unknown-absent", allowed=("unknown",),
         reason="A neutral title and absent edition field cannot prove an edition."),
    case("unknown-placeholder", ["не определено"], allowed=("unknown",),
         reason="A placeholder supplies no requested edition evidence."),
    case("other-edition", ["Common Edition"], allowed=("conflict",),
         reason="A different affirmative edition conflicts with the requested edition."),
    case("negative-en-field", ["not Special Edition"],
         reason="English negation of the only mentioned edition must not confirm it."),
    case("negative-ru-field", ["не Special Edition"],
         reason="Russian negation must retain the negative meaning of the edition clause."),
    case("excluded-field", ["Special Edition excluded"],
         reason="An explicit excluded clause cannot become affirmative from label presence."),
    case("negative-common-field", ["not Common Edition"], requested="Common Edition",
         reason="Polarity must apply symmetrically to the other extracted edition label."),
    case("negative-en-title", title=f"{FAMILY} not Special Edition",
         reason="A title-only exclusion cannot prove the edition being purchased."),
    case("negative-ru-title", title=f"{FAMILY} не Common Edition", requested="Common Edition",
         reason="Russian title-only exclusion is independent of edition-field handling."),
    case("repeat-positive-negative", ["Special Edition", "not Special Edition"], acceptance="A2",
         reason="A repeated negative assertion prevents confirmation from the positive one."),
    case("repeat-negative-positive", ["not Special Edition", "Special Edition"], acceptance="A2",
         reason="Reversing source order must not erase a contradictory assertion."),
    case("repeat-positive-positive", ["Special Edition", "Special Edition"],
         allowed=("match",), acceptance="A2",
         reason="Identical affirmative repeated fields are an ordinary positive control."),
    case("repeat-distinct", ["Special Edition", "Common Edition"], acceptance="A2",
         reason="Two distinct asserted editions leave the actual purchased edition unresolved."),
    case("transition-from-special", ["Upgrade from Special Edition to Common Edition"],
         acceptance="A2",
         reason="The old edition in a transition is not proof of the purchased edition."),
    case("transition-to-special", ["Upgrade from Common Edition to Special Edition"],
         acceptance="A2",
         reason="Unimplemented transition semantics may stay unknown; no inferred entitlement."),
    case("field-title-disagree", ["Special Edition"], title=f"{FAMILY} Common Edition",
         acceptance="A2",
         reason="An affirmative field must not hide a contradictory purchased-SKU title."),
    case("common-field-title-disagree", ["Common Edition"], title=f"{FAMILY} Special Edition",
         requested="Common Edition", acceptance="A2",
         reason="Field precedence must not hide title conflict in the reverse direction."),
    case("positive-field-negative-title", ["Special Edition"],
         title=f"{FAMILY} not Special Edition", acceptance="A2",
         reason="A selected title exclusion remains evidence even beside an affirmative field."),
    case("negative-field-positive-title", ["not Special Edition"],
         title=f"{FAMILY} Special Edition", acceptance="A2",
         reason="A selected field exclusion remains evidence beside an affirmative title."),
]


def catalogue():
    return Product(KEY, FAMILY, vendor="Synthetic audit only", available=True,
                   variants=[Variant.from_dict(row["variant"]) for row in CASES])


def snapshot(product):
    return json.dumps(product.to_dict(), ensure_ascii=False, separators=(",", ":"))


def select(client, row):
    response = client.get("/variant-badges", params={
        "product_key": KEY, "sku": row["id"], "q": row["query"],
    })
    assert response.status_code == 200
    data = response.json()
    assert (data["product_key"], data["sku"], data["query"]) == (KEY, row["id"], row["query"])
    assert data["badges"] == []
    return data


@pytest.mark.parametrize("row", CASES, ids=lambda row: row["id"])
@pytest.mark.parametrize("path", ["direct", "after-search"])
def test_source_edition_is_justified_for_actual_selected_sku(row, path):
    product = catalogue()
    original = snapshot(product)
    with TestClient(create_app(products=[product])) as client:
        if path == "after-search":
            response = client.get("/search", params={"q": row["query"]})
            assert response.status_code == 200
            constraints = response.json()["understanding"]["constraints"]
            assert constraints["edition"] == row["requested_edition"]
        data = select(client, row)
        # Preserve every ordered repeated parameter, SKU title, identity and URL.
        assert snapshot(client.app.state.by_key[KEY]) == original
        assert snapshot(product) == original
        assert data["constraint_status"]["edition"] in row["allowed_statuses"], row["reason"]


def record(output):
    """Record actual HTTP responses independently of strict pass/fail assertions."""
    product = catalogue()
    observations = []
    searches = {}
    for query in dict.fromkeys(row["query"] for row in CASES):
        rows = [row for row in CASES if row["query"] == query]
        with TestClient(create_app(products=[product])) as client:
            direct = {row["id"]: select(client, row) for row in rows}
            search_response = client.get("/search", params={"q": query})
            assert search_response.status_code == 200
            result = search_response.json()
            searches[query] = result
            assert result["understanding"]["constraints"]["edition"] == rows[0]["requested_edition"]
            for row in rows:
                warm = select(client, row)
                observations.append({
                    "input": row,
                    "direct_selection": direct[row["id"]],
                    "after_search_selection": warm,
                    "source_preserved": snapshot(client.app.state.by_key[KEY]) == snapshot(product),
                    "direct_pass": direct[row["id"]]["constraint_status"]["edition"]
                    in row["allowed_statuses"],
                    "after_search_pass": warm["constraint_status"]["edition"]
                    in row["allowed_statuses"],
                })
    files = [
        "src/search/rank.py", "src/search/understand.py", "src/search/api.py",
        "src/search/models.py", "src/search/normalize.py", str(Path(__file__).relative_to(ROOT)),
    ]
    report = {
        "scope": "Explicitly synthetic catalogue; no original-feed or live-store claim",
        "recorded_at_utc": datetime.now(UTC).isoformat(),
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
        ).strip(),
        "file_sha256": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in files
        },
        "catalogue": product.to_dict(),
        "search_responses": searches,
        "observations": observations,
    }
    Path(output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"cases": len(observations), "direct_pass": sum(
        row["direct_pass"] for row in observations), "after_search_pass": sum(
        row["after_search_pass"] for row in observations)}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True)
    record(parser.parse_args().record)
