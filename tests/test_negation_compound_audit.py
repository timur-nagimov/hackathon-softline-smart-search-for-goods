"""Independent source-backed audit; queries are authored here, never held-out labels.

Run directly to print dated observations as JSON. Pytest assertions remain active on
known defects: this audit must be handed off to the implementation dependency.
"""

import hashlib
import json
import re
import subprocess
from copy import deepcopy
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.rank import search
from search.understand import understand

FIXTURE = project_path("tests/fixtures/feed_sample.xml")
MICROSOFT = "Microsoft Corporation"
KASPERSKY = "Лаборатория Касперского"
CARD_FIELDS = ("product_key", "name", "selected_sku", "relevant", "section",
               "constraint_status", "explanation")
RECOMMENDATION_FIELDS = ("product_key", "name", "selected_sku", "section", "explanation",
                         "relation", "source", "date")


def projected_cards(cards):
    return [{k: c[k] for k in CARD_FIELDS} for c in cards]


def totals(rows):
    failing = sum(bool(r["violations"] or r["public_violations"]) for r in rows)
    return {"case_count": len(rows), "passing": len(rows) - failing, "failing": failing,
            "status": "unavailable" if not rows else "fail" if failing else "pass"}


def case(query, *, key=None, server=False, vendor=None, antivirus=False,
         excluded_type=None, constraints=None):
    return {
        "query": query, "key": key, "server": server, "excluded_vendor": vendor,
        "excluded_antivirus": antivirus, "constraints": constraints or {},
        "excluded_type": excluded_type,
    }


