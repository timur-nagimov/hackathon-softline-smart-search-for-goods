"""Tiny synthetic catalogue/capture controls through the real HTTP entry point."""

import hashlib
import json
from copy import deepcopy
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from scripts.import_baseline import import_saved
from search.api import create_app
from search.baseline import WebsiteBaseline
from search.models import Product

QUERY = "synthetic archive"
DATE = "2026-11-26T11:23:45+00:00"
SOURCE = "https://store.softline.ru/search/?" + urlencode({"query": QUERY})


def product(key, name):
    return Product(product_key=key, name=name)


def row(name, key=None, slug="archive"):
    return {"name": name, "url": f"https://store.softline.ru/{slug}/", "product_key": key}


def save_cache(root, rows, **overrides):
    folder = root / DATE[:10]
    folder.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(rows, ensure_ascii=False).encode()
    (folder / "synthetic.saved.json").write_bytes(raw)
    record = {
        "query": QUERY, "status": "ok", "fetched_at": DATE, "source_url": SOURCE,
        "provenance": "manual_import", "saved_by": "synthetic-test-only",
        "raw_path": "synthetic.saved.json", "sha256": hashlib.sha256(raw).hexdigest(),
        "results": rows,
    }
    record.update(overrides)
    path = folder / (hashlib.sha256(QUERY.encode()).hexdigest() + ".json")
    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    return path


