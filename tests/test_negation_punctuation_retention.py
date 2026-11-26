"""Tiny synthetic preparation for corrected punctuation evidence retention."""

import gzip
import hashlib
import json
import runpy
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

READER = Path(__file__).resolve().parents[1] / "docs/negation-punctuation-evidence/pairs.py"
RECEIPT = READER.with_name("receipt.py")
VERIFIER = READER.with_name("verify.py")


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def write_rows(directory, arm, rows):
    (directory / f"{arm}-dev.jsonl.gz").write_bytes(
        gzip.compress(b"".join(encode(row) + b"\n" for row in rows), mtime=0))


@pytest.fixture
def miniature(tmp_path):
    # Synthetic, deliberately different below SKU identity and ranking fields.
    before = [{"query_id": f"novel-{i}", "response": {
        "query": f"AnyDesk без Neutral, {i}",
        "results": [{"product_key": "mock:allowed", "variants": [{
            "sku": "mock:sku", "currency": "RUR", "params": [
                {"name": "повтор", "value": "первый"},
                {"name": "повтор", "value": "второй"}]}]}],
        "evidence": {"source": None, "unknown_future_field": [False, 0, ""]}}}
        for i in range(3)]
    after = deepcopy(before)
    after[0]["response"]["evidence"]["source"] = "synthetic"
    after[2]["response"]["results"][0]["variants"][0]["params"].reverse()
    report = {"response_sha256": [
        {"query_id": left["query_id"], "before": digest(left["response"]),
         "after": digest(right["response"])}
        for left, right in zip(before, after, strict=True)],
        "changes": [{"query_id": before[i]["query_id"], "before": before[i]["response"],
                     "after": after[i]["response"]} for i in (0, 2)]}
    for arm, rows in (("before", before), ("after", after)):
        write_rows(tmp_path, arm, rows)
    return tmp_path, report, before, after


def test_a2_changed_miniature_preserves_complete_both_arms(miniature):
    directory, report, before, after = miniature
    pairs = []
    reader = runpy.run_path(str(READER))["read_pairs"]
    assert reader(directory, report, lambda *pair: pairs.append(pair)) == (
        3, ["novel-0", "novel-2"])
    assert pairs == [(left["query_id"], left["response"], right["response"])
                     for left, right in zip(before, after, strict=True)]


def test_a2_changed_miniature_accepts_original_hash_change_schema(miniature):
    directory, report, _, _ = miniature
    for change in report["changes"]:
        for arm in ("before", "after"):
            change[arm] = digest(change[arm])
    assert runpy.run_path(str(READER))["read_pairs"](directory, report) == (
        3, ["novel-0", "novel-2"])


@pytest.mark.parametrize("kind", ["vendor", "product", "category"])
def test_a1_control_checker_rejects_excluded_cards(kind):
    target = "synthetic-forbidden"
    exclusion = {"kind": kind, "target": (
        {"product_keys": [target]} if kind == "category" else target)}
    response = {"query": "synthetic query", "understanding": {
        "constraints": {"excluded_entities": [exclusion]}}, "results": [
            {"product_key": target if i == 0 else f"mock:{i}", "vendor": target,
             "constraint_status": {}} for i in range(4)]}
    row = {"backend": "memory", "query": response["query"],
           "before": response, "after": response}
    with pytest.raises(ValueError, match="excluded card"):
        runpy.run_path(str(VERIFIER))["check_controls"]([row] * 32)


@pytest.fixture(scope="module")
def retained_result(tmp_path_factory):
    # An ordinary detached package copy exercises the public standalone entry point.
    import shutil

    root = tmp_path_factory.mktemp("punctuation-detached")
    exported = root / "bundle"
    shutil.copytree(READER.parent, exported, ignore=shutil.ignore_patterns("__pycache__"))
    unrelated = root / "unrelated"
    unrelated.mkdir()
    done = subprocess.run([sys.executable, "-B", "-E", "-S", str(exported / "verify.py")],
                          cwd=unrelated, capture_output=True, text=True, timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_a1_complete_retained_official_evaluations_and_source_controls(retained_result):
    assert retained_result["pairs"] == 466
    assert retained_result["controls"] == 32
    assert retained_result["changed_ids"] == []
    assert retained_result["capture_revision"] == "b63759f52a5dcf0e739c11dd7df49e20fe2ec1fc"
    assert retained_result["baseline"] == "2405300"
    assert retained_result["production_revision"] == "a7d2510"
    assert retained_result["heldout_claim"] is False


def test_a2_retained_size_receipt_and_historical_originals():
    root = READER.parent
    assert sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) < 50 * 2**20
    manifest = json.loads((root / "manifest.json").read_bytes())
    receipt = json.loads((root / "receipt.json").read_bytes())
    assert receipt["bytes"] == 35770752
    assert len(receipt["files"]) == 9
    assert manifest["historical_originals"] == json.loads(
        (root / "historical-readback.json").read_bytes())
    transport = root.parent / "negation-transfer"
    inventory = json.loads((transport / "manifest.json").read_bytes())
    for record in inventory["files"]:
        path = transport / record["blob_path"]
        assert {"bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} == (
                    manifest["historical_originals"][record["original_path"]])


