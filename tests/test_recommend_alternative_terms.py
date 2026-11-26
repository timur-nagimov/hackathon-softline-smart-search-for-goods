"""Genuine fixture regressions and explicitly synthetic purchase-term controls."""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
import yaml
from fastapi.testclient import TestClient

from search import api as api_module
from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.normalize import correct_layout
from search.rank import search
from search.recommend import recommend
from search.understand import understand

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.mark.parametrize("query", ["Windows 10 на 2 года", "Windows 10 Pro на 2 года"])
def test_a1_genuine_api_and_recommend_select_own_two_year_variant(products, query, monkeypatch):
    def dated_recommend(*args, **kwargs):
        return recommend(*args, **kwargs, now=NOW)

    monkeypatch.setattr(api_module, "recommend", dated_recommend)
    with TestClient(create_app(products=products)) as client:
        response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    payload = response.json()
    assert payload["understanding"]["constraints"]["duration_months"] == 24
    cards = [c for c in payload["recommendations"] if c["product_key"] == "group:121231"]
    source_keys = [c["product_key"] for c in payload["results"] if c.get("relevant")]
    cards += [
        c
        for c in recommend(query, products, source_keys, now=NOW)
        if c["product_key"] == "group:121231"
    ]
    assert len(cards) == 2
    for card in cards:
        assert card["selected_sku"] == "482095"
        selected = next(v for v in card["variants"] if v["sku"] == "482095")
        assert selected["available"]
        assert (card["price"], card["url"]) == (selected["price"], selected["url"])
        assert card["constraint_status"] == {"duration_months": "match"}
        assert card["caveat"] in card["explanation"]
        assert not card["compatibility_badge_eligible"]
        if card["evidence_status"] == "catalog_category":
            observed = card["provenance"]["catalog_observations"]["target"]
            assert (observed["sku"], observed["url"]) == ("482095", selected["url"])
            assert card["date"] == observed["date"] == "2026-11-25"
    target = search("Astra Linux Special Edition на 2 года", products)["results"][0]
    assert target["product_key"] == "group:121231"
    assert target["selected_sku"] == "482095"
    assert target["constraint_status"]["duration_months"] == "match"


@pytest.mark.parametrize("query,months", [
    ("Windows 10 for 2 years", 24),
    ("цштвщцы 10 ащк 2 нуфкы", 24),
    ("Windows 10 на -2 года", None),
    ("Windows 10 на +2 года", None),
    ("Windows 10 на 1/2 года", None),
    ("Windows 10 на 1 . 2 года", None),
])
def test_a4_genuine_http_and_direct_share_original_interpretation(products, query, months):
    with TestClient(create_app(products=products)) as client:
        response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    payload = response.json()
    parsed = payload["understanding"]
    assert parsed["constraints"].get("duration_months") == months
    if query.startswith("цшт"):
        assert "layout" in parsed["mechanisms"]
    keys = [c["product_key"] for c in payload["results"] if c.get("relevant")]
    cards = [
        next(c for c in collection if c["product_key"] == "group:121231")
        for collection in (
            payload["recommendations"], recommend(query, products, keys, now=NOW),
        )
    ]
    for card in cards:
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        assert (card["price"], card["url"]) == (selected["price"], selected["url"])
        if card["evidence_status"] == "catalog_category":
            witness = card["provenance"]["catalog_observations"]["target"]
            assert (witness["sku"], witness["url"]) == (card["selected_sku"], card["url"])
        if months:
            assert card["selected_sku"] == "482095"
            assert selected["available"]
            assert card["constraint_status"] == {"duration_months": "match"}
        else:
            assert "duration_months" not in card.get("constraint_status", {})
            assert "Срок действия: соответствует запросу" not in card["explanation"]


@pytest.mark.parametrize("term,months", [
    ("for 1,25 years", 15), ("на 0.25 года", 3),
    ("на −3 года", None), ("for 1e2 years", None),
    ("на 1, 25 года", None), ("на 0.1 года", None),
])
@pytest.mark.parametrize("order", ["before", "after"])
def test_a4_novel_raw_terms_and_orders_follow_shared_semantics(tmp_path, term, months, order):
    synthetic = catalog([
        variant("cheap", 10, [("Срок действия", "12 мес.")]),
        variant("matching", 90, [("Срок действия", f"{months or 15} мес.")]),
    ])
    query = f"{term} Synthetic Source" if order == "before" else f"Synthetic Source {term}"
    assert understand(query, synthetic, tmp_path).constraints.get("duration_months") == months
    (card,) = recommend(query, synthetic, [synthetic[0].product_key], tmp_path, now=NOW)
    if months:
        assert card["selected_sku"] == "matching"
        assert card["constraint_status"] == {"duration_months": "match"}
    else:
        assert card["selected_sku"] == "cheap"
        assert "constraint_status" not in card


