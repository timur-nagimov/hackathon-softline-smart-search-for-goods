"""Export an offline, directed evidence browser; never rank or expand knowledge."""

import argparse
import hashlib
import html
import json
from pathlib import Path
from urllib.parse import urlsplit

from search import project_path
from search.knowledge import load_knowledge
from search.recommend import _load as load_relations

TYPES = (
    "alias", "slang", "former_name", "successor", "alternative", "compatible_with", "complements"
)
FILES = ("aliases.yaml", "intents.yaml", "relations.yaml")


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)


def _rows(data, collection):
    """Require renderable objects, without duplicating runtime eligibility rules."""
    rows = data.get(collection, [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"relations.yaml: {collection} must be a list of objects")
    if collection != "task_templates":
        for row in rows:
            fields = ("type", "target", "direction", "source_url", "verified_on",
                      "verified_by", "evidence_status", "reason", "caveat")
            source = "source_name" if collection == "unavailable_source_alternatives" else "source"
            if any(not isinstance(row.get(key), str) or not row[key] for key in (*fields, source)):
                raise ValueError(f"relations.yaml: {collection} has incomplete evidence fields")
    return rows


def explore(knowledge_dir="knowledge", *, query="", relation_type=None):
    """Return schema v1 with original records and hashes of the observed inputs.

    The query is a case-insensitive substring of the sorted JSON record. It has
    no search-engine semantics. Reader acceptance is not evidence certification.
    """
    if relation_type is not None and relation_type not in TYPES:
        raise ValueError(f"unsupported type: {relation_type}")
    directory = project_path(knowledge_dir)
    # Unlike the runtime's optional-file fallback, an evidence export requires
    # all three inputs. Hash before and after reading to reject a changing tree.
    before = {name: (directory / name).read_bytes() for name in FILES}
    vocabulary = load_knowledge(directory)
    relations = load_relations(directory)
    if relations.get("schema_version") != 1 or "entries" not in relations:
        raise ValueError("relations.yaml: expected schema_version 1 and entries")
    entries = [{"collection": "aliases/intents", "record": row} for row in vocabulary]
    for collection in ("entries", "unavailable_source_alternatives"):
        entries.extend(
            {"collection": f"relations.{collection}", "record": row}
            for row in _rows(relations, collection)
        )
    templates = _rows(relations, "task_templates")
    if not entries:
        raise ValueError("knowledge contains no directed entries")
    if any((directory / name).read_bytes() != raw for name, raw in before.items()):
        raise ValueError("knowledge changed while reading; retry with fixed inputs")
    # A filter must never conceal malformed extra fields in an excluded record.
    _json({"entries": entries, "task_templates": templates})
    filtered = [
        entry for entry in entries
        if (relation_type is None or entry["record"]["type"] == relation_type)
        and query.casefold() in _json(entry["record"]).casefold()
    ]
    result = {
        "schema_version": 1,
        "inputs": [
            {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}
            for name, raw in before.items()
        ],
        "filter": {"query": query, "type": relation_type, "mode": "casefold_json_substring"},
        "total_entries": len(entries),
        "matched_entries": len(filtered),
        "entries": filtered,
        "task_templates": templates,
    }
    # Also ensure optional, retained YAML fields have a lossless JSON representation.
    _json(result)
    return result


def _escape(value):
    return html.escape(value if isinstance(value, str) else _json(value), quote=True)


def _link(value):
    """Only absolute HTTP(S) evidence URLs become links; everything else is text."""
    if isinstance(value, str):
        try:
            url = urlsplit(value)
            safe = (
                url.scheme.lower() in {"http", "https"} and bool(url.hostname)
                and not url.username and not url.password
                and not any(char.isspace() or ord(char) < 32 for char in value)
            )
        except ValueError:
            safe = False
        if safe:
            return f'<a href="{_escape(value)}" rel="noreferrer">{_escape(value)}</a>'
    return _escape(value)


def render_html(report):
    """Render original evidence as escaped text with no scripts or remote assets."""
    sections = []
    kinds = list(TYPES) + sorted({e["record"]["type"] for e in report["entries"]} - set(TYPES))
    for kind in kinds:
        cards = []
        for entry in report["entries"]:
            row = entry["record"]
            if row["type"] != kind:
                continue
            source = row.get("source", row.get("source_name", "Not supplied"))
            scope = row.get("scope", "Not supplied; see category and caveat below.")
            details = "".join(
                f"<dt>{_escape(key)}</dt>"
                f"<dd>{_link(value) if key == 'Source URL' else _escape(value)}"
                "</dd>" for key, value in (
                    ("Relation", row["type"]), ("Direction", row["direction"]),
                    ("Scope", scope), ("Source URL", row["source_url"]),
                    ("Observation date", row["verified_on"]), ("Checker", row["verified_by"]),
                    ("Evidence status", row["evidence_status"]),
                )
            )
            caveats = "".join(
                f"<p><strong>{key}:</strong> {_escape(row[key])}</p>"
                for key in ("note", "reason", "caveat") if key in row
            )
            cards.append(
                f"<article><h3>{_escape(source)} → {_escape(row['target'])}</h3>"
                f"<p>Collection: {_escape(entry['collection'])}</p><dl>{details}</dl>{caveats}"
                f"<details><summary>All original fields</summary><pre>{_escape(row)}</pre>"
                "</details></article>"
            )
        sections.append(
            f"<section><h2>{_escape(kind)} ({len(cards)})</h2>{''.join(cards)}</section>"
        )
    empty = "<p><strong>No matches / Нет совпадений.</strong></p>" if not report["entries"] else ""
    templates = "".join(f"<pre>{_escape(t)}</pre>" for t in report["task_templates"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';
base-uri 'none'; form-action 'none'">
<title>Directed knowledge evidence</title><style>
body{{font:16px system-ui,sans-serif;line-height:1.5;margin:auto;max-width:1100px;padding:1rem;
background:#f4f6fa;color:#17263b}}article,aside{{background:white;padding:1rem;margin:1rem 0;
border:1px solid #ccd4df;border-radius:8px}}h3,dd,pre,a{{overflow-wrap:anywhere}}
dl{{display:grid;grid-template-columns:minmax(7rem,1fr) 4fr;gap:.4rem}}dt{{font-weight:600}}
dd{{margin:0;min-width:0}}pre{{white-space:pre-wrap}}a{{color:#164daa}}
@media(max-width:600px){{dl{{display:block}}dd{{margin-bottom:.6rem}}}}
</style></head><body><h1>Directed knowledge evidence</h1>
<aside>Textual browsing only: case-insensitive substring of each original record's sorted JSON.
No ranking, expansion, or certification is performed. Former names preserve historical SKU names.
Complements are planning suggestions; compatibility requires configuration-specific evidence.
Source dates describe observations, not current validity. Templates below are separate planning
metadata and are not filtered or counted as directed entries.</aside>
<p>Matched {report['matched_entries']} of {report['total_entries']} directed entries.</p>
<p>Filter: <code>{_escape(report['filter'])}</code></p>{empty}
{''.join(sections)}<section><h2>Task templates (unfiltered planning metadata)</h2>
{templates}</section>
<section><h2>Input SHA-256</h2><pre>{_escape(report['inputs'])}</pre></section>
</body></html>
"""


def _paths_alias(left, right):
    """Compare normalized destinations and existing file identity, following links."""
    if left.resolve() == right.resolve():
        return True
    try:
        return left.samefile(right)
    except FileNotFoundError:
        # A new output (including a dangling symlink) has no inode to compare.
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knowledge-dir", type=Path, default=project_path("knowledge"))
    parser.add_argument("--query", default="")
    parser.add_argument("--type", dest="relation_type", choices=TYPES)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args(argv)
    try:
        # Validate every destination before writing either output. Resolved paths
        # cover new files/symlinks; file identity also catches existing hard links.
        inputs = [project_path(args.knowledge_dir) / name for name in FILES]
        outputs = [p for p in (args.output, args.json_output) if p is not None]
        for index, output in enumerate(outputs):
            if any(_paths_alias(output, other) for other in outputs[:index]):
                raise ValueError(f"output paths must be distinct: {output} aliases another output")
            for source in inputs:
                if _paths_alias(output, source):
                    raise ValueError(f"output {output} cannot overwrite knowledge input {source}")
        report = explore(args.knowledge_dir, query=args.query, relation_type=args.relation_type)
        page, snapshot = render_html(report), _json(report) + "\n"
        args.output.write_text(page, encoding="utf-8")
        if args.json_output:
            args.json_output.write_text(snapshot, encoding="utf-8")
    except (OSError, ValueError, TypeError, RecursionError) as error:
        parser.exit(2, f"Knowledge export failed: {error}\n")
    status = "No matches; " if not report["matched_entries"] else ""
    print(
        f"{status}matched {report['matched_entries']} of {report['total_entries']}: {args.output}"
    )


if __name__ == "__main__":
    main()
