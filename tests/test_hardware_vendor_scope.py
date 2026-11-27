"""Explicit hardware vendors through public search; novel catalogues are synthetic."""

from pathlib import Path

import pytest
import yaml

from search.build import build_index, load_products
from search.models import Product, Variant
from search.rank import search
from search.understand import understand

# ('сервер', 'DEPO') model families, read from the fixture's raw offers. Within a group
# every offer has the same <name>, <vendor>DEPO</vendor>, <categoryId> and
# <param name="Серия сервера">; only the CPU configuration differs (T-1244).
DEPO_SERVER_FAMILIES = [
    # 438239/438240/438241: <name>Rack-сервер DEPO Storm 3470S2A</name>, Серия сервера Storm
    {"url:https://store.softline.ru/depo/3470s2a-1-438239/",
     "url:https://store.softline.ru/depo/3470s2a-2-438240/",
     "url:https://store.softline.ru/depo/3470s2a-3-438241/"},
    # 467607/467608/467609: <name>Rack-сервер DEPO Storm 3470E2A</name>, Серия сервера Storm
    {"url:https://store.softline.ru/depo/3470e2a-6-467607/",
     "url:https://store.softline.ru/depo/3470e2a-7-467608/",
     "url:https://store.softline.ru/depo/3470e2a-8-467609/"},
    # 467610/528225: <name>Rack-сервер DEPO Storm 3470Z1A</name>, Серия сервера Storm
    {"url:https://store.softline.ru/depo/3470z1a-4-467610/",
     "url:https://store.softline.ru/depo/depo-storm-3470z1a-528225/"},
    # 528223: <name>Rack-сервер DEPO Storm 3470U1A</name>, Серия сервера Storm
    {"url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/"},
    # 528224: <name>Rack-сервер DEPO Storm 3470G2A</name>, Серия сервера Storm
    {"url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/"},
    # 531625: <name>Микросервер DEPO Stream 1040C2X</name>, Серия сервера Stream
    {"url:https://store.softline.ru/depo/"
     "1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/"},
]


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("hardware-vendor")
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(params=[False, True], ids=["memory", "sqlite"])
def entry(request, genuine):
    products, index = genuine
    return products, index if request.param else None


@pytest.mark.parametrize("query", ["сервер Dell", "Dell сервер", "купить сервер DELL"])
def test_a1_genuine_absent_dell_server_keeps_honest_four_cards(entry, query):
    products, index = entry
    assert any(p.vendor == "Dell Technologies" for p in products)
    assert not any(p.vendor == "Dell Technologies" and p.name.startswith("Сервер")
                   for p in products)
    response = search(query, products, index)
    assert response["understanding"]["intent"] == "hardware_category"
    categories = response["understanding"]["entities"]
    assert categories and all(e["vendor"] == "Dell Technologies" for e in categories)
    assert all(e["product_keys"] == [] for e in categories)
    assert response["relevant_count"] == 0
    assert len({c["product_key"] for c in response["results"]}) >= 4
    by_key = {p.product_key: p for p in products}
    for card in response["results"]:
        assert card["product_key"] in by_key
        assert not card["relevant"]
        assert card["section"] == "Популярное в категории"
        assert "не подтверждено" in card["explanation"]
        assert card["score_components"]["identity"] == 0
        assert card["score_components"]["intent"] == 0
        assert card["selected_sku"] in {v.sku for v in by_key[card["product_key"]].variants}


@pytest.mark.parametrize(("category", "vendor", "source_vendor", "prefix"), [
    ("сервер", "DEPO", "DEPO", ("Rack-сервер", "Микросервер")),
    ("сервер", "INFERIT", "Инферит", ("Сервер INFERIT",)),
    ("сервер", "Инферит", "Инферит", ("Сервер INFERIT",)),
    ("ноутбук", "Lenovo", "Lenovo", ("Ноутбук",)),
    ("ноутбук", "ASUS", "ASUS", ("Ноутбук",)),
    ("коммутатор", "D-Link", "D-Link", ("Коммутатор",)),
    ("коммутатор", "DLink", "D-Link", ("Коммутатор",)),
])
@pytest.mark.parametrize("order", ["{category} {vendor}", "{vendor} {category}",
                                   "купить {category} {vendor}"])
