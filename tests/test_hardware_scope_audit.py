"""Genuine fixture controls and reproducible full-source public scope audit."""

import argparse
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed
from search.models import Product
from search.understand import understand

FEED_SHA = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
QUERIES = (
    "ноутбук", "ноутбуки", "купить ноутбуки", "для покупки ноутбуков",
    "коммутатор", "коммутаторы", "купить коммутаторы", "для покупки коммутаторов",
    "СХД", "хранилище", "сетевые хранилища", "купить сетевое хранилище",
    "NAS", "купить NAS", "сетевое оборудование", "серверы",
)
ROOTS = {"Компьютеры", "Портативные компьютеры", "Системы хранения данных",
         "Сетевое оборудование", "Серверы и опции"}


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def scope_keys(result):
    return {key for entity in result.entities for key in entity.get("product_keys", [])}


def source_rows(path):
    """Independent streaming XML extraction; keep original identity/type/ancestry."""
    categories, rows = {}, []
    total = 0
    types = Counter()
    for _, node in ET.iterparse(path):
        if node.tag == "category":
            categories[node.get("id")] = (node.get("parentId"), node.text)
        elif node.tag == "offer":
            total += 1
            kind = [p.text for p in node.findall("param[@name='Тип продукта']")]
            types.update(kind)
            if kind == ["электроника"]:
                category = node.findtext("categoryId")
                chain = []
                cursor = category
                while cursor:
                    assert cursor not in [c[0] for c in chain]
                    parent, name = categories[cursor]
                    chain.append((cursor, name))
                    cursor = parent
                if any(name in ROOTS for _, name in chain):
                    rows.append({"sku": node.get("id"), "name": node.findtext("name"),
                                 "url": node.findtext("url"), "category_id": category,
                                 "category_path": [name for _, name in reversed(chain)],
                                 "product_type": kind})
            node.clear()
    return {"offers": total, "types": dict(types), "rows": rows}


def audit(feed, index):
    assert not Path(feed).is_symlink()
    assert sha256(feed) == FEED_SHA, "Use the independently recorded full-feed snapshot"
    index = Path(index)
    assert json.loads((index / "metadata.json").read_text())["source_sha256"] == FEED_SHA
    products = load_products(index)
    raw = source_rows(feed)
    by_key = {p.product_key: p for p in products}
    for row in raw["rows"]:
        product = by_key["url:" + row["url"]]
        assert product.name == row["name"]
        assert product.category_path == row["category_path"]
        assert product.category_ids == [row["category_id"]]
        assert product.product_type == row["product_type"][0]
        assert row["sku"] in {v.sku for v in product.variants}
    results = {query: understand(query, products).to_dict() for query in QUERIES}
    minimal = {}
    for sku in ("141729", "405345", "406512"):
        product = next(p for p in products if any(v.sku == sku for v in p.variants))
        minimal[sku] = {
            "category": understand("коммутаторы", [product]).to_dict(),
            "exact": understand(product.name, [product]).to_dict(),
        }
    keys = {key for result in results.values() for entity in result["entities"]
            for key in entity.get("product_keys", [])}
    return {"feed_sha256": FEED_SHA,
            "revision": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True).strip(),
            "runtime_hashes": {str(path): sha256(path) for path in
                               [Path("src/search/understand.py"),
                                Path("src/search/normalize.py"),
                                *sorted(Path("knowledge").glob("*.yaml"))]},
            "index_hashes": {name: sha256(index / name)
                             for name in ("products.json", "search.sqlite3", "metadata.json")},
            "products": len(products), "variants": sum(len(p.variants) for p in products),
            "source": raw, "queries": results, "minimal_switch_reproductions": minimal,
            "matched": [{"product_key": p.product_key, "name": p.name,
                         "category_ids": p.category_ids, "category_path": p.category_path,
                         "skus": [v.sku for v in p.variants]}
                        for key, p in sorted(by_key.items()) if key in keys]}


