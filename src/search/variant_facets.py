"""Exact source licence options: python -m search.variant_facets (no server)."""

import argparse
import html
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from search.inspect_product import _validate, inspect_product
from search.models import Product

HTML_FACETS = 100
HTML_PARAMS = 100
HTML_TEXT = 1000


def variant_facets(product: Product, *, param: str | None = None,
                   value: str | None = None) -> dict:
    """Pure snapshot; exact Unicode membership, with no normalization or inference.

    Counts always use the complete source family. Row indices are zero-based and
    remain stable after filtering. A repeated occurrence increments occurrences,
    but a source row and a nonempty SKU each count only once per facet bucket.
    """
    if (param is None) != (value is None):
        raise ValueError("param and value must be supplied together")
    if param is not None and (not isinstance(param, str) or not isinstance(value, str)):
        raise ValueError("param and value must be strings")
    _validate(product)
    snapshot = product.to_dict()
    variants = snapshot.pop("variants")
    sku_counts = Counter(v["sku"] for v in variants if v["sku"])
    dimensions = {}
    rows = []
    for row_index, variant in enumerate(variants):
        matches = []
        for position, parameter in enumerate(variant["params"]):
            name, raw_value, unit = (parameter[k] for k in ("name", "value", "unit"))
            buckets = dimensions.setdefault(name, {})
            bucket = buckets.setdefault((raw_value, unit), [])
            bucket.append({"variant_index": row_index, "parameter_index": position,
                           "sku": variant["sku"]})
            if name == param and raw_value == value:
                matches.append(position)
        if param is None or matches:
            rows.append({"variant_index": row_index,
                         "duplicate_sku": sku_counts[variant["sku"]] > 1,
                         "missing_sku": not variant["sku"],
                         "matching_parameter_indices": matches, "variant": variant})
    facets = []
    for name, buckets in dimensions.items():
        present = {o["variant_index"] for occurrences in buckets.values() for o in occurrences}
        facets.append({
            "name": name,
            "missing_variant_indices": [i for i in range(len(variants)) if i not in present],
            "empty_value_variant_indices": sorted({o["variant_index"]
                for (v, _), occurrences in buckets.items() if v == "" for o in occurrences}),
            "values": [{"value": v, "unit": unit, "occurrence_count": len(occurrences),
                        "variant_row_count": len({o["variant_index"] for o in occurrences}),
                        "unique_sku_count": len({o["sku"] for o in occurrences if o["sku"]}),
                        "occurrences": occurrences}
                       for (v, unit), occurrences in buckets.items()],
        })
    if param is not None and param not in dimensions:
        facets.append({"name": param, "missing_variant_indices": list(range(len(variants))),
                       "empty_value_variant_indices": [], "values": []})
    return {
        "schema_version": 1, "product": snapshot,
        "filter": None if param is None else {"param": param, "value": value},
        "denominators": {"variant_rows": len(variants), "unique_skus": len(sku_counts),
                         "missing_sku_rows": sum(not v["sku"] for v in variants)},
        "matched_variant_rows": len(rows),
        "matched_unique_skus": len({r["variant"]["sku"] for r in rows if r["variant"]["sku"]}),
        "no_parameters_variant_indices": [i for i, v in enumerate(variants) if not v["params"]],
        "duplicate_skus": [{"sku": sku, "variant_indices": [i for i, v in enumerate(variants)
                             if v["sku"] == sku], "ambiguous": True}
                           for sku, count in sku_counts.items() if count > 1],
        "facets": facets, "rows": rows,
    }


def _text(value):
    text = str(value)
    if len(text) > HTML_TEXT:
        text = text[:HTML_TEXT] + "… [truncated; complete in JSON]"
    return html.escape(text, quote=True)


def _link(value):
    try:
        parsed = urlsplit(value)
        safe = (len(value) <= HTML_TEXT and parsed.scheme.lower() in {"http", "https"}
                and parsed.hostname and not parsed.username and not parsed.password
                and not any(ord(c) <= 32 or ord(c) == 127 for c in value) and "\\" not in value)
    except ValueError:
        safe = False
    label = _text(value)
    return f'<a href="{label}" rel="noreferrer noopener">{label}</a>' if safe else label


