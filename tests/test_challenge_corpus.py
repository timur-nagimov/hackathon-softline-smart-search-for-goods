"""Supplemental freeze contracts, checked without importing or calling ranking."""

import csv
import hashlib
import io
import json
import re
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/generate_challenge_queries.py"
GEN = runpy.run_path(str(SCRIPT))
EVAL = ROOT / "data/eval"
PINNED = {
    "challenge.csv": "391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac",
    "challenge_manifest.json": "3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f",
    "label_audit.json": "e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d",
    "queries.csv": "c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c",
    "manifest.json": "fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3",
}


def rows(name="challenge.csv"):
    return list(csv.DictReader(io.StringIO((EVAL / name).read_text())))


def manifest():
    return json.loads((EVAL / "challenge_manifest.json").read_text())


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True
    )


def test_a1_unique_novel_justified_and_same_schema():
    challenge = rows()
    original = rows("queries.csv")
    assert len(challenge) >= 60
    assert tuple(challenge[0]) == tuple(original[0])
    normalize = GEN["normalize"]
    assert len({normalize(r["query"]) for r in challenge}) == len(challenge)
    assert len({r["query_id"] for r in challenge}) == len(challenge)
    assert not {normalize(r["query"]) for r in challenge} & {
        normalize(r["query"]) for r in original
    }
    assert {r["split"] for r in challenge} == {"test"}
    for row in challenge:
        assert row["family"] and len(row["rationale"]) >= 30
        assert row["intent"] in {"product", "vendor", "unknown"}
        assert (row["answerable"] == "true") == bool(row["expected_product_keys"])
    counts = Counter(t for r in challenge for t in r["phenomenon"].split("|"))
    for tag in ("alias", "former_name", "version", "year", "term", "users", "devices"):
        assert counts[tag] >= 5, (tag, counts[tag])
    assert counts["ambiguous"] >= 5


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("  Ёлка—CSP  5.0! ", "елка csp 5 0"),
        ("ＡｎｙＤｅｓｋ", "anydesk"),
        ("Webinar.ru", "webinar ru"),
    ],
)
def test_a1_normalization_handles_more_than_original_examples(query, expected):
    assert GEN["normalize"](query) == expected


def test_a1_byte_identical_regeneration_and_refusal_to_overwrite(tmp_path):
    assert run("--check").returncode == 0
    result = run("--freeze", "--output-dir", tmp_path)
    assert result.returncode == 0, result.stderr
    for name in PINNED.keys() - {"queries.csv", "manifest.json"}:
        assert (tmp_path / name).read_bytes() == (EVAL / name).read_bytes()
    assert run("--output-dir", tmp_path).returncode == 0
    assert run("--freeze", "--output-dir", tmp_path).returncode != 0
    path = tmp_path / "challenge.csv"
    path.write_bytes(path.read_bytes().replace(b"product", b"vendor", 1))
    assert run("--check", "--output-dir", tmp_path).returncode != 0
    assert run("--output-dir", tmp_path).returncode != 0
    assert run("--check", "--freeze", "--output-dir", tmp_path).returncode != 0


@pytest.mark.parametrize("artifact", ["challenge_manifest.json", "label_audit.json"])
def test_a2_manifest_and_audit_tampering_rejected(tmp_path, artifact):
    assert run("--freeze", "--output-dir", tmp_path).returncode == 0
    path = tmp_path / artifact
    content = json.loads(path.read_text())
    content["version"] = 999
    path.write_text(json.dumps(content))
    assert run("--check", "--output-dir", tmp_path).returncode != 0
    assert run("--output-dir", tmp_path).returncode != 0


