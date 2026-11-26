"""Independent standalone-document audit; every input is explicitly synthetic."""

import hashlib
import json
import subprocess
import sys
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote

import pytest

from search.models import Product, Variant

SECTIONS = ("catalog", "queries", "failures", "recommendations", "financial")
LABELS = ("Архив\u00a0№７ — 東京 🧭", "Cafe\u0301 / Café", "مستند — शाखा")
EVIDENCE_IDS = ("снимок:東京/№７", "preuve:Cafe\u0301", "دليل:🧭")


class Document(HTMLParser):
    """Collect identifiers, references and decoded text without a browser or lxml."""

    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.references = []
        self.sections = []
        self.text = []
        self.pre_blocks = []
        self._pre = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "section":
            self.sections.append(attrs.get("id"))
        for name in ("href", "xlink:href"):
            value = attrs.get(name, "")
            if value.startswith("#"):
                self.references.append(unquote(value[1:]))
        for name in ("aria-labelledby", "aria-describedby", "headers", "for"):
            self.references.extend(attrs.get(name, "").split())
        if tag == "pre":
            assert self._pre is None, "nested pre blocks lose source boundaries"
            self._pre = []

    def handle_data(self, data):
        self.text.append(data)
        if self._pre is not None:
            self._pre.append(data)

    def handle_endtag(self, tag):
        if tag == "pre":
            self.pre_blocks.append(json.loads("".join(self._pre)))
            self._pre = None


def _write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


@pytest.fixture
def generated(tmp_path):
    products = [Product(
        "group:unicode-audit", LABELS[0], category_path=[LABELS[2]],
        variants=[Variant("sku:№７", LABELS[1], "https://example.invalid/sku/7", price=720)],
        min_price=720,
    )]
    index = tmp_path / "products.json"
    _write_json(index, [product.to_dict() for product in products])
    sources = [dict(evidence_id=identifier, label=label, date="2026-11-26",
                    source=f"https://example.invalid/evidence/{n}#observation")
               for n, (identifier, label) in enumerate(zip(EVIDENCE_IDS, LABELS, strict=True))]
    metadata = {"source_population": "synthetic", "source_evidence": sources}
    metadata_path = tmp_path / "metadata.json"
    _write_json(metadata_path, metadata)
    # Hand-derived failure: one answerable query, naive misses, engine finds the target.
    # No evaluator helper participates in this audit's oracle.
    query_id = "audit:東京/№７:Cafe\u0301:🧭"
    case = {"query_id": query_id, "query": LABELS[1], "phenomenon": LABELS[2],
            "expected_product_keys": products[0].product_key, "intent": "product",
            "answerable": True,
            "systems": {"naive": {"results": []}, "engine": {"results": [
                {"product_key": products[0].product_key, "name": LABELS[0]}]}}}
    systems = {name: {"per_query": {query_id: {
        "observed": True, "answerable": True, "hit_at_1": hit,
        "recall_at_4": hit, "result_count": hit}}}
        for name, hit in (("naive", 0), ("engine", 1))}
    metrics = {"schema_version": 1, "quality": {"artifacts": {},
        "limitations": ["Synthetic Unicode document audit; no traffic measured"],
        "datasets": {LABELS[0]: {"splits": {"dev": {
            "population": "Synthetic", "systems": systems, "cases": [case]}}}}}}
    measurements = tmp_path / "metrics.json"
    _write_json(measurements, metrics)
    inputs = {path: path.read_bytes() for path in (index, metadata_path, measurements)}
    output = tmp_path / "standalone.html"
    command = [sys.executable, "-m", "search.analytics", "--index", str(index),
               "--metrics", str(measurements), "--output", str(output),
               "--source-population", "synthetic"]
    documents = []
    for _ in range(2):
        result = subprocess.run(command, cwd=tmp_path, text=True, capture_output=True,
                                timeout=30)
        assert result.returncode == 0, result.stderr
        assert f"Wrote {output}" in result.stdout
        documents.append(Document(output.read_text(encoding="utf-8")))
        assert {path: path.read_bytes() for path in inputs} == inputs
    return documents, metadata, case, inputs


def test_a1_every_identifier_is_unique_and_every_internal_reference_resolves(generated):
    documents, _, _, _ = generated
    for document in documents:
        assert document.sections == list(SECTIONS)
        assert all(document.ids)
        assert all(count == 1 for count in Counter(document.ids).values())
        # Explicit expected navigation also prevents a vacuous no-links pass.
        assert document.references == list(SECTIONS)
        assert all(target in document.ids for target in document.references)
    assert documents[0].ids == documents[1].ids
    assert documents[0].references == documents[1].references


def test_a1_unicode_text_and_source_mappings_survive_repeat_generation(generated):
    documents, metadata, case, inputs = generated
    source_mappings = []
    for document in documents:
        visible = "".join(document.text)
        for literal in (*LABELS, *EVIDENCE_IDS, case["query_id"]):
            assert literal in visible
        assert case in document.pre_blocks  # Complete structured evidence, not substrings.
        catalog = [block for block in document.pre_blocks
                   if isinstance(block, dict) and "population" in block and "counts" in block]
        assert len(catalog) == 1
        observed = catalog[0]["population"]["source_metadata"]
        for key, value in metadata.items():
            assert observed[key] == value
        for path, payload in inputs.items():
            if path.name == "products.json":
                assert observed["analytics_products_sha256"] == hashlib.sha256(payload).hexdigest()
            elif path.name == "metrics.json":
                assert observed["analytics_metrics"] == {
                    "path": str(path), "sha256": hashlib.sha256(payload).hexdigest()}
        source_mappings.append(observed)
    assert source_mappings[0] == source_mappings[1]
