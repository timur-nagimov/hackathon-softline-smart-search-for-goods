"""Synthetic catalogue-scale regressions for the private no-copy load_products path."""

import gc
import json
import time
from dataclasses import fields
from pathlib import Path

import pytest

import search.build
from search.build import build_index, load_products
from search.models import Product, Variant
from search.monetary_json import _loads_products

# Product and SKU counts of the full 2026-11-25 feed; every row value is synthetic.
PRODUCTS, VARIANTS = 12_538, 136_040


def public_load(path: Path) -> list[Product]:
    """load_products as it was before the private path: the public, copying from_dict."""
    with path.open(encoding="utf-8") as stream:
        return [Product.from_dict(row) for row in _loads_products(stream.read())]


def synthetic_variant(product: int, index: int) -> dict:
    """Feed-shaped variant: repeated params and raw attribute/field containers.

    Values are ASCII so the decoded payload string stays one byte per character,
    which bounds this test's memory without changing the containers being copied.
    """
    sku = f"syn-{product}-{index}"
    url = f"https://example.invalid/catalog/{product}/{sku}?edition={index % 4}"
    price = 1000 + product % 97 * 12.5 + index
    return {
        "sku": sku,
        "name": f"Synthetic licence {product} variant {index}",
        "url": url,
        "price": price,
        "oldprice": price * 2 if index % 3 == 0 else None,
        "currency": "RUR",
        "available": index % 5 != 0,
        "params": [
            {"name": "Term", "value": str(12 * (1 + index % 3)), "unit": "months"},
            {"name": "Platform", "value": "Linux", "unit": None},
            {"name": "Platform", "value": "Windows", "unit": None},
        ],
        "picture": f"https://example.invalid/img/{sku}.png" if index % 2 else None,
        "vendor_code": f"SYN-{product:05d}-{index:02d}",
        "description": f"Synthetic fixture {sku}; not catalogue data.",
        "raw_fields": {
            "attributes": {"id": sku, "available": "true", "group_id": str(product)},
            "fields": {"categoryId": [str(product % 40)], "price": [str(price)],
                       "vendor": [f"Vendor {product % 300}"]},
        },
    }


def synthetic_row(product: int, count: int) -> dict:
    return {
        "product_key": f"group:syn-{product}",
        "name": f"Synthetic family {product}",
        "vendor": f"vendor {product % 300}",
        "vendor_url": None,
        "category_ids": [str(product % 40), str(product % 7)],
        "category_path": ["Software", f"Section {product % 40}"],
        "product_type": "software",  # ASCII stand-in; models do not validate the type.
        "variants": [synthetic_variant(product, index) for index in range(count)],
        "min_price": 1000 + product % 97 * 12.5,
        "available": True,
        "picture": None,
        "description": f"Synthetic family {product}; not catalogue data.",
        "raw_fields": {"vendor": f"Vendor {product % 300}", "catalog_date": "2026-11-25 00:00",
                       "group_id": str(product), "complete_server": False},
    }


def write_export(path: Path, products: int) -> Path:
    """Stream an export in build_index's format, one product row at a time."""
    base, extra = divmod(VARIANTS, PRODUCTS)
    with path.open("w", encoding="utf-8") as stream:
        stream.write("[")
        for product in range(products):
            if product:
                stream.write(",")
            row = synthetic_row(product, base + (product < extra))
            # json.dumps uses the C encoder; streaming json.dump is several times slower.
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False))
        stream.write("]\n")
    return path


@pytest.fixture
def catalogue_export(tmp_path):
    """A catalogue-scale export, with both loaders already warmed outside any timing."""
    warm = write_export(tmp_path / "warm.json", 200)
    for _ in range(3):  # Imports, first calls and interpreter specialisation happen here.
        load_products(warm)
        public_load(warm)
    path = write_export(tmp_path / "products.json", PRODUCTS)
    yield path
    path.unlink()  # About 100 MB; do not leave it in pytest's retained temporary roots.


PRODUCT_FIELDS = [field.name for field in fields(Product)]


