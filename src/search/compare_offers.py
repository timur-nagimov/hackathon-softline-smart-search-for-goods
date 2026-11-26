"""Compare exact source offers: python -m search.compare_offers (see docs/compare-offers.md)."""

import argparse
import hashlib
import html
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from search.models import Product

MAX_ROWS = 200
MAX_CELL = 2000
_MISSING = object()


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f"Nonfinite JSON number: {value}")


def _validate(row):
    if not isinstance(row, dict) or not isinstance(row.get("variants"), list):
        raise ValueError("Product requires an ordered variants list")
    product = Product.from_dict(row)
    for obj, fields in [(product, ("product_key", "name")),
                        *[(v, ("sku", "name", "url", "currency")) for v in product.variants]]:
        if any(not isinstance(getattr(obj, key), str) or not getattr(obj, key) for key in fields):
            raise ValueError("Product/SKU identity and source strings must be nonempty")
        if not isinstance(obj.available, bool) or not isinstance(obj.raw_fields, dict):
            raise ValueError("Invalid availability or raw_fields")
    for variant in product.variants:
        if not isinstance(variant.params, list):
            raise ValueError("Parameters must be an ordered list")
        for param in variant.params:
            if (not isinstance(param, dict) or set(param) != {"name", "value", "unit"}
                    or not all(isinstance(param[k], str) for k in ("name", "value"))
                    or (param["unit"] is not None and not isinstance(param["unit"], str))):
                raise ValueError("Invalid parameter name/value/unit")
    return product


def compare_offers(source: Path, left_product: str, left_sku: str,
                   right_product: str, right_sku: str) -> dict:
    """Hash the same bytes decoded; resolve exact identities without ranking or substitution."""
    payload = source.read_bytes()
    rows = json.loads(payload, object_pairs_hook=_unique_fields, parse_constant=_invalid_constant)
    if not isinstance(rows, list):
        raise ValueError("Index must be a JSON array")
    products, skus = {}, set()
    for row in rows:
        product = _validate(row)
        if product.product_key in products:
            raise ValueError(f"Duplicate product key: {product.product_key}")
        products[product.product_key] = row
        for variant in product.variants:
            if variant.sku in skus:
                raise ValueError(f"Duplicate SKU: {variant.sku}")
            skus.add(variant.sku)

    def select(key, sku):
        if key not in products:
            raise ValueError(f"Unknown product key: {key}")
        row = products[key]
        offers = [v for v in row["variants"] if v["sku"] == sku]
        if len(offers) != 1:
            raise ValueError(f"Unknown SKU {sku} for product {key}")
        return {"product": {k: v for k, v in row.items() if k != "variants"},
                "offer": offers[0]}

    return {"schema_version": 1,
            "source": {"products_sha256": hashlib.sha256(payload).hexdigest(),
                       "product_count": len(rows)},
            "left": select(left_product, left_sku), "right": select(right_product, right_sku)}


def _attributes(selection):
    result = {f"product.{key}": value for key, value in selection["product"].items()}
    offer = selection["offer"]
    result.update({f"offer.{key}": value for key, value in offer.items() if key != "params"})
    # Position, rather than parameter name, keeps identical duplicates and source ordering.
    for position, param in enumerate(offer.get("params", [])):
        result[f"offer.params[{position}]"] = param
    raw = offer.get("raw_fields", {})
    fields = raw.get("fields", {})
    if isinstance(fields, dict):
        result["offer.sales_notes"] = fields.get("sales_notes", _MISSING)
    return result


def _text(value):
    return html.escape(str(value), quote=True)


def _cell(value, field):
    if value is _MISSING or value is None:
        return "unknown — цена по запросу" if field == "offer.price" else "missing / unknown"
    label = (value if isinstance(value, str) else
             json.dumps(value, ensure_ascii=False, allow_nan=False))
    if len(label) > MAX_CELL:
        return _text(label[:MAX_CELL]) + "… [truncated; complete value in --json]"
    # Conservative links: no credentials, controls, whitespace, backslashes or invalid ports.
    if field == "offer.url" and isinstance(value, str):
        try:
            url = urlsplit(value)
            safe = (url.scheme.lower() in {"http", "https"} and url.hostname
                    and re.fullmatch(r"[A-Za-z0-9.-]+", url.hostname)
                    and url.username is None and url.password is None
                    and url.port != 0 and not re.search(r"[\s\x00-\x1f\x7f\\]", value))
        except ValueError:
            safe = False
        if safe:
            return f'<a href="{_text(value)}" rel="noreferrer noopener">{_text(label)}</a>'
    return _text(label)


