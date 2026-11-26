"""Public CLI diagnostics; genuine fixture controls and synthetic malformed inputs."""

import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from search.build import build_index, load_products
from search.catalog_audit import audit_catalog

MODULES = ("catalog_audit", "bench")
FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def cli(module, index, *extra):
    args = [sys.executable, "-m", f"search.{module}", "--index", str(index)]
    if module == "bench":
        args += ["--iterations", "1", "--warmup", "1"]
    return subprocess.run(args + list(extra), capture_output=True, text=True, check=False)


def diagnostic(process, path):
    assert process.returncode == 2
    assert not process.stdout
    assert str(path) in process.stderr
    assert "error:" in process.stderr
    assert "Traceback" not in process.stderr


@pytest.mark.parametrize("module", MODULES)
@pytest.mark.parametrize("kind", ["missing-root", "empty-directory", "file-parent"])
def test_a1_missing_index(module, kind, tmp_path):
    path = tmp_path / "unbuilt index"
    if kind == "empty-directory":
        path.mkdir()
    elif kind == "file-parent":
        path.write_text("not a directory")
        path /= "products.json"
    process = cli(module, path)
    diagnostic(process, path)
    assert "products.json" in process.stderr


@pytest.mark.parametrize("module", MODULES)
@pytest.mark.parametrize(
    "contents",
    [
        "{broken",
        "{}",
        '"wrong shape"',
        "null",
        "[null]",
        '[{"name": "missing identity"}]',
        '[{"product_key": "synthetic:bad", "name": "bad", "variants": {}}]',
        '[{"product_key": "synthetic:bad", "name": "bad", "variants": [null]}]',
        '[{"product_key": "synthetic:bad", "name": "bad", "min_price": -1}]',
    ],
)
def test_a1_invalid_json_or_product_shape(module, contents, tmp_path):
    path = tmp_path / "products.json"
    path.write_text(contents, encoding="utf-8")
    diagnostic(cli(module, path), path)


@pytest.mark.parametrize("module", MODULES)
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("product_key", None),
        ("name", None),
        ("vendor", 123),
        ("vendor_url", []),
        ("product_type", {}),
        ("description", None),
        ("picture", False),
        ("available", "false"),
        ("category_ids", None),
        ("category_ids", [123]),
        ("category_path", "Server"),
        ("category_path", [123]),
        ("raw_fields", None),
        ("raw_fields", []),
        ("min_price", True),
        ("min_price", 10**400),
    ],
)
def test_a1_invalid_product_field_types(module, field, value, tmp_path):
    # Synthetic malformed inputs include both independent review reproductions.
    row = {"product_key": "synthetic:invalid", "name": "Synthetic invalid input", field: value}
    path = tmp_path / "products.json"
    path.write_text(json.dumps([row]))
    process = cli(module, path)
    diagnostic(process, path)
    assert field in process.stderr


@pytest.mark.parametrize("module", MODULES)
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sku", None),
        ("name", []),
        ("url", 123),
        ("currency", False),
        ("description", None),
        ("picture", {}),
        ("vendor_code", []),
        ("available", 1),
        ("raw_fields", None),
        ("raw_fields", {"fields": None}),
        ("raw_fields", {"fields": {"price": None}}),
        ("params", None),
        ("params", [None]),
        ("params", [{}]),
        ("params", [{"name": "Version", "value": 123}]),
        ("params", [{"name": "Version", "value": "1", "unit": []}]),
        ("price", "10"),
        ("oldprice", False),
    ],
)
def test_a1_invalid_variant_field_types(module, field, value, tmp_path):
    variant = {"sku": "invalid", "name": "Synthetic invalid input", "url": "", field: value}
    row = {"product_key": "synthetic:invalid", "name": "Synthetic input", "variants": [variant]}
    path = tmp_path / "products.json"
    path.write_text(json.dumps([row]))
    process = cli(module, path)
    diagnostic(process, path)
    assert field in process.stderr


@pytest.mark.parametrize("module", MODULES)
def test_a1_invalid_encoding(module, tmp_path):
    path = tmp_path / "products.json"
    path.write_bytes(b"\xff")
    diagnostic(cli(module, path), path)


@pytest.mark.parametrize("module", MODULES)
@pytest.mark.parametrize("contents", ["[", "[]", "null"])
def test_a1_invalid_metadata(module, contents, tmp_path):
    (tmp_path / "products.json").write_text("[]")
    metadata = tmp_path / "metadata.json"
    metadata.write_text(contents)
    diagnostic(cli(module, tmp_path), metadata)


