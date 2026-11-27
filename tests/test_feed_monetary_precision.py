"""T-1423: synthetic monetary boundaries through public XML and build CLI."""

import hashlib
import json
import os
import subprocess
import sys
from decimal import Decimal, InvalidOperation, getcontext, localcontext
from pathlib import Path

import pytest

from search.feed import parse_feed


def feed(tmp_path, price="17.17", oldprice="20.20", extra=""):
    source = tmp_path / "synthetic-money.xml"
    source.write_text(
        '<yml_catalog date="2026-11-25 14:12"><shop><categories>'
        '<category id="1">Root</category><category id="2" parentId="1">Family</category>'
        '</categories><offers><offer id="precision" group_id="2" available="true">'
        '<name>SKU &amp; source</name><url>https://example.test/sku?x=1&amp;y=2</url>'
        '<categoryId>1</categoryId><vendor> Программы и лицензии Vendor </vendor>'
        f'<price>{price}</price><oldprice>{oldprice}</oldprice><currencyId>USD</currencyId>'
        '<param name="Seats" unit="users">2</param><param name="Seats">4</param>'
        f'{extra}</offer></offers></shop></yml_catalog>',
        encoding="utf-8",
    )
    return source


def cli(source, output):
    return subprocess.run(
        [sys.executable, "-m", "search.build", str(source), "--output", str(output),
         "--aliases", str(source.parent / "missing-aliases.yaml")],
        capture_output=True, text=True, timeout=20,
    )


@pytest.mark.parametrize("price,oldprice", [
    ("9007199254740992.01", "9007199254740992.02"),
    ("9007199254740992.02", "9007199254740992.01"),
    ("17.17", "9007199254740992.02"),
    ("9.00719925474099201e15", "17.17"),
    ("17.17", "9.00719925474099202e15"),
])
def test_a1_public_parser_rejects_rounded_evidence(tmp_path, price, oldprice):
    source = feed(tmp_path, price, oldprice)
    before = source.read_bytes()
    with pytest.raises(ValueError, match="Unsupported catalogue monetary precision.*SKU"):
        parse_feed(source)
    assert source.read_bytes() == before


@pytest.mark.parametrize("value", [
    "0.1", "17.17", "17.17000", "1.717e1", "1717e-2", " +0017.1700 ",
    "9007199254740993", "9007199254740993.000", "900719925474099300e-2",
    "1e100", "1e308", "1e-300", "5e-324",
])
def test_a2_supported_values_preserve_decimal_semantics_and_raw_source(tmp_path, value):
    source = feed(tmp_path, value, value)
    before = source.read_bytes()
    (product,) = parse_feed(source)
    (variant,) = product.variants
    for amount in (variant.price, variant.oldprice, product.min_price):
        assert Decimal(str(amount)) == Decimal(value)
    if Decimal(value) == Decimal(value).to_integral_value():
        assert type(variant.price) is int
    assert variant.raw_fields["fields"]["price"] == [value]
    assert variant.raw_fields["fields"]["oldprice"] == [value]
    assert variant.currency == "USD" and variant.available and product.available
    assert product.product_key == "group:2" and product.name == "Family"
    assert product.category_ids == ["1"] and product.category_path == ["Root"]
    assert variant.sku == "precision" and variant.name == "SKU & source"
    assert variant.url == "https://example.test/sku?x=1&y=2"
    assert variant.params == [
        {"name": "Seats", "value": "2", "unit": "users"},
        {"name": "Seats", "value": "4", "unit": None},
    ]
    assert product.vendor == "Vendor"
    assert product.raw_fields["vendor"] == " Программы и лицензии Vendor "
    assert source.read_bytes() == before


@pytest.mark.parametrize("value", ["", "  ", "0", "0.000", "-0", "0e-1000000"])
def test_a2_blank_and_actual_zero_remain_unknown(tmp_path, value):
    (product,) = parse_feed(feed(tmp_path, value, value))
    assert product.min_price is None
    assert product.variants[0].price is product.variants[0].oldprice is None


