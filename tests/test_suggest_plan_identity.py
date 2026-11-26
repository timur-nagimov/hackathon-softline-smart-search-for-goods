"""Resolved-identity suggestions; genuine fixture by default, optional full catalogue."""

import argparse
import hashlib
import json
import os
import platform
import subprocess
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns

import pytest

from search.bench import SUGGEST_QUERIES, _stats, measure
from search.build import load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.normalize import correct_layout
from search.suggest import clear_cache, suggest


@pytest.fixture(scope="module")
def catalog():
    if path := os.environ.get("SEARCH_PLAN_PRODUCTS"):
        return load_products(path)
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


def assert_cards(response, products, expected):
    cards = response["products"]
    assert {card["product_key"] for card in cards} == set(expected)
    assert len(cards) == len(expected)
    by_key = {p.product_key: p for p in products}
    for card in cards:
        product = by_key[card["product_key"]]
        assert card["name"] == product.name
        assert any(
            (card["price"], card["url"], card["picture"])
            == (v.price, v.url, v.picture or product.picture)
            for v in product.variants
        )
        assert card["explanation"]


@pytest.mark.parametrize(
    ("query", "key"),
    [
        ("Microsoft 365 Business Standard", "group:169704"),
        ("Microsoft 365 бизнес стандарт", "group:169704"),
        ("Microsoft 365 Personal", "group:283494"),
        ("Microsoft 365 Персональный", "group:283494"),
        ("Microsoft Office 2024 для дома и бизнеса", "group:391338"),
        ("Microsoft Office для дома и бизнеса 2024", "group:391338"),
        ("Microsoft 365 Business Basic", "group:65743"),
        ("365", "group:165034"),
    ],
)
def test_a1_genuine_translated_plan_and_display_prefix(catalog, query, key):
    response = suggest(query, catalog)
    assert_cards(response, catalog, [key])


@pytest.mark.parametrize(
    "qualifier", [" new license for 9 users", " новая лицензия на 9 пользователей"]
)
@pytest.mark.parametrize("layout", [False, True])
def test_a1_translated_plan_with_purchase_constraints(catalog, qualifier, layout):
    query = "Microsoft 365 Business Standard"
    if layout:
        query = correct_layout(query.casefold(), "en_to_ru")
    assert_cards(suggest(query + qualifier, catalog), catalog, ["group:169704"])


@pytest.mark.parametrize(
    "query",
    [
        "Microsoft 365 Business Premium",
        "Microsoft 365 Personal Plus",
        "Microsoft Office 2021 для дома и бизнеса",
        "Microsoft 365 Business Standard Extra",
        "Microsoft Office Standard 2024",
        "Astra Linux Common edtion",
        "Astra Linux 2024 Common edtion",
        "Astra Linux version 1.8 Common edtion",
    ],
)
@pytest.mark.parametrize("layout", [False, True])
def test_a2_absent_identity_and_corrected_forms_stay_empty(catalog, query, layout):
    if layout:
        query = correct_layout(query.casefold(), "en_to_ru")
    assert suggest(query, catalog) == {"queries": [], "categories": [], "products": []}


@pytest.mark.parametrize("query", ["КриптоПро CSP 5.0", "Программа КриптоПро CSP 5.0"])
def test_a3_genuine_singleton_display_prefix(catalog, query):
    products = [next(p for p in catalog if p.product_key == "group:22268")]
    assert_cards(suggest(query, products), products, ["group:22268"])


@pytest.mark.parametrize("query", ["КриптоПро CSP 6.0", "КриптоПро CSP 5.0 Extra"])
def test_a3_no_unknown_version_or_identity_broadening(catalog, query):
    products = [next(p for p in catalog if p.product_key == "group:22268")]
    assert suggest(query, products) == {"queries": [], "categories": [], "products": []}


def synthetic_product(key, name, snapshot="A", price=None):
    return Product(
        key,
        name,
        variants=[
            Variant(
                snapshot + key,
                name,
                f"https://example.test/{snapshot}/{key}",
                price=price,
                available=True,
                picture=f"https://example.test/{snapshot}.png",
            )
        ],
    )


