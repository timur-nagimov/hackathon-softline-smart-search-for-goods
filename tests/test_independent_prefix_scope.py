"""T-1362: synthetic prefix boundaries, with an independent public-output oracle."""

import json
from copy import deepcopy

import pytest
import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant
from search.suggest import suggest


def catalogue():
    return [
        Product(
            "group:synthetic-" + key, name,
            category_ids=[key], category_path=[name],
            variants=[Variant(key, name, "https://example.test/" + key,
                              price=i + 1, available=True)],
        )
        for i, (key, name) in enumerate([
            ("team24", "Лира Team 2024"), ("team25", "Лира Team 2025"),
            ("teams24", "Лира Teams 2024"),
        ])
    ]


# Expected identities are explicit, not computed using the implementation's parser.
CASES = [
    ("л", ["team24", "team25", "teams24"], "exact"),
    ("лира team", ["team24", "team25", "teams24"], "exact"),
    ("лира teams", ["teams24"], "exact"),
    ("лира team 2", ["team24", "team25"], "exact"),
    ("лира team 202", ["team24", "team25"], "exact"),
    ("лира team 2024", ["team24"], "exact"),
    ("лира team 2026", [], "exact"),
    ("лира team 2024 Professional Edition", [], "exact"),
    ("лира team 2024 Extra", [], "exact"),
    ("лира tean", ["team24", "team25", "teams24"], "typo"),
    ("\t\u00a0\u2003\n", [], "exact"),
]
LABELS = {"exact": "Совпадение префикса", "typo": "Исправлена опечатка", "alias": "Алиас"}


def expected_output(products, keys, mechanism, *, sources=None, query=None):
    """Build the complete expected payload solely from explicit identity/selected SKU."""
    result = {"queries": [], "categories": [], "products": []}
    for key in keys:
        p = next(p for p in products if p.product_key == "group:synthetic-" + key)
        v = p.variants[0]
        reason = dict(explanation=LABELS[mechanism], mechanism=mechanism, sources=sources or [])
        if not result["queries"] or query is None:
            result["queries"].append(dict(query=query or p.name, **deepcopy(reason)))
        result["categories"].append(dict(category_id=key, name=p.name))
        result["products"].append(dict(
            product_key=p.product_key, name=p.name, price=v.price,
            price_label=f"{v.price:g} ₽", url=v.url, picture=None, **deepcopy(reason),
        ))
    return result


@pytest.mark.parametrize(("query", "keys", "mechanism"), CASES)
def test_a1_complete_grouped_boundary_output(tmp_path, query, keys, mechanism):
    products = catalogue()
    original = deepcopy(products)
    assert suggest(query, products, tmp_path) == expected_output(products, keys, mechanism)
    assert products == original


def test_a1_incremental_unicode_and_top_k_are_different_claims(tmp_path):
    products = catalogue()
    chain = "лира team 2024"
    previous = {p.product_key for p in products}
    for end in range(1, len(chain) + 1):
        result = suggest(chain[:end], products, tmp_path)
        current = {p["product_key"] for p in result["products"]}
        assert current and current <= previous
        assert all(p["mechanism"] == "exact" for p in result["products"])
        previous = current
    # A valid narrower request may reveal an item outside the preceding top-1.
    broad = suggest("лира team", products, tmp_path, limit=1)
    narrow = suggest("лира teams", products, tmp_path, limit=1)
    assert broad == expected_output(products, ["team24"], "exact")
    assert narrow == expected_output(products, ["teams24"], "exact")


def alias_file(path):
    row = dict(
        type="alias", source="лира tean", target="group:synthetic-teams24",
        direction="source_to_target", source_url="https://example.test/evidence",
        verified_on="2026-11-27", verified_by="synthetic-test",
        evidence_status="proposed", scope="Synthetic exact alias control",
        note="Synthetic vocabulary, not a production claim",
    )
    (path / "aliases.yaml").write_text(
        yaml.safe_dump(dict(schema_version=1, entries=[row]), allow_unicode=True),
        encoding="utf-8",
    )


def test_a1_a2_exact_alias_suppresses_nearby_typo_and_http_isolation(tmp_path):
    alias_file(tmp_path)
    products = catalogue()
    original = deepcopy(products)
    source = (tmp_path / "aliases.yaml").read_bytes()
    app = create_app(products=products, knowledge_dir=tmp_path)
    with TestClient(app) as client:
        response = client.get("/suggest", params={"q": "лира tean"})
        assert response.status_code == 200
        alias = response.json()
        assert alias["products"]  # Prevent empty output from satisfying the source check.
        sources = alias["products"][0]["sources"]
        assert sources and sources[0]["source"] == "https://example.test/evidence"
        assert alias == expected_output(
            products, ["teams24"], "alias", sources=sources, query="лира tean",
        )
        retained = deepcopy(alias)
        alias["products"][0]["sources"][0]["scope"] = "caller poison"
        alias["categories"].clear()
        for query, keys, mechanism in CASES:
            if query == "лира tean":
                continue
            got = client.get("/suggest", params={"q": query})
            assert got.status_code == 200
            expected = expected_output(products, keys, mechanism)
            if query == "л":
                # The broad prefix also completes the explicit alias expression.
                expected["queries"].extend(retained["queries"])
            assert got.json() == expected
        assert client.get("/suggest", params={"q": "лира tean"}).json() == retained
        assert app.state.products == original
    assert products == original
    assert (tmp_path / "aliases.yaml").read_bytes() == source


@pytest.mark.parametrize("corruption", ["identity", "reason", "query", "category", "price"])
def test_a2_independent_oracle_rejects_corrupted_controls(tmp_path, corruption):
    products = catalogue()
    expected = expected_output(products, ["team24"], "exact")
    actual = suggest("лира team 2024", products, tmp_path)
    assert actual == expected
    bad = deepcopy(actual)
    if corruption == "identity":
        bad["products"][0]["product_key"] = "group:synthetic-team25"
    elif corruption == "reason":
        bad["products"][0]["mechanism"] = "typo"
    elif corruption == "query":
        bad["queries"][0]["query"] = "Лира Team 2026"
    elif corruption == "category":
        bad["categories"][0]["category_id"] = "teams24"
    else:
        bad["products"][0]["price"] = 2
    with pytest.raises(AssertionError):
        assert bad == expected


if __name__ == "__main__":
    # One-shot public reproducer; no server, feed, network, or private helper calls.
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=".") as directory:
        products = catalogue()
        print(json.dumps([
            dict(query=q, expected_keys=k, mechanism=m, actual=suggest(q, products, directory))
            for q, k, m in CASES
        ], ensure_ascii=False, indent=2))
