"""Compare two observed requests offline: python -m search.compare_queries --help."""

import argparse
import hashlib
import html
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

from search import project_path
from search.build import load_products
from search.inspect_product import _link
from search.rank import search

_INDEX_FILES = ("products.json", "search.sqlite3", "metadata.json")
_KNOWLEDGE_FILES = ("aliases.yaml", "intents.yaml")


def _json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)


def _equal(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
        right, sort_keys=True, allow_nan=False)


def _observe(path):
    """Fingerprint content and identity, including missing optional files."""
    resolved = path.resolve()
    if not path.exists():
        return {"path": str(resolved), "sha256": None}
    stat = path.stat()
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": str(resolved), "sha256": digest, "size": stat.st_size,
            "device": stat.st_dev, "inode": stat.st_ino, "mtime_ns": stat.st_mtime_ns,
            "ctime_ns": stat.st_ctime_ns}


class _Inputs:
    def __init__(self, index, knowledge):
        self.index = Path(index).absolute()
        logical = self.index / "products.json" if self.index.is_dir() else self.index
        self.product = logical.resolve(strict=True)
        self.generation = self.product.parent
        self.knowledge = project_path(knowledge).absolute()
        if not self.knowledge.is_dir():
            raise ValueError("Knowledge directory does not exist")
        # Public symlinks and resolved files are both watched: pointer swaps fail too.
        paths = [logical, self.product]
        for folder in {logical.parent, self.generation}:
            paths.extend(folder / name for name in _INDEX_FILES)
            paths.extend(folder / ("search.sqlite3" + suffix)
                         for suffix in ("-wal", "-shm", "-journal"))
        paths.extend(self.knowledge / name for name in _KNOWLEDGE_FILES)
        self.paths = list(dict.fromkeys(paths))
        self.before = self.observe()
        for path, state in zip(self.paths, self.before, strict=True):
            if path.name.endswith(("-wal", "-journal")) and state.get("size", 0):
                raise ValueError("Index has a live SQLite journal; use a completed generation")

    def observe(self):
        return [_observe(path) for path in self.paths]

    def unchanged(self):
        if self.observe() != self.before:
            raise ValueError("Source inputs changed during comparison")

    def protect_outputs(self, outputs):
        roots = [self.knowledge.resolve()]
        if self.index.is_dir():
            roots.extend((self.index.resolve(), self.generation))
        for output in outputs:
            target = output.resolve()
            if any(target == root or target.is_relative_to(root) for root in roots):
                raise ValueError("Output must not overwrite source inputs")
            for source in self.paths:
                if target == source.resolve() or (
                    output.exists() and source.exists() and output.samefile(source)
                ):
                    raise ValueError("Output must not overwrite source inputs")
        if len(outputs) == 2 and (outputs[0].resolve() == outputs[1].resolve() or (
            outputs[0].exists() and outputs[1].exists() and outputs[0].samefile(outputs[1])
        )):
            raise ValueError("HTML and JSON outputs must be distinct")


def _differences(left, right, prefix=""):
    """JSON paths, with missing distinct from null and booleans distinct from numbers."""
    if _equal(left, right):
        return []
    if isinstance(left, dict) and isinstance(right, dict):
        paths = []
        for key in sorted(left.keys() | right.keys()):
            path = prefix + "/" + key.replace("~", "~0").replace("/", "~1")
            paths.extend(_differences(left[key], right[key], path)
                         if key in left and key in right else [path])
        return paths
    if isinstance(left, list) and isinstance(right, list):
        paths = []
        for i in range(max(len(left), len(right))):
            path = prefix + "/" + str(i)
            paths.extend(_differences(left[i], right[i], path)
                         if i < min(len(left), len(right)) else [path])
        return paths
    return [prefix or "/"]


def compare_queries(index, left, right, *, knowledge_dir="knowledge", outputs=()):
    """Call public rank unchanged on a private copy; never write to source inputs."""
    inputs = _Inputs(index, knowledge_dir)
    inputs.protect_outputs(outputs)
    with tempfile.TemporaryDirectory(prefix="compare-queries-") as temporary:
        root = Path(temporary)
        snapshot, knowledge = root / "index", root / "knowledge"
        snapshot.mkdir()
        knowledge.mkdir()
        (snapshot / "products.json").write_bytes(inputs.product.read_bytes())
        for name in _INDEX_FILES[1:]:
            source = inputs.generation / name
            if source.is_file():
                (snapshot / name).write_bytes(source.read_bytes())
        for name in _KNOWLEDGE_FILES:
            source = inputs.knowledge / name
            if source.is_file():
                (knowledge / name).write_bytes(source.read_bytes())
        inputs.unchanged()
        products = load_products(snapshot)
        if not products or len({p.product_key for p in products}) != len(products):
            raise ValueError("Catalogue must have unique products and be nonempty")
        responses = []
        for query in (left, right):
            responses.append(search(query, products, index_dir=snapshot, knowledge_dir=knowledge))
            inputs.unchanged()
        source = {
            "scope": "Supplied catalogue snapshot; completeness is not verified",
            "requested_index": str(inputs.index),
            "pinned_generation": str(inputs.generation),
            "product_count": len(products),
            "variant_count": sum(len(p.variants) for p in products),
            "catalog_dates": sorted({str(p.raw_fields["catalog_date"]) for p in products
                                     if p.raw_fields.get("catalog_date")}),
            "products_sha256": _observe(snapshot / "products.json")["sha256"],
            "fts_used": (snapshot / "search.sqlite3").is_file(),
            "files": inputs.before,
        }
        report = {"schema_version": 1, "entry_point": "search.rank.search (default limit=10)",
                  "source": source, "left": responses[0], "right": responses[1],
                  "differences": _differences(*responses)}
        # Ensure serialization succeeds before any output is staged.
        _json(report)
        inputs.unchanged()
        return report, inputs