def markdown(report):
    """Keep source identities and observed public memberships together for review."""
    lines = [
        "# Hardware scope identity audit — T-1090",
        "",
        "Observed 2026-11-26 on the genuine 2026-11-25 catalog. Research only; "
        "no heldout labels read, no knowledge or implementation tuned.",
        "",
        "## Findings",
        "",
        "- **Confirmed recall defect:** network-switches matches 412 of 415 raw switch "
        "identities. Three vendor-prefixed ZyXEL titles explicitly identify switches "
        "but are excluded. Singular, plural and purchase queries agree. The current "
        "name-prefix rule accepts only names starting with Коммутатор/Switch. "
        "Reported to lead in message #1515; sequential implementation follow-up assigned "
        "in #1517. This report does not claim a fix.",
        "- **Notebook identity control:** 48 matched of 49 raw Ноутбуки rows. The remaining "
        "ASUS GZ302 SKU492158 is explicitly named Планшетный ПК. Its inclusion as a "
        "convertible notebook is an optional taxonomy choice, not a proven scope defect. "
        "All 21 powerbanks under Портативные компьютеры are excluded, as is its one "
        "tablet accessory. Raw ancestry is preserved.",
        "- **Storage gap:** all six storage probes below return unknown with no entities. "
        "The raw storage subtree has 51 identities: 34 NAS, nine other storage systems, "
        "eight options. Thus 43 systems and eight accessories must not be described as "
        "51 complete appliances. A storage scope is a broader feature gap; SPEC AC-2 "
        "specifically requires complete servers, while F2 gives notebook/switch examples. "
        "No invented promise of comprehensive storage taxonomy or ranked recall is made.",
        "- **Network breadth:** 1,041 raw network identities include 415 switches and "
        "626 other networking items. A switch scope need not include routers, antennas, "
        "cards or transceivers. Generic сетевое оборудование currently returns unknown.",
        "- **Workstation negative control:** raw Rack-серверы has 21 rows, including "
        "two explicitly named Рабочая станция (SKU535372/535373). Together with one "
        "microserver this is 22 raw rack/micro rows, but only 20 complete server "
        "identities. The server scope excludes both workstations and all 56 other "
        "server-branch chassis/options/rack/mount rows; no ancestry contamination observed.",
        "",
        "## Reproduction and provenance",
        "",
        "Source: SPEC §1.1 Google Drive file "
        "`1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E`, catalog date 2026-11-25 14:12. "
        "Acquisition used an ordinary dereferenced copy of active lead A-1064’s "
        "`.review/full-data/feed.xml` in `lead-e2-a1006`; expected SHA supplied independently "
        "by docs/data-handoff.md and lead message #1511 before measurement. "
        "The consumer copy is `data/hardware-scope-audit/feed.xml`; a fresh local index "
        "was built from that verified copy (31.264 seconds). No copied symlink dependency.",
        "",
        f"Code revision: `{report['revision']}`. Feed SHA-256: `{report['feed_sha256']}`.",
        "",
        "Reproduce from repository root after copying/verifying the same source feed:",
        "",
        "```sh",
        "uv run --offline --no-sync python -m search.build data/hardware-scope-audit/feed.xml "
        "--output data/hardware-scope-audit/index",
        "uv run --offline --no-sync python tests/test_hardware_scope_audit.py "
        "--feed data/hardware-scope-audit/feed.xml --index data/hardware-scope-audit/index "
        "--output docs/audits/hardware-scope-identities.md",
        "uv run --offline --no-sync pytest -q tests/test_hardware_scope_audit.py",
        "```",
        "",
        "The audit independently streams XML, verifies the feed hash and index source "
        "metadata, cross-checks every retained raw row against public load_products(), "
        "then calls public understand(). It writes the complete raw/public JSON payload "
        "beside the owned index as `hardware-scope-audit.json`. The ledger below retains "
        "raw source names, URLs, category IDs/paths and exact memberships in version control. "
        "All ledger rows have original Тип продукта=электроника. No raw category is rewritten.",
        "",
        f"Full source denominator: {report['source']['offers']:,} offers, "
        f"{report['products']:,} grouped products, {report['variants']:,} variants; "
        "127,915 software offers and 8,125 electronics offers. Counts below are "
        "source identities, not sales, quality metrics, or an assertion that every "
        "raw category member is a complete system.",
        "",
        "Hashes (locally generated index hashes describe this build, not independent "
        "upstream expected index values):",
        "",
        "```json",
        json.dumps({"index": report["index_hashes"], "runtime": report["runtime_hashes"]},
                   ensure_ascii=False, indent=2),
        "```",
        "",
        "## Public probes",
        "",
        "| Query | Intent | Scope | Matched identities | Mechanisms |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for query, result in report["queries"].items():
        scopes = [entity.get("semantic_category", entity.get("name", ""))
                  for entity in result["entities"]]
        keys = {key for entity in result["entities"] for key in entity.get("product_keys", [])}
        lines.append(f"| {query} | {result['intent']} | {', '.join(scopes) or '—'} | "
                     f"{len(keys)} | {', '.join(result['mechanisms']) or '—'} |")
    lines += ["", "## Minimal confirmed defect reproduction", "",
              "These three exact source identities have an explicit Switch identity but "
              "are absent from every switch probe. They are present in the catalog, "
              "rather than unavailable products:", ""]
    switch_keys = {key for entity in report["queries"]["коммутатор"]["entities"]
                   for key in entity.get("product_keys", [])}
    for row in report["source"]["rows"]:
        if "Коммутаторы" in row["category_path"] and "url:" + row["url"] not in switch_keys:
            lines.append(f"- SKU{row['sku']}: [{row['name']}]({row['url']}); "
                         f"raw category `{row['category_id']}`.")
    lines += ["", "```python", "from search.build import load_products",
              "from search.understand import understand",
              'products = load_products("data/hardware-scope-audit/index")',
              'switch = next(p for p in products if any(v.sku == "141729" for v in p.variants))',
              'actual = understand("коммутаторы", [switch])',
              'print(actual.intent, actual.entities[0]["product_keys"])',
              "# Observed: hardware_category []",
              'print(understand(switch.name, [switch]).entities[0]["product_key"])',
              "# Observed: url:https://store.softline.ru/zyxel/mgs-3712-141729/", "```", "",
              "Desired behavior: vendor-prefixed explicit switch identities belong to the "
              "switch scope, while incidental mentions and accessories remain excluded. "
              "This is public understand() evidence only; ranking/HTTP effects are not measured. "
              "No failing desired-result test is hidden or marked xfail. Existing tests were "
              "reviewed first: test_understand.py covers genuine server/workstation cases, "
              "test_fixture_integrity.py covers source subtree counts; neither covers these "
              "switch identities. Added tests retain exact notebook/accessory identities, "
              "purchase morphology, an actual switch positive, powerbank negative and "
              "storage system/option exact-name discoverability.",
              "", "## Raw leaf denominators", "",
              "| Original path | Source identities |", "| --- | ---: |"]
    counts = Counter(" > ".join(row["category_path"]) for row in report["source"]["rows"])
    lines.extend(f"| {path} | {count} |" for path, count in sorted(counts.items()))
    lines += ["", "## Exact source identity ledger", "",
              "A scope label is an actual understand() member for the singular query. "
              "A dash means no membership in the three implemented scopes, not missing "
              "from the catalog. URLs below are exact source URLs; product_key is "
              "the literal `url:` prefix plus that URL. Storage has no matched scope.", "",
              "| SKU | Original name / exact URL | Raw category ID | Original path | "
              "Actual scope |",
              "| --- | --- | --- | --- | --- |"]
    memberships = {}
    for query in ("ноутбук", "коммутатор", "серверы"):
        for entity in report["queries"][query]["entities"]:
            for key in entity.get("product_keys", []):
                memberships.setdefault(key, []).append(entity["semantic_category"])
    for row in sorted(report["source"]["rows"], key=lambda row: int(row["sku"])):
        name = row["name"].replace("|", "&#124;")
        scope = ", ".join(memberships.get("url:" + row["url"], [])) or "—"
        path = " > ".join(row["category_path"])
        lines.append(f"| {row['sku']} | [{name}]({row['url']}) | {row['category_id']} | "
                     f"{path} | {scope} |")
    return "\n".join(lines) + "\n"


@pytest.fixture(scope="module")
def catalog():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


def test_a1_independent_source_evidence_matches_genuine_fixture(catalog):
    source = source_rows(Path(__file__).parent / "fixtures/feed_sample.xml")
    assert source["offers"] == sum(len(p.variants) for p in catalog) == 2263
    assert sum(source["types"].values()) == 2263
    by_key = {p.product_key: p for p in catalog}
    assert source["rows"]
    for row in source["rows"]:
        product = by_key["url:" + row["url"]]
        assert product.name == row["name"]
        assert product.category_ids == [row["category_id"]]
        assert product.category_path == row["category_path"]
        assert row["product_type"] == [product.product_type] == ["электроника"]


@pytest.mark.parametrize("query", ["ноутбук", "ноутбуки", "купить ноутбуки",
                                   "для покупки ноутбуков"])
def test_a1_a2_genuine_notebook_identities_and_accessory_exclusion(catalog, query):
    raw_notebooks = [p for p in catalog if p.category_ids == ["70824"]]
    assert len(raw_notebooks) == 49
    # An independent identity review found a tablet PC in this raw category.
    # Do not convert ancestry into a semantic completeness requirement.
    tablets = [p for p in raw_notebooks if p.name.startswith("Планшетный ПК")]
    assert [v.sku for p in tablets for v in p.variants] == ["492158"]
    expected = {p.product_key for p in raw_notebooks if p.name.startswith("Ноутбук")}
    assert len(expected) == 48
    result = understand(query, catalog)
    assert result.intent == "hardware_category"
    assert scope_keys(result) == expected
    assert not ({p.product_key for p in tablets} & scope_keys(result))
    # Real fixture stand and tablet accessory, not invented negative identities.
    for sku in ("83721", "425491"):
        product = next(p for p in catalog if any(v.sku == sku for v in p.variants))
        assert product.product_key not in scope_keys(result)
    assert all(p.product_type == "электроника" for p in catalog if p.product_key in expected)


@pytest.mark.parametrize("query", ["серверов", "для покупки серверов"])
def test_a2_genuine_workstation_ancestry_is_preserved_and_excluded(catalog, query):
    workstations = [p for p in catalog if any(v.sku in {"535372", "535373"}
                                            for v in p.variants)]
    assert len(workstations) == 2
    result = understand(query, catalog)
    assert result.intent == "hardware_category"
    keys = scope_keys(result)
    assert keys
    for product in workstations:
        assert product.category_path == ["Серверы и опции", "Rack-серверы"]
        assert product.category_ids == ["86563"]
        assert product.name.startswith("Рабочая станция")
        assert product.product_key not in keys
        assert product.variants[0].raw_fields["fields"]["categoryId"] == ["86563"]


@pytest.mark.parametrize("query", ["коммутатор", "коммутаторы", "купить коммутаторы",
                                   "для покупки коммутаторов"])
def test_a1_a2_genuine_switch_positive_and_powerbank_negative(query):
    # Exact source rows copied from the verified full feed; not synthetic inventory.
    switch = Product(
        "url:https://store.softline.ru/d-link/des-1008d-l2b-85372/",
        "Коммутатор D-LINK DES-1008D", category_ids=["85741"],
        category_path=["Сетевое оборудование", "Коммутаторы"], product_type="электроника",
    )
    powerbank = Product(
        "url:https://store.softline.ru/cactus/cs-pbfsda-20000-477408/",
        "Мобильный аккумулятор Cactus CS-PBFSDA-20000 20000mAh 4.5A USB-A/2xUSB-C черный",
        category_ids=["91451"],
        category_path=["Портативные компьютеры", "Внешние аккумуляторы"],
        product_type="электроника",
    )
    for phrase in (query, "купить ноутбуки"):
        result = understand(phrase, [switch, powerbank])
        assert powerbank.product_key not in scope_keys(result)
    assert scope_keys(understand(query, [switch, powerbank])) == {switch.product_key}


def test_a1_a2_storage_source_partition_and_exact_identity_controls(catalog):
    rows = [p for p in catalog if "Системы хранения данных" in p.category_path]
    assert len(rows) == 51
    assert Counter(p.category_path[-1] for p in rows) == {
        "Сетевые хранилища (NAS)": 34,
        "Сетевые системы хранения данных": 9,
        "Опции к системам хранения": 8,
    }
    for sku in ("416748", "542147"):
        product = next(p for p in rows if any(v.sku == sku for v in p.variants))
        result = understand(product.name, catalog)
        assert product.product_key in {entity.get("product_key") for entity in result.entities}
    # The raw rail option remains discoverable but cannot become a notebook or switch.
    rail = next(p for p in rows if any(v.sku == "416748" for v in p.variants))
    assert rail.name == "Опции к системам хранения QNAP Направляющие RAIL-B02"
    for query in ("ноутбук", "коммутатор"):
        assert rail.product_key not in scope_keys(understand(query, catalog))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.feed, args.index)
    raw_output = args.index / "hardware-scope-audit.json"
    raw_output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(markdown(report))
