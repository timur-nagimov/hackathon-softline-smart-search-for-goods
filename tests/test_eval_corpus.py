"""Frozen, independently labeled queries: no dependency on ranking output."""

import csv
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/generate_queries.py"
spec = importlib.util.spec_from_file_location("generate_queries", SCRIPT)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def corpus():
    return list(csv.DictReader(io.StringIO((ROOT / "data/eval/queries.csv").read_text())))


def test_a1_unique_justified_answerable_and_unanswerable():
    rows = corpus()
    assert len(rows) >= 400
    assert len({generator.normalize(r["query"]) for r in rows}) == len(rows)
    assert len({r["query_id"] for r in rows}) == len(rows)
    assert {r["answerable"] for r in rows} == {"true", "false"}
    for row in rows:
        assert all(
            row[f] for f in ("query_id", "query", "intent", "phenomenon", "rationale", "family")
        )
        assert len(row["rationale"]) >= 30
        assert (row["answerable"] == "true") == bool(
            row["expected_product_keys"] or row["expected_category"]
        )


@pytest.mark.parametrize(
    "phenomenon",
    [
        "exact_name",
        "brand",
        "typo",
        "layout",
        "translit",
        "slang",
        "former_name",
        "category",
        "task",
        "nonsense",
        "acceptance",
        "version",
        "term",
        "seats",
    ],
)
def test_a1_required_phenomena(phenomenon):
    assert any(phenomenon in r["phenomenon"].split("|") for r in corpus())


def test_a1_official_and_stress():
    rows = corpus()
    official = {r["query"]: r for r in rows if "official" in r["phenomenon"].split("|")}
    assert len(official) == 10
    expected = {
        "astra linux": "group:121231",
        "Microsoft Office для дома и бизнеса": "group:391338",
        "kaspersky small office security": "group:3761",
        "крипто про csp 5.0": "group:22268",
        "anydesk": "group:306539",
        "сканер-вс": "group:46421",
        "max patrol": "group:437421",
        "365": "group:165034",
    }
    for query, key in expected.items():
        assert official[query]["expected_product_keys"] == key
    assert set(official["кибер бэкап"]["expected_product_keys"].split("|")) == {
        "group:173614",
        "group:173615",
        "group:442025",
        "group:444870",
    }
    assert official["кибер бэкап"]["expected_category"] == "1033"
    assert set(official["мтс"]["expected_product_keys"].split("|")) == {
        "group:414326",
        "group:447242",
        "group:447243",
    }
    stress = {r["query"] for r in rows if "stress" in r["phenomenon"].split("|")}
    assert stress == set(official) | {
        "сервер",
        "ноутбук",
        "антивирус",
        "офис",
        "винда",
        "антивирь",
        "мдаемон",
        "астра линукс",
    }


def test_a1_ac3_and_intent_cases():
    indexed = {r["query"]: r for r in corpus()}
    for query in (
        "антивирь",
        "винда",
        "офис",
        "мдаемон",
        "астра линукс",
        "фыекф дштгч",
        "каспер",
        "крипто про",
        "макс патрол",
        "кибербэкап",
        "анидеск",
        "офис 365",
        "р7 офис",
        "мой офис",
    ):
        row = indexed[query]
        assert "acceptance" in row["phenomenon"].split("|")
        assert row["answerable"] == "true"
    for query in ("сервер", "серверы", "купить сервер"):
        assert indexed[query]["intent"] == "hardware_category"
        assert indexed[query]["expected_category"] == "86563"
    for query in ("ПО для сервера", "windows server", "серверная лицензия", "альт сервер"):
        assert indexed[query]["intent"] in {"software_category", "product"}
    assert indexed["рецепт торта"]["answerable"] == "false"