def test_a4_novel_layout_purchase_terms_use_same_knowledge(tmp_path):
    synthetic = catalog([
        variant("cheap", 10, [("К-во пользователей до", "7")]),
        variant("matching", 90, [("К-во пользователей до", "17")]),
    ])
    synthetic[0].name = "Prism Journal"
    query = correct_layout("Prism Journal for 17 users renewal", "en_to_ru")
    parsed = understand(query, synthetic, tmp_path)
    assert "layout" in parsed.mechanisms
    assert parsed.constraints["users"] == 17
    assert parsed.constraints["license_type"] == "renewal"
    (card,) = recommend(query, synthetic, [synthetic[0].product_key], tmp_path, now=NOW)
    assert card["selected_sku"] == "matching"
    assert card["constraint_status"] == {"users": "match", "license_type": "unknown"}


def variant(sku, price, params=(), *, available=True):
    return Variant(
        sku,
        "Synthetic replacement",
        "https://example.org/" + sku,
        price=price,
        available=available,
        params=[{"name": k, "value": v, "unit": None} for k, v in params],
    )


def catalog(variants):
    """Synthetic source and replacement, never real product/source evidence."""
    source = Product(
        "synthetic:source",
        "Synthetic Source",
        category_ids=["synthetic:os"],
        variants=[variant("source", 1, available=False)],
        available=False,
        raw_fields={"catalog_date": "2024-02-29 13:37"},
    )
    target = Product(
        "synthetic:target",
        "Synthetic Target",
        category_ids=["synthetic:os"],
        variants=variants,
        available=True,
        raw_fields={"catalog_date": "2024-02-29 15:00"},
    )
    return [source, target]


def curated(tmp_path, relation="alternative", *, absent=False):
    row = {
        "id": "synthetic:relation",
        "type": relation,
        "source": "synthetic:source",
        "target": "synthetic:target",
        "source_url": "https://example.org/relation",
        "verified_on": "2024-02-29",
        "verified_by": "synthetic-test",
        "direction": "source_to_target",
        "reason": "Synthetic functional relation.",
        "caveat": "Проверьте функции и платформу; эквивалентность не подтверждена.",
        "evidence_status": {
            "alternative": "functional_alternative",
            "complements": "task_template",
            "compatible_with": "verified_matrix",
        }[relation],
    }
    if absent:
        row.pop("source")
        row.update(source_name="ABBYY FineReader", source_status="not_in_feed")
    if relation == "compatible_with":
        row.update(
            compatibility_badge_eligible=True,
            valid_until="2027-01-01",
            matrix_url="https://example.org/matrix",
        )
        for prefix, sku in (("source", "source"), ("target", "cheap")):
            row[prefix + "_sku"] = sku
            for key, value in (
                ("version", "1"),
                ("platform", "Linux"),
                ("edition", "Standard"),
                ("architecture", "x64"),
            ):
                row[prefix + "_" + key] = value
    key = "unavailable_source_alternatives" if absent else "entries"
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({key: [row]}))
    return row


@pytest.mark.parametrize(
    "query,key,wrong,right",
    [
        (
            "Synthetic Source на 18 месяцев",
            "duration_months",
            ("Срок действия", "12 мес."),
            ("Срок действия", "18 мес."),
        ),
        (
            "Synthetic Source for 17 users",
            "users",
            ("К-во пользователей до", "7"),
            ("К-во пользователей до", "20"),
        ),
        ("Synthetic Source для 9 устройств", "devices", ("К-во узлов", "3"), ("К-во узлов", "9")),
        (
            "Synthetic Source новая лицензия",
            "license_type",
            ("Тип лицензии", "Продление"),
            ("Тип лицензии", "Полная"),
        ),
        (
            "Synthetic Source продление",
            "license_type",
            ("Тип лицензии", "Полная"),
            ("Тип лицензии", "Продление"),
        ),
    ],
)
@pytest.mark.parametrize("curated_relation", [False, True])
def test_a2_novel_terms_precede_price(
    products, tmp_path, query, key, wrong, right, curated_relation
):
    synthetic = catalog([variant("cheap", 10, [wrong]), variant("matching", 90, [right])])
    if curated_relation:
        curated(tmp_path)
    before = deepcopy(synthetic)
    (card,) = recommend(query, synthetic, [synthetic[0].product_key], tmp_path, now=NOW)
    assert card["selected_sku"] == "matching"
    assert (card["price"], card["url"]) == (90, "https://example.org/matching")
    assert card["constraint_status"] == {key: "match"}
    if not curated_relation:
        assert card["provenance"]["catalog_observations"]["target"]["sku"] == "matching"
    assert synthetic == before


