"""T-1307: cross-consumer boundaries on genuine products and synthetic edges.

Synthetic edges and .invalid URLs are controls, never observed certificates.
"""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path

import pytest
import yaml

from search.feed import parse_feed
from search.knowledge import load_knowledge
from search.recommend import recommend
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]
FILES = ("aliases.yaml", "intents.yaml", "relations.yaml")
NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


@pytest.fixture(scope="module")
def catalog():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture
def products(catalog):
    before = deepcopy(catalog)
    yield catalog
    assert catalog == before


def committed(filename, identity):
    rows = yaml.safe_load((ROOT / "knowledge" / filename).read_text())["entries"]
    return next(row for row in rows if row["id"] == identity)


def vocabulary(**changes):
    return {
        "id": "synthetic-transition", "type": "alias", "source": "zirconbridge",
        "target": "group:344604", "direction": "source_to_target",
        "source_url": "https://audit.invalid/synthetic", "verified_on": "2026-11-25",
        "verified_by": "synthetic:T-1307", "evidence_status": "synthetic-test-only",
        "scope": "Synthetic directed control", "note": "No external verification claimed",
        **changes,
    }


def write_tree(directory, *, aliases=(), intents=(), relations=()):
    directory.mkdir(exist_ok=True)
    for name, rows in zip(FILES, (aliases, intents, relations), strict=True):
        (directory / name).write_text(
            yaml.safe_dump({"schema_version": 1, "entries": list(rows)}, allow_unicode=True),
            encoding="utf-8",
        )


def cli(directory, *args):
    before = {name: (directory / name).read_bytes() for name in FILES}
    result = subprocess.run(
        [sys.executable, "-m", "search.explore_knowledge", "--knowledge-dir", str(directory),
         "--output", str(directory / "out.html"), "--json-output", str(directory / "out.json"),
         *args],
        cwd=directory, capture_output=True, text=True, check=False, timeout=30,
    )
    assert {name: (directory / name).read_bytes() for name in FILES} == before
    return result


def exported(directory, rows, *args):
    result = cli(directory, *args)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    report = json.loads((directory / "out.json").read_text())
    assert [entry["record"] for entry in report["entries"]] == rows
    assert report["matched_entries"] == len(rows)
    assert report["total_entries"] == sum(
        len(yaml.safe_load((directory / name).read_text())["entries"]) for name in FILES
    )
    status = "No matches; " if not rows else ""
    assert result.stdout == (
        f"{status}matched {len(rows)} of {report['total_entries']}: {directory / 'out.html'}\n"
    )
    assert report["inputs"] == [
        {"path": name, "sha256": hashlib.sha256((directory / name).read_bytes()).hexdigest()}
        for name in FILES
    ]
    return report


def assert_card(card, row, products):
    target = next(p for p in products if p.product_key == row["target"])
    selected = next(v for v in target.variants if v.sku == card["selected_sku"])
    assert card["product_key"] == target.product_key
    assert card["name"] == target.name
    assert card["url"] == selected.url
    assert card["price"] == selected.price
    assert card["variants"] == [v.to_dict() for v in target.variants]
    assert card["provenance"] == row
    assert card["source"] == row["source_url"]
    assert card["date"] == row["verified_on"]
    assert card["verified_by"] == row["verified_by"]
    assert card["relation"] == row["type"]
    assert card["compatibility_badge_eligible"] is False
    assert card["badges"] == []