def test_a2_labels_have_actual_catalog_evidence():
    manifest = json.loads((ROOT / "data/eval/manifest.json").read_text())
    products = {p["key"]: p for p in manifest["product_evidence"]}
    categories = manifest["category_evidence"]
    assert manifest["catalog_source"]["sha256"]
    for row in corpus():
        for key in filter(None, row["expected_product_keys"].split("|")):
            assert key in products
            proof = products[key]
            assert proof["name"] and proof["offer_id"] and proof["vendor"]
            assert proof["offer_url"].startswith("https://store.softline.ru/")
        if row["expected_category"]:
            assert row["expected_category"] in categories
            assert categories[row["expected_category"]]["source"]


def test_a2_family_split_has_no_entity_or_variant_leakage():
    rows = corpus()
    assignments = {}
    products = {}
    for row in rows:
        family = row["family"]
        assert row["split"] == generator.split_for(family)
        assignments.setdefault(family, set()).add(row["split"])
        # Broad category rows may overlap relevance sets, but named entities and
        # generated transformations must not cross the boundary.
        if row["intent"] in {"product", "vendor"}:
            for key in filter(None, row["expected_product_keys"].split("|")):
                products.setdefault(key, set()).add(row["split"])
    assert all(len(values) == 1 for values in assignments.values())
    assert all(len(values) == 1 for values in products.values())
    assert sum(r["split"] == "test" for r in rows) >= 100


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True
    )


def test_a2_byte_identical_regeneration_and_readonly_check(tmp_path):
    assert run("--check").returncode == 0
    result = run("--output-dir", tmp_path, "--freeze")
    assert result.returncode == 0, result.stderr
    for name in ("queries.csv", "manifest.json"):
        assert (tmp_path / name).read_bytes() == (ROOT / "data/eval" / name).read_bytes()
    assert run("--output-dir", tmp_path).returncode == 0
    assert run("--output-dir", tmp_path, "--freeze").returncode != 0
    csv_path = tmp_path / "queries.csv"
    csv_path.write_bytes(csv_path.read_bytes().replace(b"astra linux", b"astra linuz", 1))
    assert run("--output-dir", tmp_path, "--check").returncode != 0


def test_a2_manifest_mutation_detected(tmp_path):
    assert run("--output-dir", tmp_path, "--freeze").returncode == 0
    path = tmp_path / "manifest.json"
    content = json.loads(path.read_text())
    content["test_sha256"] = "0" * 64
    path.write_text(json.dumps(content))
    assert run("--output-dir", tmp_path, "--check").returncode != 0
    assert run("--output-dir", tmp_path).returncode != 0


def test_a2_initial_freeze_hashes_are_pinned_independently():
    # Changing generator and manifest together must still break the original
    # freeze. Any correction needs an explicit version and label audit.
    rows = corpus()
    assert generator.digest(generator.serialize(rows)) == (
        "c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c"
    )
    assert generator.digest(generator.test_bytes(rows)) == (
        "e1415297398aea9b72bd03c638fb8570205844c66ffc3e03dbb9334e04438c63"
    )


def test_a2_wrong_catalog_cannot_validate_frozen_labels(tmp_path):
    # Explicitly synthetic negative input: a genuine label must not be accepted
    # merely because a caller supplies an XML file with a familiar product name.
    path = tmp_path / "unrelated.xml"
    path.write_text(
        '<yml_catalog><shop><categories><category id="999">AnyDesk</category>'
        '</categories><offers><offer id="1" group_id="999">'
        '<vendor>Imaginary test vendor</vendor></offer></offers></shop></yml_catalog>'
    )
    with pytest.raises(AssertionError, match="Missing products"):
        generator.validate_catalog(path)


def test_a2_generated_typos_preserve_numeric_constraints():
    for query, phenomenon in generator.variants("Astra Linux 2024 CSP 5.0 на 10 мест"):
        assert phenomenon in {"typo", "layout", "translit"}
        assert "".join(c for c in query if c.isdigit()) == "20245010"
    assert generator.variants("12345") == []
