#!/usr/bin/env python3
"""Raw XML vocabulary census, independent of application extraction/ranking.

All exact name/unit/value strings survive in JSON, including whitespace and missing
versus empty units. Axis labels are review scopes, never eligibility verdicts.
"""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lxml import etree

AXES = {
    "version": ("Версия",),
    "year": ("Версия", "Год выпуска модели"),
    "duration": ("Срок действия", "Срок техподдержки", "Срок действия (мес.)"),
    "users": ("К-во пользователей до", "Пользователь"),
    "devices": ("К-во узлов", "Модель лицензирования", "Тип устройства"),
    "new-renewal": ("Тип лицензии", "Лицензионная программа"),
}
UNKNOWN = {"", "не определено", "другое или отсутствует", "другое"}


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def form_kind(name, value):
    """Descriptive buckets only; raw values are still separate counter keys."""
    text = value.strip().casefold()
    if text in UNKNOWN:
        return "empty-or-placeholder"
    if name == "Версия":
        return "numeric-version-or-year" if re.fullmatch(r"\d+(?:\.\d+)*", text) else (
            "edition-or-other-label"
        )
    if name in {"Срок действия", "Срок действия (мес.)", "Срок техподдержки"}:
        if re.fullmatch(r"[1-9]\d*\s*мес\.?", text):
            return "explicit-month-count"
        if "бессроч" in text:
            return "perpetual"
        return "other-or-ambiguous-term"
    if name in {"К-во пользователей до", "К-во узлов"}:
        return "positive-integer" if re.fullmatch(r"[1-9]\d*", text) else (
            "other-or-ambiguous-count"
        )
    if name == "Тип лицензии":
        if text in {"полная версия", "full"}:
            return "explicit-full"
        if text == "продление":
            return "explicit-renewal"
        return "other-license-status"
    return "context-only"


def review_signals(parameters, title):
    """Locate raw forms needing review, without deciding semantic eligibility."""
    values = defaultdict(list)
    for p in parameters:
        values[p["name"]].append(p["value"])
    signals = []
    if any(re.fullmatch(r"\d+\.\d+ мес\.", v) for v in values["Срок действия"]):
        signals.append("fractional-months")
    if any(re.fullmatch(r"\d+ дн\.", v) for v in values["Срок действия"]):
        signals.append("day-terms")
    if "мес." in values["Срок действия"]:
        signals.append("unit-only-duration")
    if {"Полная версия", "Продление"} <= set(values["Тип лицензии"]):
        signals.append("new-and-renewal-labels")
    if (not values["К-во пользователей до"] and
            re.search(r"\b[1-9]\d* пользовател\w*", title, re.I)):
        signals.append("user-title-without-count")
    return signals


def inventory(path, expected_sha256):
    path = Path(path)
    source_hash = digest(path)
    if source_hash != expected_sha256:
        raise ValueError("Source SHA-256 differs from independently supplied expectation")
    fields = {}
    population = Counter(offers=0, software_offers=0, parameter_occurrences=0)
    signals = {}
    title_patterns = {
        "version": r"\b\d+\.\d+(?:\.\d+)*\b",
        "year": r"\b20\d{2}\b",
        "duration": r"\b\d+\s*(?:мес(?:яц\w*)?|год\w*|лет|months?|years?)\b",
        "users": r"\b\d+\s*(?:пользовател\w*|users?)\b",
        "devices": r"\b\d+\s*(?:устройств\w*|компьютер\w*|ПК|devices?)\b",
        "new-renewal": r"продлен\w*|полная версия|renewal|\bfull\b",
    }
    titles = {axis: {"offers": 0, "witnesses": []} for axis in AXES}
    for _, offer in etree.iterparse(
        str(path), events=("end",), tag="offer", resolve_entities=False, no_network=True
    ):
        population["offers"] += 1
        raw = [{"name": p.get("name"), "unit": p.get("unit"),
                "value": "".join(p.itertext())} for p in offer.findall("param")]
        kinds = [p["value"] for p in raw if p["name"] == "Тип продукта"]
        software = "софт" in kinds
        population["software_offers"] += software
        population["parameter_occurrences"] += len(raw)
        witness = {
            "sku": offer.get("id"), "group_id": offer.get("group_id"),
            "name": offer.findtext("name"), "vendor": offer.findtext("vendor"),
            "url": offer.findtext("url"),
        }
        for signal in review_signals(raw, witness["name"] or ""):
            record = signals.setdefault(signal, {"offers": 0, "witnesses": []})
            record["offers"] += 1
            if len(record["witnesses"]) < 3:
                record["witnesses"].append({**witness, "parameters": raw})
        for axis, pattern in title_patterns.items():
            if re.search(pattern, witness["name"] or "", re.I):
                titles[axis]["offers"] += 1
                examples = titles[axis]["witnesses"]
                if len(examples) < 3 and all(
                    w["group_id"] != witness["group_id"] for w in examples
                ):
                    examples.append(witness)
        grouped = defaultdict(list)
        for index, p in enumerate(raw):
            key = (p["name"], p["unit"])
            if key not in fields:
                fields[key] = {
                    "occurrences": 0, "offers": 0, "values": Counter(), "witnesses": {},
                    "repeated_name_offers": 0, "distinct_value_or_unit_offers": 0,
                    "repeat_witnesses": [], "families": set(), "software_offers": 0,
                }
            field = fields[key]
            field["occurrences"] += 1
            field["values"][p["value"]] += 1
            field["families"].add(offer.get("group_id") or offer.findtext("url"))
            field["witnesses"].setdefault(p["value"], {**witness, "parameter_index": index})
            grouped[p["name"]].append(p)
        for key in {(p["name"], p["unit"]) for p in raw}:
            field = fields[key]
            field["offers"] += 1
            field["software_offers"] += software
            repeats = grouped[key[0]]
            if len(repeats) > 1:
                field["repeated_name_offers"] += 1
                distinct = len({(p["value"], p["unit"]) for p in repeats}) > 1
                field["distinct_value_or_unit_offers"] += distinct
                if len(field["repeat_witnesses"]) < 3:
                    field["repeat_witnesses"].append({
                        **witness, "distinct": distinct, "parameters": raw,
                    })
        offer.clear()
        while offer.getprevious() is not None:
            del offer.getparent()[0]
    if digest(path) != source_hash:
        raise ValueError("Source changed during inventory")
    rows = []
    for (name, unit), field in sorted(fields.items(), key=lambda item: (
        item[0][0] is not None, item[0][0] or "", item[0][1] is not None, item[0][1] or ""
    )):
        values = [{"value": value, "occurrences": count,
                   "kind": form_kind(name, value), "witness": field["witnesses"][value]}
                  for value, count in sorted(field["values"].items(), key=lambda x: (-x[1], x[0]))]
        rows.append({"name": name, "unit": unit,
                     **{k: v for k, v in field.items() if k not in {
                         "values", "witnesses", "families"
                     }}, "families": len(field["families"]), "values": values})
    return {"source_sha256": source_hash, "source_bytes": path.stat().st_size,
            "population": dict(population), "fields": rows,
            "axes": {axis: list(names) for axis, names in AXES.items()},
            "title_hints": titles, "review_signals": signals}