@pytest.mark.parametrize(
    "params,status",
    [
        ([], "unknown"),
        ([("Срок действия", "12 мес.")], "conflict"),
        ([("Срок действия", "18 мес."), ("Срок действия", "12 мес.")], "conflict"),
        ([("К-во пользователей до", "7"), ("К-во пользователей до", "17")], "unknown"),
    ],
)
def test_a2_no_matching_evidence_is_explicit(tmp_path, params, status):
    synthetic = catalog([variant("only", 10, params)])
    synthetic[1].raw_fields.clear()
    (card,) = recommend(
        "Synthetic Source на 18 месяцев", synthetic, [synthetic[0].product_key], tmp_path, now=NOW
    )
    assert card["constraint_status"] == {"duration_months": status}
    expected = "не соответствует запросу" if status == "conflict" else "нет подтверждения"
    assert expected in card["explanation"]
    assert card["date"] is None
    assert "Дата общего наблюдения каталога неизвестна" in card["caveat"]
    assert card["provenance"]["catalog_observations"]["target"]["sku"] == "only"


def test_a2_identity_platform_independent_and_all_terms_jointly_checked(tmp_path):
    good = [
        ("Срок действия", "18 мес."),
        ("К-во пользователей до", "17"),
        ("К-во узлов", "9"),
        ("Тип лицензии", "Полная"),
        ("Версия", "1.0"),
        ("ОС", "Linux"),
        ("Редакция", "Other Edition"),
    ]
    synthetic = catalog([variant("cheap", 10, good[:-4]), variant("matching", 90, good)])
    (card,) = recommend(
        "Synthetic Source version 5.0 2024 Special Edition on Windows "
        "на 18 месяцев для 17 пользователей и 9 устройств новая лицензия",
        synthetic,
        [synthetic[0].product_key],
        tmp_path,
        now=NOW,
    )
    assert card["selected_sku"] == "matching"
    assert card["constraint_status"] == dict.fromkeys(
        ["duration_months", "users", "devices", "license_type"], "match"
    )
    assert not card["compatibility_badge_eligible"]


@pytest.mark.parametrize("relation", ["complements", "compatible_with"])
def test_a2_complements_and_certified_sku_bindings_stay_independent(tmp_path, relation):
    identity = [("Версия", "1"), ("ОС", "Linux"), ("Редакция", "Standard"), ("Архитектура", "x64")]
    synthetic = catalog(
        [
            variant("cheap", 10, identity + [("Срок действия", "12 мес.")]),
            variant("matching", 90, [("Срок действия", "18 мес.")]),
        ]
    )
    synthetic[0].available = True
    synthetic[0].variants[0].params = [{"name": k, "value": v, "unit": None} for k, v in identity]
    curated(tmp_path, relation)
    (card,) = recommend(
        "Synthetic Source на 18 месяцев", synthetic, [synthetic[0].product_key], tmp_path, now=NOW,
        selected_sources={synthetic[0].product_key: synthetic[0].variants[0].sku},
    )
    assert card["selected_sku"] == "cheap"
    assert "constraint_status" not in card
    assert card["compatibility_badge_eligible"] == (relation == "compatible_with")


def test_a2_absent_source_alternative_preserves_curated_evidence_and_own_badges(tmp_path):
    synthetic = catalog(
        [
            variant("cheap", 10, [("Срок действия", "12 мес.")]),
            variant("matching", 90, [("Срок действия", "18 мес.")]),
        ]
    )
    synthetic[1].variants[0].oldprice = 100
    original = curated(tmp_path, absent=True)
    (card,) = recommend("FineReader PDF 16 на 18 месяцев", synthetic[1:], [], tmp_path, now=NOW)
    assert card["selected_sku"] == "matching"
    assert card["date"] == "2024-02-29"
    assert card["provenance"] == original
    assert "отсутствует в каталоге" in card["explanation"]
    assert card["badges"] == []
    assert card["constraint_status"] == {"duration_months": "match"}


def test_a2_unconstrained_selection_and_empty_variant_controls(tmp_path):
    synthetic = catalog([variant("cheap", 10), variant("expensive", 90)])
    (card,) = recommend(
        "Synthetic Source", synthetic, [synthetic[0].product_key], tmp_path, now=NOW
    )
    assert card["selected_sku"] == "cheap"
    assert "constraint_status" not in card
    synthetic[1].variants.clear()
    assert (
        recommend(
            "Synthetic Source на 18 месяцев",
            synthetic,
            [synthetic[0].product_key],
            tmp_path,
            now=NOW,
        )
        == []
    )


