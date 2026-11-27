"""Catalogue-derived vocabulary through the offline CLI and prompt API."""

import hashlib
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

import search.agent_vocabulary as vocabulary_module
from search.agent_vocabulary import build_vocabulary, load_vocabulary, prompt_text
from search.build import build_index, load_products
from search.models import Product, Variant

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"
FEED_HASH = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"


def test_a1_fixture_cli_determinism_and_counts(tmp_path):
    index = tmp_path / "fixture index"
    build_index(FIXTURE, index)
    outputs = [tmp_path / "first.json", tmp_path / "second.json"]
    for output in outputs:
        subprocess.run(
            [sys.executable, "-m", "search.agent_vocabulary", "--index", str(index),
             "--out", str(output)], check=True,
        )
    assert outputs[0].read_bytes() == outputs[1].read_bytes()
    data = load_vocabulary(outputs[0])
    products = load_products(index)
    assert data["product_count"] == len(products)
    assert sum(row["product_count"] for row in data["vendors"]) == len(products)
    assert data["categories"]
    assert {row["kind"] for row in data["categories"]} <= {"software", "hardware", "service"}
    assert {row["level"] for row in data["categories"]} == {"top", "leaf"}
    vendors = {row["name"]: row for row in data["vendors"]}
    assert "«Лаборатория Касперского»" in vendors["Kaspersky"]["raw_spellings"]
    assert "Группа Астра" in vendors["Astra"]["raw_spellings"]
    assert data["source"]["feed_sha256"] == hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    assert data["source"]["catalog_date"] == "2026-11-25 14:12"
    assert data["source"]["products_sha256"] == hashlib.sha256(
        (index / "products.json").read_bytes()
    ).hexdigest()
    assert data == build_vocabulary(list(reversed(products)), source=data["source"])
    for limit in (100, 500, 4000):
        assert len(prompt_text(limit, vocabulary=data)) <= limit


def test_observed_values_raw_vendors_kinds_and_family_limit():
    params = [{"name": name, "value": value, "unit": None} for name, value in [
        ("Тип лицензии", "Продление"), ("Тип лицензии", "Продление"),
        (" ОС ", "Linux"), ("Операционная система", "Linux"),
        ("Платформа", ""),
    ]]
    products = [Product(
        product_key=str(i), name=f"Family {i:03}",
        vendor="Программы и лицензии Example", product_type=kind,
        category_path=["Root", f"Leaf {kind}"],
        raw_fields={"vendor": "Программы и лицензии Example"},
        variants=[Variant(sku=str(i), name="SKU", url="https://example.test", params=params)],
    ) for i, kind in enumerate(["софт", "электроника", "услуга"] * 101)]
    products.append(Product(product_key="missing", name="Missing vendor"))
    data = build_vocabulary(products, source={})
    assert {row["kind"] for row in data["categories"]} == {"software", "hardware", "service"}
    assert data["vendors"] == [
        {"name": "Example", "product_count": 303,
         "raw_spellings": ["Программы и лицензии Example"],
         "kinds": {"hardware": 101, "service": 101, "software": 101}},
        {"name": "", "product_count": 1, "raw_spellings": [""], "kinds": {"software": 1}},
    ]
    assert data["license_types"] == [{"value": "Продление", "variant_count": 303}]
    assert data["os_values"] == [{"value": "Linux", "variant_count": 303}]
    assert len(data["families"]) == 300
    assert data["families"][0] == {
        "vendor": "Example", "name": "Family 000", "product_count": 1, "variant_count": 1,
        "kind": "software",
    }


