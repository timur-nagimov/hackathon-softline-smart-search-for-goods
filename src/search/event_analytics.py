"""Standalone observed-session diagnosis, separate from frozen evaluation analytics."""

import argparse
import json
from collections import Counter
from decimal import Decimal, InvalidOperation
from html import escape
from math import ceil
from pathlib import Path

from search.events import SOURCES, read_event_bytes, validate_event


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key")
        result[key] = value
    return result


def _comparison_payload(line):
    # JSON arrays decode to lists, so a tuple tags numbers distinctly from booleans.
    # Decimal also preserves source differences that round to the same binary float.
    def number(token):
        try:
            return (Decimal(token),)
        except InvalidOperation:
            # An exponent can exceed Decimal's limits even when float() underflows to zero.
            return (token,)

    return json.loads(line, parse_int=number, parse_float=number)


def load_events(path):
    """Return validated unique observations and explicit input diagnostics."""
    diagnostics = {
        "input_status": "available",
        "lines": 0,
        "malformed_lines": 0,
        "duplicate_events": 0,
        "conflicting_event_ids": 0,
        "conflicting_event_lines": 0,
        "conflicts": [],
        "issues": [],
    }
    try:
        raw = read_event_bytes(path)
    except OSError as exc:
        diagnostics.update(input_status="unavailable", error=type(exc).__name__)
        return [], diagnostics
    # JSONL records end only at LF; bare CR is valid JSON whitespace, not a boundary.
    # Keep terminators for completeness checks, without a synthetic tail after final LF.
    parts = raw.split(b"\n")
    lines = [part + b"\n" for part in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    observations, repeated = {}, {}
    for number, line in enumerate(lines, 1):
        diagnostics["lines"] += 1
        try:
            text = line.decode("utf-8")
            if not text.strip():
                continue
            if not line.endswith(b"\n"):
                raise ValueError("Incomplete line")
            event = json.loads(text, object_pairs_hook=_unique_object)
            validate_event(event)
        except (ValueError, TypeError, UnicodeError, RecursionError):
            diagnostics["malformed_lines"] += 1
            diagnostics["issues"].append({"line": number, "kind": "malformed"})
            continue
        event_id = event["event_id"]
        if event_id in observations:
            repeated.setdefault(event_id, []).append(number)
        else:
            observations[event_id] = (number, event)

    for event_id, retries in sorted(repeated.items()):
        first, _ = observations[event_id]
        original = _comparison_payload(lines[first - 1])
        if any(_comparison_payload(lines[n - 1]) != original for n in retries):
            del observations[event_id]
            affected = [first, *retries]
            diagnostics["conflicts"].append({"event_id": event_id, "lines": affected})
            diagnostics["conflicting_event_ids"] += 1
            diagnostics["conflicting_event_lines"] += len(affected)
            kind = "conflicting_event_id"
        else:
            affected = retries
            diagnostics["duplicate_events"] += len(retries)
            kind = "duplicate_event_id"
        diagnostics["issues"].extend({"line": n, "kind": kind} for n in affected)
    diagnostics["issues"].sort(key=lambda issue: issue["line"])
    return [event for _, event in observations.values()], diagnostics


def _counts(values):
    return [
        {"value": value, "count": count}
        for value, count in sorted(Counter(values).items(), key=lambda pair: (-pair[1], pair[0]))
    ]


def _summarize(events):
    gaps = Counter()
    clusters = {
        key: []
        for key in (
            "unknown_intent",
            "zero_relevant",
            "missing_target",
            "constraint_unknown",
            "constraint_conflict",
        )
    }
    for event in events:
        if event["observed_intent"] == "unknown":
            clusters["unknown_intent"].append(event["query"])
        if event["actual_relevant_count"] == 0:
            clusters["zero_relevant"].append(event["query"])
        if event["missing_targets"]:
            clusters["missing_target"].append(event["query"])
            for target in event["missing_targets"]:
                gaps[(target, "identity", "missing_target")] += 1
        statuses_seen = set()
        for row in event["result_observations"]:
            # Unrelated padding supplies no evidence about the requested family's data.
            if not row["relevant"]:
                continue
            for requirement, status in row["constraint_status"].items():
                if status in {"unknown", "conflict"}:
                    statuses_seen.add(status)
                    gaps[(row["product_key"], requirement, status)] += 1
        for status in statuses_seen:
            clusters[f"constraint_{status}"].append(event["query"])
    latencies = sorted(event["latency_ms"] for event in events)
    return {
        "event_count": len(events),
        "status": "available" if events else "unavailable_no_events",
        "zero_relevant_events": len(clusters["zero_relevant"]),
        "zero_relevant_rate": len(clusters["zero_relevant"]) / len(events) if events else None,
        "top_queries": _counts(event["query"] for event in events),
        "intents": _counts(event["observed_intent"] for event in events),
        "mechanisms": _counts(m for event in events for m in set(event["query_mechanisms"])),
        "explicit_requirements": _counts(
            k for event in events for k in event["explicit_constraints"]
        ),
        "clusters": {
            key: {"event_count": len(queries), "queries": _counts(queries)}
            for key, queries in clusters.items()
        },
        "source_catalog_gaps": [
            {"target": target, "requirement": requirement, "status": status, "observations": count}
            for (target, requirement, status), count in sorted(gaps.items())
        ],
        "measured_latency_ms": {
            "count": len(latencies),
            "p50": latencies[ceil(len(latencies) * 0.5) - 1] if latencies else None,
            "p95": latencies[ceil(len(latencies) * 0.95) - 1] if latencies else None,
            "max": max(latencies) if latencies else None,
        },
    }


def build_report(path):
    """Recompute every count from the current validated JSONL snapshot."""
    events, diagnostics = load_events(path)
    groups = {
        source: _summarize([e for e in events if e["context"]["source"] == source])
        for source in sorted(SOURCES)
    }
    incomplete = (
        diagnostics["input_status"] != "available"
        or diagnostics["malformed_lines"]
        or diagnostics["duplicate_events"]
        or diagnostics["conflicting_event_ids"]
    )
    return {
        "schema_version": 1,
        "status": (
            "unavailable_no_events" if not events else "partial" if incomplete else "available"
        ),
        "data_completeness": "incomplete" if incomplete else "valid_snapshot",
        "valid_event_count": len(events),
        "diagnostics": diagnostics,
        "sources": groups,
        "synthetic_profile_events": sum("synthetic_profile" in e["context"] for e in events),
        "scope": "Local search observations; fixture/mock/offline records are separate sources. "
        "No customer traffic volume, clicks, orders, popularity or revenue is inferred.",
        "interpretation": "Relevance is the engine's observed retrieval flag, not human quality "
        "judgment. Constraint clusters describe displayed relevant families only; "
        "a conflict is a review signal, not proof the entire catalog lacks an SKU. "
        "Zero relevant results remains a failure even with four fallback cards.",
        "cost": {"status": "unavailable", "reason": "No measured cost data supplied"},
    }


def render_html(report):
    """Escape every dynamic value; no scripts, remote assets, or active source links."""

    def text(value):
        return escape(str(value), quote=True)

    def table(rows, columns):
        if not rows:
            return "<p>Unavailable: no observations.</p>"
        return (
            "<table><thead><tr>"
            + "".join(f"<th>{text(c)}</th>" for c in columns)
            + "</tr></thead><tbody>"
            + "".join(
                "<tr>" + "".join(f"<td>{text(row[c])}</td>" for c in columns) + "</tr>"
                for row in rows
            )
            + "</tbody></table>"
        )

    parts = [
        '<!doctype html><html lang="en"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>Local search-event diagnosis</title>",
        "<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:1rem}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #bbb;padding:.4rem;"
        "text-align:left;overflow-wrap:anywhere}pre{white-space:pre-wrap}</style><body>",
        "<h1>Local search-event diagnosis</h1>",
        f"<p>Status: <strong>{text(report['status'])}</strong>; "
        f"valid events: {text(report['valid_event_count'])}; "
        f"completeness: {text(report['data_completeness'])}</p>",
        f"<p>{text(report['scope'])}</p><p>{text(report['interpretation'])}</p>",
        "<h2>Input diagnostics</h2>",
        "<pre>" + text(json.dumps(report["diagnostics"], ensure_ascii=False, indent=2)) + "</pre>",
    ]
    for source, group in report["sources"].items():
        parts.extend(
            [
                f"<section><h2>Source: {text(source)}</h2>",
                f"<p>{text(group['status'])}; events: {text(group['event_count'])}; "
                f"zero relevant: {text(group['zero_relevant_events'])}</p>",
                "<h3>Top queries</h3>" + table(group["top_queries"], ["value", "count"]),
                "<h3>Observed intents</h3>" + table(group["intents"], ["value", "count"]),
                "<h3>Query mechanisms</h3>" + table(group["mechanisms"], ["value", "count"]),
                "<h3>Explicit requirements</h3>"
                + table(group["explicit_requirements"], ["value", "count"]),
            ]
        )
        for name, cluster in group["clusters"].items():
            parts.append(
                f"<h3>{text(name)}: {text(cluster['event_count'])} events</h3>"
                + table(cluster["queries"], ["value", "count"])
            )
        parts.extend(
            [
                "<h3>Observed source/catalog gaps requiring review</h3>"
                + table(
                    group["source_catalog_gaps"],
                    ["target", "requirement", "status", "observations"],
                ),
                "<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>"
                + text(json.dumps(group["measured_latency_ms"], indent=2))
                + "</pre></section>",
            ]
        )
    parts.extend(
        [
            "<h2>Cost</h2><p>Unavailable: no measured cost data supplied.</p>",
            "<p>Synthetic profile events: " + text(report["synthetic_profile_events"]) + "</p>",
            "</body></html>",
        ]
    )
    return "\n".join(parts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="Standalone HTML destination")
    parser.add_argument("--json-output", type=Path, help="Optional machine-readable report")
    args = parser.parse_args(argv)
    paths = [args.events.resolve(), args.output.resolve()]
    if args.json_output:
        paths.append(args.json_output.resolve())
    if len(set(paths)) != len(paths):
        parser.error("Input and output paths must be different")
    report = build_report(args.events)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_html(report), encoding="utf-8")
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    print(
        f"{report['status']}: {report['valid_event_count']} valid events; "
        f"{report['diagnostics']['malformed_lines']} malformed lines; "
        f"{report['diagnostics']['conflicting_event_ids']} conflicting event IDs"
    )
    return 0 if report["status"] == "available" else 1


if __name__ == "__main__":
    raise SystemExit(main())
