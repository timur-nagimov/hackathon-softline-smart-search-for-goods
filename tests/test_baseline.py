"""Synthetic adapter tests; these snapshots are never website quality evidence."""

import json
import sys
from pathlib import Path

import pytest

from search.baseline import LiteralBaseline, WebsiteBaseline
from search.feed import parse_feed
from search.models import Product

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.import_baseline import import_saved  # noqa: E402


def test_literal_casefold_raw_offer_order_and_dedup(tmp_path):
    # First product appearance differs from first *matching* offer order.
    feed = tmp_path / "synthetic.xml"
    offers = [
        ("1", "a", "Other"),
        ("2", "b", "STRAẞE Pro"),
        ("3", "a", "Straße Pro"),
        ("4", "b", "Straße Again"),
    ]
    feed.write_text(
        '<yml_catalog><shop><categories><category id="c">Cat</category>'
        '<category id="a" parentId="c">A</category>'
        '<category id="b" parentId="c">B</category></categories><offers>'
        + "".join(
            f'<offer id="{sku}" group_id="{group}"><name>{name}</name>'
            f"<url>https://store.softline.ru/{sku}/</url><categoryId>c</categoryId></offer>"
            for sku, group, name in offers
        )
        + "</offers></shop></yml_catalog>"
    )
    baseline = LiteralBaseline(feed, parse_feed(feed))
    assert baseline.search("STRASSE")["results"] == [
        {"product_key": "group:b"},
        {"product_key": "group:a"},
    ]
    assert baseline.search(" strasse")["results"] == []
    assert baseline.search("strasse-pro")["results"] == []
    with pytest.raises(ValueError, match="absent from source feed"):
        LiteralBaseline(feed, [*parse_feed(feed), Product("extra", "Synthetic extra")])


def saved(tmp_path, query="probe", rows=None, products=()):
    raw = tmp_path / "synthetic-saved.json"
    raw.write_text(
        json.dumps(
            rows
            if rows is not None
            else [{"name": "Unique Product", "url": "https://store.softline.ru/unique/"}]
        )
    )
    root = tmp_path / "manual"
    import_saved(
        raw,
        query=query,
        source_url=f"https://store.softline.ru/search/?query={query}",
        fetched_at="2026-11-26T12:00:00+00:00",
        saved_by="synthetic test",
        root=root,
        products=products,
    )
    return root


def test_manual_import_vs_denied_and_missing(tmp_path):
    products = [Product("group:1", "Unique Product")]
    root = saved(tmp_path)
    denied = tmp_path / "denied"
    denied.mkdir()
    (denied / "record.json").write_text(
        json.dumps(
            {
                "query": "probe",
                "source_url": "https://store.softline.ru/search/?query=probe",
                "fetched_at": "2026-11-27T12:00:00+00:00",
                "status": "unavailable_robots",
                "results": [],
            }
        )
    )
    baseline = WebsiteBaseline([root, denied], products)
    response, evidence = baseline.observation("probe")
    assert response["results"][0]["product_key"] == "group:1"
    assert evidence["provenance"] == "manual_import"
    assert WebsiteBaseline([denied], products).observation("probe")[0] is None
    assert baseline.observation("missing")[1]["status"] == "unavailable_missing"


def test_mapping_is_unique_exact_and_unknown_keeps_position(tmp_path):
    products = [
        Product("a", "Duplicate"),
        Product("b", "Duplicate"),
        Product("c", "Unique Product"),
    ]
    root = saved(
        tmp_path,
        rows=[
            {"name": "Duplicate", "url": "https://store.softline.ru/1/", "product_key": "a"},
            {"name": "Unique", "url": "https://store.softline.ru/2/"},
            {"name": "  UNIQUE   PRODUCT ", "url": "https://store.softline.ru/3/"},
        ],
    )
    response, evidence = WebsiteBaseline([root], products).observation("probe")
    assert len(response["results"]) == 3
    assert all(c["product_key"].startswith("unmapped-site:") for c in response["results"][:2])
    assert response["results"][2]["product_key"] == "c"
    assert evidence["mapped"] == 1


def test_observed_empty_is_available_and_tamper_is_unavailable(tmp_path):
    root = saved(tmp_path, rows=[])
    assert WebsiteBaseline([root], []).observation("probe")[0] == {"results": []}
    next(root.rglob("*.saved.json")).write_text("tampered")
    response, evidence = WebsiteBaseline([root], []).observation("probe")
    assert response is None
    assert evidence["status"] == "unavailable_raw_hash"


@pytest.mark.parametrize(
    "xml",
    [
        '<!DOCTYPE yml_catalog [<!ENTITY x "payload">]><yml_catalog>&x;</yml_catalog>',
        '<!DOCTYPE yml_catalog SYSTEM "https://invalid.example/x"><yml_catalog/>',
    ],
)
def test_literal_rejects_unsafe_xml(tmp_path, xml):
    path = tmp_path / "unsafe.xml"
    path.write_text(xml)
    with pytest.raises(ValueError):
        LiteralBaseline(path, [])


@pytest.mark.parametrize(
    "field,value",
    [
        ("fetched_at", 42),
        ("status", []),
        ("source_url", []),
        ("fetched_at", "2026-11-26T12:00:00"),
        ("source_url", "https://store.softline.ru/search/?query=other"),
        ("raw_path", "../outside.json"),
        ("saved_by", ""),
    ],
)
def test_invalid_cache_evidence_is_unavailable(tmp_path, field, value):
    root = saved(tmp_path)
    path = next(p for p in root.rglob("*.json") if ".saved." not in p.name)
    data = json.loads(path.read_text())
    data[field] = value
    path.write_text(json.dumps(data))
    observed, evidence = WebsiteBaseline([root], []).observation("probe")
    assert observed is None
    assert evidence["status"].startswith("unavailable_")


def test_genuine_denied_capture_never_becomes_empty_ranking():
    path = Path(__file__).parent / "fixtures/baseline/server-denied.json"
    observed, evidence = WebsiteBaseline([path], []).observation("сервер")
    assert observed is None
    assert evidence["status"] == "unavailable_robots"
    assert evidence["fetched_at"] == "2026-11-26T11:56:54.317258+00:00"