@pytest.mark.parametrize("arm", ["before", "after"])
@pytest.mark.parametrize("fault", ["corruption", "truncation", "missing", "extra", "duplicate",
                                   "order", "missing_change", "extra_change", "wrong_change"])
def test_a2_rejects_damaged_streams_and_change_inventory(miniature, arm, fault):
    directory, report, before, after = miniature
    rows = before if arm == "before" else after
    path = directory / f"{arm}-dev.jsonl.gz"
    if fault == "truncation":
        path.write_bytes(path.read_bytes()[:-7])
    elif fault == "missing_change":
        report["changes"].pop()
    elif fault == "extra_change":
        report["changes"].append({"query_id": "extra"})
    elif fault == "wrong_change":
        report["changes"][0]["after"] = before[0]["response"]
    else:
        if fault == "corruption":
            rows[1]["response"]["evidence"]["source"] = "tampered"
        elif fault == "missing":
            rows.pop()
        elif fault == "extra":
            rows.append(rows[0])
        elif fault == "duplicate":
            rows[1]["query_id"] = rows[0]["query_id"]
        elif fault == "order":
            rows.reverse()
        write_rows(directory, arm, rows)
    with pytest.raises(ValueError):
        runpy.run_path(str(READER))["read_pairs"](directory, report)


def test_a1_reader_has_no_checkout_or_cwd_dependency(miniature, tmp_path):
    directory, report, _, _ = miniature
    exported = tmp_path / "detached"
    exported.mkdir()
    (exported / "pairs.py").write_bytes(READER.read_bytes())
    (directory / "comparison.json").write_bytes(encode(report))
    done = subprocess.run([sys.executable, "-B", "-E", "-S", "-c",
        "import json,runpy,sys; from pathlib import Path; "
        "reader=runpy.run_path(sys.argv[1])['read_pairs']; "
        "root=Path(sys.argv[2]); "
        "print(reader(root,json.loads((root/'comparison.json').read_bytes())))",
        str(exported / "pairs.py"), str(directory)],
        cwd=exported, capture_output=True, text=True, timeout=10)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "(3, ['novel-0', 'novel-2'])"


def test_a2_receipt_is_ordinary_independent_readback_and_keeps_sources(tmp_path):
    receipt = runpy.run_path(str(RECEIPT))
    original = tmp_path / "transport.blob"
    original.write_bytes(b"synthetic closed original\x00\xff")
    expected = {"before-dev.jsonl.gz": receipt["metadata"](original)}
    consumer = tmp_path / "consumer"
    assert receipt["receive"]({"before-dev.jsonl.gz": original}, consumer, expected) == expected
    copied = consumer / "before-dev.jsonl.gz"
    assert not copied.is_symlink()
    assert not copied.samefile(original)
    assert original.read_bytes() == copied.read_bytes()


@pytest.mark.parametrize("fault", ["size", "sha", "missing", "extra", "symlink",
                                   "existing", "too_large", "traversal"])
def test_a2_receipt_rejects_invalid_inventory_before_copying(tmp_path, fault):
    receipt = runpy.run_path(str(RECEIPT))
    original = tmp_path / "transport.blob"
    original.write_bytes(b"synthetic original")
    sources = {"original.json": original}
    expected = {"original.json": receipt["metadata"](original)}
    consumer = tmp_path / "consumer"
    if fault == "size":
        expected["original.json"]["bytes"] += 1
    elif fault == "sha":
        expected["original.json"]["sha256"] = "0" * 64
    elif fault == "missing":
        sources.clear()
    elif fault == "extra":
        sources["extra"] = original
    elif fault == "symlink":
        link = tmp_path / "link.blob"
        link.symlink_to(original)
        sources["original.json"] = link
    elif fault == "existing":
        consumer.mkdir()
        (consumer / "original.json").hardlink_to(original)
    elif fault == "too_large":
        expected["original.json"]["bytes"] = 50 * 2**20 + 1
    elif fault == "traversal":
        sources["../escape"] = sources.pop("original.json")
        expected["../escape"] = expected.pop("original.json")
    with pytest.raises(ValueError):
        receipt["receive"](sources, consumer, expected)
    assert original.read_bytes() == b"synthetic original"
    assert not consumer.exists() or fault == "existing"
