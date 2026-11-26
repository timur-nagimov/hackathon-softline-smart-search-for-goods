"""Synthetic identity witnesses; no real vendor or certificate evidence is asserted."""

import json
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import yaml

from search.knowledge import load_knowledge
from search.models import Product, Variant
from search.recommend import recommend
from search.understand import understand

NOW = datetime(2026, 11, 27, 0, tzinfo=UTC)
PRIMARY, SIBLING, TARGET, TWIN, OLD = (
    "group:7101", "group:7102", "group:7201", "group:7202", "group:7001"
)


def catalog():
    """Different keys and globally unique SKUs; display/vendor forms deliberately collide."""
    return [
        Product(
            key, name, vendor, available=True,
            variants=[Variant(
                sku, name, f"https://example.invalid/{sku}", available=True,
                params=[
                    {"name": name, "value": value, "unit": None}
                    for name, value in (
                        ("Версия", "1"), ("ОС", "Linux"),
                        ("Редакция", "Audit"), ("Архитектура", "x86_64"),
                    )
                ],
            )],
        )
        for key, sku, name, vendor in (
            (PRIMARY, "qa", "Quartz Vault", "Quartz LLC"),
            (SIBLING, "qb", "Quartz Vault", "Quartz Limited"),
            (TARGET, "ha", "Harbor Guard", "Harbor LLC"),
            (TWIN, "hb", "Harbor Guard", "Harbor Limited"),
            (OLD, "old", "Old Harbor", "Harbor LLC"),
        )
    ]


def vocabulary(source, target, relation="alias"):
    return {
        "type": relation, "source": source, "target": target,
        "direction": "source_to_target", "source_url": "https://example.invalid/vocabulary",
        "verified_on": "2026-11-26", "verified_by": "synthetic T-1361",
        "evidence_status": "synthetic-test-only", "scope": "Only the stated target key",
        "note": "Synthetic collision control; no external evidence claimed",
    }


def matrix():
    row = {
        "id": "synthetic-matrix", "type": "compatible_with",
        "source": PRIMARY, "target": TARGET, "direction": "source_to_target",
        "source_url": "https://example.invalid/evidence", "verified_on": "2026-11-26",
        "verified_by": "synthetic T-1361", "evidence_status": "verified_matrix",
        "reason": "Synthetic directed configuration control", "caveat": "Synthetic only",
        "compatibility_badge_eligible": True, "matrix_url": "https://example.invalid/matrix",
        "valid_until": "2026-12-01", "source_sku": "qa", "target_sku": "ha",
    }
    for side in ("source", "target"):
        row.update({
            f"{side}_version": "1", f"{side}_platform": "Linux",
            f"{side}_edition": "Audit", f"{side}_architecture": "x86_64",
        })
    return row


def write_knowledge(directory, aliases, relations):
    documents = {
        "aliases.yaml": {"schema_version": 1, "entries": aliases},
        "intents.yaml": {"schema_version": 1, "entries": []},
        "relations.yaml": {"schema_version": 1, "entries": relations},
    }
    for name, document in documents.items():
        (directory / name).write_text(yaml.safe_dump(document), encoding="utf-8")


def observe(query, products, directory):
    """Use public interpretation to supply actual keys to public recommendation."""
    before = deepcopy(products)
    original_files = {p.name: p.read_bytes() for p in directory.iterdir()}
    original_rows = deepcopy(load_knowledge(directory))
    understood = understand(query, products, directory)
    matched = [
        entity["product_key"] for entity in understood.entities
        if entity["kind"] == "product"
    ]
    matched_before = list(matched)
    cards = recommend(query, products, matched, directory, now=NOW)
    assert matched == matched_before
    assert products == before
    assert load_knowledge(directory) == original_rows
    assert {p.name: p.read_bytes() for p in directory.iterdir()} == original_files
    return {"understanding": understood.to_dict(), "matched_keys": matched, "cards": cards}


MATRIX_CASES = (
    "valid-primary", "sibling-alias", "wrong-source-subject", "wrong-target-subject",
    "reverse-endpoints", "same-name-source-key", "missing-target", "independent-sibling-edge",
)


