"""Read-only product evidence: python -m search.inspect_product."""

import argparse
import hashlib
import html
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from search.models import Product
from search.monetary_json import _loads_products


def _invalid_constant(value):
    raise ValueError(f"Nonfinite JSON number: {value}")


def _unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Duplicate JSON field: {name}")
        result[name] = value
    return result


def _validate(product):
    """Validate evidence shapes not enforced by dataclass constructors."""
    def require(value, kind, label):
        if not isinstance(value, kind):
            raise ValueError(f"{label}: expected {kind.__name__}")

    for obj, strings, lists in [
        (product, ("product_key", "name", "vendor", "product_type", "description"),
         ("category_ids", "category_path")),
        *[(v, ("sku", "name", "url", "currency", "description"), ()) for v in product.variants],
    ]:
        for field in strings:
            require(getattr(obj, field), str, field)
        for field in lists:
            require(getattr(obj, field), list, field)
            for value in getattr(obj, field):
                require(value, str, field)
        require(obj.raw_fields, dict, "raw_fields")
        require(obj.available, bool, "available")
    for variant in product.variants:
        require(variant.params, list, "params")
        for param in variant.params:
            require(param, dict, "parameter")
            if set(param) != {"name", "value", "unit"}:
                raise ValueError("Parameter requires exactly name, value, unit")
            for field in ("name", "value"):
                require(param[field], str, f"parameter {field}")
            if param["unit"] is not None:
                require(param["unit"], str, "parameter unit")


def inspect_product(index: str | Path, product_key: str) -> dict:
    """Hash and decode the same bytes; retain every selected model field."""
    path = Path(index)
    if path.is_dir():
        path /= "products.json"
    payload = path.read_bytes()
    rows = _loads_products(payload, parse_constant=_invalid_constant,
                           object_pairs_hook=_unique_fields)
    if not isinstance(rows, list):
        raise ValueError("Index must be a JSON array of products")
    keys, selected = set(), None
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("variants", []), list):
            raise ValueError("Index contains a malformed product")
        product = Product.from_dict(row)
        _validate(product)
        if not product.product_key or product.product_key in keys:
            raise ValueError("Index contains empty or duplicate product keys")
        keys.add(product.product_key)
        if product.product_key == product_key:
            selected = product
    if selected is None:
        raise ValueError(f"Unknown product key: {product_key}")
    dimensions = {}
    for variant_index, variant in enumerate(selected.variants):
        for parameter_index, param in enumerate(variant.params):
            dimensions.setdefault(param["name"], []).append({
                "variant_index": variant_index, "sku": variant.sku,
                "parameter_index": parameter_index, "value": param["value"], "unit": param["unit"],
            })
    return {
        "schema_version": 1,
        "source": {"products_sha256": hashlib.sha256(payload).hexdigest(),
                   "product_count": len(rows),
                   "catalog_date": selected.raw_fields.get("catalog_date")},
        "product": selected.to_dict(),
        "variant_count": len(selected.variants),
        "variant_dimensions": [{"name": name, "occurrences": values}
                               for name, values in dimensions.items()],
    }


def _text(value):
    return html.escape(str(value), quote=True)


def _link(value):
    """Only absolute HTTP(S) links without control characters are clickable."""
    label = _text(value)
    try:
        url = urlsplit(value)
        safe = (url.scheme.lower() in {"http", "https"} and url.hostname
                and not any(ord(c) <= 32 or ord(c) == 127 for c in value)
                and "\\" not in value)
    except ValueError:
        safe = False
    if not safe:
        return label
    return f'<a href="{label}" rel="noreferrer noopener">{label}</a>'


