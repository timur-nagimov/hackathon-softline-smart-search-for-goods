"""Deterministic corpus independent of retrieval. --check verifies the freeze.

Default regenerates CSV, but never changes the manifest. --freeze creates the
initial manifest and refuses overwrite. Catalog evidence transcribes real rows.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FIELDS = (
    "query_id", "query", "expected_product_keys", "expected_category", "intent",
    "phenomenon", "split", "rationale", "answerable", "family",
)
SPLIT_ALGORITHM = "sha256('softline-eval-v1:' + family), first 8 hex as int % 4 == 0 -> test; else dev"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_for(family: str) -> str:
    value = int(digest(("softline-eval-v1:" + family).encode())[:8], 16)
    return "test" if value % 4 == 0 else "dev"


def normalize(query: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", query).casefold().split())


def serialize(rows: list[dict[str, str]]) -> bytes:
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")


def test_bytes(rows: list[dict[str, str]]) -> bytes:
    return serialize([row for row in rows if row["split"] == "test"])


EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,."
RU = "йцукенгшщзхъфывапролджэячсмитьбю"
TRANSLIT = dict(zip("абвгдеёзийклмнопрстуфыэ", (
    "a", "b", "v", "g", "d", "e", "e", "z", "i", "y", "k", "l", "m",
    "n", "o", "p", "r", "s", "t", "u", "f", "y", "e",
), strict=True))
TRANSLIT.update(ж="zh", х="kh", ц="ts", ч="ch", ш="sh", щ="sch", ъ="", ь="", ю="yu", я="ya")


def variants(name: str) -> list[tuple[str, str]]:
    """Single adjacent-letter typo; wrong physical keyboard; RU-to-Latin translit.

    Only letters are changed, so version/year/count digits are preserved.
    These artificial queries are explicitly tagged generated, never knowledge.
    """
    name = name.casefold()
    result = []
    for i in range(len(name) - 1):
        if name[i].isalpha() and name[i + 1].isalpha() and name[i] != name[i + 1]:
            result.append((name[:i] + name[i + 1] + name[i] + name[i + 2:], "typo"))
            break
    table = str.maketrans(EN + RU, RU + EN)
    if any(c in EN + RU for c in name):
        result.append((name.translate(table), "layout"))
    translit = "".join(TRANSLIT.get(c, c) for c in name)
    if translit != name:
        result.append((translit, "translit"))
    return result


def build_rows() -> list[dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}

    def add(query, keys, category, intent, tags, rationale, family):
        norm = normalize(query)
        row = dict(zip(FIELDS, (
            "q-" + digest(norm.encode())[:16], query, "|".join(keys), category,
            intent, "|".join(sorted(set(tags))), split_for(family), rationale,
            "true" if keys or category else "false", family,
        ), strict=True))
        if norm in rows:
            previous = rows[norm]
            for field in ("expected_product_keys", "expected_category", "family"):
                if previous[field] != row[field]:
                    raise ValueError(f"Conflicting label for {query}: {field}")
            previous["phenomenon"] = "|".join(sorted(
                set(previous["phenomenon"].split("|")) | set(tags)
            ))
            return
        rows[norm] = row

    for item in CATALOG:
        key = item["key"]
        family = item["family"]
        name = item["name"]
        reason = f"Catalog 2026-11-25 category-name product; offer {item['offer_id']}; {key}."
        add(name, [key], "", "product", ["exact_name", "catalog"], reason, family)
        for prefix in ("купить ", "лицензия ", "цена "):
            add(prefix + name, [key], "", "product", ["natural", "catalog"],
                reason + " Explicit named-product purchase intent; no SKU suitability asserted.", family)
        for query, phenomenon in variants(name):
            add(query, [key], "", "product", [phenomenon, "generated"],
                reason + f" Synthetic deterministic {phenomenon} of {name!r}.", family)

    for query, keys, category, intent, tags, rationale, family in CURATED:
        add(query, keys, category, intent, tags.split("|"), rationale, family)
    return sorted(rows.values(), key=lambda row: row["query_id"])


def validate_catalog(path: Path) -> None:
    """Validate every frozen product against real XML, streaming under low memory."""
    wanted = {item["key"]: item for item in CATALOG}
    seen = set()
    categories = {}
    for _, element in ET.iterparse(path, events=("end",)):
        if element.tag == "category":
            categories[element.attrib["id"]] = element.text or ""
        elif element.tag == "offer":
            group = element.get("group_id")
            key = "group:" + group if group else ""
            if key in wanted:
                assert categories[group] == wanted[key]["name"], key
                seen.add(key)
            element.clear()
    assert seen == set(wanted), f"Missing products: {set(wanted) - seen}"
    for category, evidence in CATEGORY_EVIDENCE.items():
        assert categories.get(category) == evidence["name"], category


def manifest_for(rows: list[dict[str, str]]) -> dict:
    return {
        "version": 1,
        "frozen_at": "2026-11-26",
        "purpose": "Initial freeze before ranking tuning; not observed user logs.",
        "csv_sha256": digest(serialize(rows)),
        "test_sha256": digest(test_bytes(rows)),
        "row_count": len(rows),
        "split_counts": {s: sum(r["split"] == s for r in rows) for s in ("dev", "test")},
        "split_algorithm": SPLIT_ALGORITHM,
        "encoding": "UTF-8, LF, csv excel quoting; product keys and phenomena separated by |",
        "family_design": "All variants and products of a vendor share a family; Microsoft/Office, MTS/Webinar and Cyberprotect legacy aliases grouped. Generic category/task scopes have their own families. Relevance overlap across category and named-product queries is allowed; lexical variants never split. Not a test of unseen products or brands.",
        "stress_discrepancy": "F8 references 18 stress queries in main section 1.2, which lists only 10 organiser rows. docs/spec/feed-profile.md section 7 lists those ten plus сервер, ноутбук, антивирус, офис, винда, антивирь, мдаемон, астра линукс. All 18 are tagged stress. SPEC remains unchanged per lead instruction.",
        "metrics_contract": "Expected keys are acceptable relevant products, not a requirement to retrieve all for broad intents; no-answer rows excluded from relevance metrics but included in fallback/intent checks. Product labels do not assert SKU version/term/seat suitability.",
        "change_policy": "Never silently relabel test or overwrite manifest. Corrections require a new corpus version with reason, old/new hashes and label audit, before further measurement.",
        "catalog_source": CATALOG_SOURCE,
        "product_evidence": CATALOG,
        "category_evidence": CATEGORY_EVIDENCE,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/eval")
    args = parser.parse_args()
    if args.check and args.freeze:
        parser.error("--check and --freeze are mutually exclusive")
    rows = build_rows()
    payload = serialize(rows)
    manifest = manifest_for(rows)
    if args.catalog:
        validate_catalog(args.catalog)
    csv_path = args.output_dir / "queries.csv"
    manifest_path = args.output_dir / "manifest.json"
    if args.check:
        if csv_path.read_bytes() != payload or json.loads(manifest_path.read_text()) != manifest:
            raise SystemExit("Frozen evaluation corpus mismatch")
    else:
        if args.freeze and manifest_path.exists():
            raise SystemExit("Refusing to overwrite frozen manifest; version and audit corrections")
        if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
            raise SystemExit("Regeneration differs from frozen manifest")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        csv_path.write_bytes(payload)
        if args.freeze:
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"Verified {len(rows)} queries; splits {manifest['split_counts']}; sha256 {manifest['csv_sha256']}")


if __name__ == "__main__":
    main()
