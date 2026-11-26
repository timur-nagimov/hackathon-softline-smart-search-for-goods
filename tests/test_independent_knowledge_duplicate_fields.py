"""Synthetic duplicate-field audit; no URLs are fetched or certificates asserted real.

Run this file directly for complete raw inputs and public consumer/CLI outputs.
Duplicate acceptance is a characterization of the pinned parser, not a schema policy.
"""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from search.knowledge import load_knowledge
from search.models import Product, Variant
from search.recommend import recommend
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)
QUERY = "quartzsignal"
FILES = ("aliases.yaml", "intents.yaml", "relations.yaml")


def _products():
    return [
        Product(
            product_key=f"group:{side}", name=f"Synthetic {side} application",
            available=True,
            variants=[Variant(
                sku=side, name=f"Synthetic {side} SKU", url=f"https://audit.invalid/{side}",
                available=True, params=[
                    {"name": name, "value": value, "unit": None}
                    for name, value in (
                        ("Версия", version), ("ОС", "Linux"),
                        ("Редакция", "Audit"), ("Архитектура", "x86_64"),
                    )
                ],
            )],
        )
        for side, version in (("source", "1"), ("target", "2"))
    ]


def _alias():
    return {
        "type": "alias", "source": QUERY, "target": "group:source",
        "direction": "source_to_target", "source_url": "https://audit.invalid/alias",
        "verified_on": "2026-11-20", "verified_by": "synthetic audit only",
        "evidence_status": "synthetic-test-only", "scope": "Synthetic alias scope",
        "note": "Synthetic fixture, no external verification",
    }


def _relation():
    row = {
        "id": "synthetic-matrix", "type": "compatible_with",
        "source": "group:source", "target": "group:target",
        "direction": "source_to_target", "source_url": "https://audit.invalid/evidence",
        "verified_on": "2026-11-20", "verified_by": "synthetic audit only",
        "evidence_status": "verified_matrix", "compatibility_badge_eligible": True,
        "reason": "Synthetic configuration control", "caveat": "Synthetic, not a certificate",
        "matrix_url": "https://audit.invalid/matrix", "valid_until": "2026-12-01",
    }
    for side, version in (("source", "1"), ("target", "2")):
        row.update({
            f"{side}_sku": side, f"{side}_version": version,
            f"{side}_platform": "Linux", f"{side}_edition": "Audit",
            f"{side}_architecture": "x86_64",
        })
    return row


def _cases():
    alias, relation = _alias(), _relation()
    a, r = list(alias.items()), list(relation.items())
    # expected_key/badge are independent public claim boundaries, not YAML parsing.
    return {
        "alias-reordered": ("aliases.yaml", a[::-1], "group:source", False),
        "alias-identical": ("aliases.yaml", a + [
            (key, alias[key]) for key in ("source", "target", "source_url", "verified_on")
        ], "group:source", False),
        "alias-conflicting-first": ("aliases.yaml", [
            ("source", "retired opaque label"), ("target", "group:target"),
            ("source_url", "https://retired.invalid/alias"), ("verified_on", "2020-01-01"),
        ] + a, "group:source", False),
        "alias-conflicting-target-last": (
            "aliases.yaml", a + [("target", "group:target")], "group:target", False,
        ),
        "alias-malformed-first": ("aliases.yaml", [
            ("source", None), ("source_url", False), ("verified_on", 123),
        ] + a, "group:source", False),
        "alias-malformed-last": (
            "aliases.yaml", a + [("verified_on", False)], None, False,
        ),
        "alias-runtime-field-names": ("aliases.yaml", a + [
            ("from", "old from"), ("from", "unrelated from"),
            ("to", "group:source"), ("to", "group:target"),
            ("date", "2020-01-01"), ("date", "2099-01-01"),
        ], "group:source", False),
        "matrix-reordered": ("relations.yaml", r[::-1], "group:source", True),
        "matrix-identical": ("relations.yaml", r + [
            (key, relation[key]) for key in ("source", "target", "source_sku", "verified_on")
        ], "group:source", True),
        "matrix-conflicting-first": ("relations.yaml", [
            ("source_sku", "wrong-subject"), ("verified_on", "2099-01-01"),
            ("source_url", "javascript:alert(1)"), ("evidence_status", "unverified"),
        ] + r, "group:source", True),
        "matrix-wrong-subject-last": (
            "relations.yaml", r + [("source_sku", "wrong-subject")], "group:source", False,
        ),
        "matrix-wrong-endpoint-last": (
            "relations.yaml", r + [("source", "group:absent")], "group:source", False,
        ),
        "matrix-future-date-last": (
            "relations.yaml", r + [("verified_on", "2099-01-01")], "group:source", False,
        ),
        "matrix-malformed-date-last": (
            "relations.yaml", r + [("verified_on", False)], "group:source", False,
        ),
        "matrix-hostile-url-last": (
            "relations.yaml", r + [("source_url", "javascript:alert(1)")], "group:source", False,
        ),
        "matrix-unverified-last": (
            "relations.yaml", r + [("evidence_status", "unverified")], "group:source", False,
        ),
    }


