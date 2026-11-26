"""Tiny synthetic calendar controls through the public recommendation entry point.

example.org URLs and all products/relations below are synthetic, never vendor evidence.
Set CALENDAR_AUDIT_OUTPUT to retain complete inputs, expectations and actual responses.
"""

import gzip
import json
import os
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml

from search.models import Product, Variant
from search.recommend import recommend

ACTIVATIONS = ["2032-02-29T00:00:00+00:00", "2033-01-01T00:00:00+00:00"]
EXPIRATIONS = ["2032-03-01T00:00:00+00:00", "2033-01-01T00:00:00+00:00"]
TICK = timedelta(microseconds=1)


def catalog():
    products = []
    for role, version in (("source", "7.2"), ("target", "8.1")):
        products.append(Product(
            f"synthetic:{role}", f"Synthetic Calendar {role.title()}", available=True,
            raw_fields={"catalog_date": "2031-12-30"},
            variants=[Variant(
                role, f"Synthetic {role} licence", f"https://example.org/sku/{role}",
                price=1234.75 if role == "target" else 500, currency="EUR", available=True,
                params=[
                    {"name": name, "value": value, "unit": None}
                    for name, value in (
                        ("Версия", version), ("ОС", "Linux"),
                        ("Редакция", "Calendar"), ("Архитектура", "x86_64"),
                    )
                ],
            )],
        ))
    return products


def relation(verified_on, kind="complements", *, valid_until="2033-01-02"):
    row = {
        "id": "synthetic:calendar", "source": "synthetic:source", "target": "synthetic:target",
        "type": kind, "direction": "source_to_target",
        "source_url": "https://example.org/synthetic-relationship",
        "verified_on": verified_on, "verified_by": "synthetic calendar audit",
        "reason": "Synthetic directed relation; no vendor claim.",
        "caveat": "Проверьте конфигурацию и лицензию; только синтетический контроль.",
        "evidence_status": {
            "complements": "task_template", "alternative": "functional_alternative",
            "compatible_with": "verified_matrix",
        }[kind],
        "compatibility_badge_eligible": kind == "compatible_with",
    }
    if kind == "compatible_with":
        row.update(matrix_url="https://example.org/synthetic-matrix", valid_until=valid_until)
        for role, version in (("source", "7.2"), ("target", "8.1")):
            row.update({
                f"{role}_sku": role, f"{role}_version": version,
                f"{role}_platform": "Linux", f"{role}_edition": "Calendar",
                f"{role}_architecture": "x86_64",
            })
    return row


def promotion(boundary, *, ends_at=None):
    return {
        "product_key": "synthetic:target", "sku": "target",
        "title": "Synthetic calendar offer", "source_url": "https://example.org/synthetic-promo",
        "checked_at": (boundary - timedelta(hours=1)).isoformat(),
        "starts_at": (boundary - timedelta(hours=1)).isoformat(),
        "ends_at": (ends_at or boundary).isoformat(),
    }