def test_a2_genuine_vendor_category_intersection(entry, category, vendor, source_vendor,
                                                prefix, order):
    products, index = entry
    expected = {p.product_key for p in products
                if p.vendor.casefold() == source_vendor.casefold()
                and p.product_type == "электроника" and p.name.startswith(prefix)}
    response = search(order.format(category=category, vendor=vendor), products, index, limit=100)
    assert response["understanding"]["intent"] == "hardware_category"
    entities = response["understanding"]["entities"]
    assert entities and all(e["kind"] == "category" for e in entities)
    assert {k for e in entities for k in e["product_keys"]} == expected
    relevant = {c["product_key"] for c in response["results"] if c["relevant"]}
    if (category, source_vendor) == ("сервер", "DEPO"):
        # Configurations of one model collapse to a single relevant card per family.
        assert set().union(*DEPO_SERVER_FAMILIES) == expected
        assert relevant <= expected
        assert [len(relevant & family) for family in DEPO_SERVER_FAMILIES] == [1] * 6
        assert response["relevant_count"] == len(DEPO_SERVER_FAMILIES)
    else:
        assert relevant == expected
        assert response["relevant_count"] == len(expected)
    assert len(response["results"]) >= 4
    for card in response["results"]:
        assert card["relevant"] == (card["product_key"] in expected)
        if not card["relevant"]:
            assert card["section"] == "Популярное в категории"


def test_a2_genuine_canonical_software_vendor_scope_remains_valid(entry):
    products, index = entry
    response = search("Windows Server", products, index)
    assert response["understanding"]["intent"] == "software_category"
    assert response["relevant_count"] == 4
    by_key = {p.product_key: p for p in products}
    for card in response["results"][:4]:
        assert card["relevant"]
        assert by_key[card["product_key"]].vendor == "Microsoft Corporation"
        assert by_key[card["product_key"]].product_type == "софт"


@pytest.fixture
def synthetic(tmp_path):
    """Synthetic vendor spellings/aliases, unrelated inventory and misleading mentions."""
    from search import project_path

    category = yaml.safe_load(project_path("knowledge/intents.yaml").read_text())["entries"][3]
    alias = {**category, "id": "synthetic-alias", "source": "North Star",
             "target": "vendor:Acme", "scope": "Synthetic vendor alias test only",
             "verified_by": "synthetic-test"}
    alias.pop("product_type")
    (tmp_path / "intents.yaml").write_text(yaml.safe_dump({
        "schema_version": 1, "entries": [category, alias],
    }))
    products = []
    for key, name, vendor, vendor_url, kind in [
        ("server", "Сервер Acme R1", "ООО Acme Corporation", "https://example.test/acme/",
         "электроника"),
        ("other", "Сервер AcmePlus R2", "AcmePlus", "https://example.test/acme/", "электроника"),
        ("incidental", "Сервер Unrelated R3 для Acme", "Unrelated", None, "электроника"),
        ("parts", "Шасси для сервера Acme", "ООО Acme Corporation", None, "электроника"),
        ("support", "Поддержка сервера Acme", "ООО Acme Corporation", None, "услуга"),
        ("software", "Сервер Acme Software", "ООО Acme Corporation", None, "софт"),
        ("notebook", "Ноутбук Acme", "ООО Acme Corporation", None, "электроника"),
    ]:
        products.append(Product(
            f"synthetic:{key}", name, vendor=vendor, vendor_url=vendor_url, product_type=kind,
            category_path=["Серверы и опции", "Rack-серверы"],
            description="Synthetic compatibility mention Acme",
            variants=[Variant(f"synthetic:{key}", name, f"https://example.test/{key}")],
        ))
    return products, tmp_path


@pytest.mark.parametrize("vendor", ["Acme", "ООО Acme Corporation", "North Star", "AcmePlus"])
@pytest.mark.parametrize("order", ["сервер {vendor}", "{vendor} сервер"])
def test_a2_synthetic_alias_legal_form_boundary_and_incidental_controls(synthetic, vendor, order):
    products, knowledge = synthetic
    response = search(order.format(vendor=vendor), products, knowledge_dir=knowledge)
    expected = "synthetic:other" if vendor == "AcmePlus" else "synthetic:server"
    assert {c["product_key"] for c in response["results"] if c["relevant"]} == {expected}
    assert response["relevant_count"] == 1
    assert response["understanding"]["intent"] == "hardware_category"
    assert len(response["results"]) >= 4
    assert all(c["section"] == "Популярное в категории"
               for c in response["results"] if not c["relevant"])
    if vendor == "North Star":
        assert any(s["from"] == "North Star" for s in response["understanding"]["sources"])


def test_a2_synthetic_exact_model_wins_and_responses_remain_isolated(synthetic):
    products, knowledge = synthetic
    before = [p.to_dict() for p in products]
    exact = search("Сервер Acme R1", products, knowledge_dir=knowledge)
    assert exact["understanding"]["intent"] == "product"
    assert exact["results"][0]["product_key"] == "synthetic:server"
    expected = understand("сервер Acme", products, knowledge).to_dict()
    changed = understand("сервер Acme", products, knowledge)
    changed.entities[0]["product_keys"].append("synthetic:other")
    assert understand("сервер Acme", products, knowledge).to_dict() == expected
    assert [p.to_dict() for p in products] == before