def render_html(report):
    def escaped(value):
        return html.escape(str(value), quote=True)

    def raw(value):
        return "<pre>" + escaped(_json(value)) + "</pre>"

    def row(label, values):
        changed = not _equal(*values)
        return (f'<tr data-field="{escaped(label)}" data-changed="{str(changed).lower()}">'
                f'<th>{escaped(label)}{" (different)" if changed else ""}</th>'
                + "".join("<td>" + raw(value) + "</td>" for value in values) + "</tr>")

    sides = [report["left"], report["right"]]
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
             'style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
             '<title>Compare shopper queries</title><style>',
             'body{font:16px system-ui;margin:2rem}table{width:100%;border-collapse:collapse;'
             'table-layout:fixed}td,th{border:1px solid #aaa;padding:.5rem;vertical-align:top;'
             'overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere}'
             '[data-changed=true]{background:#fff4d1}th:first-child{width:18%}',
             '</style><body><h1>Compare shopper queries</h1>',
             '<p>Observed responses, without relevance labels or a quality improvement claim. '
             'Fallback ≠ relevance. Stock, constraint status and relevance are separate fields. '
             'No measured popularity or inferred compatibility. Uses public rank.search; '
             'HTTP badge/recommendation enrichment is not applied.</p>',
             '<h2>Observed catalogue scope and hashes</h2>', raw(report["source"]),
             '<h2>Changed raw JSON paths</h2>',
             raw(report["differences"]) if report["differences"] else
             '<p>No raw JSON differences.</p>',
             '<table><thead><tr><th>Observed field</th><th>Left query</th>'
             '<th>Right query</th></tr></thead><tbody>',
             row("query", [side["query"] for side in sides])]
    for field in ("normalized", "intent", "entities", "mechanisms", "constraints", "sources"):
        parts.append(row("understanding." + field,
                         [side["understanding"].get(field) for side in sides]))
    for position in range(4):
        cards = [side["results"][position] if position < len(side["results"]) else None
                 for side in sides]
        changed = str(not _equal(*cards)).lower()
        parts.append(f'<tr data-card="{position}" data-changed="{changed}">'
                     f'<th>Card {position + 1}</th>')
        for card in cards:
            if card is None:
                parts.append('<td>No real catalogue card at this position.</td>')
                continue
            selected = next((v for v in card["variants"] if v["sku"] == card["selected_sku"]), {})
            price = card["price"] if card["price"] is not None else "цена по запросу"
            parts.extend(['<td><article>', f'<h3>{escaped(card["name"])}</h3>',
                          f'<p>Selected SKU: {escaped(card["selected_sku"])}; '
                          f'Price: {escaped(price)}; '
                          f'Stock: {escaped(selected.get("available", "unknown"))}; '
                          f'Relevant: {escaped(card.get("relevant", "unknown"))}</p>',
                          '<p>Selected SKU URL: ' + _link(card["url"] or "") + '</p>',
                          '<p>' + escaped(card["explanation"]) + '</p>',
                          '<p>Source evidence URLs (dates retained below):</p>'])
            for evidence in card.get("sources", []):
                parts.append('<p>' + _link(evidence.get("source", "")) + '</p>')
            parts.append(raw(card) + '</article></td>')
        parts.append('</tr>')
    parts.extend(['</tbody></table><h2>Complete responses (all returned cards)</h2>',
                  raw({"left": report["left"], "right": report["right"]}), '</body></html>'])
    return "\n".join(parts) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--left", required=True)
    parser.add_argument("--right", required=True)
    parser.add_argument("--output", type=Path, required=True, help="Static HTML output")
    parser.add_argument("--json-output", type=Path, help="Optional full JSON report")
    parser.add_argument("--knowledge-dir", type=Path, default=project_path("knowledge"))
    args = parser.parse_args(argv)
    outputs = [args.output] + ([args.json_output] if args.json_output else [])
    staged = []
    try:
        report, inputs = compare_queries(args.index, args.left, args.right,
                                         knowledge_dir=args.knowledge_dir, outputs=outputs)
        contents = [render_html(report)] + ([_json(report) + "\n"] if args.json_output else [])
        for output, content in zip(outputs, contents, strict=True):
            if output.is_dir():
                raise ValueError("Output must be a file")
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent,
                                             delete=False) as stream:
                staged.append((Path(stream.name), output))
                stream.write(content)
        inputs.unchanged()
        inputs.protect_outputs(outputs)
        for temporary, output in staged:
            os.replace(temporary, output)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, sqlite3.Error) as error:
        print(f"Query comparison failed: {error}", file=sys.stderr)
        return 1
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