def field_fingerprint(product: Product) -> tuple:
    """Per field: name, exact value type and a hash of the value's repr.

    repr distinguishes 1 from 1.0 and names the class and every field of each
    Variant, so equal fingerprints mean equal fields without keeping two
    catalogue-scale results (each several hundred MiB) in memory at once.
    """
    assert type(product) is Product
    values = [(name, getattr(product, name)) for name in PRODUCT_FIELDS]
    return tuple((name, type(value), hash(repr(value))) for name, value in values)


def timed_load(load, path: Path) -> tuple[float, list[Product]]:
    gc.collect()
    started = time.process_time()  # CPU time: other pytest workers cannot inflate it.
    products = load(path)
    return time.process_time() - started, products


def timed_fingerprints(load, path: Path) -> tuple[float, int, list[tuple]]:
    elapsed, products = timed_load(load, path)
    variants = sum(len(product.variants) for product in products)
    return elapsed, variants, [field_fingerprint(product) for product in products]


def test_a1_load_products_is_twice_as_fast_as_public_from_dict_at_catalogue_scale(
    catalogue_export,
):
    # Fast first: it pays fresh-page costs the later public load may reuse.
    fast_seconds, fast_variants, fast = timed_fingerprints(load_products, catalogue_export)
    public_seconds, public_variants, public = timed_fingerprints(public_load, catalogue_export)
    assert len(fast) == len(public) == PRODUCTS
    assert fast_variants == public_variants == VARIANTS
    mismatches = [
        (index, left[0], right[0])
        for index, (product_fast, product_public) in enumerate(zip(fast, public, strict=True))
        for left, right in zip(product_fast, product_public, strict=True)
        if left != right
    ]
    assert mismatches[:5] == []
    del fast, public
    attempts = [(fast_seconds, public_seconds)]
    # Only the timing is retried, at most three attempts in all; equality is checked once.
    while attempts[-1][1] < 2 * attempts[-1][0] and len(attempts) < 3:
        attempts.append((timed_load(load_products, catalogue_export)[0],
                         timed_load(public_load, catalogue_export)[0]))
    assert any(public >= 2 * fast for fast, public in attempts), (
        f"over {PRODUCTS} products / {VARIANTS} SKUs, (load_products, public from_dict) "
        f"CPU seconds per attempt: {attempts}"
    )


def assert_same_fields(left, right):
    """Compare dataclass fields one by one, including exact scalar value types."""
    assert type(left) is type(right)
    for field in fields(left):
        a, b = getattr(left, field.name), getattr(right, field.name)
        if field.name == "variants":
            assert len(a) == len(b)
            for variant_a, variant_b in zip(a, b, strict=True):
                assert_same_fields(variant_a, variant_b)
            continue
        assert type(a) is type(b), field.name
        assert a == b, field.name
        assert repr(a) == repr(b), field.name  # Nested JSON keeps types, order and values.


EDGE_ROWS = [
    synthetic_row(1, 3),
    {"product_key": "group:defaults", "name": "Только обязательные поля"},
    {
        "product_key": "url:https://example.invalid/a%2fb?x=2&x=1#frag",
        "name": "Синтетический сервер — «редакция» 7.2",
        "product_type": "электроника",
        "category_ids": ["27", "11", "27"],
        "min_price": 43.875,
        "available": True,
        "raw_fields": {"nested": [{"values": [None, False, 0, -1, 9007199254740993, 0.125,
                                              1e-7, "001.00", {"deep": [[[]]]}]}]},
        "variants": [
            {"sku": "dup", "name": "Тот же SKU", "url": "https://example.invalid/1",
             "price": 43.875, "oldprice": 87, "params": [
                 {"name": "Версия", "value": "7.2", "unit": None},
                 {"name": "Версия", "value": "7.2", "unit": None},
                 {"name": "Узлы", "value": "27", "unit": "шт"}]},
            {"sku": "dup", "name": "Тот же SKU", "url": "https://example.invalid/2"},
            {"sku": "bare", "name": "Minimal", "url": "https://example.invalid/3",
             "raw_fields": {"price": 1.1, "list": [1.5, 2]}},
        ],
    },
]


