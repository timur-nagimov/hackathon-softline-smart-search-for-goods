"""Offline integrity gate for this research report, never imported by the application."""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from xml.etree import ElementTree

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(frozen, findings, sources, evidence_dir=BASE):
    fixture = ROOT / frozen["catalogue"]["fixture_path"]
    assert digest(fixture) == frozen["catalogue"]["fixture_sha256"], "catalogue hash"
    provenance = json.loads((ROOT / frozen["catalogue"]["provenance_path"]).read_text())
    assert provenance["fixture_sha256"] == frozen["catalogue"]["fixture_sha256"]
    assert provenance["source_sha256"] == frozen["catalogue"]["feed_sha256"]
    tree = ElementTree.parse(fixture)
    originals = {o.get("id"): o for o in tree.findall(".//offer")}
    for sku, record in frozen["skus"].items():
        original = originals[sku]
        assert record["attributes"] == original.attrib, "SKU attributes"
        assert record["fields"] == [
            {"tag": c.tag, "attributes": dict(c.attrib), "value": c.text} for c in original
        ], "original SKU fields"
        assert record["product_key"] == "group:" + original.get("group_id")
        assert record["product_name"] == next(
            c.text for c in tree.findall(".//category")
            if c.get("id") == original.get("group_id")
        )
    assert 1 <= len(frozen["pairs"]) <= 3, "bounded pairs"
    assert len(findings["pairs"]) == len(frozen["pairs"]), "pair coverage"
    observed = {}
    for source in sources:
        assert source["id"] not in observed, "duplicate observation"
        observed[source["id"]] = source
        for key in ("url", "final_url"):
            url = urlsplit(source[key])
            assert url.scheme == "https" and url.hostname in {
                "astra.ru", "support.r7-office.ru"
            }, "official source URL"
        timestamp = datetime.fromisoformat(source["observed_at"])
        assert timestamp.tzinfo is not None, "dated observation"
        assert datetime.fromisoformat(frozen["frozen_at"]) < timestamp, "freeze before lookup"
        assert source["http_status"] == 200, "successful observation"
        for key in ("response_sha256", "excerpt_sha256"):
            assert re.fullmatch("[0-9a-f]{64}", source.get(key) or ""), "evidence hash"
        capture = PurePosixPath(source["excerpt_capture"])
        assert capture.parts and not capture.is_absolute() and ".." not in capture.parts
        excerpt_path = evidence_dir / capture
        assert excerpt_path.is_file(), "missing excerpt"
        assert digest(excerpt_path) == source["excerpt_sha256"], "corrupt excerpt"
        assert excerpt_path.read_text().strip(), "empty excerpt"
        assert source["excerpt_spans"], "missing excerpt spans"
        assert excerpt_path.read_text() == "\n[…]\n".join(source["excerpt_spans"]) + "\n"
        assert len(" ".join(source["excerpt_spans"]).split()) <= 25
        raw = ROOT / source["raw_capture"]
        if raw.is_file():
            assert digest(raw) == source["response_sha256"], "corrupt raw response"
    used = set()
    seen = set()
    for pair in findings["pairs"]:
        assert pair["id"] not in seen, "duplicate pair"
        seen.add(pair["id"])
        binding = {key: pair[key] for key in ("id", "source_sku", "target_sku")}
        assert binding in frozen["pairs"], "selected SKU binding"
        assert pair["observations"], "missing observations"
        for ref in pair["observations"]:
            assert ref in observed, "unknown observation"
            used.add(ref)
            assert pair["document_date"] <= observed[ref]["observed_at"][:10]
        assert pair["evidence_kind"] and pair["document_id"]
        assert all(pair["supported_scope"].get(k) for k in (
            "source", "target", "platform", "boundaries"
        )), "document scope"
        conditions = pair["conditions"]
        assert len({c["dimension"] for c in conditions}) == len(conditions)
        for condition in conditions:
            assert condition["catalogue_fields"] and condition["finding"], "field trace"
            assert condition["status"] in {"match", "missing", "conflict"}
        # These frozen SKUs genuinely omit deployed update/kernel/configuration.
        # A report edit cannot remove that limitation or turn a major version into a build.
        kernel = next(c for c in conditions if c["dimension"] ==
                      "source_update_kernel_configuration")
        assert kernel["status"] == "missing", "missing selected source build"
        assert any(c["dimension"].startswith("target_release") and
                   c["status"] == "missing" for c in conditions), "missing target build"
        assert pair["status"] == "unverified", "incomplete scope cannot confirm"
    assert used == set(observed), "unreferenced observation"
    assert findings["recommended_for_certification"] == [], "no complete candidate"


def main():
    frozen = json.loads((BASE / "frozen-candidates.json").read_text())
    findings = json.loads((BASE / "findings.json").read_text())
    sources = json.loads((BASE / "observed-responses.json").read_text())
    validate(frozen, findings, sources)
    for pair in findings["pairs"]:
        missing = sum(c["status"] != "match" for c in pair["conditions"])
        print(f"{pair['id']}: {pair['source_sku']} -> {pair['target_sku']}: "
              f"unverified ({missing} unresolved conditions)")
    print("Recommended for certification: 0; runtime and knowledge curation: none")


if __name__ == "__main__":
    main()