def _document(pairs, format):
    """Retain repeated names in bytes; dumping a Python dict would erase the audit."""
    if format == "json":
        fields = ",".join(f"{json.dumps(k)}:{json.dumps(v)}" for k, v in pairs)
        return '{"schema_version":1,"entries":[{' + fields + "}]}\n"
    return "schema_version: 1\nentries:\n  - " + "\n    ".join(
        f"{key}: {json.dumps(value)}" for key, value in pairs
    ) + "\n"


def _write(directory, filename, pairs, format):
    directory.mkdir()
    inputs = {name: "schema_version: 1\nentries: []\n" for name in FILES}
    inputs["aliases.yaml"] = _document(list(_alias().items()), format)
    inputs[filename] = _document(pairs, format)
    for name, raw in inputs.items():
        (directory / name).write_text(raw, encoding="utf-8")
    return inputs


def _cli(directory, output, *extra):
    result = subprocess.run(
        [sys.executable, "-m", "search.explore_knowledge", "--knowledge-dir", str(directory),
         "--output", str(output / "browse.html"), "--json-output", str(output / "browse.json"),
         *extra],
        cwd=ROOT, capture_output=True, text=True, timeout=30, check=False,
    )
    return result


def _capture(call, directory):
    try:
        value = call()
        return {"value": value.to_dict() if hasattr(value, "to_dict") else value}
    except ValueError as error:
        return {"error": str(error).replace(str(directory), "<knowledge>")}


def _observe(directory, output, products):
    matched = ["group:source"]
    before_products, before_matched = deepcopy(products), list(matched)
    result = {
        "load_knowledge": _capture(lambda: load_knowledge(directory), directory),
        "understand": _capture(lambda: understand(QUERY, products, directory), directory),
        "recommend": _capture(
            lambda: recommend(QUERY, products, matched, directory, now=NOW), directory,
        ),
    }
    cli = _cli(directory, output)
    result["cli"] = {
        "returncode": cli.returncode,
        "stdout": cli.stdout.replace(str(output), "<output>"),
        "stderr": cli.stderr.replace(str(directory), "<knowledge>"),
        "json": json.loads((output / "browse.json").read_text())
        if (output / "browse.json").exists() else None,
    }
    assert products == before_products
    assert matched == before_matched
    return result


@pytest.mark.parametrize("format", ["yaml", "json"])
@pytest.mark.parametrize("case", list(_cases()))
def test_a1_a2_public_duplicate_fields(tmp_path, case, format):
    filename, pairs, expected_key, badge = _cases()[case]
    directory = tmp_path / "knowledge"
    inputs = _write(directory, filename, pairs, format)
    observed = _observe(directory, tmp_path, _products())
    if expected_key is None:
        assert observed["load_knowledge"] == {
            "error": "<knowledge>/aliases.yaml: evidence fields must be nonempty strings",
        }
        assert observed["understand"] == observed["load_knowledge"]
        assert observed["recommend"] == observed["load_knowledge"]
        assert observed["cli"]["returncode"] == 2
        assert observed["cli"]["json"] is None
        assert not (tmp_path / "browse.html").exists()
    else:
        expected_alias = dict(pairs) if filename == "aliases.yaml" else _alias()
        assert observed["load_knowledge"] == {"value": [expected_alias]}
        understanding = observed["understand"]["value"]
        assert [e["product_key"] for e in understanding["entities"]] == [expected_key]
        # Runtime from/to/date must come from canonical fields, never optional lookalikes.
        assert understanding["sources"] == [{
            "source": expected_alias["source_url"], "date": expected_alias["verified_on"],
            "verified_by": expected_alias["verified_by"], "relation": "alias",
            "from": QUERY, "to": expected_key, "scope": expected_alias["scope"],
            "evidence_status": "synthetic-test-only", "note": expected_alias["note"],
        }]
        cards = observed["recommend"]["value"]
        if badge:
            assert len(cards) == 1
            card = cards[0]
            assert card["product_key"] == "group:target"
            assert card["selected_sku"] == "target"
            assert card["compatibility_badge_eligible"] is True
            assert card["evidence_status"] == "verified_matrix"
            assert card["provenance"] == dict(pairs)
            assert card["badges"] == [{
                "label": "Совместимость подтверждена для выбранной конфигурации",
                "source": "https://audit.invalid/matrix", "date": "2026-11-20",
                "conditions": dict(pairs),
            }]
        else:
            assert cards == []
        # The browser exports even rejected relation evidence; rendering is no certification.
        assert observed["cli"]["returncode"] == (2 if case == "matrix-malformed-date-last" else 0)
        if observed["cli"]["returncode"] == 0:
            exported = observed["cli"]["json"]
            records = [e["record"] for e in exported["entries"]]
            assert records == ([dict(pairs)] if filename == "aliases.yaml"
                               else [_alias(), dict(pairs)])
            assert exported["inputs"] == [
                {"path": name, "sha256": hashlib.sha256(inputs[name].encode()).hexdigest()}
                for name in FILES
            ]
        # Returned nested objects must not poison loader or future public calls.
        observed["load_knowledge"]["value"][0]["note"] = "caller edit"
        understanding["sources"][0]["source"] = "caller edit"
        assert load_knowledge(directory) == [expected_alias]
        assert understand(QUERY, _products(), directory).sources[0]["source"] == (
            expected_alias["source_url"]
        )
    assert {name: (directory / name).read_text() for name in FILES} == inputs