def test_a1_both_paths_load_edge_rows_with_equal_fields(tmp_path):
    path = tmp_path / "products.json"
    path.write_text(json.dumps(EDGE_ROWS, ensure_ascii=False), encoding="utf-8")
    fast, public = load_products(path), public_load(path)
    assert len(fast) == len(public) == len(EDGE_ROWS)
    for product_fast, product_public in zip(fast, public, strict=True):
        assert_same_fields(product_fast, product_public)
    assert fast[1].variants == [] and fast[1].product_type == "софт"
    assert fast[2].raw_fields["nested"][0]["values"][4] == 9007199254740993


def test_a1_build_index_export_loads_equally_through_both_paths(tmp_path, monkeypatch):
    feed = Path(__file__).parent / "fixtures" / "feed_sample.xml"
    output = tmp_path / "index"
    build_index(feed, output, aliases_path=tmp_path / "absent.yaml")

    def unexpected(payload, **options):
        raise AssertionError("build_index writes only shortest-repr floats")

    monkeypatch.setattr(search.build, "_loads_products", unexpected)
    fast, public = load_products(output), public_load(output / "products.json")
    assert len(fast) == len(public) > 0
    for product_fast, product_public in zip(fast, public, strict=True):
        assert_same_fields(product_fast, product_public)


def test_loaded_products_share_no_containers_with_each_other(tmp_path):
    path = tmp_path / "products.json"
    path.write_text(json.dumps([synthetic_row(5, 2), synthetic_row(5, 2)]), encoding="utf-8")
    first, second = load_products(path)
    again, _ = load_products(path)
    assert first == second == again
    first.category_ids.append("changed")
    first.raw_fields["vendor"] = "changed"
    first.variants[0].params[0]["value"] = "changed"
    first.variants[0].raw_fields["fields"]["price"].clear()
    first.variants.pop()
    assert second == again
    assert second.variants[0].params[0]["value"] == "12"


def test_owned_constructor_adopts_its_input_while_public_from_dict_isolates_it():
    row = synthetic_row(7, 2)
    owned = Product._from_owned_dict(row)
    assert owned.category_ids is row["category_ids"]
    assert owned.raw_fields is row["raw_fields"]
    assert owned.variants[0].params is row["variants"][0]["params"]
    assert owned.variants[0].raw_fields is row["variants"][0]["raw_fields"]
    assert owned.variants is not row["variants"]
    assert Variant._from_owned_dict(row["variants"][1]).params is row["variants"][1]["params"]

    row = synthetic_row(7, 2)
    public, sibling = Product.from_dict(row), Product.from_dict(row)
    assert public == sibling == owned
    public.category_ids.append("changed")
    public.raw_fields["vendor"] = "changed"
    public.variants[0].params[0]["value"] = "changed"
    public.variants[0].raw_fields["fields"]["price"].clear()
    assert row == synthetic_row(7, 2)
    assert sibling == owned
    variant_row = synthetic_row(7, 2)["variants"][0]
    Variant.from_dict(variant_row).params.clear()
    assert variant_row == synthetic_row(7, 2)["variants"][0]


def row(**changes):
    return {**synthetic_row(3, 2), **changes}


def variant(**changes):
    return {**synthetic_variant(3, 0), **changes}


INVALID_EXPORTS = {
    "row is a list": [[1, 2]],
    "row is a string": ["product"],
    "row is null": [None],
    "top level is an object": {"product_key": "x"},
    "top level is null": None,
    "missing name": [{"product_key": "group:x"}],
    "missing product_key": [{"name": "X"}],
    "unknown product field": [row(unknown={"nested": []})],
    "unknown variant field": [row(variants=[variant(unknown=1)])],
    "variant missing url": [row(variants=[{"sku": "x", "name": "X"}])],
    "variant is a string": [row(variants=["sku"])],
    "variant is a list": [row(variants=[["sku", "x"]])],
    "variants is an object": [row(variants={"sku": "x"})],
    "variants is a number": [row(variants=7)],
    "variants is null": [row(variants=None)],
    "zero min_price": [row(min_price=0)],
    "negative min_price": [row(min_price=-1.5)],
    "boolean min_price": [row(min_price=True)],
    "text min_price": [row(min_price="12.5")],
    "negative zero price": [row(variants=[variant(price=-0.0)])],
    "text oldprice": [row(variants=[variant(oldprice="9")])],
    # Variant errors surface before product-level ones, exactly as before.
    "bad variant and unknown product field": [row(unknown=1, variants=[variant(price=0)])],
    "second row invalid": [row(), row(name=None, variants=[variant(), variant(sku_x=1)])],
}