def render_html(report: dict) -> str:
    left, right = (_attributes(report[side]) for side in ("left", "right"))
    keys = list(dict.fromkeys([*left, *right]))
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
             '<meta http-equiv="Content-Security-Policy" '
             'content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'">',
             '<title>Source offer comparison</title><style>',
             'body{font:16px system-ui;margin:2rem}table{border-collapse:collapse;width:100%}'
             'td,th{border:1px solid #aaa;padding:.5rem;vertical-align:top;text-align:left;'
             'overflow-wrap:anywhere;max-width:30rem} .different{background:#fff2cc}'
             '.missing{background:#eee}', '</style></head><body><h1>Source offer comparison</h1>',
             '<p>Raw source observations only. Field equality does not establish licence '
             'suitability or compatibility. No currency conversion or savings calculation.</p>',
             '<p>Missing / unknown includes absent and null values. Parameter rows align by '
             'zero-based source position; each retains its original name, value and unit.</p>',
             f'<p>products.json SHA-256: {_text(report["source"]["products_sha256"])}</p>',
             f'<p>Attributes: {len(keys)}. Displayed: {min(MAX_ROWS, len(keys))}. '
             f'Omitted: {max(0, len(keys) - MAX_ROWS)}. '
             f'Cells limited to {MAX_CELL} characters; '
             '--json retains complete selected evidence.</p>',
             '<table><thead><tr><th>Raw attribute</th><th>Left</th><th>Right</th>'
             '<th>Exact source comparison</th></tr></thead><tbody>']
    for key in keys[:MAX_ROWS]:
        a, b = left.get(key, _MISSING), right.get(key, _MISSING)
        status = ("missing" if any(v is _MISSING or v is None for v in (a, b)) else
                  "equal" if type(a) is type(b) and a == b else "different")
        label = key[:MAX_CELL] + ("… [truncated]" if len(key) > MAX_CELL else "")
        parts.append(f'<tr class="{status}"><th>{_text(label)}</th><td>{_cell(a, key)}</td>'
                     f'<td>{_cell(b, key)}</td><td>{status}</td></tr>')
    return '\n'.join([*parts, '</tbody></table></body></html>']) + '\n'


def _protect_output(index: Path, source: Path, output: Path):
    """Reject lexical paths, symlinks and hardlinks to canonical index evidence before writes."""
    roots = {source.parent, source.resolve().parent}
    if index.is_dir():
        roots.add(index)
    protected = {source}
    for root in roots:
        protected.update(root / name for name in
                         ("products.json", "metadata.json", "search.sqlite3", ".current"))
    target = output.resolve()
    for path in protected:
        if (target == path.resolve() or output.absolute() == path.absolute()
                or (output.exists() and path.exists() and output.samefile(path))):
            raise ValueError("Output must not overwrite source index or its aliases")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    for side in ("left", "right"):
        parser.add_argument(f"--{side}-product", required=True)
        parser.add_argument(f"--{side}-sku", required=True)
    parser.add_argument("--json", action="store_true",
                        help="Complete evidence JSON instead of HTML")
    parser.add_argument("--output", type=Path, help="Atomic UTF-8 output file instead of stdout")
    args = parser.parse_args(argv)
    temporary = None
    try:
        source = args.index / "products.json" if args.index.is_dir() else args.index
        if args.output:
            _protect_output(args.index, source, args.output)
        report = compare_offers(source, args.left_product, args.left_sku,
                                args.right_product, args.right_sku)
        rendered = (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
                    if args.json else render_html(report))
        if args.output:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent,
                                             delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(rendered)
            _protect_output(args.index, source, args.output)
            os.replace(temporary, args.output)
        else:
            sys.stdout.write(rendered)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        print(f"Offer comparison failed: {error}", file=sys.stderr)
        return 1
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