def matrix_case(case, directory):
    products = catalog()
    aliases = [vocabulary("qvault primary", PRIMARY), vocabulary("qvault sibling", SIBLING)]
    row = matrix()
    rows, query = [row], "qvault primary"
    if case == "sibling-alias":
        query = "qvault sibling"
    elif case == "wrong-source-subject":
        row["source_sku"] = "qb"
    elif case == "wrong-target-subject":
        row["target_sku"] = "hb"
    elif case == "reverse-endpoints":
        row.update(source=TARGET, target=PRIMARY)
        aliases.append(vocabulary("harbor primary", TARGET))
        query = "harbor primary"
    elif case == "same-name-source-key":
        row["source"] = SIBLING
    elif case == "missing-target":
        row["target"] = "group:7299"
    elif case == "independent-sibling-edge":
        rows.append({**row, "id": "sibling-matrix", "source": SIBLING, "target": TWIN,
                     "source_sku": "qb", "target_sku": "hb"})
        query = "qvault sibling"
    write_knowledge(directory, aliases, rows)
    return query, products, aliases, rows


@pytest.mark.parametrize("case", MATRIX_CASES)
@pytest.mark.parametrize("reverse_catalog", [False, True])
def test_a1_a2_certificate_subjects_are_keys_and_skus(tmp_path, case, reverse_catalog):
    query, products, _, rows = matrix_case(case, tmp_path)
    if reverse_catalog:
        products.reverse()
    actual = observe(query, products, tmp_path)
    # Independent oracle: literal subjects, never display names or vendor normalization.
    expected = {
        "valid-primary": [(TARGET, "ha", PRIMARY, "qa")],
        "independent-sibling-edge": [(TWIN, "hb", SIBLING, "qb")],
    }.get(case, [])
    assert [
        (c["product_key"], c["selected_sku"], c["provenance"]["source"],
         c["provenance"]["source_sku"])
        for c in actual["cards"]
    ] == expected
    for card in actual["cards"]:
        assert card["provenance"] in rows
        assert card["relation"] == "compatible_with"
        assert card["compatibility_badge_eligible"] is True
        assert card["badges"] == [{
            "label": "Совместимость подтверждена для выбранной конфигурации",
            "source": "https://example.invalid/matrix", "date": "2026-11-26",
            "conditions": card["provenance"],
        }]


HISTORY_CASES = ("forward", "current-name", "missing-subject", "explicit-reverse")


def history_case(case, directory):
    products = catalog()
    row = vocabulary("Old Harbor", TARGET, "successor")
    query = "Old Harbor"
    if case == "current-name":
        query = "Harbor Guard"
    elif case == "missing-subject":
        products = [p for p in products if p.product_key != TARGET]
    elif case == "explicit-reverse":
        row = vocabulary("Harbor Guard", OLD, "successor")
        query = "Harbor Guard"
    write_knowledge(directory, [row], [])
    return query, products, [row], []


@pytest.mark.parametrize("case", HISTORY_CASES)
@pytest.mark.parametrize("reverse_catalog", [False, True])
def test_a1_a2_successor_direction_does_not_transfer_between_named_twins(
    tmp_path, case, reverse_catalog,
):
    query, products, rows, _ = history_case(case, tmp_path)
    if reverse_catalog:
        products.reverse()
    actual = observe(query, products, tmp_path)
    successors = [e for e in actual["understanding"]["entities"] if e["kind"] == "successor"]
    assert [e["product_key"] for e in successors] == {
        "forward": [TARGET], "explicit-reverse": [OLD],
    }.get(case, [])
    assert actual["cards"] == []  # A successor is not a compatibility recommendation.
    if successors:
        assert successors[0]["target"] == rows[0]["target"]
        assert successors[0]["relation"] == "successor"
        assert actual["understanding"]["sources"][0]["from"] == query
        assert actual["understanding"]["sources"][0]["to"] == rows[0]["target"]
    else:
        assert actual["understanding"]["sources"] == []
    if case in {"forward", "missing-subject"}:
        assert actual["matched_keys"] == [OLD]


def capture():
    """One-shot full public-output transcript for the owned report; no server/network."""
    observations = {}
    for case in (*MATRIX_CASES, *HISTORY_CASES):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            factory = matrix_case if case in MATRIX_CASES else history_case
            query, products, aliases, relations = factory(case, directory)
            observations[case] = {
                "query": query, "products": [p.product_key for p in products],
                "aliases": aliases, "relations": relations,
                "actual": observe(query, products, directory),
            }
    return {"synthetic_catalog": [p.to_dict() for p in catalog()], "cases": observations}


if __name__ == "__main__":
    print(json.dumps(capture(), ensure_ascii=False, sort_keys=True, indent=2))
