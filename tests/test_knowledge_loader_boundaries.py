"""Synthetic loader audit; .invalid URLs are labels, never fetched evidence."""

from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from search.build import build_index
from search.knowledge import evidence, load_knowledge
from search.models import Product, Variant
from search.suggest import suggest
from search.understand import understand

ALIAS = "quartzbridge"


def _row(label="alpha", date="2026-11-20"):
    return {
        "type": "alias", "source": ALIAS, "target": f"category:audit-{label}",
        "direction": "source_to_target",
        "source_url": f"https://{label}.invalid/synthetic-audit",
        "verified_on": date, "verified_by": f"synthetic-{label}",
        "evidence_status": "synthetic-test-only", "scope": f"synthetic scope {label}",
        "note": "Synthetic fixture; no external verification claimed",
        "product_type": "софт", "product_keys": [f"group:{label}"],
        "audit_metadata": {"labels": [label]},
    }


def _write(root, document, filename="aliases.yaml"):
    root.mkdir(exist_ok=True)
    path = root / filename
    before = (path.stat().st_mtime_ns, path.stat().st_size) if path.exists() else None
    text = document if isinstance(document, str) else yaml.safe_dump(document, allow_unicode=True)
    path.write_text(text, encoding="utf-8")
    assert (path.stat().st_mtime_ns, path.stat().st_size) != before
    return path


def _document(row):
    return {"schema_version": 1, "entries": [row]}


@pytest.fixture
def products():
    return [
        Product(
            product_key=f"group:{label}", name=f"Synthetic {label} suite",
            category_ids=[f"audit-{label}"], category_path=[f"Synthetic {label}"],
            variants=[Variant(sku=label, name=label, url=f"https://{label}.invalid/sku")],
        )
        for label in ("alpha", "beta")
    ]


def _assert_public(root, row, products):
    expected = evidence(row)
    result = understand(ALIAS, products, root)
    assert result.sources == [expected]
    assert result.entities[0]["target"] == row["target"]
    assert result.entities[0]["product_keys"] == row["product_keys"]
    response = suggest(ALIAS, products, root)
    assert [p["product_key"] for p in response["products"]] == row["product_keys"]
    assert response["products"][0]["sources"] == [expected]
    assert response["queries"][0]["sources"] == [expected]
    return result, response


def test_a1_alternating_roots_keep_scopes_and_nested_results_isolated(tmp_path, products):
    roots = [tmp_path / "one", tmp_path / "two"]
    rows = [_row(), _row("beta", "2026-11-21")]
    for root, row in zip(roots, rows, strict=True):
        _write(root, _document(row))
    original_products = deepcopy(products)
    for index in (0, 1, 0, 1, 1, 0):
        root, row = roots[index], rows[index]
        loaded = load_knowledge(root)
        assert loaded == [row]
        loaded[0]["audit_metadata"]["labels"].append("poison")
        loaded[0]["product_keys"].clear()
        loaded.append({"poison": True})
        translated = evidence(row)
        assert translated == {
            "source": row["source_url"], "date": row["verified_on"],
            "verified_by": row["verified_by"], "relation": "alias", "from": ALIAS,
            "to": row["target"], "scope": row["scope"],
            "evidence_status": row["evidence_status"], "note": row["note"],
        }
        translated["source"] = "poison"
        result, response = _assert_public(root, row, products)
        result.entities[0]["product_keys"].append("group:poison")
        result.sources[0]["date"] = "1900-01-01"
        result.sources.append({"source": "poison"})
        response["products"][0]["sources"][0]["source"] = "poison"
        response["queries"][0]["sources"].append({"source": "poison"})
        response["categories"][0]["name"] = "poison"
        response["products"].clear()
        assert load_knowledge(root) == [row]
        _assert_public(root, row, products)
    assert products == original_products


@pytest.mark.parametrize("filename", ["aliases.yaml", "intents.yaml"])
def test_a1_natural_stat_update_refreshes_loader_and_public_caches(tmp_path, products, filename):
    first, second = _row(), _row("beta", "2026-11-22")
    _write(tmp_path, _document(first), filename)
    _assert_public(tmp_path, first, products)
    _write(tmp_path, _document(second), filename)
    assert load_knowledge(tmp_path) == [second]
    _assert_public(tmp_path, second, products)