def test_duplicate_edges_keep_observations_but_never_imply_reverse(tmp_path, products):
    row = committed("relations.yaml", "astra_myoffice")
    later = {**row, "id": "synthetic-second-observation", "verified_on": "2026-11-25",
             "verified_by": "synthetic:T-1307", "source_url": "https://audit.invalid/second"}
    write_tree(tmp_path, relations=[row, row, later])
    exported(tmp_path, [row, row, later])
    cards = recommend("audit", products, [row["source"]], tmp_path, now=NOW)
    assert len(cards) == 1
    assert_card(cards[0], row, products)
    assert recommend("audit", products, [row["target"]], tmp_path, now=NOW) == []
    reverse = {**later, "id": "synthetic-explicit-reverse",
               "source": row["target"], "target": row["source"]}
    write_tree(tmp_path, relations=[row, row, later, reverse])
    exported(tmp_path, [row, row, later, reverse])
    cards = recommend("audit", products, [row["target"]], tmp_path, now=NOW)
    assert len(cards) == 1
    assert_card(cards[0], reverse, products)
    # Both explicitly matched endpoints must never recommend each other again.
    assert recommend("audit", products, [row["source"], row["target"]], tmp_path, now=NOW) == []


@pytest.mark.parametrize("changes", [
    {"verified_on": "2025-02-29"},
    {"verified_on": "2026-11-27"},
    {"verified_by": " \t\n"},
    {"source": "group:missing-audit-source"},
    {"target": "group:missing-audit-target"},
    {"direction": "target_to_source"},
])
def test_unavailable_first_edge_cannot_hide_valid_duplicate(tmp_path, products, changes):
    good = committed("relations.yaml", "astra_myoffice")
    bad = {**good, "id": "synthetic-ineligible", **changes}
    write_tree(tmp_path, relations=[bad])
    # Browser acceptance is explicitly not recommendation eligibility certification.
    exported(tmp_path, [bad])
    assert recommend("audit", products, [good["source"]], tmp_path, now=NOW) == []
    write_tree(tmp_path, relations=[bad, good])
    exported(tmp_path, [bad, good])
    cards = recommend("audit", products, [good["source"]], tmp_path, now=NOW)
    assert len(cards) == 1
    assert_card(cards[0], good, products)


@pytest.mark.parametrize("changes,message", [
    ({"verified_by": False}, "evidence fields must be nonempty strings"),
    ({"verified_by": ["synthetic:T-1307"]}, "evidence fields must be nonempty strings"),
    ({"verified_by": ""}, "evidence fields must be nonempty strings"),
    ({"verified_on": "2025-02-29"}, "invalid verified_on date"),
])
def test_malformed_intent_not_hidden_by_valid_alias_or_filter(tmp_path, products, changes, message):
    good = vocabulary()
    bad = vocabulary(id="synthetic-malformed-intent", type="former_name", **changes)
    write_tree(tmp_path, aliases=[good], intents=[bad])
    expected = f"{tmp_path / 'intents.yaml'}: {message}"
    with pytest.raises(ValueError) as error:
        load_knowledge(tmp_path)
    assert str(error.value) == expected
    with pytest.raises(ValueError, match="intents.yaml"):
        understand(good["source"], products, tmp_path)
    result = cli(tmp_path, "--type", "alias")
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr == f"Knowledge export failed: {expected}\n"
    assert not (tmp_path / "out.html").exists()
    assert not (tmp_path / "out.json").exists()


def test_missing_group_is_preserved_for_inspection_without_inventing_product(tmp_path, products):
    missing = vocabulary(target="group:missing-audit-target")
    valid = vocabulary(id="synthetic-resolvable")
    write_tree(tmp_path, aliases=[missing])
    assert load_knowledge(tmp_path) == [missing]
    exported(tmp_path, [missing])
    unresolved = understand(missing["source"], products, tmp_path)
    assert unresolved.entities == []
    assert unresolved.sources == []
    write_tree(tmp_path, aliases=[missing], intents=[valid])
    assert load_knowledge(tmp_path) == [missing, valid]
    exported(tmp_path, [missing, valid])
    resolved = understand(valid["source"], products, tmp_path)
    assert [e["product_key"] for e in resolved.entities] == [valid["target"]]
    assert [(s["source"], s["date"], s["to"]) for s in resolved.sources] == [
        (valid["source_url"], valid["verified_on"], valid["target"])
    ]


