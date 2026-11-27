"""Pinned raw T1400 bytes; public loader, inspector and HTTP regressions."""

import hashlib
import json
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import load_products
from search.inspect_product import inspect_product
from search.inspect_product import main as inspect_main
from search.monetary_json import _loads_products

AUDIT_COMMIT = "4112f9d65c724fbf33a3264f4bac35adac29fbd4"
KEY = "group:synthetic-nimbus"
QUERY = "Synthetic Nimbus 5.0"

# Exact original Git blobs, not JSON reserialization.
RAW = {

    'sku': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-FIRST", "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'name': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 4.0", "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'vendor_code': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-FIRST", "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'available': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": false, "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'url': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/first", "url": "ht'
        b'tps://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'product_key': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-original", "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'escaped_sku': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-FIRST", "\\u0073ku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'unique': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'same_values': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true, "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST", "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0", "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST", "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true, "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",'
        b' "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'metadata_unique': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true, "annotation": {"sku": ['
        b'7, "free text"], "available": "unparsed prose", "name": {"opaque"'
        b': null}, "url": "not a source URL"}}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
    'metadata_duplicate': (
        b'[\n'
        b'  {\n'
        b'    "product_key": "group:synthetic-nimbus",\n'
        b'    "name": "Synthetic Nimbus",\n'
        b'    "vendor": "Synthetic Vendor",\n'
        b'    "product_type": "\xd1\x81\xd0\xbe\xd1\x84\xd1\x82",\n'
        b'    "available": true,\n'
        b'    "min_price": 123,\n'
        b'    "raw_fields": {"synthetic": true, "catalog_date": "2026-11-25 14:12"},\n'
        b'    "variants": [\n'
        b'      {\n'
        b'        "sku": "SYN-LAST",\n'
        b'        "name": "Synthetic Nimbus 5.0",\n'
        b'        "vendor_code": "ARTICLE-LAST",\n'
        b'        "available": true,\n'
        b'        "url": "https://example.invalid/nimbus/last?x=1&x=2#sku",\n'
        b'        "price": 123,\n'
        b'        "currency": "RUR",\n'
        b'        "params": [],\n'
        b'        "raw_fields": {"synthetic": true, "annotation": {"label":'
        b' "draft prose", "label": "final prose", "available": "not stock"}'
        b'}\n'
        b'      }\n'
        b'    ]\n'
        b'  }\n'
        b']\n'
    ),
}

PINS = {
    'sku': (647, "dc47da31ff6f4e355aba1ed8ef531a4b8cf91760da51812f37338852fe5218ca"),
    'name': (659, "5d605cac1b61ba29da50f867227eea54a13ab659131625c98adf67fbb0f2f2fe"),
    'vendor_code': (659, "c44bbeea8909d9b5e61aed2e12660b1901cca81526c0e978d3bbe7172c1990ec"),
    'available': (647, "643317bb372642126653a0f38828cf8b00e0872a59c66dda797c7bf5e73bab24"),
    'url': (674, "b8726c477da53159aa70815e244812bf5d2a12e85750210ebf92c290dbd3c07a"),
    'product_key': (670, "69e5e58009b8483c6ba2c36dc31cdfc5da297629eaf8beee428e8e268966c694"),
    'escaped_sku': (652, "a743fa38e067b15904fdd8627bc1875bbc2d4c795675ea1ec5d2c21d8636ff6d"),
    'unique': (627, "c75fe59c12210332ce4d0d5268b73e68fa063dadd045604b1b0d2687478bc40a"),
    'same_values': (805, "8bb2d7022cd307bf1183763fa608c9cd8839fb48d996728f1bbd4217ea920fa0"),
    'metadata_unique': (752, "0f90ffb3872ebc54c5fa27a8a43f7181de7f58a5887840b33b1fc8f540c3030a"),
    'metadata_duplicate': (717, "eaec69a4489b8f79be172a9f1923020e092da6fd5e4359474e5e95a6280ace2d"),
}

DUPLICATES = [name for name in RAW if name not in ("unique", "metadata_unique")]


@pytest.mark.parametrize("case", RAW)
def test_a1_a2_original_audit_bytes_are_pinned(case):
    payload = RAW[case]
    assert (len(payload), hashlib.sha256(payload).hexdigest()) == PINS[case]


@pytest.mark.parametrize("case", DUPLICATES)
def test_a1_a2_duplicates_reject_before_public_catalogue_startup(tmp_path, case):
    path = tmp_path / "products.json"
    path.write_bytes(RAW[case])
    before = set(tmp_path.iterdir())
    with pytest.raises(ValueError, match="Duplicate JSON field"):
        load_products(path)
    with pytest.raises(ValueError, match="Duplicate JSON field"):
        inspect_product(path, KEY)
    app = create_app(index_dir=path)
    with pytest.raises(ValueError, match="Duplicate JSON field"):
        with TestClient(app) as client:
            client.get("/search", params={"q": QUERY})
            pytest.fail("Duplicate catalogue reached public requests")
    assert not hasattr(app.state, "products")
    assert not hasattr(app.state, "by_key")
    assert path.read_bytes() == RAW[case]
    assert set(tmp_path.iterdir()) == before