def render_html(report: dict, limit: int = 50) -> str:
    """Static document; limit counts variants, never parameter rows."""
    if limit < 1:
        raise ValueError("limit must be positive")
    product, source = report["product"], report["source"]
    total = report["variant_count"]
    displayed = min(limit, total)
    parts = ['<!doctype html><html lang="ru"><meta charset="utf-8">',
             '<meta http-equiv="Content-Security-Policy" '
             'content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<title>Product licence inspection</title><style>',
             'body{font:16px system-ui;margin:2rem;line-height:1.5} '
             'table{border-collapse:collapse;width:100%;margin:1rem 0} '
             'td,th{border:1px solid #aaa;padding:.4rem;text-align:left;vertical-align:top} '
             'table{max-width:100%} '
             'h1,h3,p,li,a,summary,td,th{overflow-wrap:anywhere;word-break:break-word} '
             'pre{white-space:pre-wrap;overflow-wrap:anywhere;max-width:100%} '
             '@media(max-width:600px){body{margin:1rem}}',
             '</style><body>', f'<h1>{_text(product["name"])}</h1>',
             '<p>Source observations only; no licence suitability or compatibility inference.</p>',
             f'<p>Product key: {_text(product["product_key"])}; '
             f'Type: {_text(product["product_type"])}</p>',
             f'<p>Vendor: {_text(product["vendor"])}; '
             f'Original vendor: {_text(product["raw_fields"].get("vendor") or "unknown")}</p>',
             f'<p>Raw category ancestry: {_text(" > ".join(product["category_path"]))}; '
             f'Category IDs: {_text(", ".join(product["category_ids"]))}</p>',
             f'<p>Catalogue source date: {_text(source["catalog_date"] or "unknown")}</p>',
             f'<p>Index products: {source["product_count"]}; '
             f'products.json SHA-256: {_text(source["products_sha256"])}</p>',
             f'<p>Total variants: {total}. Displayed: {displayed}. '
             f'Omitted: {total - displayed}. Variant limit: {limit}. '
             'JSON always includes all variants.</p>',
             '<h2>Parameter dimensions (all variants)</h2><ul>']
    for dimension in report["variant_dimensions"]:
        parts.append(f'<li>{_text(dimension["name"])}: '
                     f'{len(dimension["occurrences"])} occurrences</li>')
    parts.append('</ul><h2>Original variants in source order</h2>')
    for variant in product["variants"][:limit]:
        price = (f'{variant["price"]} {_text(variant["currency"])}'
                 if variant["price"] is not None else 'unknown — цена по запросу')
        parts.extend([f'<article><h3>SKU {_text(variant["sku"])}: '
                      f'{_text(variant["name"])}</h3>',
                      f'<p>Price: {price}; Stock: '
                      f'{"available" if variant["available"] else "unavailable"}</p>',
                      f'<p>Source URL: {_link(variant["url"])}</p>',
                      '<table><thead><tr><th>Position</th><th>Parameter</th>'
                      '<th>Value</th><th>Unit</th></tr></thead><tbody>'])
        for position, param in enumerate(variant["params"]):
            parts.append(f'<tr><td>{position}</td><td>{_text(param["name"])}</td>'
                         f'<td>{_text(param["value"])}</td>'
                         f'<td>{_text(param["unit"] if param["unit"] is not None else "unknown")}'
                         '</td></tr>')
        parts.append('</tbody></table><details open><summary>Original model fields</summary><pre>'
                     + _text(json.dumps(variant, ensure_ascii=False, indent=2, allow_nan=False))
                     + '</pre></details></article>')
    parts.append('</body></html>')
    return '\n'.join(parts) + '\n'


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--product-key", required=True)
    parser.add_argument("--format", choices=("json", "html"), default="json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--limit", type=int, default=50, help="HTML variant limit (default: 50)")
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be positive")
    temporary = None
    try:
        source = args.index / "products.json" if args.index.is_dir() else args.index
        protected = {source.resolve()}
        for parent in (source.parent, source.resolve().parent):
            protected.update((parent / name).resolve() for name in
                             ("products.json", "metadata.json", "search.sqlite3", ".current"))
        if args.output and args.output.resolve() in protected:
            raise ValueError("Output must not overwrite source index")
        report = inspect_product(args.index, args.product_key)
        rendered = (render_html(report, args.limit) if args.format == "html" else
                    json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
        if args.output:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent,
                                             delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(rendered)
            os.replace(temporary, args.output)
        else:
            sys.stdout.write(rendered)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        print(f"Product inspection failed: {error}", file=sys.stderr)
        return 1
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