def literal(value):
    return "`" + json.dumps(value, ensure_ascii=False).replace("|", "\\|") + "`"


def markdown(report):
    lines = ["# Genuine licence parameter vocabulary", "",
             f"Source SHA-256: `{report['source_sha256']}`; bytes: {report['source_bytes']}.",
             "", f"Population: {json.dumps(report['population'], sort_keys=True)}.", "",
             "Exact XML names/units follow. null means absent; empty strings remain distinct.",
             "Occurrences count elements; offers count each field once per offer; families use",
             "raw group_id, otherwise raw URL. Values and witnesses are in the JSON output.", "",
             "| Raw name | Raw unit | Occurrences | Offers | Software offers | Families | Values |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for f in report["fields"]:
        lines.append(f"| {literal(f['name'])} | {literal(f['unit'])} | {f['occurrences']} | "
                     f"{f['offers']} | {f['software_offers']} | "
                     f"{f['families']} | {len(f['values'])} |")
    for axis, names in report["axes"].items():
        lines += ["", f"## Review scope: {axis}", "",
                  "Scope includes contextual/ambiguous fields; "
                  "membership does not certify a constraint."]
        for f in report["fields"]:
            if f["name"] not in names:
                continue
            buckets = Counter()
            for v in f["values"]:
                buckets[v["kind"]] += v["occurrences"]
            lines += ["", f"{literal(f['name'])}, unit {literal(f['unit'])}: "
                      f"{json.dumps(dict(buckets), sort_keys=True)}.", "",
                      "| Raw value | Occurrences | First genuine SKU | Group | SKU title |",
                      "| --- | ---: | --- | --- | --- |"]
            # Full small vocabularies; top ten for large numeric capacity vocabularies.
            shown = f["values"] if len(f["values"]) <= 80 else f["values"][:10]
            for v in shown:
                w = v["witness"]
                lines.append(f"| {literal(v['value'])} | {v['occurrences']} | {w['sku']} | "
                             f"{w['group_id']} | {literal(w['name'])} |")
            lines += ["", f"Repeated-name offers: {f['repeated_name_offers']}; "
                      f"distinct raw value/unit offers: {f['distinct_value_or_unit_offers']}."]
            for w in f["repeat_witnesses"]:
                selected = [p for p in w["parameters"] if p["name"] == f["name"]]
                lines.append(f"- SKU {w['sku']}: {literal(selected)}")
        hints = report["title_hints"][axis]
        lines += ["", f"Title lexical hints: {hints['offers']} offers (not certified identities)."]
        for w in hints["witnesses"]:
            lines.append(f"- SKU {w['sku']}, group {w['group_id']}: {literal(w['name'])}")
    lines += ["", "## Raw review signals", "",
              "Signals locate forms for manual review; counts are not extraction-failure counts."]
    relevant = {name for names in AXES.values() for name in names}
    for signal, record in sorted(report["review_signals"].items()):
        lines += ["", f"### {signal}: {record['offers']} offers", ""]
        for w in record["witnesses"]:
            params = [p for p in w["parameters"] if p["name"] in relevant]
            lines += [f"- SKU {w['sku']}, group {w['group_id']}: {literal(w['name'])}",
                      f"  URL: {w['url']}", f"  Raw relevant parameters: {literal(params)}"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    report = inventory(args.feed, args.expected_sha256)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if args.markdown:
        args.markdown.write_text(markdown(report))
    print(json.dumps({"source_sha256": report["source_sha256"], **report["population"]}))


if __name__ == "__main__":
    main()