@pytest.mark.parametrize(
    "values,expected",
    [
        (["5", "50"], "conflict"),
        (["50", "5"], "conflict"),
        (["5-50"], "match"),
    ],
)
def test_a2_shared_validator_preserves_independent_device_assertions(tmp_path, values, expected):
    """Synthetic repeated exact assertions differ from an explicit sourced range."""
    synthetic = catalog([variant("only", 10, [("К-во узлов", n) for n in values])])
    (card,) = recommend(
        "Synthetic Source для 20 устройств",
        synthetic,
        [synthetic[0].product_key],
        tmp_path,
        now=NOW,
    )
    assert card["constraint_status"] == {"devices": expected}
    if expected == "conflict":
        assert "не соответствует запросу" in card["explanation"]


def test_a2_shared_validator_prefers_explicit_range_to_contradictory_cheap_sku(tmp_path):
    synthetic = catalog(
        [
            variant("cheap", 10, [("К-во узлов", "5"), ("К-во узлов", "50")]),
            variant("matching", 90, [("К-во узлов", "5-50")]),
        ]
    )
    (card,) = recommend(
        "Synthetic Source для 20 устройств",
        synthetic,
        [synthetic[0].product_key],
        tmp_path,
        now=NOW,
    )
    assert card["selected_sku"] == "matching"
    assert card["constraint_status"] == {"devices": "match"}


def test_a3_retained_comparison_records_complete_fixed_input_quality_pair():
    import hashlib
    import json

    directory = project_path("docs/alternative-purchase-terms")
    summary = json.loads((directory / "comparison.json").read_text())
    manifests = [
        json.loads((directory / (label + ".manifest.json")).read_text())
        for label in ("api-before", "api-after")
    ]
    assert summary["queries"] == 466
    assert summary["fixed_tree_during_each_run"] is True
    assert summary["changed_tree_paths"] == ["src/search/recommend.py"]
    assert all(m["fixed_tree"] and m["responses"] == 466 for m in manifests)
    assert manifests[0]["capture_script_sha256"] == manifests[1]["capture_script_sha256"]
    captured_script = (directory / "captured-script.txt").read_bytes()
    assert hashlib.sha256(captured_script).hexdigest() == summary["capture_script_sha256"]
    for name, sha in summary["source_hashes"].items():
        assert manifests[0]["tree"][name] == manifests[1]["tree"][name] == sha
    for label, manifest in zip(("api-before", "api-after"), manifests, strict=True):
        raw_name = label + ".responses.json.gz"
        assert manifest["artifacts"][raw_name] == summary["raw_artifacts"][raw_name]
        assert len(bytes.fromhex(manifest["artifacts"][raw_name])) == 32
        file_name = label + ".manifest.json"
        actual = hashlib.sha256((directory / file_name).read_bytes()).hexdigest()
        assert summary["manifest_sha256"][file_name] == actual
    for metrics in summary["official_metrics"].values():
        assert metrics["entire_engine_metric_object_equal"] is True
        assert metrics["before"] == metrics["after"]
        assert metrics["before"]["counts"]["queries"] == 466


def test_a3_review_pair_reconstructs_both_complete_artifacts():
    import json
    import runpy

    directory = project_path("docs/alternative-purchase-terms/review-fix")
    summary = json.loads((directory / "comparison.json").read_text())
    verifier = runpy.run_path(str(directory / "pack.py"))["verify"]
    before, after = verifier(directory)
    assert before == after
    assert summary["changed_complete_responses"] == 0
    assert summary["selected_sku_changes"] == []
    assert summary["retained_artifact_bytes"] == 40647725 < 50 * 1024 * 1024
    expected = {
        "feed.xml": "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148",
        "index/products.json": "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab",
        "index/search.sqlite3": "68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6",
        "index/metadata.json": "9802bf329bbd46a135651d55b30c69b2efd4e511e309c9312bc480614e61c7ef",
    }
    for label in ("before", "after"):
        manifest = json.loads((directory / (label + ".manifest.json")).read_text())
        assert manifest["hash_seed"] == "0"
        assert all(manifest["tree"]["data/review-inputs/" + k] == v for k, v in expected.items())


def test_a3_review_verifier_rejects_corrupted_retained_payload(tmp_path):
    import json
    import runpy

    directory = project_path("docs/alternative-purchase-terms/review-fix")
    summary = json.loads((directory / "comparison.json").read_text())
    name = "changed-responses.json.gz"
    summary["retained_artifacts"] = {name: summary["retained_artifacts"][name]}
    (tmp_path / "comparison.json").write_text(json.dumps(summary))
    (tmp_path / name).write_bytes((directory / name).read_bytes() + b"corrupt")
    verifier = runpy.run_path(str(directory / "pack.py"))["verify"]
    with pytest.raises(AssertionError, match=name):
        verifier(tmp_path)