def test_a2_independent_pins_and_source_hashes():
    digest = lambda data: hashlib.sha256(data).hexdigest()  # noqa: E731
    for name, pin in PINNED.items():
        assert digest((EVAL / name).read_bytes()) == pin
    m = manifest()
    assert m["csv_sha256"] == PINNED["challenge.csv"]
    assert m["label_audit_sha256"] == PINNED["label_audit.json"]
    for name, pin in m["source_sha256"].items():
        assert digest((ROOT / name).read_bytes()) == pin
    assert m["row_count"] == len(rows())
    assert "Supplemental" in m["measurement_policy"]
    assert "original v1 test headline" in m["measurement_policy"]
    assert "overlapping entities" in m["limitations"]
    assert "No silent corrections" in m["change_policy"]
    # The generation entry point must remain independent of retrieval.
    source = SCRIPT.read_text()
    assert "import search" not in source and "search.rank" not in source


def test_a2_every_label_has_real_source_witness_and_scoped_constraints():
    tree = ET.parse(ROOT / "tests/fixtures/feed_sample.xml")
    offers = {o.get("id"): o for o in tree.findall(".//offer")}
    categories = {c.get("id"): c.text for c in tree.findall(".//category")}
    evidence = manifest()["evidence"]
    for row in rows():
        proofs = evidence[row["query_id"]]
        for p in proofs:
            actual = offers[p["sku"]]
            assert actual.get("group_id") == p["group_id"]
            assert categories[p["group_id"]] == p["product_name"]
            for field in ("name", "vendor", "url"):
                assert actual.findtext(field) == p[field]
            assert p["params"] == [
                {"name": e.get("name"), "value": e.text, "unit": e.get("unit")}
                for e in actual.findall("param")
            ]
        if row["answerable"] == "false":
            assert row["intent"] == "unknown" and not row["expected_category"]
            assert "no_answer" in row["phenomenon"]
            continue
        assert set(row["expected_product_keys"].split("|")) == {
            "group:" + p["group_id"] for p in proofs
        }
        query = row["query"]
        p = proofs[0]

        # Repeated source parameters can describe licence ranges. Preserve every
        # value; collapsing to a dict would discard the witnessed first value.
        def values(field, proof=p):
            return [e["value"] for e in proof["params"] if e["name"] == field]

        tags = row["phenomenon"].split("|")
        if "version" in tags:
            version = re.search(r"версия (\d+\.\d+)", query)[1]
            assert "версии " + version in p["name"]
            if "на сервере" in query:
                assert "на сервере" in p["name"]
            if "на рабочем месте" in query:
                assert "рабочем" in p["name"]
        if "year" in tags:
            year = re.search(r"выпуск (\d+)", query)[1]
            assert year in p["name"] or year in p["product_name"]
        if "term" in tags:
            count = re.search(r"на (\d+) месяцев", query)[1]
            assert count + " мес." in values("Срок действия")
        for tag, field, word in [
            ("users", "К-во пользователей до", "пользователей"),
            ("devices", "К-во узлов", "устройств"),
        ]:
            if tag in tags:
                count = re.search(r"на (\d+) " + word, query)[1]
                assert count in values(field)
        if "former_name" in tags:
            assert row["intent"] == "vendor"
            assert {p["vendor"] for p in proofs} == {"МТС Линк"}


def test_a2_explicit_versioned_intent_audit_keeps_original_values():
    audit = json.loads((EVAL / "label_audit.json").read_text())
    original = {r["query_id"]: r for r in rows("queries.csv")}
    assert audit["version"] == 1
    assert audit["original_csv_sha256"] == PINNED["queries.csv"]
    assert len(audit["corrections"]) == 3
    assert {e["query"] for e in audit["corrections"].values()} == {
        "МТС Линк",
        "Webinar",
        "Webinar.ru",
    }
    assert "raw v1 scores" in audit["policy"]
    assert "separately" in audit["policy"]
    for qid, correction in audit["corrections"].items():
        assert correction["original"] == original[qid]
        assert correction["proposed"] == {**original[qid], "intent": "vendor"}
        assert correction["rationale"] and audit["sources"]
    mts = next(r for r in original.values() if r["query"] == "мтс")
    assert mts["intent"] == "vendor"
    for correction in audit["corrections"].values():
        assert correction["proposed"]["expected_product_keys"] == mts["expected_product_keys"]
