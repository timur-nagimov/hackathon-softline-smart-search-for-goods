"""Synthetic decimal-token audit; run this file with --record to retain full outputs."""

import json
import subprocess
import sys
from copy import deepcopy
from dataclasses import asdict
from decimal import Decimal, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from search.analytics import render_report
from search.build import load_products
from search.catalog_audit import audit_catalog
from search.catalogue_prices import catalogue_price_population
from search.inspect_product import inspect_product

CASES = {
    "fractional-alias-control": [("A", "0.015625", "RUB"), ("A", "0.015625", "RUR"),
                                 ("B", "0.046875", "RUB"), ("C", "null", "UNKNOWN")],
    "large-cent-conflict": [("A", "9007199254740992.01", "RUB"),
                            ("A", "9007199254740992.02", "RUR")],
    "fractional-conflict": [("A", "0.123456789012345678901", "RUB"),
                           ("A", "0.123456789012345678902", "RUR")],
    "eur-conflict-control": [("A", "0.015625", "RUB"), ("A", "0.015625", "EUR"),
                             ("B", "0.046875", "RUR")],
    "unknown-known-rejection": [("A", "0.015625", "UNKNOWN")],
    "tiny-finite-rejection": [("A", "1e-400", "RUR")],
    "nonfinite-rejection": [("A", "NaN", "RUR")],
}


def source_bytes(case):
    # Insert literal numeric tokens: converting Decimal to float here would mask the bug.
    variants = []
    for sku, token, currency in CASES[case]:
        row = {"sku": sku, "name": "Synthetic precision", "url": "https://example.test/sku",
               "currency": currency, "price": "TOKEN"}
        variants.append(json.dumps(row).replace('"TOKEN"', token))
    return ('[{"product_key":"synthetic:precision","name":"Synthetic precision",'
            '"variants":[' + ','.join(variants) + ']}]').encode()


def independent_population(case):
    """Oracle works on labelled decimal source tokens, never application outputs."""
    evidence = {}
    for sku, token, currency in CASES[case]:
        known = evidence.setdefault(sku, set())
        if token != "null":
            amount = Decimal(token)
            if not amount.is_finite() or amount <= 0:
                raise ValueError("invalid monetary source token")
            known.add((amount, "RUB" if currency in {"RUR", "RUB"} else currency))
    conflicts = sum(len(values) > 1 for values in evidence.values())
    amounts = []
    for values in evidence.values():
        if len(values) == 1:
            amount, currency = next(iter(values))
            if currency != "RUB":
                raise ValueError("unsupported monetary currency")
            amounts.append(amount)
    with localcontext() as context:
        context.prec = 100
        total = sum(amounts, Decimal(0))
        mean = total / len(amounts) if amounts else None
    return {"known": len(amounts), "conflicts": conflicts,
            "sum": str(total), "mean": str(mean) if mean is not None else None}


def observe(case, directory):
    path = directory / "products.json"
    original = source_bytes(case)
    path.write_bytes(original)
    output = {}
    calls = {"inspect_product": lambda: inspect_product(path, "synthetic:precision"),
             "catalogue_price_population": lambda: asdict(
                 catalogue_price_population(load_products(path))),
             "audit_catalog": lambda: audit_catalog(load_products(path),
                                                     source_population="synthetic")}
    for name, call in calls.items():
        try:
            output[name] = {"returned": call()}
        except (ValueError, OverflowError) as error:
            output[name] = {"exception": type(error).__name__, "message": str(error)}
    if case in {"large-cent-conflict", "fractional-conflict"}:
        commands = [[sys.executable, "-m", "search.inspect_product", "--index", str(path),
                     "--product-key", "synthetic:precision"]]
        if case == "large-cent-conflict":
            metrics = directory / "metrics.json"
            metrics.write_text('{"schema_version":1,"quality":{"datasets":{}}}')
            report = directory / "analytics.html"
            commands.extend([
                [sys.executable, "-m", "search.catalog_audit", "--index", str(path),
                 "--source-population", "synthetic"],
                [sys.executable, "-m", "search.analytics", "--index", str(path),
                 "--metrics", str(metrics), "--output", str(report),
                 "--source-population", "synthetic"],
            ])
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            output[command[2] + " CLI"] = {
                "argv": command, "exit": result.returncode,
                "stdout": result.stdout, "stderr": result.stderr}
        if case == "large-cent-conflict" and report.exists():
            output["analytics HTML artifact"] = report.read_text(encoding="utf-8")
    assert path.read_bytes() == original
    return output