LITERAL_EXPORTS = {
    "lossy min_price": '[{"product_key": "x", "name": "X", "min_price": 0.30000000000000001}]',
    "lossy price": '[{"product_key": "x", "name": "X", "variants": [{"sku": "a", "name": "A",'
                   ' "url": "u", "price": 9007199254740992.01}]}]',
    "overflow oldprice": '[{"product_key": "x", "name": "X", "variants": [{"sku": "a",'
                         ' "name": "A", "url": "u", "oldprice": 1e400}]}]',
    "underflow price": '[{"product_key": "x", "name": "X", "variants": [{"sku": "a",'
                       ' "name": "A", "url": "u", "price": 1e-400}]}]',
    "NaN price": '[{"product_key": "x", "name": "X", "variants": [{"sku": "a", "name": "A",'
                 ' "url": "u", "price": NaN}]}]',
    "malformed JSON": '[{"product_key": "x", "name": "X", "min_price": 1.50,',
    "trailing data": '[] []',
}


def raised(load, path):
    with pytest.raises(Exception) as caught:
        load(path)
    return type(caught.value), str(caught.value)


@pytest.mark.parametrize("payload", [
    *[json.dumps(value) for value in INVALID_EXPORTS.values()], *LITERAL_EXPORTS.values(),
], ids=[*INVALID_EXPORTS, *LITERAL_EXPORTS])
def test_a2_invalid_rows_raise_the_same_errors_through_load_products(tmp_path, payload):
    path = tmp_path / "products.json"
    path.write_text(payload, encoding="utf-8")
    assert raised(load_products, path) == raised(public_load, path)
    assert path.read_text(encoding="utf-8") == payload


@pytest.mark.parametrize(("payload", "error", "message"), [
    (INVALID_EXPORTS["unknown product field"], TypeError,
     "Product.__init__() got an unexpected keyword argument 'unknown'"),
    (INVALID_EXPORTS["unknown variant field"], TypeError,
     "Variant.__init__() got an unexpected keyword argument 'unknown'"),
    (INVALID_EXPORTS["missing name"], TypeError,
     "Product.__init__() missing 1 required positional argument: 'name'"),
    (INVALID_EXPORTS["zero min_price"], ValueError,
     "min_price must be a finite positive number or None"),
    (INVALID_EXPORTS["bad variant and unknown product field"], ValueError,
     "price must be a finite positive number or None"),
    (LITERAL_EXPORTS["lossy min_price"], ValueError,
     "Unsupported monetary precision at products[0].min_price: "
     "source decimal cannot be represented without value loss"),
], ids=["unknown product field", "unknown variant field", "missing name", "zero min_price",
        "variant error first", "lossy min_price"])
def test_a2_load_products_keeps_its_existing_error_messages(tmp_path, payload, error, message):
    path = tmp_path / "products.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
    assert raised(load_products, path) == (error, message)


@pytest.mark.parametrize(("token", "guarded"), [
    ("1234.5", False), ("0.1", False), ("-0.0", False), ("1e-07", False), ("17", False),
    ("1.50", True), ("1e3", True), ("1717e-2", True), ("0.1000", True), ("1E-7", True),
])
def test_guarded_decoder_runs_only_when_a_float_token_is_not_its_shortest_repr(
    tmp_path, monkeypatch, token, guarded,
):
    path = tmp_path / "products.json"
    path.write_text(
        '[{"product_key": "x", "name": "X", "raw_fields": {"value": ' + token + "},"
        ' "variants": [{"sku": "a", "name": "A", "url": "u", "price": 2.5}]}]',
        encoding="utf-8",
    )
    calls = []

    def spy(payload, **options):
        calls.append(payload)
        return _loads_products(payload, **options)

    monkeypatch.setattr(search.build, "_loads_products", spy)
    (product,) = load_products(path)
    assert bool(calls) is guarded
    assert product == public_load(path)[0]
    value = product.raw_fields["value"]
    assert repr(value) == repr(json.loads(token)) and type(value) is type(json.loads(token))
