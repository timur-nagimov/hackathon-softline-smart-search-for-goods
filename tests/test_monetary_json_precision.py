"""Literal synthetic JSON tokens exercise the boundary before float rounding."""

import json
import subprocess
import sys
from decimal import Decimal

import pytest

from search.build import load_products
from search.catalogue_prices import catalogue_price_population
from search.inspect_product import inspect_product

KEY = "synthetic:money"


def source(*tokens, field="price", currencies=None):
    currencies = currencies or ["RUB", "RUR"] * len(tokens)
    variants = []
    for token, currency in zip(tokens, currencies, strict=False):
        variants.append('{"sku":"A","name":"Synthetic","url":"https://example.test/a",'
                        f'"currency":"{currency}","{field}":{token}}}')
    if field == "min_price":
        return ('[{"product_key":"' + KEY + '","name":"Synthetic",'
                '"min_price":' + tokens[0] + '}]').encode()
    return ('[{"product_key":"' + KEY + '","name":"Synthetic","variants":['
            + ','.join(variants) + ']}]').encode()


def cli(module, index, *args):
    return subprocess.run([sys.executable, "-m", f"search.{module}", "--index", str(index),
                           *map(str, args)], capture_output=True, text=True, timeout=20)


@pytest.mark.parametrize("tokens", [
    ("9007199254740992.01", "9007199254740992.02"),
    ("9007199254740992.02", "9007199254740992.01"),
    ("9.00719925474099201e15", "900719925474099202e-2"),
    ("0.123456789012345678901", "0.123456789012345678902"),
])
def test_a1_source_contradiction_rejects_before_any_cli_output(tmp_path, tokens):
    assert Decimal(tokens[0]) != Decimal(tokens[1])
    payload = source(*tokens)
    index = tmp_path / "products.json"
    index.write_bytes(payload)
    with pytest.raises(ValueError, match="Unsupported monetary precision"):
        load_products(index)
    with pytest.raises(ValueError, match="Unsupported monetary precision"):
        inspect_product(index, KEY)
    metrics = tmp_path / "metrics.json"
    metrics.write_text('{"schema_version":1,"quality":{"datasets":{}}}')
    for module, args in [
        ("effect", []),
        ("inspect_product", ["--product-key", KEY]),
        ("inspect_product", ["--product-key", KEY, "--format", "html"]),
        ("analytics", ["--metrics", metrics, "--source-population", "synthetic"]),
    ]:
        output = tmp_path / f"{module}.output"
        if module != "effect":
            args = [*args, "--output", output]
        before = set(tmp_path.iterdir())
        result = cli(module, index, *args)
        assert result.returncode != 0
        assert "Unsupported monetary precision" in result.stderr
        assert "Traceback" not in result.stderr
        assert not result.stdout
        assert set(tmp_path.iterdir()) == before
        if module != "effect":
            output.write_text("existing report")
            result = cli(module, index, *args)
            assert result.returncode != 0 and not result.stdout
            assert output.read_text() == "existing report"
        assert index.read_bytes() == payload


@pytest.mark.parametrize("field", ["price", "oldprice", "min_price"])
@pytest.mark.parametrize("token", [
    "9007199254740992.01", "1.00000000000000001", "1e-400", "1e400",
    "123456789012345678901234567890.125", "1.79769313486231579e308",
])
def test_a2_all_monetary_fields_reject_precision_or_range_loss(tmp_path, field, token):
    path = tmp_path / "products.json"
    payload = source(token, field=field)
    path.write_bytes(payload)
    for reader in (lambda: load_products(path), lambda: inspect_product(path, KEY)):
        with pytest.raises(ValueError, match=rf"Unsupported monetary precision.*{field}"):
            reader()
    assert path.read_bytes() == payload


@pytest.mark.parametrize("field", ["price", "oldprice", "min_price"])
@pytest.mark.parametrize("token", ["0.1", "17.17", "1717e-2", "0.1000", "1e3",
                                    "9007199254740993", "9223372036854775807", "null"])
def test_a2_supported_values_keep_public_number_shapes(tmp_path, field, token):
    path = tmp_path / "products.json"
    payload = source(token, field=field)
    path.write_bytes(payload)
    products = load_products(path)
    report = inspect_product(path, KEY)
    obj = products[0] if field == "min_price" else products[0].variants[0]
    value = getattr(obj, field)
    expected = None if token == "null" else Decimal(token)
    assert (None if value is None else Decimal(str(value))) == expected
    assert value is None or type(value) in (int, float)
    assert json.loads(json.dumps(products[0].to_dict(), allow_nan=False)) == report["product"]
    assert path.read_bytes() == payload


@pytest.mark.parametrize("token", ["-0", "-0.0", "-0e8", "0", "NaN", "Infinity", "-Infinity",
                                    '"17.17"', "true"])
def test_a2_invalid_money_stays_invalid(tmp_path, token):
    path = tmp_path / "products.json"
    payload = source(token)
    path.write_bytes(payload)
    with pytest.raises(ValueError):
        load_products(path)
    with pytest.raises(ValueError):
        inspect_product(path, KEY)
    assert path.read_bytes() == payload


def test_a2_alias_unknown_and_metadata_controls_through_clis(tmp_path):
    index = tmp_path / "index"
    index.mkdir()
    path = index / "products.json"
    # Text and arbitrary raw metadata named price are not monetary model fields.
    rows = json.loads(source("0.1", "0.10", "null", currencies=["RUB", "RUR", "UNKNOWN"]))
    rows[0]["variants"][-1]["sku"] = "unknown"
    rows[0]["raw_fields"] = {"price": "9007199254740992.01", "min_price": {"price": 17}}
    payload = json.dumps(rows).replace('"price": 17', '"price": 9007199254740992.01').encode()
    path.write_bytes(payload)
    products = load_products(index)
    population = catalogue_price_population(products)
    assert population.prices == (0.1, None)
    assert population.diagnostics["known_sku_count"] == 1
    assert population.diagnostics["excluded_conflict_count"] == 0
    assert population.diagnostics["unknown_sku_count"] == 1
    result = cli("effect", index)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["prices"]["mean"] == 0.1
    result = cli("inspect_product", index, "--product-key", KEY)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["product"] == products[0].to_dict()
    metrics = tmp_path / "metrics.json"
    metrics.write_text('{"schema_version":1,"quality":{"datasets":{}}}')
    output = tmp_path / "analytics.html"
    result = cli("analytics", index, "--metrics", metrics, "--output", output,
                 "--source-population", "synthetic")
    assert result.returncode == 0, result.stderr
    assert "Synthetic test population" in output.read_text()
    assert path.read_bytes() == payload
    products[0].variants[0].currency = "EUR"
    products[0].variants[1].currency = "EUR"
    path.write_text(json.dumps([products[0].to_dict()]))
    result = cli("effect", path)
    assert result.returncode != 0 and "currency conversion is not modeled" in result.stderr
