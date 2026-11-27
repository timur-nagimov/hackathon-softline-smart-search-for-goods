"""Combined API assembly controls; all matrix/profile/capture examples are synthetic."""

import hashlib
import json
import shutil
from copy import deepcopy
from urllib.parse import urlencode

import pytest
import yaml
from fastapi.testclient import TestClient

from search import api, project_path
from search.build import build_index
from search.events import validate_event
from search.models import Product, Variant


def variant(sku, version, price, *, discount=False):
    return Variant(
        sku, f"Novel Alder Host версия {version}", f"https://example.org/synthetic/{sku}",
        price=price, oldprice=price * 2 if discount else None, available=True,
        params=[{"name": name, "value": value, "unit": None} for name, value in (
            ("Версия", version), ("ОС", "Linux"), ("Редакция", "Business"),
            ("Архитектура", "x86_64"),
        )],
    )


@pytest.fixture
def assembled(tmp_path, monkeypatch):
    monkeypatch.delenv("SEARCH_EVENT_LOG", raising=False)
    catalog = [
        Product("synthetic:host", "Novel Alder Host", available=True, variants=[
            variant("src1", "1.0", 10), variant("src2", "2.0", 20),
        ]),
        Product("synthetic:target", "Novel Alder Agent", available=True, variants=[
            variant("dst", "7.0", 30, discount=True), variant("dst-other", "8.0", 40),
        ], raw_fields={"catalog_date": "2026-11-26"}),
        Product("synthetic:excluded", "Synthetic Office", vendor="Microsoft", available=True,
                variants=[variant("excluded", "1.0", 1)]),
        Product("synthetic:peer", "Novel Alder Agent", available=True,
                variants=[variant("peer", "1.0", 50)]),
        Product("synthetic:extra", "Synthetic Storage", available=True,
                variants=[variant("extra", "1.0", 60)]),
    ]
    row = {
        "id": "synthetic-assembly-matrix", "source": catalog[0].product_key,
        "target": catalog[1].product_key, "type": "compatible_with",
        "direction": "source_to_target", "reason": "Synthetic matrix control.",
        "caveat": "Synthetic evidence, no real vendor certification.",
        "source_url": "https://example.org/synthetic-evidence", "verified_on": "2026-11-26",
        "valid_until": "2099-01-01", "verified_by": "T1253 synthetic assembly control",
        "matrix_url": "https://example.org/synthetic-matrix", "evidence_status": "verified_matrix",
        "compatibility_badge_eligible": True,
    }
    for side, product in zip(("source", "target"), catalog[:2], strict=True):
        selected = product.variants[0]
        row[f"{side}_sku"] = selected.sku
        for axis, parameter in (
            ("version", "Версия"), ("platform", "ОС"), ("edition", "Редакция"),
            ("architecture", "Архитектура"),
        ):
            row[f"{side}_{axis}"] = next(
                p["value"] for p in selected.params if p["name"] == parameter
            )
    excluded_relation = {
        **row, "id": "synthetic-excluded-complement", "target": catalog[2].product_key,
        "type": "complements", "evidence_status": "task_template",
        "compatibility_badge_eligible": False,
    }
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({
        "entries": [row, excluded_relation],
    }))
    profiles = [{
        "schema_version": 1, "id": name, "label": f"Synthetic {name}", "synthetic": True,
        "preferred_os": [system],
    } for name, system in (("linux", "Linux"), ("windows", "Windows"))]
    profile_file = tmp_path / "profiles.json"
    profile_file.write_text(json.dumps(profiles))
    return catalog, row, {
        "products": catalog, "knowledge_dir": tmp_path,
        "context_profiles_path": profile_file, "baseline_dir": tmp_path / "cache",
        "event_log": tmp_path / "events.jsonl", "event_source": "fixture",
    }


def get(client, query, **params):
    response = client.get("/search", params={"q": query, **params})
    assert response.status_code == 200, response.text
    return response.json()