def test_same_phrase_former_name_and_successor_stay_distinct(tmp_path, products):
    former = vocabulary(type="former_name")
    successor = vocabulary(id="synthetic-successor", type="successor", target="group:222227")
    write_tree(tmp_path, aliases=[former], intents=[successor, successor])
    assert load_knowledge(tmp_path) == [former, successor, successor]
    exported(tmp_path, [former, successor, successor])
    result = understand(former["source"], products, tmp_path)
    assert [(e["kind"], e["product_key"], e["relation"]) for e in result.entities] == [
        ("product", "group:344604", "former_name"),
        ("successor", "group:222227", "successor"),
    ]
    assert [(s["relation"], s["from"], s["to"]) for s in result.sources] == [
        ("former_name", former["source"], former["target"]),
        ("successor", successor["source"], successor["target"]),
    ]
    for source, row in zip(result.sources, (former, successor), strict=True):
        assert source == {
            "source": row["source_url"], "date": row["verified_on"],
            "verified_by": row["verified_by"], "relation": row["type"],
            "from": row["source"], "to": row["target"], "scope": row["scope"],
            "evidence_status": row["evidence_status"], "note": row["note"],
        }
    exported(tmp_path, [successor, successor], "--type", "successor")
    for key in (former["target"], successor["target"]):
        product = next(p for p in products if p.product_key == key)
        reverse = understand(product.name, products, tmp_path)
        assert not any(s["from"] == former["source"] for s in reverse.sources)


def test_genuine_rename_and_successor_with_duplicate_cross_file_observations(tmp_path, products):
    former = committed("aliases.yaml", "webinar-history-1")
    successor = committed("aliases.yaml", "kaspersky-successor")
    write_tree(tmp_path, aliases=[former, successor], intents=[former, successor])
    exported(tmp_path, [former, successor, former, successor])
    for row, kind, identity in ((former, "vendor", "МТС Линк"),
                                (successor, "successor", "group:341252")):
        result = understand(row["source"], products, tmp_path)
        assert len(result.entities) == len(result.sources) == 1
        entity = result.entities[0]
        assert entity["kind"] == kind
        assert entity.get("vendor", entity.get("product_key")) == identity
        assert result.sources[0]["source"] == row["source_url"]
        assert result.sources[0]["date"] == row["verified_on"]
        assert result.sources[0]["verified_by"] == row["verified_by"]
        assert result.sources[0]["relation"] == row["type"]
        assert result.sources[0].get("effective_on") == row.get("effective_on")


class ParsedPage(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.text = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


@pytest.mark.parametrize("url", [
    'https://user:password@audit.invalid/" onmouseover="alert(1)',
    "data:text/html,<svg onload=alert(1)>",
    "https://audit.invalid/evidence?a=1&b=%22literal%22",
])
def test_hostile_checker_and_duplicate_history_remain_literal(tmp_path, url):
    hostile = '</pre><svg onload="alert(1)"><a href="javascript:alert(2)"> & Ω'
    row = vocabulary(type="former_name", verified_by=hostile, source_url=url, note=hostile)
    write_tree(tmp_path, aliases=[row], intents=[row])
    assert load_knowledge(tmp_path) == [row, row]
    # The documented filter searches serialized JSON, including escaped quotes.
    raw = exported(tmp_path, [], "--query", hostile)
    assert raw["total_entries"] == 2
    assert raw["filter"]["query"] == hostile
    serialized_literal = json.dumps(hostile, ensure_ascii=False)[1:-1]
    exported(tmp_path, [row, row], "--query", serialized_literal)
    page = ParsedPage((tmp_path / "out.html").read_text())
    assert hostile in "".join(page.text)
    assert not {tag for tag, _ in page.tags} & {"svg", "script", "iframe", "img"}
    assert not any(k.lower().startswith("on") for _, attrs in page.tags for k in attrs)
    links = [attrs["href"] for tag, attrs in page.tags if tag == "a"]
    assert links == ([url, url] if url.startswith("https://audit.invalid/") else [])