def test_a1_invalid_population_and_empty_benchmark(tmp_path):
    (tmp_path / "products.json").write_text("[]")
    (tmp_path / "metadata.json").write_text('{"source_population": []}')
    diagnostic(cli("catalog_audit", tmp_path), tmp_path)
    diagnostic(cli("bench", tmp_path), tmp_path)
    # An explicit supported population overrides the metadata declaration.
    assert cli("catalog_audit", tmp_path, "--source-population", "synthetic").returncode == 0


@pytest.mark.parametrize(
    ("module", "args"),
    [("bench", ["--warmup", "0"]), ("bench", ["--iterations", "bad"]),
     ("catalog_audit", ["--source-population", "bad"])],
)
def test_a1_argument_errors(module, args, tmp_path):
    process = cli(module, tmp_path, *args)
    assert process.returncode == 2
    assert not process.stdout
    assert "error:" in process.stderr
    assert "Traceback" not in process.stderr


@pytest.fixture(scope="module")
def genuine_indexes(tmp_path_factory):
    root = tmp_path_factory.mktemp("genuine-cli")
    built = root / "built"
    build_index(FIXTURE, built)
    json_only = root / "json-only"
    json_only.mkdir()
    (json_only / "products.json").write_bytes((built / "products.json").read_bytes())
    return built, json_only


@pytest.mark.parametrize("module", MODULES)
@pytest.mark.parametrize("kind", ["built", "json-directory", "json-file"])
def test_a2_genuine_fixture_outputs(module, kind, genuine_indexes):
    built, json_only = genuine_indexes
    path = {"built": built, "json-directory": json_only,
            "json-file": json_only / "products.json"}[kind]
    process = cli(module, path)
    assert process.returncode == 0, process.stderr
    assert not process.stderr
    report = json.loads(process.stdout)
    products = load_products(path)
    assert len(products) == 348
    assert sum(len(p.variants) for p in products) == 2263
    if module == "catalog_audit":
        population = "stratified_fixture" if kind == "built" else "unspecified"
        expected = audit_catalog(products, source_population=population,
                                 source_metadata=report["population"]["source_metadata"])
        assert report == expected
    else:
        assert report["catalogue"]["products"] == 348
        assert report["catalogue"]["variants"] == 2263
        assert report["catalogue"]["sha256"] == hashlib.sha256(
            (json_only / "products.json").read_bytes()
        ).hexdigest()
        assert report["config"]["iterations"] == report["config"]["warmup_rounds"] == 1
        for target in ("search", "suggest"):
            assert report[target]["status"] == "measured"
            assert report[target]["samples"] == len(report["config"][f"{target}_queries"])


@pytest.mark.parametrize("module", MODULES)
@pytest.mark.parametrize("error", [ValueError, TypeError, OSError, RuntimeError])
def test_a2_internal_errors_propagate(module, error, genuine_indexes, monkeypatch):
    target = importlib.import_module(f"search.{module}")

    def broken(*args, **kwargs):
        raise error("internal programming failure")

    monkeypatch.setattr(target, "benchmark" if module == "bench" else "audit_catalog", broken)
    monkeypatch.setattr(sys, "argv", [module, "--index", str(genuine_indexes[1])])
    with pytest.raises(error, match="internal programming failure"):
        target.main()


@pytest.mark.parametrize("module", MODULES)
def test_a2_optional_defaults_nulls_and_extension_values(module, tmp_path):
    # Synthetic success control: optional defaults and extension JSON stay supported.
    row = {
        "product_key": "synthetic:valid",
        "name": "Synthetic valid input",
        "vendor_url": None,
        "picture": None,
        "raw_fields": {"custom": [None, 123, {"nested": True}]},
        "variants": [{
            "sku": "valid",
            "name": "Synthetic variant",
            "url": "https://example.test/valid",
            "vendor_code": None,
            "params": [{"name": "Version", "value": "1", "unit": None}],
            "raw_fields": {"fields": {"price": ["0"]}, "extra": None},
        }],
    }
    path = tmp_path / "products.json"
    path.write_text(json.dumps([row]))
    process = cli(module, path)
    assert process.returncode == 0, process.stderr
    assert not process.stderr
    report = json.loads(process.stdout)
    if module == "catalog_audit":
        assert report["counts"]["products"] == report["counts"]["variant_rows"] == 1
        assert report["diagnostics"]["raw_zero_price_variants"]["count"] == 1
    else:
        assert report["catalogue"]["products"] == report["catalogue"]["variants"] == 1