@pytest.mark.parametrize("case", ["large-cent-conflict", "fractional-conflict"])
@pytest.mark.parametrize("entrypoint", ["inspection", "catalogue"])
def test_a1_decimal_source_conflicts_are_preserved_or_explicitly_rejected(
    tmp_path, case, entrypoint,
):
    original = source_bytes(case)
    path = tmp_path / "products.json"
    path.write_bytes(original)
    expected = independent_population(case)
    assert expected["known"] == 0 and expected["conflicts"] == 1
    try:
        if entrypoint == "inspection":
            inspected = inspect_product(path, "synthetic:precision")
        else:
            population = catalogue_price_population(load_products(path))
    except ValueError as error:
        assert any(word in str(error).lower() for word in ("precision", "range", "decimal"))
    else:
        if entrypoint == "inspection":
            actual = [Decimal(str(row["price"])) for row in inspected["product"]["variants"]]
            assert actual == [Decimal(token) for _, token, _ in CASES[case]], (
                "Public inspection silently changed distinct source monetary tokens", actual)
        else:
            assert population.diagnostics["excluded_conflict_count"] == expected["conflicts"]
            assert population.diagnostics["known_sku_count"] == expected["known"]
    finally:
        assert path.read_bytes() == original


@pytest.mark.parametrize("case", ["fractional-alias-control", "eur-conflict-control"])
def test_a2_supported_controls_match_decimal_oracle_without_mutation(tmp_path, case):
    path = tmp_path / "products.json"
    original = source_bytes(case)
    path.write_bytes(original)
    products = load_products(path)
    before = deepcopy([product.to_dict() for product in products])
    expected = independent_population(case)
    actual = catalogue_price_population(products)
    assert actual.diagnostics["known_sku_count"] == expected["known"]
    assert actual.diagnostics["excluded_conflict_count"] == expected["conflicts"]
    assert sum((Decimal(str(p)) for p in actual.prices if p is not None),
               Decimal(0)) == Decimal(expected["sum"])
    report = render_report(products, source_population="synthetic")
    assert "Synthetic test population" in report
    assert [product.to_dict() for product in products] == before
    assert path.read_bytes() == original


@pytest.mark.parametrize("case", ["unknown-known-rejection", "tiny-finite-rejection",
                                  "nonfinite-rejection"])
def test_a2_corrupted_or_unsupported_money_does_not_become_a_comparable_price(tmp_path, case):
    path = tmp_path / "products.json"
    original = source_bytes(case)
    path.write_bytes(original)
    with pytest.raises(ValueError):
        catalogue_price_population(load_products(path))
    if case != "unknown-known-rejection":
        with pytest.raises(ValueError):
            inspect_product(path, "synthetic:precision")
    assert path.read_bytes() == original


def record_report():
    target = Path("docs/parallel-audits/money-precision.md")
    revision = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    sections = ["# Monetary precision audit — 2026-11-27\n",
                f"Source revision: `{revision}`.\n",
                "All rows are synthetic. No live network or catalogue feed was used. "
                "The independent oracle reads decimal source tokens before float conversion. "
                "RUR/RUB alias; other currencies never convert. Complete public function "
                "returns (including the full analytics HTML) and exceptions follow.\n",
                "Reproduce all observations: `.venv/bin/python "
                "tests/test_independent_money_precision.py --record`. "
                "Run regressions: `.venv/bin/python -m pytest -q "
                "tests/test_independent_money_precision.py`.\n",
                "## Findings\n\n"
                "Large-cent and fractional conflicts silently become one known SKU. "
                "Expected: retain exact differing amounts and exclude the SKU, or explicitly "
                "reject unsupported decimal precision. Actual: inspection changes both tokens "
                "to the same float, population reports zero conflicts, and analytics uses the "
                "large rounded amount as a basket proxy without a precision warning. "
                "This is one upstream decimal-decoding defect with two magnitude controls; "
                "it is not a claim that the population helper accepts Decimal model fields. "
                "Models explicitly require int/float. Production ownership remains with lead.\n",
                "Fractional alias and EUR conflict controls must agree with exact sums; "
                "unknown positive currency must reject. Tiny positive finite source is "
                "outside float range and may reject honestly; NaN is invalid and must reject.\n",
                "## Verification status\n\n"
                "Canonical unfiltered scripts/check.sh: NOT RUN; T1355 scheduling hold. "
                "No acceptance or publication claim is made. Focused results are recorded "
                "in the task handoff after execution.\n"]
    with TemporaryDirectory() as temporary:
        for case in CASES:
            sections.append(f"## {case}\n\nSource bytes:\n\n```json\n"
                            + source_bytes(case).decode() + "\n```\n")
            try:
                expected = independent_population(case)
            except ValueError as error:
                expected = {"rejection": str(error)}
            if case == "tiny-finite-rejection":
                expected = {"policy": "preserve finite 1e-400 or explicitly reject range"}
            sections.append("Independent expectation:\n\n```json\n"
                            + json.dumps(expected, indent=2) + "\n```\n")
            actual = observe(case, Path(temporary))
            sections.append("Complete actual public outputs:\n\n```json\n"
                            + json.dumps(actual, ensure_ascii=False, indent=2,
                                         allow_nan=False) + "\n```\n")
    target.write_text("\n".join(sections), encoding="utf-8")


if __name__ == "__main__" and sys.argv[1:] == ["--record"]:
    record_report()