def synthetic_knowledge(directory):
    # Synthetic source vocabulary only; never new production knowledge rows.
    (directory / "aliases.yaml").write_text(
        "schema_version: 1\nentries:\n"
        "  - id: synthetic-suite\n    type: alias\n    source: Nebula Suite\n"
        "    target: family:Nebula Suite\n    direction: source_to_target\n"
        "    source_url: catalog\n    verified_on: '2026-11-26'\n"
        "    verified_by: synthetic-test\n    evidence_status: proposed\n"
        "    scope: Synthetic family only\n    note: Synthetic regression\n"
    )


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Nebula Suite Team", ["synthetic:team"]),
        ("Nebula Suite Командный", ["synthetic:team"]),
        ("Nebula Suite Basic 2024", ["synthetic:basic"]),
        ("Nebula Suite Basic 2021", []),
        ("Nebula Suite Team Extra", []),
        ("Nebula Suite Basic Deluxe 2024", []),
        ("Nebula Suite Enterprise", []),
    ],
)
def test_a1_a3_novel_synthetic_translated_and_prefixed_identities(tmp_path, query, expected):
    synthetic_knowledge(tmp_path)
    products = [
        synthetic_product("synthetic:team", "Nebula Suite Team (Командный)"),
        synthetic_product("synthetic:basic", "Облачная платформа Nebula Suite Basic 2024"),
    ]
    assert_cards(suggest(query, products, tmp_path), products, expected)


def test_a2_resolved_identity_snapshot_and_response_isolation(tmp_path):
    synthetic_knowledge(tmp_path)
    a = [synthetic_product("synthetic:team", "Nebula Suite Team (Командный)")]
    b = [synthetic_product("synthetic:team", "Nebula Suite Team (Командный)", "B", 91)]
    before = deepcopy((a, b))
    for products in (a, b, a, b):
        response = suggest("Nebula Suite Командный", products, tmp_path)
        assert_cards(response, products, ["synthetic:team"])
        response["products"][0]["sources"][0]["scope"] = "changed"
        response["queries"].clear()
        again = suggest("Nebula Suite Командный", products, tmp_path)
        assert again["products"][0]["sources"][0]["scope"] != "changed"
        assert again["queries"]
    assert (a, b) == before


def test_a3_resolved_identity_selects_own_version_sku():
    # Synthetic mixed-version SKU control using genuine CSP identity knowledge.
    product = synthetic_product("group:22268", "Программа КриптоПро CSP 5.0", price=41)
    product.variants.append(
        Variant("cheap-4", "КриптоПро CSP 4.0", "https://example.test/4", price=1, available=True)
    )
    for query in ("КриптоПро CSP 5.0", "Программа КриптоПро CSP 5.0"):
        card = suggest(query, [product])["products"][0]
        assert card["url"] == product.variants[0].url
        assert card["price"] == 41


@pytest.mark.parametrize(
    "query", ["Astra Linux version 1.8 Special edtion", "Astra Linux 2024 Special edtion"]
)
def test_a2_corrected_available_identity_keeps_complete_context(query):
    # Synthetic SKU with explicit metadata tests syntax repair across version/year.
    product = synthetic_product("group:121231", "Astra Linux Special Edition")
    product.variants[0].params = [
        {"name": "Версия", "value": "1.8", "unit": None},
        {"name": "Год", "value": "2024", "unit": None},
    ]
    assert_cards(suggest(query, [product]), [product], [product.product_key])
    assert suggest(query + " Extra", [product]) == {"queries": [], "categories": [], "products": []}


def test_a2_resolved_plan_disappears_between_snapshots(tmp_path):
    synthetic_knowledge(tmp_path)
    team = [synthetic_product("synthetic:team", "Nebula Suite Team (Командный)")]
    basic = [synthetic_product("synthetic:basic", "Облачная платформа Nebula Suite Basic")]
    for products in (team, basic, team, basic):
        expected = ["synthetic:team"] if products is team else []
        assert_cards(suggest("Nebula Suite Командный", products, tmp_path), products, expected)


def test_a2_resolved_identity_catalog_mutation_with_explicit_invalidation(tmp_path):
    synthetic_knowledge(tmp_path)
    products = [synthetic_product("synthetic:team", "Nebula Suite Team (Командный)")]
    query = "Nebula Suite Командный"
    previous = suggest(query, products, tmp_path)
    product = products[0]
    product.variants[0].price = 72
    product.variants[0].url = "https://example.test/changed"
    product.variants[0].picture = None
    # clear_cache is the documented protocol after in-place catalogue changes.
    clear_cache()
    current = suggest(query, products, tmp_path)
    assert_cards(current, products, [product.product_key])
    assert current["products"][0]["price"] == 72
    assert current["products"][0]["picture"] is None
    assert previous["products"][0]["price"] is None
    assert previous["products"][0]["url"] != current["products"][0]["url"]
    product.name = "Nebula Suite Basic"
    clear_cache()
    assert suggest(query, products, tmp_path) == {"queries": [], "categories": [], "products": []}