def test_a1_a2_interleaved_exclusion_profile_binding_and_completed_event(assembled, monkeypatch):
    catalog, row, settings = assembled
    before = deepcopy(catalog)
    completed, applied = [], []
    real_build, real_context = api.build_event, api.apply_context

    def build(query, response, elapsed, **kwargs):
        completed.append(deepcopy(response))
        return real_build(query, response, elapsed, **kwargs)

    def context(response, products, profile):
        # Exclusions must already hold before context sees any card.
        assert all(c["product_key"] != "synthetic:excluded"
                   for field in ("results", "recommendations") for c in response[field])
        applied.append(profile["id"])
        return real_context(response, products, profile)

    monkeypatch.setattr(api, "build_event", build)
    monkeypatch.setattr(api, "apply_context", context)
    with TestClient(api.create_app(**settings)) as client:
        responses = []
        for version, profile in (("1.0", "linux"), ("2.0", "windows"), ("1.0", None)):
            query = f"Novel Alder Host версия {version} без Microsoft"
            payload = get(client, query, **({"context": profile} if profile else {}))
            responses.append(deepcopy(payload))
            source = next(c for c in payload["results"] if c["product_key"] == row["source"])
            assert source["relevant"] and source["selected_sku"] == f"src{version[0]}"
            assert source["url"] == f"https://example.org/synthetic/src{version[0]}"
            assert payload["understanding"]["constraints"]["excluded_entities"]
            assert all(c["product_key"] != "synthetic:excluded"
                       for field in ("results", "recommendations") for c in payload[field])
            assert len({c["product_key"] for c in payload["results"]}) == 4
            if version == "1.0":
                (target,) = payload["recommendations"]
                assert target["relation"] == "compatible_with"
                assert (target["selected_sku"], target["price"], target["url"]) == (
                    "dst", 30, "https://example.org/synthetic/dst",
                )
                assert target["source"] == row["source_url"]
                assert target["date"] == row["verified_on"]
                certificate = next(b for b in target["badges"] if "conditions" in b
                                   and "source_sku" in b["conditions"])
                assert certificate["conditions"]["source_sku"] == source["selected_sku"]
                assert certificate["conditions"]["target_sku"] == target["selected_sku"]
                # A manual target switch cannot inherit either certificate or sibling discount.
                selected = client.get("/variant-badges", params={
                    "product_key": row["target"], "sku": "dst-other", "q": query,
                })
                assert selected.status_code == 200 and selected.json()["badges"] == []
                payload["recommendations"][0]["provenance"]["source_sku"] = "caller edit"
            else:
                assert payload["recommendations"] == []
            if profile:
                assert payload["context"]["profile_id"] == profile
                assert payload["context"]["synthetic"] is True
                assert "синтетические" in payload["context"]["notice"]
            else:
                assert "context" not in payload
            assert client.get("/variant-badges", params={
                "product_key": "synthetic:excluded", "sku": "excluded", "q": query,
            }).status_code == 404
        assert client.get("/search", params={"q": "Novel Alder Host", "context": "absent"}
                          ).status_code == 404
    assert applied == ["linux", "windows"]
    assert completed == responses
    events = [json.loads(line) for line in settings["event_log"].read_text().splitlines()]
    assert len(events) == len(responses) == 3
    for event, response in zip(events, responses, strict=True):
        validate_event(event)
        assert event["query"] == response["query"]
        assert event["explicit_constraints"] == response["understanding"]["constraints"]
        assert event["actual_relevant_count"] == response["relevant_count"]
        assert event["result_family_keys"] == [c["product_key"] for c in response["results"]]
        assert event["context"] == {
            "source": "fixture",
            **({"synthetic_profile": response["context"]} if "context" in response else {}),
        }
    assert catalog == before