@pytest.mark.parametrize("field", ["price", "oldprice"])
@pytest.mark.parametrize("value", [
    "1e-324", "1e-1000000", "1e309", "1e1000000", "1e999999999999999999999",
    "0.100000000000000001", "1" * 1025, "1e" + "9" * 1025,
])
def test_a2_unsupported_precision_is_bounded_in_both_fields(tmp_path, field, value):
    source = feed(tmp_path, **{field: value})
    diagnostic = f"Unsupported catalogue monetary precision.*<{field}>"
    with pytest.raises(ValueError, match=diagnostic) as e:
        parse_feed(source)
    assert len(str(e.value)) < 200


@pytest.mark.parametrize("field", ["price", "oldprice"])
@pytest.mark.parametrize("value", ["-1", "-1e-1000000", "NaN", "sNaN", "Infinity", "-inf"])
def test_a2_invalid_amounts_never_become_unknown(tmp_path, field, value):
    with pytest.raises(ValueError, match=f"Invalid catalogue price.*<{field}>"):
        parse_feed(feed(tmp_path, **{field: value}))


@pytest.mark.parametrize("field", ["price", "oldprice"])
def test_a2_repeated_fields_cannot_hide_unsupported_precision(tmp_path, field):
    with pytest.raises(ValueError, match=f"Unsupported catalogue monetary precision.*<{field}>"):
        parse_feed(feed(tmp_path, extra=f"<{field}>9007199254740992.01</{field}>"))
    (product,) = parse_feed(feed(tmp_path, extra=f"<{field}>23.23</{field}>"))
    assert product.variants[0].raw_fields["fields"][field][-1] == "23.23"
    assert getattr(product.variants[0], field) == (17.17 if field == "price" else 20.2)


def test_a2_decimal_context_and_group_minimum_are_preserved(tmp_path):
    source = feed(tmp_path, "9007199254740993", "9007199254740994")
    source.write_text(source.read_text().replace(
        "</offers>", '<offer id="second" group_id="2" available="false"><name>Other</name>'
        '<url>https://example.test/other</url><categoryId>1</categoryId>'
        '<price>9007199254740992</price></offer></offers>',
    ))
    with localcontext() as context:
        context.prec = 2
        context.Emax = 5
        context.Emin = -5
        context.clear_flags()
        before = context.copy()
        (product,) = parse_feed(source)
        assert product.min_price == 9007199254740992
        assert [v.sku for v in product.variants] == ["precision", "second"]
        assert product.available
        for value in ("17.17", "broken", "1e999999999999999999999"):
            candidate = feed(tmp_path, value)
            if value == "17.17":
                assert parse_feed(candidate)[0].min_price == 17.17
            else:
                with pytest.raises(ValueError):
                    parse_feed(candidate)
        assert getcontext().prec == before.prec
        assert getcontext().Emax == before.Emax and getcontext().Emin == before.Emin
        assert getcontext().flags == before.flags and getcontext().traps == before.traps


@pytest.mark.parametrize("price,oldprice", [
    ("9007199254740992.01", "9007199254740992.02"),
    ("9007199254740992.02", "9007199254740992.01"),
    ("17.17", "9007199254740992.02"),
    ("1e-1000000", "20.20"),
    ("17.17", "1e309"),
])
def test_a1_a2_real_cli_failure_preserves_existing_output(tmp_path, price, oldprice):
    source = feed(tmp_path)
    output = tmp_path / "index"
    good = cli(source, output)
    assert good.returncode == 0, good.stderr
    generation = (output / ".current").resolve()
    snapshot = {p.name: p.read_bytes() for p in generation.iterdir()}
    siblings = set(tmp_path.iterdir())
    feed(tmp_path, price, oldprice)
    before = source.read_bytes()
    result = cli(source, output)
    assert result.returncode != 0
    assert "Unsupported catalogue monetary precision" in result.stderr
    assert not result.stdout
    assert (output / ".current").resolve() == generation
    assert {p.name: p.read_bytes() for p in generation.iterdir()} == snapshot
    assert set(tmp_path.iterdir()) == siblings
    fresh = tmp_path / "fresh-index"
    assert cli(source, fresh).returncode != 0
    assert not fresh.exists()
    assert source.read_bytes() == before