def test_a2_synthetic_category_word_inside_vendor_is_not_an_independent_request(synthetic):
    products, knowledge = synthetic
    web = Product("synthetic:web", "WebServer Service", vendor="WebServer",
                  variants=[Variant("synthetic:web", "WebServer Service", "https://example.test/w")])
    products = [*products, web]
    for query in ("web server support", "support webserver",
                  "rd web server security suite base price"):
        response = search(query, products, knowledge_dir=knowledge)
        assert response["understanding"]["intent"] == "vendor"
        assert {c["product_key"] for c in response["results"] if c["relevant"]} == {web.product_key}
    response = search("сервер WebServer", products, knowledge_dir=knowledge)
    assert response["understanding"]["intent"] == "hardware_category"
    assert response["relevant_count"] == 0


def test_a2_rank_validates_vendor_binding_before_fts_relevance(synthetic, monkeypatch, tmp_path):
    import sqlite3

    import search.rank as rank
    from search.models import QueryUnderstanding

    products, knowledge = synthetic
    monkeypatch.setattr(rank, "understand", lambda *args: QueryUnderstanding(
        "сервер acme", "hardware_category", entities=[{
            "kind": "category", "semantic_category": "servers", "product_type": "электроника",
            "vendor": "ООО Acme Corporation", "matched": "сервер",
            "product_keys": ["synthetic:server", "synthetic:other", "synthetic:software"],
        }],
    ))
    with sqlite3.connect(tmp_path / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description)")
        for product in products:
            db.execute("INSERT INTO products_fts VALUES (?,?,?,?,?,?)",
                       (product.product_key, "сервер acme", product.vendor, "", "", ""))
    for index in (None, tmp_path):
        response = rank.search("сервер Acme", products, index, knowledge)
        assert {c["product_key"] for c in response["results"] if c["relevant"]} == {
            "synthetic:server"}