def test_a2_committed_full_catalogue_provenance_and_prompt(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    data = load_vocabulary()
    assert data["source"]["feed_sha256"] == FEED_HASH
    assert data["source"]["catalog_date"] == "2026-11-25 14:12"
    assert len(data["source"]["products_sha256"]) == 64
    assert data["product_count"] == 12538
    assert data["variant_count"] == 136040
    vendors = {row["name"] for row in data["vendors"]}
    for name in ("Kaspersky", "Astra", "МойОфис"):
        assert name in vendors
    text = prompt_text(4000)
    assert len(text) <= 4000
    assert "categories" in text and "vendors:" in text
    assert len(data["families"]) == 300
    assert sum(row["product_count"] for row in data["vendors"]) == data["product_count"]


def test_committed_snapshot_records_every_vendor_and_family_kind():
    data = load_vocabulary()
    kinds = {"software", "hardware", "service"}
    for row in data["vendors"]:
        assert row["kinds"] and set(row["kinds"]) <= kinds
        assert all(isinstance(count, int) and count > 0 for count in row["kinds"].values())
        assert sum(row["kinds"].values()) == row["product_count"]
    assert all(row["kind"] in kinds for row in data["families"])
    vendors = {row["name"]: row for row in data["vendors"]}
    assert vendors["Бюрократ"]["kinds"] == {"hardware": 159}
    assert vendors["МойОфис"]["kinds"] == {"software": 5}


def _line(text, label):
    return next(line for line in text.splitlines() if line.startswith(label + ":"))


def test_committed_prompt_covers_b2b_software_and_hardware(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    text = prompt_text(4000)
    assert len(text) <= 4000 and "not exhaustive" in text
    for name in ("Kaspersky", "Astra", "МойОфис"):
        assert f'"{name}"' in _line(text, "vendors")
    assert '"Антивирусы и безопасность"' in _line(text, "categories software top")
    assert "Kaspersky: " in _line(text, "families")
    assert _line(text, "categories hardware top")
    assert text == prompt_text(4000)


def test_sourced_low_count_vendor_shares_space_with_catalogue_volume(monkeypatch, tmp_path):
    directory = tmp_path / "knowledge"
    directory.mkdir()

    def record(target, *, status="catalog_documented", source="synthetic alias"):
        return {"type": "alias", "source": source, "target": target,
                "direction": "source_to_target", "source_url": "catalog",
                "verified_on": "2026-11-27", "verified_by": "synthetic test",
                "evidence_status": status, "scope": "Synthetic vendor label only",
                "note": "Synthetic vocabulary; no real vendor claim"}

    rows = [record("vendor:NamedTiny"), record("vendor:ProposedTiny", status="proposed"),
            record("vendor:RackWorks000"), record("group:NamedTiny")]
    (directory / "aliases.yaml").write_text(yaml.safe_dump({"schema_version": 1,
                                                           "entries": rows}))
    monkeypatch.setattr(vocabulary_module, "project_path", lambda path: tmp_path / path)
    data = _built_mixed_catalogue()
    data["vendors"].extend(
        {"name": name, "product_count": count, "raw_spellings": [name],
         "kinds": {"software": count}}
        for name, count in [(f"Volume{i:03}", 100 - i) for i in range(80)]
        + [("NamedTiny", 1), ("UnnamedTiny", 1), ("ProposedTiny", 1)]
    )
    text = prompt_text(700, vocabulary=data)
    vendors = _line(text, "vendors")
    assert len(text) <= 700
    assert '"NamedTiny"' in vendors and '"Volume000"' in vendors
    assert '"UnnamedTiny"' not in vendors and '"ProposedTiny"' not in vendors
    assert "RackWorks" not in vendors
    assert _line(text, "categories hardware top")
    assert vocabulary_module._knowledge_vendor_counts(data)["NamedTiny"] == 1
    reversed_data = {k: list(reversed(v)) if isinstance(v, list) else v
                     for k, v in data.items()}
    assert text == prompt_text(700, vocabulary=reversed_data)


def test_sourced_vendor_raw_spelling_and_family_label_are_exact(monkeypatch):
    data = {"vendors": [{"name": "Brand", "raw_spellings": ["Программы и лицензии Brand"]}]}
    base = {"type": "alias", "evidence_status": "catalog_documented"}
    monkeypatch.setattr(vocabulary_module, "load_knowledge", lambda _: [
        {**base, "source": "alias", "target": "vendor:Программы и лицензии Brand"},
        {**base, "source": "other alias", "target": "vendor:Программы и лицензии Brand"},
        {**base, "source": "alias", "target": "family:Brand"},
        {**base, "source": "alias", "target": "family:Brand Extended"},
        {**base, "source": "alias", "target": "group:Brand"},
    ])
    assert vocabulary_module._knowledge_vendor_counts(data) == {"Brand": 2}


def test_only_sourced_directed_recommendation_reasons_name_vendors(monkeypatch, tmp_path):
    directory = tmp_path / "knowledge"
    directory.mkdir()
    base = {"type": "alternative", "source": "group:synthetic",
            "target": "group:other", "direction": "source_to_target",
            "source_url": "https://example.test/vendor", "verified_on": "2026-11-27",
            "verified_by": "synthetic test", "evidence_status": "functional_alternative",
            "reason": "Consider NamedTiny for documents."}
    rows = [base, {**base, "reason": "Consider PrefixExtended."},
            {**base, "reason": "ProposedTiny", "evidence_status": "proposed"},
            {**base, "reason": "ReversedTiny", "direction": "target_to_source"},
            {**base, "reason": "UndatedTiny", "verified_on": "unknown"},
            {**base, "reason": "UnsourcedTiny", "source_url": ""},
            {**base, "reason": "Consider something else.", "caveat": "CaveatTiny"}]
    (directory / "relations.yaml").write_text(yaml.safe_dump({"schema_version": 1,
                                                             "entries": rows}))
    monkeypatch.setattr(vocabulary_module, "project_path", lambda path: tmp_path / path)
    data = {"vendors": [{"name": name} for name in
                        ("NamedTiny", "Prefix", "ProposedTiny", "ReversedTiny",
                         "UndatedTiny", "UnsourcedTiny", "CaveatTiny")]}
    assert vocabulary_module._knowledge_vendor_counts(data) == {"NamedTiny": 1}


@pytest.mark.parametrize("budget", [1200, 2500, 3999, 4000, 4001, 8000])
def test_typed_committed_prompt_budget_and_software_separation(budget):
    text = prompt_text(budget)
    assert len(text) <= budget
    vendors = _line(text, "vendors")
    assert '"Бюрократ"' not in vendors
    assert _line(text, "categories hardware top")
    if budget >= 4000:
        for name in ("Kaspersky", "МойОфис", "Astra"):
            assert f'"{name}"' in vendors


def _mixed_vocabulary():
    rows = [("software", "top", "Office"), ("hardware", "top", "Printers"),
            ("service", "top", "Support"), ("hardware", "leaf", "Toner")]
    return {
        "categories": [{"kind": k, "level": lv, "name": n, "path": [n], "product_count": 5}
                       for k, lv, n in rows],
        "vendors": [{"name": f"Hard{i}", "product_count": 500 - i, "raw_spellings": []}
                    for i in range(60)]
        + [{"name": "Софтик", "product_count": 3, "raw_spellings": []},
           {"name": "Suite Corp", "product_count": 2, "raw_spellings": []}],
        "families": [{"vendor": "Suite Corp", "name": 'Suite "Pro" 2', "product_count": 1,
                      "variant_count": 40}],
        "license_types": [{"value": "Подписка", "variant_count": 9}],
        "os_values": [],
    }


def test_novel_vocabulary_gives_software_a_share_and_keeps_hardware():
    data = _mixed_vocabulary()
    text = prompt_text(700, vocabulary=data)
    assert len(text) <= 700
    assert '"Suite Corp"' in _line(text, "vendors")
    assert '"Софтик"' in _line(text, "vendors")
    assert 'Suite Corp: Suite \\"Pro\\" 2' in text
    assert '"Printers"' in text and '"Support"' in text
    assert '"Hard0"' in _line(text, "vendors (hardware/other)")
    assert text.count("Hard") < 60  # bounded: hardware volume does not crowd software out


def _built_mixed_catalogue():
    def product(key, name, vendor, kind, path):
        return Product(product_key=key, name=name, vendor=vendor, product_type=kind,
                       category_path=[path],
                       variants=[Variant(sku=key, name=name, url="https://example.test")])
    products = [product(str(i), f"Chassis {i:03}", f"RackWorks{i:03}", "электроника", "Hardware")
                for i in range(200)]
    products += [product("sw", "OfficeWeave Business", "Weave Systems", "софт", "Software"),
                 product("svc", "Managed Support", "ZCare", "услуга", "Services")]
    return build_vocabulary(products, source={})


@pytest.mark.parametrize("limit", [700, 1500, 4000])
def test_built_vocabulary_keeps_software_when_hardware_families_dominate(limit):
    data = _built_mixed_catalogue()
    text = prompt_text(limit, vocabulary=data)
    assert len(text) <= limit
    assert '"Weave Systems"' in _line(text, "vendors")
    assert "Weave Systems: OfficeWeave Business" in _line(text, "families")
    assert '"ZCare"' in _line(text, "vendors (hardware/service)")
    assert "RackWorks" in text
    assert text == prompt_text(limit, vocabulary={k: list(reversed(v)) if isinstance(v, list)
                                                   else v for k, v in data.items()})


def test_older_snapshot_without_kinds_still_renders():
    data = _mixed_vocabulary()
    assert all("kinds" not in row for row in data["vendors"])
    assert _line(prompt_text(700, vocabulary=data), "vendors")


def test_input_order_does_not_change_prompt():
    data = _mixed_vocabulary()
    shuffled = {key: list(reversed(rows)) for key, rows in data.items()}
    for limit in (0, 1, 80, 150, 400, 4000):
        assert prompt_text(limit, vocabulary=data) == prompt_text(limit, vocabulary=shuffled)


def test_every_limit_is_bounded_and_values_stay_whole():
    data = _mixed_vocabulary()
    for limit in list(range(0, 400, 7)) + [1000, 4000, 10000]:
        text = prompt_text(limit, vocabulary=data)
        assert len(text) <= limit
        for line in text.splitlines()[1:]:
            label, _, body = line.partition(": ")
            assert body.startswith('"') or "Suite Corp: " in body
            assert body.count('"') - body.count('\\"') >= 2
            assert not body.endswith(";")


@pytest.mark.parametrize("limit", [0, 1, 70, 100, 500, 4000, 10000])
def test_prompt_respects_budget(limit):
    assert len(prompt_text(limit, vocabulary=build_vocabulary([], source={}))) <= limit


def test_prompt_rejects_negative_budget():
    with pytest.raises(ValueError, match="nonnegative"):
        prompt_text(-1)