def _invalid_documents():
    base = _row()
    yield "entries-only-runtime", {"entries": [base]}
    yield "nonmapping-document", [base]
    yield "entries-not-list", {"schema_version": 1, "entries": {"row": base}}
    yield "nonmapping-entry", {"schema_version": 1, "entries": ["synthetic nonmapping"]}
    for name, field, value in [
        ("unknown-relation", "type", "same_as"),
        ("nonstring-relation", "type", []),
        ("reversed-direction", "direction", "target_to_source"),
        ("nonstring-direction", "direction", {"synthetic": "source_to_target"}),
        ("invalid-date", "verified_on", "2026-02-30"),
        ("nonstring-date", "verified_on", None),
        ("nonstring-target", "target", ["group:alpha"]),
        ("untyped-target", "target", "untyped-synthetic-target"),
        ("missing-target-separator", "target", "group"),
        ("empty-target-identity", "target", "group:"),
        ("blank-target-identity", "target", "group:  "),
        ("nonstring-mechanism", "mechanism", ["alias"]),
        ("empty-mechanism", "mechanism", ""),
        ("blank-mechanism", "mechanism", "  "),
        ("nonstring-vendor", "vendor", ["Synthetic Vendor"]),
        ("nonlist-product-keys", "product_keys", 42),
        ("nonstring-product-key", "product_keys", ["group:alpha", {"key": "group:beta"}]),
        ("empty-product-key", "product_keys", [""]),
        ("blank-product-key", "product_keys", ["  "]),
    ]:
        yield name, _document({**base, field: value})
    yield "raw-invalid-date", """schema_version: 1
entries:
- type: alias
  source: quartzbridge
  target: category:audit-alpha
  direction: source_to_target
  source_url: https://alpha.invalid/synthetic-audit
  verified_on: 2026-02-30
  verified_by: synthetic-alpha
  evidence_status: synthetic-test-only
  scope: synthetic
  note: synthetic data
  product_type: софт
  product_keys: [group:alpha]
"""
    yield "raw-invalid-syntax", "schema_version: 1\nentries: [\n"
    yield "raw-unsupported-tag", "schema_version: 1\nentries: !synthetic-invalid []\n"


@pytest.mark.parametrize(
    "case,document", [pytest.param(case, doc, id=case) for case, doc in _invalid_documents()]
)
@pytest.mark.parametrize("entry_point", ["load", "understand", "suggest"])
@pytest.mark.parametrize("filename", ["aliases.yaml", "intents.yaml"])
def test_a2_rejection_names_file_and_valid_rewrite_recovers(
    tmp_path, products, case, document, entry_point, filename
):
    good = _row()
    path = _write(tmp_path, _document(good), filename)
    _assert_public(tmp_path, good, products)
    _write(tmp_path, document, filename)
    calls = {
        "load": lambda: load_knowledge(tmp_path),
        "understand": lambda: understand(ALIAS, products, tmp_path),
        "suggest": lambda: suggest(ALIAS, products, tmp_path),
    }
    try:
        with pytest.raises(ValueError) as error:
            calls[entry_point]()
        assert str(path) in str(error.value), f"{case}: rejection must identify source file"
        if case.startswith("raw-"):
            assert error.value.__cause__ is not None
    finally:
        # Recovery runs even when rejection assertions fail, without clearing caches.
        restored = _row("beta", "2026-11-23")
        _write(tmp_path, _document(restored), filename)
        assert load_knowledge(tmp_path) == [restored]
        _assert_public(tmp_path, restored, products)


@pytest.mark.parametrize("filename", ["aliases.yaml", "intents.yaml"])
@pytest.mark.parametrize("optional", [
    {"mechanism": "transliteration"},
    {"mechanism": "synthetic-mechanism", "vendor": ""},
    {"vendor": "Synthetic Vendor"},
    {"product_keys": []},
])
def test_a2_valid_optional_values_remain_supported(tmp_path, products, filename, optional):
    row = {**_row(), **optional}
    for product in products:
        product.vendor = "Synthetic Vendor"
    _write(tmp_path, _document(row), filename)
    assert load_knowledge(tmp_path) == [row]
    if row["product_keys"]:
        _assert_public(tmp_path, row, products)
    else:
        result = understand(ALIAS, products, tmp_path)
        assert result.sources == [evidence(row)]
        assert result.entities[0]["product_keys"] == []
        assert suggest(ALIAS, products, tmp_path)["products"] == []


def test_a2_entries_only_build_compatibility_does_not_relax_runtime(tmp_path):
    root = tmp_path / "knowledge"
    row = {**_row(), "target": "group:22268"}
    for field in ("scope", "evidence_status", "note"):
        del row[field]
    path = _write(root, {"entries": [row]})
    stats = build_index(
        Path(__file__).parent / "fixtures/feed_sample.xml",
        tmp_path / "index", aliases_path=path,
    )
    assert stats["knowledge"]["status"] == "loaded"
    assert stats["knowledge"]["indexed_alias_count"] == 1
    with pytest.raises(ValueError, match="schema_version") as error:
        load_knowledge(root)
    assert str(path) in str(error.value)