@pytest.fixture(scope="module")
def records():
    retained = []
    yield retained
    if output := os.environ.get("CALENDAR_AUDIT_OUTPUT"):
        destination = Path(output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        payload = (
            json.dumps({"synthetic": True, "calls": retained}, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
        destination.write_bytes(
            gzip.compress(payload, mtime=0) if destination.suffix == ".gz" else payload
        )


@pytest.fixture
def audit(tmp_path, records, request):
    def invoke(products, row, now, *, count=1, promo=None, promo_visible=False,
               status=None, query="Synthetic Calendar Source"):
        (tmp_path / "relations.yaml").write_text(
            yaml.safe_dump({"entries": [row]}), encoding="utf-8"
        )
        (tmp_path / "promos.json").write_text(json.dumps([promo] if promo else []))
        before = deepcopy(products)
        cards = recommend(query, products, [products[0].product_key], tmp_path, now=now)
        certified = row["type"] == "compatible_with"
        records.append({
            "test": request.node.name,
            "input": {
                "products": [p.to_dict() for p in before], "relations": {"entries": [row]},
                "promos": [promo] if promo else [], "prices": [],
                "now": now.isoformat(), "query": query, "matched_keys": [products[0].product_key],
            },
            "expected": {
                "count": count, "relationship_source": row["source_url"],
                "relationship_date": row["verified_on"],
                "compatibility": certified if count else False,
                "promo_visible": promo_visible, "constraint_status": status,
                "selected_sku": "target" if count else None,
                "price": before[1].variants[0].price if count else None,
                "url": before[1].variants[0].url if count else None,
            },
            "actual": deepcopy(cards),
        })
        assert products == before
        assert len(cards) == count
        for card in cards:
            selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
            assert card["selected_sku"] == "target"
            assert (card["price"], card["url"]) == (selected["price"], selected["url"])
            assert selected == before[1].variants[0].to_dict()
            assert card["source"] == row["source_url"]
            assert card["date"] == row["verified_on"]
            assert card["provenance"] == row
            assert card["caveat"] in card["explanation"]
            assert card.get("constraint_status") == status
            assert card["compatibility_badge_eligible"] is certified
            matrix_badges = [b for b in card["badges"] if "совместим" in b["label"].lower()]
            assert len(matrix_badges) == int(certified)
            if certified:
                assert matrix_badges[0]["source"] == row["matrix_url"]
                assert matrix_badges[0]["date"] == row["verified_on"]
            offers = [b for b in card["badges"] if b.get("evidence_status") == "dated_snapshot"]
            assert len(offers) == int(promo_visible)
            if promo_visible:
                assert offers[0]["source"] == promo["source_url"]
                assert offers[0]["date"] == promo["checked_at"]
                assert offers[0]["conditions"] == promo
        return cards

    return invoke


@pytest.mark.parametrize("stamp", ACTIVATIONS)
@pytest.mark.parametrize("kind", ["complements", "alternative", "compatible_with"])
def test_a1_relationship_activates_at_calendar_midnight_without_redating(audit, stamp, kind):
    boundary = datetime.fromisoformat(stamp)
    row = relation(boundary.date().isoformat(), kind)
    products = catalog()
    audit(products, row, boundary - TICK, count=0)
    first = audit(products, row, boundary)
    later = audit(products, row, boundary + timedelta(days=1))
    assert first == later


@pytest.mark.parametrize("stamp", EXPIRATIONS)
def test_a1_commercial_expiry_does_not_expire_or_redate_relationship(audit, stamp):
    boundary = datetime.fromisoformat(stamp)
    row = relation((boundary - timedelta(days=2)).date().isoformat())
    products, promo = catalog(), promotion(boundary)
    for clock, eligible in ((boundary - TICK, True), (boundary, True), (boundary + TICK, False)):
        audit(products, row, clock, promo=promo, promo_visible=eligible)


@pytest.mark.parametrize("stamp", EXPIRATIONS)
def test_a1_live_promotion_cannot_extend_expired_matrix(audit, stamp):
    boundary = datetime.fromisoformat(stamp)
    row = relation(
        (boundary - timedelta(days=2)).date().isoformat(), "compatible_with",
        valid_until=(boundary - timedelta(days=1)).date().isoformat(),
    )
    products = catalog()
    promo = promotion(boundary, ends_at=boundary + timedelta(hours=1))
    audit(products, row, boundary - TICK, promo=promo, promo_visible=True)
    audit(products, row, boundary, promo=promo, count=0)
    # Same clock/SKU/promotion is usable for a task relation; it cannot renew a matrix.
    task = relation(row["verified_on"])
    audit(products, task, boundary, promo=promo, promo_visible=True)


@pytest.mark.parametrize("verified_on", ["2100-02-29", "2032-02-30", "2032-12-32", None])
def test_a1_invalid_calendar_evidence_is_not_replaced_by_request_date(audit, verified_on):
    now = datetime(2100, 3, 1, tzinfo=UTC)
    promo = promotion(now)
    audit(catalog(), relation(verified_on), now, count=0, promo=promo)


@pytest.mark.parametrize("stamp", ACTIVATIONS)
@pytest.mark.parametrize("role", ["source", "target"])
@pytest.mark.parametrize("metadata", ["unknown", "conflict"])
def test_a2_fresh_matrix_at_rollover_cannot_certify_unknown_or_conflicting_sku(
    audit, stamp, role, metadata,
):
    now = datetime.fromisoformat(stamp)
    products = catalog()
    row = relation(now.date().isoformat(), "compatible_with")
    audit(products, row, now)  # Positive control: the certificate is active at this instant.
    variant = products[0 if role == "source" else 1].variants[0]
    if metadata == "unknown":
        variant.params = [p for p in variant.params if p["name"] != "Архитектура"]
    else:
        variant.params.append({"name": "Архитектура", "value": "aarch64", "unit": None})
    audit(products, row, now, count=0)
    # A caveated task relation can still show the truthful selected SKU and source.
    audit(products, relation(row["verified_on"]), now)


@pytest.mark.parametrize("stamp", ACTIVATIONS)
@pytest.mark.parametrize("metadata", ["unknown", "conflict", "contradictory"])
def test_a2_fresh_alternative_keeps_term_verdict_and_unknown_price(audit, stamp, metadata):
    now = datetime.fromisoformat(stamp)
    products = catalog()
    target = products[1].variants[0]
    target.price = None
    terms = {"unknown": [], "conflict": ["24 мес."], "contradictory": ["30 мес.", "24 мес."]}
    target.params.extend(
        {"name": "Срок действия", "value": value, "unit": None} for value in terms[metadata]
    )
    status = "unknown" if metadata == "unknown" else "conflict"
    (card,) = audit(
        products, relation(now.date().isoformat(), "alternative"), now,
        query="Synthetic Calendar Source на 30 месяцев", status={"duration_months": status},
    )
    phrase = "нет подтверждения" if status == "unknown" else "не соответствует запросу"
    assert phrase in card["explanation"]
    assert card["price"] is None
    assert card["badges"] == []