def test_a2_resolved_identity_refreshes_changed_knowledge_at_same_path(tmp_path):
    synthetic_knowledge(tmp_path)
    products = [synthetic_product("synthetic:team", "Nebula Suite Team (Командный)")]
    query = "Nebula Suite Командный"
    previous = suggest(query, products, tmp_path)
    aliases = tmp_path / "aliases.yaml"
    original = aliases.read_text()
    aliases.write_text(
        original.replace("Synthetic family only", "Revised synthetic family evidence")
    )
    current = suggest(query, products, tmp_path)
    assert_cards(current, products, [products[0].product_key])
    assert current["products"][0]["sources"][0]["scope"] == "Revised synthetic family evidence"
    assert previous["products"][0]["sources"][0]["scope"] == "Synthetic family only"


def test_a2_cached_raw_requests_keep_release_and_capacity_separate():
    # Synthetic source-backed group with distinguishable release/capacity SKUs.
    product = Product("group:22268", "Программа КриптоПро CSP 5.0")
    for release, users, price in [("5.0", 2, 12), ("5.0", 9, 19), ("4.0", 2, 3)]:
        product.variants.append(
            Variant(
                f"{release}-{users}", f"КриптоПро CSP {release}",
                f"https://example.test/{release}/{users}", price=price, available=True,
                params=[{"name": "К-во пользователей до", "value": str(users), "unit": None}],
            )
        )
    products = [product]
    for release, users, expected_price in [
        ("5.0", 2, 12), ("5.0", 9, 19), ("4.0", 2, 3), ("5.0", 9, 19), ("5.0", 2, 12)
    ]:
        query = f"КриптоПро CSP {release} на {users} пользователей"
        response = suggest(query, products)
        assert_cards(response, products, [product.product_key])
        card = response["products"][0]
        assert card["url"] == f"https://example.test/{release}/{users}"
        assert card["price"] == expected_price


def test_a1_prefix_ambiguity_limits_and_selected_nullable_fields(tmp_path):
    synthetic_knowledge(tmp_path)
    products = [
        synthetic_product("synthetic:team", "Nebula Suite Team (Командный)"),
        synthetic_product("synthetic:teams", "Nebula Suite Teams"),
    ]
    for query in ("Nebula Suite Tea", "Nebula Suite"):
        response = suggest(query, products, tmp_path)
        assert_cards(response, products, [p.product_key for p in products])
    response = suggest("Nebula Suite Командный", products, tmp_path, limit=1)
    assert all(len(group) <= 1 for group in response.values())
    card = response["products"][0]
    assert card["price"] is None and card["price_label"] == "Цена по запросу"
    assert card["picture"] == products[0].variants[0].picture