CASES = [
    case("сервер, не ПО", server=True, excluded_type="софт"),
    case("сервер без программного обеспечения", server=True, excluded_type="софт"),
    case("office without Microsoft", vendor=MICROSOFT),
    case("офис без Microsoft", vendor=MICROSOFT),
    case("сервер, не антивирус", server=True, antivirus=True),
    case("AnyDesk, не Microsoft", key="group:306539", vendor=MICROSOFT),
    case("AnyDesk without Kaspersky", key="group:306539", vendor=KASPERSKY),
    case("AnyDesk, не антивирус", key="group:306539", antivirus=True),
    case("КриптоПро CSP 5.0, не Microsoft", key="group:22268", vendor=MICROSOFT,
         constraints={"version": "5.0"}),
    case("крипто про csp 5.0 на 1 год, не Microsoft", key="group:22268", vendor=MICROSOFT,
         constraints={"version": "5.0", "duration_months": 12}),
    case("Kaspersky Small Office Security for 5 devices for 1 year without Microsoft",
         key="group:3761", vendor=MICROSOFT, constraints={"devices": 5, "duration_months": 12}),
    case("анидеск на 1 год, не Microsoft", key="group:306539", vendor=MICROSOFT,
         constraints={"duration_months": 12}),
    case("Astra Linux Special Edition, не Microsoft", key="group:121231", vendor=MICROSOFT),
    case("не только сервер", server=True),
    case("not only AnyDesk", key="group:306539"),
    case("офис не только Microsoft"),
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_hashes():
    """Hash frozen labels as bytes only; never inspect their queries or answers."""
    root = project_path("")
    paths = [FIXTURE, project_path("tests/fixtures/feed_provenance.json")]
    for directory in ("src/search", "knowledge", "data/eval"):
        paths.extend(p for p in project_path(directory).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts)
    paths.extend(project_path(p) for p in ("pyproject.toml", "uv.lock"))
    return {str(p.relative_to(root)): digest(p) for p in sorted(paths)}


def source_matches(variant, constraints):
    """Small independent oracle for the explicit constraints used in these cases."""
    name = variant.name.casefold()
    for field, value in constraints.items():
        if field == "version" and not re.search(r"\b" + re.escape(value) + r"\b", name):
            return False
        if field == "duration_months" and not any(
            p["name"] == "Срок действия" and p["value"] == f"{value} мес."
            for p in variant.params
        ):
            return False
        if field == "devices" and not re.search(rf"\b{value}\s+пк\b", name):
            return False
    return True


def violations(spec, response, products):
    """Return current errors, including empty/malformed output; no inherited verdict."""
    by_key = {p.product_key: p for p in products}
    cards = response.get("results", [])
    errors = []
    if len({c.get("product_key") for c in cards}) < 4:
        errors.append("fewer than four distinct source products")
    if not cards or not any(c.get("relevant") for c in cards):
        errors.append("no relevant result")
    if spec["key"] and (not cards or cards[0].get("product_key") != spec["key"]
                        or not cards[0].get("relevant")):
        errors.append("positive named identity lost")
    if spec["server"]:
        if response.get("understanding", {}).get("intent") != "hardware_category":
            errors.append("positive hardware intent lost")
        for card in cards[:4]:
            p = by_key.get(card.get("product_key"))
            if p is None or p.product_type != "электроника" or not (
                {"86563", "87268"} & set(p.category_ids)
            ):
                errors.append(f"non-server in top4: {card.get('product_key')}")
    if spec["query"] in {"office without Microsoft", "офис без Microsoft"} and cards:
        first = by_key.get(cards[0].get("product_key"))
        if first is None or "Офисные программы" not in first.category_path:
            errors.append("positive office category lost")
    for card in [*cards, *response.get("recommendations", [])]:
        key = card.get("product_key")
        product = by_key.get(key)
        if product is None:
            errors.append(f"unknown source identity: {key}")
            continue
        if spec["excluded_vendor"] and product.vendor == spec["excluded_vendor"]:
            errors.append(f"excluded vendor displayed: {key}")
        if spec["excluded_type"] and product.product_type == spec["excluded_type"]:
            errors.append(f"excluded product type displayed: {key}")
        if spec["excluded_antivirus"] and any(
            part.startswith("Антивирусы для") for part in product.category_path
        ):
            errors.append(f"excluded antivirus category displayed: {key}")
    expected = spec["constraints"]
    parsed = response.get("understanding", {}).get("constraints", {})
    if any(parsed.get(k) != v for k, v in expected.items()):
        errors.append("positive constraints lost")
    if expected and cards:
        product = by_key.get(cards[0].get("product_key"))
        selected = next((v for v in product.variants
                         if v.sku == cards[0].get("selected_sku")), None) if product else None
        if selected is None or not source_matches(selected, expected):
            errors.append("selected SKU lacks explicit source constraint evidence")
    if spec["query"] == "офис не только Microsoft" and not any(
        c.get("relevant") and by_key[c["product_key"]].vendor == MICROSOFT for c in cards
    ):
        errors.append("not-only incorrectly excludes Microsoft")
    return errors


def observe(spec, products, client):
    query = spec["query"]
    parsed = understand(query, products).to_dict()
    public = search(query, products)
    http = client.get("/search", params={"q": query})
    assert http.status_code == 200
    api = http.json()
    assert parsed == public["understanding"] == api["understanding"]
    # API deliberately enriches badges and adds recommendations when rank has none.
    # Compare retrieval/constraint semantics; capture both recommendation surfaces.
    assert projected_cards(public["results"]) == projected_cards(api["results"])
    return public, api


@pytest.fixture(scope="module")
def audit():
    before = input_hashes()
    provenance = json.loads(project_path("tests/fixtures/feed_provenance.json").read_text())
    assert not FIXTURE.is_symlink()
    assert digest(FIXTURE) == provenance["fixture_sha256"]
    products = parse_feed(FIXTURE)
    with TestClient(create_app(products=products)) as client:
        yield products, client
    assert input_hashes() == before


@pytest.mark.parametrize("spec", CASES, ids=[f"N{i:02}" for i in range(1, len(CASES) + 1)])
def test_a1_public_and_http_negation_compounds(audit, spec):
    products, client = audit
    public, api = observe(spec, products, client)
    errors = {"public": violations(spec, public, products),
              "api": violations(spec, api, products)}
    assert not any(errors.values()), errors


def test_a1_expected_exclusions_and_positive_constraints_have_source_witnesses(audit):
    products, _ = audit
    by_key = {p.product_key: p for p in products}
    assert len(CASES) >= 12
    assert len({c["query"] for c in CASES}) == len(CASES)
    assert any(p.vendor == MICROSOFT for p in products)
    assert any(p.vendor == KASPERSKY for p in products)
    assert sum(p.product_type == "электроника" and "86563" in p.category_ids
               for p in products) >= 4
    # These genuine products prove a non-Microsoft office pool actually exists.
    for key in ("group:222227", "group:344604"):
        assert by_key[key].vendor != MICROSOFT
        assert "Офисные программы" in by_key[key].category_path
    for spec in CASES:
        if spec["constraints"]:
            assert any(source_matches(v, spec["constraints"])
                       for v in by_key[spec["key"]].variants)


def test_a2_oracle_rejects_empty_and_failing_controls(audit):
    products, client = audit
    spec = CASES[5]
    public, _ = observe(spec, products, client)
    # Synthetic response mutations only: never catalogue or production evidence.
    assert violations(spec, {"results": [], "recommendations": []}, products)
    wrong = deepcopy(public)
    wrong["results"][0]["product_key"] = "group:391338"
    errors = violations(spec, wrong, products)
    assert "positive named identity lost" in errors
    assert any(e.startswith("excluded vendor displayed:") for e in errors)
    failed = deepcopy(public)
    for card in failed["results"]:
        card["relevant"] = False
    assert "no relevant result" in violations(spec, failed, products)
    assert totals([]) == {"case_count": 0, "passing": 0, "failing": 0,
                          "status": "unavailable"}
    assert totals([{"violations": ["synthetic failure"], "public_violations": []}]) == {
        "case_count": 1, "passing": 0, "failing": 1, "status": "fail",
    }


def test_a2_oracle_rejects_wrong_source_version_and_lost_constraints(audit):
    products, client = audit
    spec = CASES[9]
    public, _ = observe(spec, products, client)
    assert not violations(spec, public, products)
    wrong = deepcopy(public)
    wrong["results"][0]["selected_sku"] = "25266"  # Genuine CSP4.0, not CSP5.0/year.
    assert "selected SKU lacks explicit source constraint evidence" in violations(
        spec, wrong, products
    )
    wrong = deepcopy(public)
    wrong["understanding"]["constraints"].pop("duration_months")
    assert "positive constraints lost" in violations(spec, wrong, products)


def capture():
    """One-shot report, derived solely from this run; no server or output files."""
    before = input_hashes()
    products = parse_feed(FIXTURE)
    rows = []
    witnesses = {}
    by_key = {p.product_key: p for p in products}
    with TestClient(create_app(products=products)) as client:
        for i, spec in enumerate(CASES, 1):
            public, api = observe(spec, products, client)
            rows.append({
                "id": f"N{i:02}", "expected": spec,
                "understanding": public["understanding"],
                "results": projected_cards(public["results"]),
                "public_recommendations": [
                    {k: c[k] for k in RECOMMENDATION_FIELDS}
                    for c in public["recommendations"]
                ],
                "api_recommendations": [
                    {k: c[k] for k in RECOMMENDATION_FIELDS}
                    for c in api["recommendations"]
                ],
                "relevant_count": public["relevant_count"],
                "api_status": 200, "public_api_retrieval_projection_equal": True,
                "public_sha256": hashlib.sha256(json.dumps(
                    public, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
                "api_sha256": hashlib.sha256(json.dumps(
                    api, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
                "public_violations": violations(spec, public, products),
                "violations": violations(spec, api, products),
            })
            for card in [*public["results"], *api["recommendations"]]:
                p = by_key[card["product_key"]]
                v = next(v for v in p.variants if v.sku == card["selected_sku"])
                witnesses[v.sku] = {"product_key": p.product_key, "name": p.name,
                                    "vendor": p.vendor, "product_type": p.product_type,
                                    "category_ids": p.category_ids,
                                    "category_path": p.category_path,
                                    "variant": {k: getattr(v, k)
                                                for k in ("sku", "name", "url", "params")}}
    after = input_hashes()
    assert before == after
    return {"observed_at": datetime.now(UTC).isoformat(),
            "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "inputs_unchanged": before == after, "input_hashes": before,
            **totals(rows),
            "cases": rows, "source_witnesses": witnesses}


if __name__ == "__main__":
    report = capture()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["status"] == "pass" else 1)