@pytest.mark.parametrize("case", ["unique", "metadata_unique"])
def test_a2_unique_controls_keep_public_search_suggest_and_selection(tmp_path, case):
    path = tmp_path / "products.json"
    path.write_bytes(RAW[case])
    product = load_products(path)[0]
    assert inspect_product(path, KEY)["product"] == product.to_dict()
    with TestClient(create_app(index_dir=path)) as client:
        response = client.get("/search", params={"q": QUERY})
        assert response.status_code == 200
        card = response.json()["results"][0]
        assert card["selected_sku"] == "SYN-LAST" and card["relevant"]
        assert card["constraint_status"] == {"version": "match"}
        response = client.get("/suggest", params={"q": "Synthetic Nimbus"})
        assert response.status_code == 200
        assert response.json()["products"][0]["product_key"] == KEY
        response = client.get("/variant-badges", params={
            "product_key": KEY, "sku": "SYN-LAST", "q": QUERY,
        })
        assert response.status_code == 200
        assert response.json()["constraint_status"] == {"version": "match"}
        assert client.get("/variant-badges", params={
            "product_key": KEY, "sku": "SYN-FIRST",
        }).status_code == 404
    assert path.read_bytes() == RAW[case]


@pytest.mark.parametrize("case", DUPLICATES)
@pytest.mark.parametrize("format_name", ["json", "html"])
def test_a1_a2_rejection_preserves_previous_output(tmp_path, capsys, case, format_name):
    path = tmp_path / "products.json"
    path.write_bytes(RAW[case])
    output = tmp_path / f"report.{format_name}"
    output.write_bytes(b"previous retained report")
    before = set(tmp_path.iterdir())
    assert inspect_main([
        "--index", str(path), "--product-key", KEY,
        "--format", format_name, "--output", str(output),
    ]) == 1
    captured = capsys.readouterr()
    assert not captured.out and "Duplicate JSON field" in captured.err
    assert output.read_bytes() == b"previous retained report"
    assert path.read_bytes() == RAW[case]
    assert set(tmp_path.iterdir()) == before


@pytest.mark.parametrize("field", ["min_price", "price", "oldprice"])
@pytest.mark.parametrize("token", ["0.1", "17.17", "1717e-2", "9007199254740993", "null"])
def test_a2_unique_money_retains_values_and_model_shapes(tmp_path, field, token):
    row = json.loads(RAW["unique"])[0]
    target = row if field == "min_price" else row["variants"][0]
    target[field] = "TOKEN"
    row["raw_fields"]["price"] = {"opaque": [True, None, "free text"]}
    payload = json.dumps([row]).replace('"TOKEN"', token).encode()
    path = tmp_path / "products.json"
    path.write_bytes(payload)
    product = load_products(path)[0]
    obj = product if field == "min_price" else product.variants[0]
    value = getattr(obj, field)
    assert value is None if token == "null" else Decimal(str(value)) == Decimal(token)
    assert value is None or type(value) in (int, float)
    assert inspect_product(path, KEY)["product"] == product.to_dict()
    assert json.loads(json.dumps(product.to_dict(), allow_nan=False)) == product.to_dict()
    assert path.read_bytes() == payload


@pytest.mark.parametrize("field", ["min_price", "price", "oldprice"])
@pytest.mark.parametrize("token", ["9007199254740992.01", "1e-400", "1e400"])
def test_a2_unique_money_still_rejects_token_loss(tmp_path, field, token):
    row = json.loads(RAW["unique"])[0]
    target = row if field == "min_price" else row["variants"][0]
    target[field] = "TOKEN"
    payload = json.dumps([row]).replace('"TOKEN"', token).encode()
    path = tmp_path / "products.json"
    path.write_bytes(payload)
    for read in (lambda: load_products(path), lambda: inspect_product(path, KEY)):
        with pytest.raises(ValueError, match="Unsupported monetary precision"):
            read()
    assert path.read_bytes() == payload


@pytest.mark.parametrize("members", [
    '"available":true,"available":false',
    '"name":"Synthetic Nimbus 5.0","name":"Synthetic Nimbus 4.0"',
    '"price":0.1,"price":0.1',
    r'"raw_fields":{"nested":[{"\u0061":null,"a":null}]}',
])
def test_a2_novel_reverse_and_nested_duplicates(tmp_path, members):
    payload = ('[{"product_key":"synthetic:new","name":"Synthetic",'
               '"variants":[{"sku":"new","name":"Synthetic",'
               '"url":"https://example.invalid/new",' + members + '}]}]').encode()
    path = tmp_path / "products.json"
    path.write_bytes(payload)
    with pytest.raises(ValueError, match="Duplicate JSON field"):
        load_products(path)
    assert path.read_bytes() == payload


def test_a2_decoder_uses_one_parse_and_preserves_strict_callbacks(monkeypatch):
    original = json.loads
    calls = []

    def recorded(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(json, "loads", recorded)
    assert _loads_products(RAW["unique"])[0]["variants"][0]["price"] == 123
    assert calls == [1]

    def reject_constant(value):
        raise ValueError(f"strict constant: {value}")

    with pytest.raises(ValueError, match="strict constant: NaN"):
        _loads_products('[{"raw_fields":{"opaque":NaN}}]', parse_constant=reject_constant)