def _measure_full_catalog(index, expected_file, output):
    """One-shot task audit, with independently supplied hashes and raw warm samples.

    Run this module directly with --index, --expected and --output; fixture pytest
    checks never claim full-feed latency. The expected manifest is exchanged before
    copying the feed and three canonical index files (docs/data-handoff.md).
    """
    index = Path(index).resolve()
    expected = json.loads(Path(expected_file).read_text())

    def digest(path):
        with Path(path).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    observed = {name: digest(index.parent / name) for name in expected}
    assert observed == expected
    assert set(expected) == {
        "feed.xml", "index/products.json", "index/search.sqlite3", "index/metadata.json"
    }
    source_paths = [
        *Path("src/search").glob("*.py"),
        *Path("knowledge").glob("*.yaml"),
        Path(__file__),
    ]
    before = {str(path): digest(path) for path in source_paths}
    start = perf_counter_ns()
    products = load_products(index)
    load_ms = (perf_counter_ns() - start) / 1_000_000
    assert len(products) == 12538
    variants = sum(len(p.variants) for p in products)
    assert variants == 136040
    clear_cache()
    start = perf_counter_ns()
    suggest("аст", products)
    startup_ms = (perf_counter_ns() - start) / 1_000_000
    identities = {
        "Microsoft 365 Business Standard": ["group:169704"],
        "Microsoft 365 Персональный": ["group:283494"],
        "Microsoft 365 Personal": ["group:283494"],
        "Microsoft Office 2024 для дома и бизнеса": ["group:391338"],
        "Microsoft Office для дома и бизнеса 2024": ["group:391338"],
        "Microsoft 365 Business Basic": ["group:65743"],
        "365": ["group:165034"],
        "КриптоПро CSP 5.0": ["group:22268"],
        "Программа КриптоПро CSP 5.0": ["group:22268"],
        "Microsoft 365 Business Standard new license for 9 users": ["group:169704"],
        "Microsoft 365 Business Premium": [],
        "Microsoft Office 2021 для дома и бизнеса": [],
        "Astra Linux 2024 Common edtion": [],
        "Astra Linux version 1.8 Common edtion": [],
        "КриптоПро CSP 6.0": [],
    }
    for query in (
        "Microsoft 365 Business Premium", "Microsoft Office 2021 для дома и бизнеса"
    ):
        identities[correct_layout(query.casefold(), "en_to_ru")] = []
    queries = tuple(dict.fromkeys((*SUGGEST_QUERIES, *identities)))
    first_use, responses = {}, {}
    for query in queries:
        start = perf_counter_ns()
        responses[query] = suggest(query, products)
        first_use[query] = (perf_counter_ns() - start) / 1_000_000
        if query in identities:
            assert_cards(responses[query], products, identities[query])
            if not identities[query]:
                assert not any(responses[query].values())
    measurements = measure(lambda query: suggest(query, products), queries, 30, 2)
    measurements["initial_measured_call_ms"] = measurements.pop("cold_first_call_ms")
    direct_controls = {
        "Microsoft 365 Personal", "Microsoft Office 2024 для дома и бизнеса",
        "365", "Программа КриптоПро CSP 5.0",
    }
    fallback_queries = [query for query in identities if query not in direct_controls]
    first_fallback = {query: first_use[query] for query in fallback_queries}
    repeated_fallback = [
        sample for query in fallback_queries
        for sample in measurements["per_query"][query]["samples_ms"]
    ]
    assert before == {str(path): digest(path) for path in source_paths}
    assert observed == {name: digest(index.parent / name) for name in expected}
    report = {
        "status": "measured",
        "measured_at": datetime.now(UTC).isoformat(),
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "method": "in-process full calls; 2 warmup rounds; 30 rounds; nearest-rank p95",
        "cache_policy": "warm vocabulary and per-snapshot bounded complete-query resolution cache",
        "scope": "component timing, no HTTP latency claim; startup and first-use excluded",
        "machine": platform.platform(),
        "python": platform.python_version(),
        "catalogue": {
            "products": len(products), "variants": variants, "index": str(index),
            "build_metadata": json.loads((index / "metadata.json").read_text()),
        },
        "expected_sha256": expected,
        "observed_sha256": observed,
        "source_sha256": before,
        "inputs_unchanged": True,
        "load_ms": load_ms,
        "vocabulary_startup_ms": startup_ms,
        "first_use_after_vocabulary_ms": first_use,
        "unique_identity_fallback_first_use": {
            "queries": fallback_queries, "samples_ms": first_fallback,
            **_stats(list(first_fallback.values())),
        },
        "existing_prefix_and_typo_population": list(SUGGEST_QUERIES),
        "repeated_identity_fallback": _stats(repeated_fallback),
        "queries": list(queries),
        "observations": responses,
        "suggest": measurements,
        "latency_requirement_passed": (
            measurements["p95_ms"] < 50 and _stats(repeated_fallback)["p95_ms"] < 50
        ),
    }
    Path(output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    assert report["latency_requirement_passed"]
    print(json.dumps({"output": str(output), "p95_ms": measurements["p95_ms"]}))


def measure_full_catalog(index, expected_file, output):
    """Never let a failing/empty rerun inherit an older successful measurement."""
    Path(output).write_text(json.dumps({"status": "running"}) + "\n")
    try:
        _measure_full_catalog(index, expected_file, output)
    except Exception as error:
        report = json.loads(Path(output).read_text())
        report.update(status="failed", error=f"{type(error).__name__}: {error}")
        Path(output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        raise


@pytest.mark.parametrize("empty_catalog", [False, True])
def test_a2_failed_measurement_cannot_inherit_old_success(tmp_path, empty_catalog):
    # Synthetic failing audit inputs, never represented as catalogue measurements.
    index = tmp_path / "index"
    index.mkdir()
    expected_file = tmp_path / "expected.json"
    output = tmp_path / "report.json"
    expected = {}
    if empty_catalog:
        for name, content in {
            "feed.xml": "synthetic control",
            "index/products.json": "[]",
            "index/search.sqlite3": "synthetic control",
            "index/metadata.json": "{}",
        }.items():
            (tmp_path / name).write_text(content)
            expected[name] = hashlib.sha256(content.encode()).hexdigest()
    expected_file.write_text(json.dumps(expected))
    output.write_text(json.dumps({"status": "measured", "latency_requirement_passed": True}))
    with pytest.raises(AssertionError):
        measure_full_catalog(index, expected_file, output)
    report = json.loads(output.read_text())
    assert report["status"] == "failed"
    assert "latency_requirement_passed" not in report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Full-catalogue T-1149 suggestion audit")
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--expected", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    measure_full_catalog(args.index, args.expected, args.output)
