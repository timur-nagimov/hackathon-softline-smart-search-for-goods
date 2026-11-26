"""Freeze supplemental challenge v1; never uses retrieval or modifies original v1.

Run --freeze once in a new output directory; --check is read-only. Subsequent
regeneration requires identical manifest bytes. Corrections require a new version
and an explicit old/new label audit, never an overwrite of this freeze.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = tuple(next(csv.reader((ROOT / "data/eval/queries.csv").open())))
V1_SHA = "c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalize(query):
    query = unicodedata.normalize("NFKC", query).casefold().replace("ё", "е")
    return " ".join(re.sub(r"[^\w]+", " ", query).split())


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def build():
    original = (ROOT / "data/eval/queries.csv").read_bytes()
    assert digest(original) == V1_SHA, "Original v1 changed"
    v1 = list(csv.DictReader(io.StringIO(original.decode())))
    fixture = ROOT / "tests/fixtures/feed_sample.xml"
    provenance = json.loads((fixture.parent / "feed_provenance.json").read_text())
    assert digest(fixture.read_bytes()) == provenance["fixture_sha256"]
    tree = ET.parse(fixture)
    names = {e.get("id"): e.text for e in tree.findall(".//category")}
    offers = sorted(tree.findall(".//offer"), key=lambda e: e.get("id"))
    groups = {}
    for offer in offers:
        if offer.get("group_id"):
            groups.setdefault(offer.get("group_id"), []).append(offer)
    rows, evidence = [], {}
    seen = {normalize(r["query"]) for r in v1}

    def add(query, gids, intent, tags, reason, source_offers=None, family=None):
        norm = normalize(query)
        if norm in seen:
            return False
        seen.add(norm)
        qid = "ch-" + digest(norm.encode())[:16]
        chosen = source_offers or [groups[g][0] for g in gids]
        proof = []
        for o in chosen:
            proof.append(
                {
                    "sku": o.get("id"),
                    "group_id": o.get("group_id"),
                    "product_name": names[o.get("group_id")],
                    "name": o.findtext("name"),
                    "vendor": o.findtext("vendor"),
                    "url": o.findtext("url"),
                    "params": [
                        {"name": p.get("name"), "value": p.text, "unit": p.get("unit")}
                        for p in o.findall("param")
                    ],
                }
            )
        evidence[qid] = proof
        rows.append(
            dict(
                zip(
                    FIELDS,
                    (
                        qid,
                        query,
                        "|".join("group:" + g for g in gids),
                        "",
                        intent,
                        "|".join(sorted(set(tags.split("|")))),
                        "test",
                        reason,
                        "true" if gids else "false",
                        family or "vendor:" + normalize(chosen[0].findtext("vendor")),
                    ),
                    strict=True,
                )
            )
        )
        return True

    # Scoped aliases from SPEC and versioned knowledge, not observed user logs.
    for alias, gid in [
        ("астра линукс special edition", "121231"),
        ("крипто про csp", "22268"),
        ("анидеск", "306539"),
        ("мдаемон messaging server", "16940"),
        ("сканер вс эшелон", "46421"),
        ("макс патрол epp", "437421"),
        ("кибербэкап стандартная редакция", "173614"),
        ("кибербэкап расширенная редакция", "173615"),
    ]:
        add(
            "нужна лицензия " + alias,
            [gid],
            "product",
            "alias",
            "Curated synthetic request using scoped alias from SPEC F2/knowledge/aliases.yaml; "
            "edition is explicit. Catalogue group evidence; no SKU entitlement asserted.",
        )

    mts = ["414326", "447242", "447243"]
    for query in [
        "продукты Webinar Group",
        "лицензии Webinar.ru",
        "решения Webinar",
        "каталог Webinar Group",
        "платформа бывший Webinar.ru",
        "МТС Линк бывший Webinar",
        "Webinar после ребрендинга",
        "бренд Webinar Group теперь МТС Линк",
    ]:
        add(
            query,
            mts,
            "vendor",
            "former_name|brand",
            "Historical Webinar Group brand -> vendor МТС Линк, effective 2023-10-19; "
            "knowledge webinar-history-1/2/3, https://help.mts-link.ru/article/19379. "
            "All three catalog products eligible; no rewriting historical SKU names.",
        )

    # Select independent, real SKU conditions by source order, never search scores.
    specs = [
        (
            "version",
            lambda o: re.search(r"версии ([45]\.0)", o.findtext("name", "")),
            lambda m: "версия " + m[1],
        ),
        (
            "year",
            lambda o: re.search(
                r"\b(20(?:19|21|22|24|25))\b",
                names[o.get("group_id")] + " " + o.findtext("name", ""),
            ),
            lambda m: "выпуск " + m[1],
        ),
        (
            "term",
            lambda o: next(
                (
                    p.text
                    for p in o.findall("param")
                    if p.get("name") == "Срок действия" and re.fullmatch(r"\d+ мес\.", p.text or "")
                ),
                None,
            ),
            lambda v: "на " + v.split()[0] + " месяцев",
        ),
        (
            "users",
            lambda o: next(
                (
                    p.text
                    for p in o.findall("param")
                    if p.get("name") == "К-во пользователей до" and (p.text or "").isdigit()
                ),
                None,
            ),
            lambda v: "на " + v + " пользователей",
        ),
        (
            "devices",
            lambda o: next(
                (
                    p.text
                    for p in o.findall("param")
                    if p.get("name") == "К-во узлов" and (p.text or "").isdigit()
                ),
                None,
            ),
            lambda v: "на " + v + " устройств",
        ),
    ]
    for tag, extract, phrase in specs:
        count = 0
        for o in offers:
            gid = o.get("group_id")
            if not gid or not (value := extract(o)):
                continue
            base = "КриптоПро CSP" if tag == "version" else names[gid]
            if tag == "version":
                sku_name = o.findtext("name", "").casefold()
                if "для astra linux se" in sku_name:
                    base += " для Astra Linux SE"
                if "на сервере" in sku_name:
                    base += " на сервере"
                elif "рабочем" in sku_name:
                    base += " на рабочем месте"
                if "обновление" in sku_name:
                    base += " обновление"
            # A named family + explicit constraint is a product request.
            query = "подобрать " + base + " " + phrase(value)
            if add(
                query,
                [gid],
                "product",
                tag + ("|seats" if tag in {"users", "devices"} else ""),
                f"Real catalog SKU {o.get('id')} supports {tag}={phrase(value)}. "
                "Product relevance only; selected SKU must independently satisfy the "
                "constraint. Counts are source upper limits, not invented package sizes.",
                [o],
            ):
                count += 1
            if count == 10:
                break
        assert count >= 5, (tag, count)

    for query, reason in [
        (
            "КриптоПро CSP строго версии 4.0 и одновременно строго версии 5.0",
            "Mutually exclusive exact versions for one requested SKU; "
            "mixed group is not a solution.",
        ),
        (
            "Office 2024 строго выпуск 2021 без замены года",
            "Contradictory exact release requirements; do not silently replace a year.",
        ),
        (
            "Webinar.ru рецепт шоколадного торта",
            "Historical brand token does not make an unrelated cooking request answerable.",
        ),
        (
            "Webinar Group мобильный тариф для телефона",
            "Former conferencing brand does not imply unrelated MTS telecom services.",
        ),
        (
            "Office 365 какой именно план я не знаю",
            "Ambiguous plan with explicit uncertainty; no unique catalog target justified.",
        ),
        (
            "MaxPatrol EPP или SIEM пока не решил",
            "Ambiguous explicit distinct products; organiser EPP shortcut cannot resolve choice.",
        ),
        (
            "продление новой лицензии без указания продукта",
            "No named product and ambiguous new/renewal condition; no justified target.",
        ),
        (
            "КриптоПро CSP на 12 месяцев и строго на 24 месяца одновременно",
            "Mutually exclusive exact terms for a single licence; do not relax either constraint.",
        ),
    ]:
        add(
            query,
            [],
            "unknown",
            "ambiguous|no_answer",
            reason,
            [groups["22268"][0]],
            "no-answer:" + normalize(query),
        )

    rows.sort(key=lambda r: r["query_id"])
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    payload = out.getvalue().encode()
    audit = {
        "version": 1,
        "date": "2026-11-26",
        "original_csv_sha256": V1_SHA,
        "policy": "Keep raw v1 scores. Optional audited intent accuracy must be separately "
        "labelled; these are proposed corrections, never original truth.",
        "decision": "Bare brand/vendor names and their former names denote vendor unless "
        "an exact catalogue product exists. МТС Линк is vendor; named editions "
        "remain product. Webinar history inherits vendor scope.",
        "sources": [
            "SPEC §1.2 мтс",
            "knowledge/aliases.yaml webinar-history-1/2/3",
            "https://help.mts-link.ru/article/19379",
        ],
        "corrections": {},
    }
    for row in v1:
        if normalize(row["query"]) in {"мтс линк", "webinar", "webinar ru"}:
            assert row["intent"] == "product"
            assert set(row["expected_product_keys"].split("|")) == {"group:" + g for g in mts}
            audit["corrections"][row["query_id"]] = {
                "query": row["query"],
                "original": dict(row),
                "proposed": {**row, "intent": "vendor"},
                "rationale": "No exact catalog product with this bare brand name; same three "
                "vendor products as мтс. Historical brand preserves vendor scope.",
            }
    assert len(audit["corrections"]) == 3
    sources = [
        "data/eval/queries.csv",
        "data/eval/manifest.json",
        "tests/fixtures/feed_sample.xml",
        "tests/fixtures/feed_provenance.json",
        "knowledge/aliases.yaml",
        "scripts/generate_challenge_queries.py",
    ]
    manifest = {
        "version": 1,
        "frozen_at": "2026-11-26",
        "csv_sha256": digest(payload),
        "label_audit_sha256": digest(json_bytes(audit)),
        "row_count": len(rows),
        "source_sha256": {p: digest((ROOT / p).read_bytes()) for p in sources},
        "catalog_full_feed_sha256": provenance["source_sha256"],
        "catalog_scope": "Genuine source-derived fixture; positive SKU witnesses only. "
        "Not a full-feed absence audit. Ambiguous/no-answer means no justified "
        "single target or contradictory request, not global catalogue absence.",
        "split": "All test, manual phenomenon stratification. Family IDs preserve vendor scope.",
        "limitations": "Novel query strings, overlapping entities with v1 dev and knowledge; "
        "not unseen-entity generalization. Curated requests, not user logs. "
        "Product labels do not prove constraint-aware SKU selection.",
        "measurement_policy": "Supplemental challenge only. Keep original v1 test headline; "
        "report challenge separately. No rank output used for selection "
        "or labeling. Notify lead of freeze hashes before measurement/tuning. "
        "Once measured, this version is no longer unseen for later tuning.",
        "change_policy": "No silent corrections. New version with old/new hashes "
        "and explicit audit.",
        "evidence": evidence,
    }
    return {
        "challenge.csv": payload,
        "challenge_manifest.json": json_bytes(manifest),
        "label_audit.json": json_bytes(audit),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/eval")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    artifacts = build()
    paths = {name: args.output_dir / name for name in artifacts}
    if args.freeze:
        if any(p.exists() for p in paths.values()):
            raise SystemExit(
                "Refusing to overwrite frozen challenge; version and audit corrections"
            )
    else:
        if any(not paths[n].exists() or paths[n].read_bytes() != b for n, b in artifacts.items()):
            raise SystemExit("Frozen challenge mismatch; version and audit corrections")
    if not args.check:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for name, data in artifacts.items():
            paths[name].write_bytes(data)
    count = len(list(csv.DictReader(io.StringIO(artifacts["challenge.csv"].decode()))))
    print(f"Supplemental challenge verified: {count} rows")


if __name__ == "__main__":
    main()