class _Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.text = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


def test_a2_duplicate_hostile_values_are_inert_in_actual_cli(tmp_path):
    hostile = '<script>alert("duplicate")</script><img src=x onerror=alert(1)>'
    pairs = list(_alias().items()) + [
        ("note", "old harmless note"), ("note", hostile),
        ("source_url", "https://audit.invalid/old"), ("source_url", "javascript:alert(1)"),
    ]
    directory = tmp_path / "knowledge"
    before = _write(directory, "aliases.yaml", pairs, "json")
    # Filtering searches serialized JSON: quotes inside field values are escaped.
    result = _cli(directory, tmp_path, "--query", "<script>")
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path / "browse.json").read_text())
    assert report["entries"][0]["record"] == dict(pairs)
    page = _Page((tmp_path / "browse.html").read_text())
    assert hostile in "".join(page.text)
    assert not {tag for tag, _ in page.tags} & {"script", "img", "iframe"}
    assert not any("href" in attrs or any(k.startswith("on") for k in attrs)
                   for _, attrs in page.tags)
    assert {name: (directory / name).read_text() for name in FILES} == before


@pytest.mark.parametrize(
    "alias", ["direct-input", "symlink-input", "same-output", "symlink-output"],
)
def test_a2_cli_output_aliases_never_overwrite_sources(tmp_path, alias):
    directory = tmp_path / "knowledge"
    before = _write(directory, "aliases.yaml", list(_alias().items()) * 2, "yaml")
    target = directory / "aliases.yaml"
    link = tmp_path / "input-link"
    link.symlink_to(target)
    output = tmp_path / "out"
    output.mkdir()
    extra = {
        "direct-input": ["--output", str(target)],
        "symlink-input": ["--json-output", str(link)],
        "same-output": ["--json-output", str(output / "browse.html")],
        "symlink-output": ["--output", str(link)],
    }[alias]
    result = _cli(directory, output, *extra)
    assert result.returncode == 2
    assert "output paths must be distinct and cannot overwrite knowledge inputs" in result.stderr
    assert list(output.iterdir()) == []
    assert {name: (directory / name).read_text() for name in FILES} == before


def main():
    """One-shot audit transcript; private helpers above only construct synthetic inputs."""
    outputs = []
    for format in ("yaml", "json"):
        for case, (filename, pairs, _, _) in _cases().items():
            with TemporaryDirectory(prefix="duplicate-field-audit-") as temporary:
                output = Path(temporary)
                directory = output / "knowledge"
                inputs = _write(directory, filename, pairs, format)
                products = _products()
                outputs.append({
                    "case": case, "format": format, "inputs": inputs,
                    "products": [p.to_dict() for p in products],
                    "query": QUERY, "matched_keys": ["group:source"], "now": NOW.isoformat(),
                    "actual": _observe(directory, output, products),
                })
                assert {name: (directory / name).read_text() for name in FILES} == inputs
    print(json.dumps(outputs, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