def full_catalog_audit(root):
    """Opt-in genuine-source oracle and lossless paired DEV capture, never rewrites labels."""
    import csv
    import gzip
    import hashlib
    import importlib.util
    import json
    import os
    import subprocess

    from lxml import etree

    from search.metrics import evaluate

    assert os.environ.get("PYTHONHASHSEED") == "0"

    def digest(path):
        with Path(path).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    expected = json.loads((root / "expected.json").read_text())
    assert expected["feed.xml"] == (
        "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148")
    assert {name: digest(root / name) for name in expected} == expected
    assert all(not (root / name).is_symlink() for name in expected)
    inputs = subprocess.check_output([
        "git", "ls-files", "src/search", "knowledge", "data/eval", "uv.lock", __file__,
    ], text=True).splitlines()
    inputs_before = {name: digest(name) for name in inputs}
    products = load_products(root / "index")
    assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
    by_sku = {v.sku: (p, v) for p in products for v in p.variants}
    raw = {"offers": 0, "dell": [], "rack_micro": []}
    for _, node in etree.iterparse(root / "feed.xml", events=("end",), tag="offer"):
        raw["offers"] += 1
        vendor = node.findtext("vendor") or ""
        category_id = node.findtext("categoryId")
        if vendor == "Dell Technologies" or category_id in {"86563", "87268"}:
            row = {"sku": node.get("id"), "name": node.findtext("name"), "vendor": vendor,
                   "url": node.findtext("url"), "category_id": category_id,
                   "params": [{"name": p.get("name"), "value": p.text, "unit": p.get("unit")}
                              for p in node.findall("param")]}
            product, variant = by_sku[row["sku"]]
            assert (variant.name, product.raw_fields["vendor"], variant.url) == (
                row["name"], row["vendor"], row["url"])
            if vendor == "Dell Technologies":
                raw["dell"].append(row)
            if category_id in {"86563", "87268"}:
                raw["rack_micro"].append(row)
        node.clear()
        while node.getprevious() is not None:
            del node.getparent()[0]
    assert raw["offers"] == 136040
    assert len(raw["dell"]) == 33 and len(raw["rack_micro"]) == 22
    assert not any(row["vendor"] == "Dell Technologies" for row in raw["rack_micro"])
    (root / "source-witness.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2))

    def module(name):
        spec = importlib.util.spec_from_file_location(name, root / f"{name}.py")
        result = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(result)
        return result

    baseline = module("before_rank")
    baseline.understand = module("before_understand").understand
    controls = []
    for category, vendor, source_vendor, prefix in [
        ("сервер", "Dell", "Dell Technologies", ("Rack-сервер", "Микросервер", "Сервер INFERIT")),
        ("сервер", "DEPO", "DEPO", ("Rack-сервер", "Микросервер")),
        ("сервер", "INFERIT", "Инферит", ("Сервер INFERIT",)),
        ("сервер", "Инферит", "Инферит", ("Сервер INFERIT",)),
        ("ноутбук", "Lenovo", "LENOVO", ("Ноутбук",)),
        ("ноутбук", "ASUS", "ASUS", ("Ноутбук",)),
        ("коммутатор", "D-Link", "D-LINK", ("Коммутатор",)),
        ("коммутатор", "DLink", "D-LINK", ("Коммутатор",)),
    ]:
        wanted = {p.product_key for p in products if p.vendor == source_vendor
                  and p.product_type == "электроника" and p.name.startswith(prefix)}
        queries = (f"{category} {vendor}", f"{vendor} {category}", f"купить {category} {vendor}")
        for query in queries:
            for index in (None, root / "index"):
                response = search(query, products, index, limit=max(4, len(wanted)))
                assert response["understanding"]["intent"] == "hardware_category", query
                actual = {c["product_key"] for c in response["results"] if c["relevant"]}
                assert actual == wanted, query
                assert response["relevant_count"] == len(wanted)
                assert len({c["product_key"] for c in response["results"]}) >= 4
                assert all(c["section"] == "Популярное в категории" for c in response["results"]
                           if not c["relevant"])
                controls.append({"query": query, "backend": "sqlite" if index else "memory",
                                 "expected_keys": sorted(wanted), "response": response})
        print(f"source control {category} {vendor}: {len(wanted)} matching products", flush=True)
    (root / "controls.json").write_text(json.dumps(controls, ensure_ascii=False))
    with Path("data/eval/queries.csv").open() as stream:
        rows = [row for row in csv.DictReader(stream) if row["split"] == "dev"]
    assert len(rows) == 466
    paths = {arm: root / f"{arm}-dev.jsonl.gz" for arm in ("before", "after")}
    rankings = {arm: {} for arm in paths}
    changes = []
    with (gzip.open(paths["before"], "wt") as before_file,
          gzip.open(paths["after"], "wt") as after_file):
        for number, row in enumerate(rows, 1):
            responses = {"before": baseline.search(row["query"], products, root / "index"),
                         "after": search(row["query"], products, root / "index")}
            for arm, stream in (("before", before_file), ("after", after_file)):
                stream.write(json.dumps({"query_id": row["query_id"], "response": responses[arm]},
                                        ensure_ascii=False, allow_nan=False) + "\n")
                rankings[arm][row["query_id"]] = {
                    "understanding": responses[arm]["understanding"],
                    "results": [{k: c[k] for k in ("product_key", "relevant", "category_ids")}
                                for c in responses[arm]["results"]],
                }
            if responses["before"] != responses["after"]:
                fields = [k for k in responses["before"]
                          if responses["before"][k] != responses["after"][k]]
                changes.append({"query_id": row["query_id"], "query": row["query"],
                                "changed_fields": fields})
            if number % 25 == 0:
                print(f"paired complete DEV responses {number}/466", flush=True)
    # Independently read the durable bodies back; compare every field, not a card projection.
    with gzip.open(paths["before"], "rt") as left, gzip.open(paths["after"], "rt") as right:
        pairs = list(zip(left, right, strict=True))
    assert len(pairs) == 466
    assert sum(json.loads(a) != json.loads(b) for a, b in pairs) == len(changes)
    catalogue = {p.product_key: {"category_ids": p.category_ids, "category_path": p.category_path}
                 for p in products}
    metrics = {arm: evaluate(rows, ranking, products=catalogue)["aggregate"]
               for arm, ranking in rankings.items()}
    assert {name: digest(name) for name in inputs} == inputs_before
    assert {name: digest(root / name) for name in expected} == expected
    report = {"status": "complete", "seed": 0, "dev_count": len(rows), "changes": changes,
              "metrics": metrics, "source": expected, "inputs": inputs_before,
              "baseline": {name: digest(root / f"before_{name}.py")
                           for name in ("understand", "rank")},
              "artifacts": {path.name: digest(path) for path in [
                  *paths.values(), root / "source-witness.json", root / "controls.json"]}}
    (root / "comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({"changed": changes, "metrics": metrics}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=full_catalog_audit.__doc__)
    parser.add_argument("--full-catalog-root", type=Path, required=True)
    full_catalog_audit(parser.parse_args().full_catalog_root)
