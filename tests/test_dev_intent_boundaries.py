"""Dev-only diagnostic runner and controls; synthetic rows below are not evaluation labels.

Run the full-catalog audit with ``uv run --offline --no-sync python
tests/test_dev_intent_boundaries.py``. This calls the public interpreter, never rank
or an unmerged implementation. No heldout row is returned by the corpus reader.
"""

import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from search.build import load_products
from search.models import Product
from search.normalize import correct_layout
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_dev(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return [row for row in csv.DictReader(stream) if row["split"] == "dev"]


def audit_rows(rows, products):
    """Keep literal six-way intent equality separate from category relevance."""
    expected, actual, confusion = Counter(), Counter(), Counter()
    mismatches = []
    by_key = {p.product_key: p for p in products}
    for row in rows:
        result = understand(row["query"], products).to_dict()
        expected[row["intent"]] += 1
        actual[result["intent"]] += 1
        confusion[f'{row["intent"]} -> {result["intent"]}'] += 1
        if row["intent"] == result["intent"]:
            continue
        scope_keys = list(dict.fromkeys(
            key for entity in result["entities"]
            for key in ([entity["product_key"]] if "product_key" in entity
                        else entity.get("product_keys", []))
        ))
        mismatches.append({
            **row,
            "actual": result,
            "scope": [{"product_key": key, "name": by_key[key].name,
                       "category_ids": by_key[key].category_ids,
                       "category_path": by_key[key].category_path}
                      for key in scope_keys],
        })
    total = len(rows)
    return {
        "denominator": total, "correct": total - len(mismatches),
        "accuracy": (total - len(mismatches)) / total if total else None,
        "expected_counts": dict(sorted(expected.items())),
        "actual_counts": dict(sorted(actual.items())),
        "confusion": dict(sorted(confusion.items())), "mismatches": mismatches,
    }


def full_report(feed, index, corpus):
    # Verify the owned source independently of metadata before using its index.
    assert sha256(feed) == SOURCE_SHA
    metadata = json.loads((index / "metadata.json").read_text())
    assert metadata["source_sha256"] == SOURCE_SHA
    assert metadata["source_bytes"] == Path(feed).stat().st_size == 291988701
    products = load_products(index)
    assert len(products) == metadata["products"] == 12538
    assert sum(len(p.variants) for p in products) == metadata["variants"] == 136040
    manifest = json.loads((ROOT / "data/eval/manifest.json").read_text())
    assert sha256(corpus) == manifest["csv_sha256"]
    rows = read_dev(corpus)
    assert len(rows) == manifest["split_counts"]["dev"] == 466
    dev_bytes = json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()
    files = [Path("src/search") / name for name in (
        "understand.py", "normalize.py", "knowledge.py", "models.py", "build.py")]
    files += sorted(Path("knowledge").glob("*.yaml"))
    files += [Path("uv.lock"), Path("tests/test_dev_intent_boundaries.py")]
    return {
        "provenance": {
            "code_commit": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "source_sha256": sha256(feed),
            "source_bytes": Path(feed).stat().st_size,
            "index_sha256": {name: sha256(index / name) for name in (
                "products.json", "search.sqlite3", "metadata.json")},
            "corpus_sha256": sha256(corpus),
            "dev_rows_sha256": hashlib.sha256(dev_bytes).hexdigest(),
            "code_sha256": {str(path): sha256(ROOT / path) for path in files},
            "products": len(products), "variants": metadata["variants"],
            "split": "dev",
        },
        **audit_rows(rows, products),
        "synthetic_boundary_probes": synthetic_probes(),
    }


def synthetic_products():
    """Isolated invented identities, never presented as genuine catalog rows."""
    return [
        Product("synthetic:mail", "Acme Messaging Server"),
        Product("synthetic:platform", "Acme Editor для Windows", vendor="Acme"),
        Product("synthetic:layout", "Ребус"),
        Product("synthetic:translit", "Защита"),
        Product("synthetic:mixed", "Почта Mail"),
    ]


def synthetic_probes():
    products = synthetic_products()
    queries = [
        "Acme Messaging Server", "Amce Messaging Server", "Amce Messaging Servre",
        "Acme Editor для Windows", "купить Acme Editor для Windows",
        "ht,ec", correct_layout("ht,ec", "en_to_ru"),
        "zaschita", "zashchita", "gjxnf ьфшд", "Почта Mail",
    ]
    return [{"query": query, "actual": understand(query, products).to_dict()}
            for query in queries]


def test_a1_reader_excludes_heldout_before_interpretation(tmp_path):
    """Synthetic sentinel labels must never reach the diagnostic interpreter."""
    path = tmp_path / "synthetic.csv"
    path.write_text("query,intent,split\nzzqvbb,unknown,dev\nSENTINEL,SECRET,test\n")
    rows = read_dev(path)
    assert rows == [{"query": "zzqvbb", "intent": "unknown", "split": "dev"}]
    assert audit_rows(rows, []) == {
        "denominator": 1, "correct": 1, "accuracy": 1.0,
        "expected_counts": {"unknown": 1}, "actual_counts": {"unknown": 1},
        "confusion": {"unknown -> unknown": 1}, "mismatches": [],
    }


def test_a1_report_retains_exact_mismatch_and_catalog_scope():
    """Deliberately wrong synthetic label tests reporting, not product behaviour."""
    product = Product("synthetic:one", "Unique Test Editor", category_ids=["synthetic"])
    row = {"query": "Unique Test Editor", "intent": "unknown", "split": "dev",
           "expected_category": "synthetic"}
    result = audit_rows([row], [product])
    assert result["denominator"] == 1
    assert result["correct"] == 0
    assert result["expected_counts"] == {"unknown": 1}
    assert result["actual_counts"] == {"product": 1}
    mismatch, = result["mismatches"]
    assert mismatch["query"] == row["query"]
    assert mismatch["expected_category"] == "synthetic"
    assert mismatch["actual"]["intent"] == "product"
    assert mismatch["scope"] == [{"product_key": "synthetic:one",
                                  "name": product.name, "category_ids": ["synthetic"],
                                  "category_path": []}]


@pytest.mark.parametrize("query", ["Unique Test Editor", "купить Unique Test Editor"])
def test_a2_synthetic_named_product_beats_vendor_and_category(query):
    """Named product identity is not inferred from its generic category ancestry."""
    product = Product("synthetic:one", "Unique Test Editor", vendor="Unique",
                      category_path=["Серверы и опции"])
    result = understand(query, [product])
    assert result.intent == "product"
    assert result.entities[0]["product_key"] == product.product_key


@pytest.mark.parametrize(("query", "key"), [
    ("Acme Messaging Server", "synthetic:mail"),
    ("Amce Messaging Servre", "synthetic:mail"),
    ("Acme Editor для Windows", "synthetic:platform"),
    (correct_layout("ht,ec", "en_to_ru"), "synthetic:layout"),
    ("zashchita", "synthetic:translit"),
    ("Почта Mail", "synthetic:mixed"),
])
def test_a2_synthetic_boundary_positive_controls(query, key):
    """Passing controls for defects documented alongside, not assertions of bad behaviour."""
    result = understand(query, synthetic_products())
    assert result.intent == "product"
    assert result.entities[0]["product_key"] == key


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, default=ROOT / "data/feed.xml")
    parser.add_argument("--index", type=Path, default=ROOT / "data/index")
    parser.add_argument("--corpus", type=Path, default=ROOT / "data/eval/queries.csv")
    parser.add_argument("--synthetic-probes", action="store_true")
    args = parser.parse_args()
    report = (synthetic_probes() if args.synthetic_probes else
              full_report(args.feed, args.index, args.corpus))
    print(json.dumps(report,
                     ensure_ascii=False, indent=2))