def render_html(report: dict, limit: int = 50) -> str:
    """Bound rows, facet buckets, parameters and text; JSON remains complete."""
    if not 1 <= limit <= 100:
        raise ValueError("HTML limit must be between 1 and 100")
    totals = report["denominators"]
    rows = report["rows"]
    buckets = [(facet, bucket) for facet in report["facets"] for bucket in facet["values"]]
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
             'style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
             '<title>Source licence options</title><style>body{font:16px system-ui;margin:2rem}'
             'table{border-collapse:collapse;margin:1rem 0;width:100%}'
             'td,th{border:1px solid #aaa;padding:.4rem;text-align:left;overflow-wrap:anywhere;'
             'white-space:pre-wrap}'
             '</style><body>', f'<h1>{_text(report["product"]["name"])}</h1>',
             f'<p>Product key: {_text(report["product"]["product_key"])}</p>',
             '<p>Source observations only. No licence suitability or compatibility confirmation. '
             'Stock and prices describe the supplied catalogue snapshot.</p>',
             f'<p>Source rows: {totals["variant_rows"]}; unique nonempty SKUs: '
             f'{totals["unique_skus"]}; missing SKU rows: {totals["missing_sku_rows"]}.</p>',
             f'<p>Matched rows: {len(rows)}; matched unique SKUs: {report["matched_unique_skus"]}. '
             f'Displayed rows: {min(limit, len(rows))}; '
             f'omitted rows: {max(0, len(rows)-limit)}.</p>',
             f'<p>Filter (exact name/value, any unit): {_text(report["filter"])}</p>',
             f'<p>Duplicate ambiguous SKU groups: {len(report["duplicate_skus"])}. '
             'Duplicate rows are retained; row indices disambiguate observations.</p>',
             f'<p>Rows without parameters: {len(report["no_parameters_variant_indices"])}.</p>',
             '<p>Source provenance: '
             + _text(json.dumps(report.get("source", {}), ensure_ascii=False)) + '</p>',
             '<p>HTML caps: 100 facet buckets, 100 parameters per displayed row, '
             '1000 characters per field. All omissions are retained in complete JSON.</p>',
             f'<h2>Exact facets across all source rows</h2><p>Facet buckets: {len(buckets)}; '
             f'displayed: {min(HTML_FACETS, len(buckets))}; '
             f'omitted: {max(0, len(buckets)-HTML_FACETS)}.</p>',
             '<table id="facets"><thead><tr><th>Name</th><th>Value</th><th>Unit (JSON)</th>'
             '<th>Occurrences</th><th>Rows</th><th>Unique SKUs</th>'
             '<th>Missing name rows</th><th>Empty value rows</th></tr></thead><tbody>']
    for facet, bucket in buckets[:HTML_FACETS]:
        cells = [facet["name"], bucket["value"], json.dumps(bucket["unit"], ensure_ascii=False),
                 bucket["occurrence_count"], bucket["variant_row_count"],
                 bucket["unique_sku_count"],
                 len(facet["missing_variant_indices"]), len(facet["empty_value_variant_indices"])]
        parts.append('<tr>' + ''.join(f'<td>{_text(c)}</td>' for c in cells) + '</tr>')
    parts.extend(['</tbody></table><h2>Missing metadata across all source rows</h2>',
                  f'<p>Parameter names: {len(report["facets"])}; '
                  f'omitted names: {max(0, len(report["facets"])-HTML_FACETS)}.</p>',
                  '<table id="missing"><thead><tr><th>Name</th><th>Missing name rows</th>'
                  '<th>Empty value rows</th></tr></thead><tbody>'])
    for facet in report["facets"][:HTML_FACETS]:
        cells = [facet["name"], len(facet["missing_variant_indices"]),
                 len(facet["empty_value_variant_indices"])]
        parts.append('<tr>' + ''.join(f'<td>{_text(c)}</td>' for c in cells) + '</tr>')
    parts.append('</tbody></table><h2>Matching source variants</h2>')
    for row in rows[:limit]:
        v = row["variant"]
        price = v["price"] if v["price"] is not None else "unknown / цена по запросу"
        # Conditions are displayed verbatim, with no interpretation as discounts.
        raw = v["raw_fields"].get("fields", {})
        notes = raw.get("sales_notes", []) if isinstance(raw, dict) else None
        parts.extend([f'<article><h3>Row {row["variant_index"]}: SKU {_text(v["sku"])}</h3>',
                      f'<p>{_text(v["name"])}</p>',
                      f'<p>Duplicate ambiguous SKU: {row["duplicate_sku"]}; '
                      f'missing SKU: {row["missing_sku"]}</p>',
                      f'<p>Price: {_text(price)}; currency: {_text(v["currency"])}; '
                      f'old price: {_text(v["oldprice"])}; source available: {v["available"]}</p>',
                      f'<p>Quantity / sales conditions (raw JSON): '
                      f'{_text(json.dumps(notes, ensure_ascii=False))}</p>',
                      f'<p>Source URL: {_link(v["url"])}</p>',
                      f'<p>Parameters: {len(v["params"])}; omitted: '
                      f'{max(0, len(v["params"])-HTML_PARAMS)}.</p>',
                      '<table><thead><tr><th>Position</th><th>Name</th><th>Value</th>'
                      '<th>Unit (JSON)</th></tr></thead><tbody>'])
        for position, p in enumerate(v["params"][:HTML_PARAMS]):
            cells = [position, p["name"], p["value"], json.dumps(p["unit"], ensure_ascii=False)]
            parts.append('<tr>' + ''.join(f'<td>{_text(c)}</td>' for c in cells) + '</tr>')
        parts.append('</tbody></table></article>')
    parts.append('</body></html>')
    return '\n'.join(parts) + '\n'


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--product-key", required=True)
    parser.add_argument("--param")
    parser.add_argument("--value")
    parser.add_argument("--output", required=True, type=Path, help="New .html or .json file")
    parser.add_argument("--limit", type=int, default=50, help="HTML rows, 1–100 (default 50)")
    args = parser.parse_args(argv)
    try:
        if (args.param is None) != (args.value is None):
            raise ValueError("--param and --value must be supplied together")
        if not 1 <= args.limit <= 100:
            raise ValueError("--limit must be between 1 and 100")
        if args.output.suffix.lower() not in {".html", ".json"}:
            raise ValueError("--output must end in .html or .json")
        # Refuse all existing destinations, including hard links and dangling symlinks.
        if args.output.exists() or args.output.is_symlink():
            raise ValueError("Output must be a new file; existing files and aliases are refused")
        inspected = inspect_product(args.index, args.product_key)
        report = variant_facets(Product.from_dict(inspected["product"]),
                                param=args.param, value=args.value)
        report["source"] = inspected["source"]
        rendered = (render_html(report, args.limit) if args.output.suffix.lower() == ".html" else
                    json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
        # Exclusive creation also closes the check/create alias race. No source
        # or existing output is ever opened for writing, even after validation.
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(rendered)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        print(f"Variant facets failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