def test_a2_real_cli_exact_large_integer_and_fraction_roundtrip(tmp_path):
    source = feed(tmp_path, "9007199254740993.00", "9007199254740994e0")
    output = tmp_path / "index"
    result = cli(source, output)
    assert result.returncode == 0, result.stderr
    stats = json.loads(result.stdout)
    assert stats["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    (product,) = json.loads((output / "products.json").read_text())
    assert product["min_price"] == 9007199254740993
    assert product["variants"][0]["oldprice"] == 9007199254740994
    assert type(product["variants"][0]["price"]) is int
    source = feed(tmp_path, "1.717e1", "20.2000")
    assert cli(source, output).returncode == 0
    (product,) = json.loads((output / "products.json").read_text(), parse_float=Decimal)
    assert product["min_price"] == Decimal("17.17")
    assert product["variants"][0]["oldprice"] == Decimal("20.20")


@pytest.mark.parametrize("token", ["broken", "1_e_2", "1__2", "1._2", "+_17.17", "17_.17", "1e_2"])
@pytest.mark.parametrize("field", ["price", "oldprice"])
def test_a3_malformed_token_keeps_conversion_diagnostic_and_output(tmp_path, field, token):
    source = feed(tmp_path)
    output = tmp_path / "index"
    assert cli(source, output).returncode == 0
    generation = (output / ".current").resolve()
    snapshot = {p.name: p.read_bytes() for p in generation.iterdir()}
    source = feed(tmp_path, **{field: token})
    before = source.read_bytes()
    with localcontext() as context:
        context.traps[InvalidOperation] = False
        context.clear_flags()
        with pytest.raises(ValueError, match=f"could not convert.*<{field}>.*SKU") as error:
            parse_feed(source)
        assert len(str(error.value)) < 200
        assert not any(context.flags.values())
        assert not context.traps[InvalidOperation]
    result = cli(source, output)
    assert result.returncode != 0
    assert f"could not convert catalogue price: {token!r} in <{field}>" in result.stderr
    assert "Unsupported catalogue monetary precision" not in result.stderr
    assert not result.stdout
    assert (output / ".current").resolve() == generation
    assert {p.name: p.read_bytes() for p in generation.iterdir()} == snapshot
    fresh = tmp_path / "fresh-index"
    assert cli(source, fresh).returncode != 0
    assert not fresh.exists()
    assert source.read_bytes() == before


@pytest.mark.parametrize("field", ["price", "oldprice"])
@pytest.mark.parametrize("token", ["broken", "1_e_2", "1__2", "1._2", "+_17.17", "17_.17", "1e_2"])
@pytest.mark.parametrize("existing", [False, True], ids=["first-download", "refresh"])
def test_a3_fetch_rejects_malformed_money_without_publication(tmp_path, field, existing, token):
    source = feed(tmp_path)
    destination = tmp_path / "published.xml"
    good = source.read_bytes()
    if existing:
        destination.write_bytes(good)
    source = feed(tmp_path, **{field: token})
    before = source.read_bytes()
    script = Path(__file__).resolve().parents[1] / "scripts/fetch_data.sh"
    result = subprocess.run(
        ["bash", str(script), str(destination)],
        env={**os.environ, "FEED_URL": source.as_uri()},
        capture_output=True, text=True, timeout=20,
    )
    assert result.returncode != 0
    assert f"could not convert catalogue price: {token!r} in <{field}>" in result.stderr
    assert "Feed validation failed" in result.stderr and "Traceback" not in result.stderr
    assert "Validated feed saved" not in result.stdout
    if existing:
        assert destination.read_bytes() == good
    else:
        assert not destination.exists()
    assert not list(tmp_path.glob("*.download.*"))
    assert source.read_bytes() == before