def test_a1_a2_same_query_site_ambiguity_keeps_observations_and_smart_binding(assembled):
    catalog, row, settings = assembled
    query = "Novel Alder Host версия 1.0"
    folder = settings["baseline_dir"] / "2026-11-26"
    folder.mkdir(parents=True)
    observed = [{"name": "Novel Alder Agent", "url": "https://store.softline.ru/agent/",
                 "product_key": row["target"]}]
    raw = json.dumps(observed).encode()
    (folder / "raw.json").write_bytes(raw)
    record = {
        "query": query, "status": "ok", "results": observed,
        "source_url": "https://store.softline.ru/search/?" + urlencode({"query": query}),
        "fetched_at": "2026-11-26T12:00:00+00:00", "provenance": "manual_import",
        "saved_by": "synthetic-test-only", "raw_path": "raw.json",
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    path = folder / (hashlib.sha256(query.encode()).hexdigest() + ".json")
    path.write_text(json.dumps(record))
    before = {p: p.read_bytes() for p in folder.iterdir()}
    with TestClient(api.create_app(**settings)) as client:
        # Caller mutation cannot make an ambiguous pinned identity unique.
        catalog.pop(3)
        smart = get(client, query, context="linux")
        site = get(client, query, mode="site")
        assert site["query"] == smart["query"] == query
        assert site["results"][0]["product_key"].startswith("unmapped-site:")
        assert site["results"][0]["name"] == observed[0]["name"]
        assert site["results"][0]["url"] == observed[0]["url"]
        assert site["baseline"]["source"] == record["source_url"]
        assert site["baseline"]["date"] == record["fetched_at"]
        assert site["recommendations"] == [] and "context" not in site
        assert next(c for c in smart["recommendations"] if c["product_key"] == row["target"]
                    )["provenance"]["source_sku"] == "src1"
        assert get(client, query, context="linux") == smart
        assert client.get("/search", params={"q": query, "mode": "site", "context": "linux"}
                          ).status_code == 400
    assert {p: p.read_bytes() for p in folder.iterdir()} == before
    assert len(settings["event_log"].read_text().splitlines()) == 2


def test_a1_emitted_target_scope_change_cannot_keep_matrix_with_context(assembled):
    catalog, _, settings = assembled
    # The actual cheaper target differs from the matrix; context must not restore it.
    catalog[1].variants[1].price = 1
    with TestClient(api.create_app(**settings)) as client:
        for profile in ("windows", "linux"):
            payload = get(client, "Novel Alder Host версия 1.0 без Microsoft", context=profile)
            assert payload["recommendations"] == []
            assert payload["context"]["profile_id"] == profile
    assert len(settings["event_log"].read_text().splitlines()) == 2


def test_a2_pinned_verified_scope_fts_json_and_corruption(tmp_path, monkeypatch):
    monkeypatch.delenv("SEARCH_EVENT_LOG", raising=False)
    fixture = project_path("tests/fixtures/feed_sample.xml")
    output = tmp_path / "arbitrary name индекс"
    build_index(fixture, output)
    pinned = (output / "products.json").resolve()
    generation = pinned.parent
    before = {p: p.read_bytes() for p in generation.iterdir() if p.is_file()}
    json_only = tmp_path / "json-only"
    json_only.mkdir()
    for name in ("products.json", "metadata.json"):
        shutil.copyfile(generation / name, json_only / name)
    with TestClient(api.create_app(index_dir=output)) as first:
        with TestClient(api.create_app(index_dir=json_only)) as second:
            # Moving the public generation pointer cannot move the retained app's scope/FTS.
            pointer = output / ".current"
            replacement = output / ".next-test"
            replacement.symlink_to(json_only, target_is_directory=True)
            replacement.replace(pointer)
            for client in (first, second):
                payload = get(client, "крипто про csp 5.0", context="linuxprocurement")
                assert payload["catalog"]["source_population"] == "representative_sample"
                assert payload["catalog"]["source_scope_evidence"] == "verified_fixture"
                assert payload["catalog"]["source_sha256"] == hashlib.sha256(
                    fixture.read_bytes()).hexdigest()
                assert payload["catalog"]["fixture"] is False
                assert payload["catalog"]["label"] in client.get("/").text
                assert payload["context"]["synthetic"] is True
                assert client.get("/suggest", params={"q": "криптоп"}).status_code == 200
            assert first.app.state.index == generation
            assert second.app.state.index is None
    assert {p: p.read_bytes() for p in generation.iterdir() if p.is_file()} == before
    corrupt = json_only / "search.sqlite3"
    corrupt.write_bytes(b"SQLite format 3\x00synthetic-truncation")
    damaged = corrupt.read_bytes()
    with pytest.raises(ValueError, match="Invalid FTS index"):
        with TestClient(api.create_app(index_dir=json_only)):
            pytest.fail("corrupt present FTS must reject startup")
    assert corrupt.read_bytes() == damaged