def frozen_bytes(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def get_site(client, query=QUERY):
    response = client.get("/search", params={"q": query, "mode": "site"})
    assert response.status_code == 200
    return response.json()


def assert_observation(data, rows):
    assert data["query"] == QUERY
    assert data["baseline"] == {
        "status": "available", "original_status": "ok", "source": SOURCE, "date": DATE,
        "reason": "Сохранённая выдача сайта",
    }
    assert [(r["name"], r["url"]) for r in data["results"]] == [
        (r["name"], r["url"]) for r in rows
    ]
    assert data["recommendations"] == []
    for card in data["results"]:
        assert set(card) == {"product_key", "name", "url", "section", "explanation"}
        assert card["section"] == "Выдача сайта"


def test_a1_imported_identity_becomes_ambiguous_per_app_snapshot(tmp_path):
    original = product("group:a", "SyntheticNimbusArchive")
    collision = product("group:b", "  SYNTHETICNIMBUSARCHIVE\t")
    source = tmp_path / "source.json"
    source.write_text(json.dumps([row(original.name)]))
    root = tmp_path / "cache"
    imported = import_saved(
        source, query=QUERY, source_url=SOURCE, fetched_at=DATE,
        saved_by="synthetic-test-only", root=root, products=[original.to_dict()],
    )
    assert imported["results"][0]["product_key"] == "group:a"
    before = frozen_bytes(tmp_path)
    supplied = [original]
    with TestClient(create_app(products=supplied, baseline_dir=root)) as first:
        # The app owns a pinned deep copy, even if the caller mutates its catalogue.
        supplied.append(collision)
        with TestClient(create_app(products=supplied, baseline_dir=root)) as second:
            unique = get_site(first)
            ambiguous = get_site(second)
            assert unique["results"][0]["product_key"] == "group:a"
            expected, evidence = WebsiteBaseline([root], supplied).observation(QUERY)
            assert evidence["mapped"] == 0
            assert ambiguous["results"][0]["product_key"].startswith("unmapped-site:")
            assert ambiguous["results"][0]["product_key"] == expected["results"][0]["product_key"]
            assert_observation(ambiguous, imported["results"])
            assert get_site(first) == unique
    assert frozen_bytes(tmp_path) == before


@pytest.mark.parametrize("reverse", [False, True])
def test_a2_order_exact_names_missing_editions_and_years(tmp_path, reverse):
    products = [
        product("group:archive", "Synthetic Nimbus Archive"),
        product("group:2024", "Synthetic Nimbus Office Standard 2024"),
        product("group:2025", "Synthetic Nimbus Office Standard 2025"),
        product("group:pro", "Synthetic Nimbus Office Professional 2024"),
    ]
    rows = [
        row("Synthetic Nimbus Office Professional 2024", "group:2024", "pro"),
        row("Synthetic Missing Product", "group:archive", "missing"),
        row("  SYNTHETIC  Nimbus\tArchive  ", None),
        row("Synthetic Nimbus Office Standard 2023", "group:2024", "old"),
        row("Synthetic Nimbus Office Standard 2024", None, "standard"),
        row("Synthetic Nimbus Office Enterprise 2024", "group:pro", "enterprise"),
        row("Synthetic Nimbus Office Standard", "group:2025", "yearless"),
        row("Synthetic Nimbus Office Standard 2024", "group:pro", "standard-again"),
    ]
    if reverse:
        products.reverse()
    save_cache(tmp_path, rows)
    before = frozen_bytes(tmp_path)
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        data = get_site(client)
        assert_observation(data, rows)
        keys = [r["product_key"] for r in data["results"]]
        assert [keys[i] for i in (0, 2, 4, 7)] == [
            "group:pro", "group:archive", "group:2024", "group:2024",
        ]
        assert all(keys[i].startswith("unmapped-site:") for i in (1, 3, 5, 6))
        expected, evidence = WebsiteBaseline([tmp_path], products).observation(QUERY)
        assert keys == [r["product_key"] for r in expected["results"]]
        assert evidence["mapped"] == 4 and evidence["results"] == 8
        assert get_site(client, "another query")["baseline"]["status"] == "unavailable_missing"
        assert get_site(client) == data
    assert frozen_bytes(tmp_path) == before


@pytest.mark.parametrize("status", ["ok", "unavailable_robots", "unavailable_captcha"])
def test_a2_empty_and_unavailable_remain_distinct(tmp_path, status):
    save_cache(tmp_path, [], status=status)
    with TestClient(create_app(products=[], baseline_dir=tmp_path)) as client:
        data = get_site(client)
        assert data["baseline"]["status"] == ("available" if status == "ok" else status)
        assert data["baseline"]["original_status"] == status
        assert data["baseline"]["source"] == SOURCE and data["baseline"]["date"] == DATE
        assert data["results"] == [] and data["recommendations"] == []


@pytest.mark.parametrize("provenance", ["manual_import", "automated", "automated_authorized"])
def test_a2_shared_provenance_acceptance_and_rejection(tmp_path, provenance):
    rows = [row("Synthetic Nimbus Archive", "group:stale")]
    path = save_cache(
        tmp_path, rows, provenance=provenance, http_status=200,
        robots={"allowed": provenance != "automated_authorized"},
        collector="synthetic-test-only", authorization={
            "kind": "user_instruction", "reference": "person:3210",
            "authorized_by": "person:3210", "scope": "https://store.softline.ru/search/",
        },
    )
    before = frozen_bytes(tmp_path)
    products = [product("group:current", rows[0]["name"])]
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        valid = get_site(client)
        assert_observation(valid, rows)
        assert valid["results"][0]["product_key"] == "group:current"
        expected, evidence = WebsiteBaseline([tmp_path], products).observation(QUERY)
        assert evidence["status"] == "ok"
        assert expected["results"][0]["product_key"] == "group:current"
        record = json.loads(path.read_bytes())
        if provenance == "manual_import":
            record["saved_by"] = " "
        elif provenance == "automated":
            record["robots"]["allowed"] = False
        else:
            record["authorization"]["scope"] = "https://store.softline.ru/"
        path.write_text(json.dumps(record))
        invalid = get_site(client)
        assert invalid["baseline"]["status"] == "unavailable_provenance"
        assert invalid["results"] == []
        path.write_bytes(before[str(path.relative_to(tmp_path))])
        assert get_site(client) == valid
    assert frozen_bytes(tmp_path) == before


@pytest.mark.parametrize("failure", ["io", "query", "hash"])
def test_a2_invalid_evidence_is_private_and_next_request_recovers(tmp_path, monkeypatch, failure):
    rows = [row("Synthetic Nimbus Archive", "group:stale")]
    path = save_cache(tmp_path, rows)
    before = frozen_bytes(tmp_path)
    products = [product("group:current", rows[0]["name"])]
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        valid = get_site(client)
        record = json.loads(path.read_bytes())
        with monkeypatch.context() as patch:
            if failure == "io":
                def unreadable(self, *args, **kwargs):
                    raise OSError("/private/synthetic/credential-canary")

                patch.setattr(type(path), "read_text", unreadable)
            else:
                record = deepcopy(record)
                record["query" if failure == "query" else "sha256"] = "sensitive-invalid-canary"
                path.write_text(json.dumps(record))
            invalid = get_site(client)
            assert invalid["baseline"] == {
                "status": "unavailable_provenance", "reason": "Недостоверный снимок",
                "source": None, "date": None, "original_status": None,
            }
            assert invalid["results"] == [] and invalid["recommendations"] == []
            assert "canary" not in json.dumps(invalid)
        path.write_bytes(before[str(path.relative_to(tmp_path))])
        assert get_site(client) == valid
    assert frozen_bytes(tmp_path) == before
